#pragma once
#include <nsparse/detail/meta.h>
#include <nsparse/detail/util.h>
#include <nsparse/detail/count_nz.cuh>

#include <cub/cub.cuh>

#include <iostream>

#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <thrust/allocate_unique.h>
#include <thrust/copy.h>
#include <thrust/device_ptr.h>
#include <thrust/device_vector.h>
#include <thrust/host_vector.h>
#include <thrust/transform_reduce.h>
#include <utility>
#include <vector>

namespace nsparse {

template <typename index_type, typename alloc_type>
struct count_nz_functor_t {
  template <typename T>
  using container_t = thrust::device_vector<T, typename alloc_type::template rebind<T>::other>;

  using permutation_t = decltype(thrust::uninitialized_allocate_unique_n<index_type>(
      std::declval<alloc_type>(), size_t{}));

  template <size_t count>
  struct bin_offsets_t {
    index_type values[count];
  };

  ~count_nz_functor_t() {
    for (auto stream : streams)
      if (stream != nullptr)
        cudaStreamDestroy(stream);
  }

  struct global_hash_table_state_t {
    container_t<index_type> hash_table;
    container_t<index_type> hashed_row_offsets;
    container_t<index_type> hashed_row_indices;
  };

  struct row_index_res_t {
    container_t<index_type> row_index;
    global_hash_table_state_t global_hash_table_state;
    permutation_t owned_permutation;
    thrust::device_ptr<index_type> permutation;
    thrust::host_vector<index_type> bin_sizes;
    thrust::host_vector<index_type> bin_offsets;
    bool known_empty;
  };

  template <typename... Borders>
  void exec_pwarp_row(
      const container_t<index_type>& a_col_idx, const container_t<index_type>& a_row_idx,
      const container_t<index_type>& b_col_idx, const container_t<index_type>& b_row_idx,
      thrust::device_ptr<const index_type> permutation, const thrust::host_vector<index_type>& bin_offset,
      const thrust::host_vector<index_type>& bin_size, container_t<index_type>& row_idx,
      std::tuple<Borders...>) {
    constexpr size_t pwarp = 4;

    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0
             ? count_nz_pwarp_row<index_type, pwarp, Borders::config_t::block_size,
                                  Borders::max_border>
             <<<util::div(bin_size[Borders::bin_index] * pwarp, Borders::config_t::block_size),
                Borders::config_t::block_size>>>(
                 a_row_idx.data(), a_col_idx.data(),
                 b_row_idx.data(), b_col_idx.data(),
                 permutation + bin_offset[Borders::bin_index], row_idx.data(),
                 bin_size[Borders::bin_index])
             : void()));
  }

  template <typename... Borders>
  void exec_block_row(
      const container_t<index_type>& a_col_idx, const container_t<index_type>& a_row_idx,
      const container_t<index_type>& b_col_idx, const container_t<index_type>& b_row_idx,
      thrust::device_ptr<const index_type> permutation, const thrust::host_vector<index_type>& bin_offset,
      const thrust::host_vector<index_type>& bin_size, container_t<index_type>& row_idx,
      std::tuple<Borders...>) {
    static_assert(meta::all_of<(Borders::config_t::block_size % 32 == 0)...>);

    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0 ? count_nz_block_row<index_type, Borders::max_border>
             <<<(index_type)bin_size[Borders::bin_index], Borders::config_t::block_size, 0, stream_for_bin(Borders::bin_index)>>>(
                 a_row_idx.data(), a_col_idx.data(),
                 b_row_idx.data(), b_col_idx.data(),
                 permutation + bin_offset[Borders::bin_index], row_idx.data())
                                          : void()));
  }

  template <typename Border>
  global_hash_table_state_t exec_global_row(
      index_type n_cols, const container_t<index_type>& a_col_idx,
      const container_t<index_type>& a_row_idx, const container_t<index_type>& b_col_idx,
      const container_t<index_type>& b_row_idx, thrust::device_ptr<const index_type> permutation,
      const thrust::host_vector<index_type>& bin_offset, const thrust::host_vector<index_type>& bin_size,
      container_t<index_type>& row_idx, std::tuple<Border>) {
    index_type size = bin_size[Border::bin_index];

    if (size == 0)
      return {};

    container_t<index_type> aka_fail_stat(
        permutation + bin_offset[Border::bin_index],
        permutation + bin_offset[Border::bin_index] + size);

    container_t<index_type> hash_table_offsets(size + 1);

    thrust::transform(aka_fail_stat.begin(), aka_fail_stat.end(), hash_table_offsets.begin(),
                      [prod = row_idx.data()] __device__(auto row_id) { return prod[row_id]; });

    // The CUDA 12.4 segmented sort takes an int item count.
    const auto candidate_count = thrust::transform_reduce(
        hash_table_offsets.begin(), hash_table_offsets.begin() + size,
        [] __host__ __device__(index_type count) { return std::uint64_t{count}; },
        std::uint64_t{0}, thrust::plus<std::uint64_t>{});
    if (candidate_count > std::uint64_t{std::numeric_limits<int>::max()} ||
        candidate_count > std::numeric_limits<index_type>::max())
      throw std::overflow_error("CUDA SpGEMM candidate count exceeds segmented sort capacity");

    thrust::exclusive_scan(hash_table_offsets.begin(), hash_table_offsets.end(),
                           hash_table_offsets.begin());

    using namespace util;

    util::resize_and_fill_max(hash_table, candidate_count);

    count_nz_block_row_large<index_type><<<size, Border::config_t::block_size>>>(
        n_cols, a_row_idx.data(), a_col_idx.data(),
        b_row_idx.data(), b_col_idx.data(), aka_fail_stat.data(), hash_table_offsets.data(),
        hash_table.data());

    container_t<index_type> sorted_hash_table(hash_table.size());

    size_t temp_storage_bytes = 0;
    cub::DeviceSegmentedRadixSort::SortKeys(
        nullptr, temp_storage_bytes, thrust::raw_pointer_cast(hash_table.data()),
        thrust::raw_pointer_cast(sorted_hash_table.data()), static_cast<int>(candidate_count), size,
        thrust::raw_pointer_cast(hash_table_offsets.data()),
        thrust::raw_pointer_cast(hash_table_offsets.data()) + 1);

    storage.resize(temp_storage_bytes);

    cub::DeviceSegmentedRadixSort::SortKeys(
        thrust::raw_pointer_cast(storage.data()), temp_storage_bytes,
        thrust::raw_pointer_cast(hash_table.data()),
        thrust::raw_pointer_cast(sorted_hash_table.data()), static_cast<int>(candidate_count), size,
        thrust::raw_pointer_cast(hash_table_offsets.data()),
        thrust::raw_pointer_cast(hash_table_offsets.data()) + 1);

    count_unique_global_row<index_type, 256><<<size, 256>>>(
        thrust::raw_pointer_cast(sorted_hash_table.data()),
        thrust::raw_pointer_cast(hash_table_offsets.data()),
        thrust::raw_pointer_cast(aka_fail_stat.data()), thrust::raw_pointer_cast(row_idx.data()));

    return {std::move(sorted_hash_table), std::move(hash_table_offsets), std::move(aka_fail_stat)};
  }

  static constexpr unsigned lanes_per_row = 4;
  static constexpr unsigned threads_per_block = 128;
  static constexpr unsigned rows_per_block = threads_per_block / lanes_per_row;

  template <typename... Borders>
  static __device__ void classify_item(index_type item, index_type n_rows, index_type work_items,
                                      bool sparse_left, index_type max_c_cols,
                                      const index_type* rpt_a, const index_type* col_a, const index_type* rpt_b,
                                      index_type* bin_size, index_type* permutation, index_type permutation_size,
                                      index_type* sparse_counts, index_type* sparse_rows, index_type* prod_per_row) {
    constexpr size_t unused_bin = meta::max_bin<Borders...> + 1;
    using small_bins = decltype(meta::filter<meta::pwarp_row, Borders...>);
    static_assert(std::tuple_size<small_bins>::value == 1);
    constexpr size_t small_bin = std::tuple_element_t<0, small_bins>::bin_index;
    if (item >= work_items)
      return;
    const auto lane = threadIdx.x % lanes_per_row;
    const unsigned tile_start = (threadIdx.x % 32) / lanes_per_row * lanes_per_row;
    const unsigned mask = ((1u << lanes_per_row) - 1) << tile_start;

    index_type rid = item;
    if (sparse_left) {
      if (lane == 0) {
        // Find the row containing this entry, skipping equal offsets.
        index_type end = n_rows;
        rid = 0;
        while (rid < end) {
          const index_type mid = rid + (end - rid) / 2;
          if (rpt_a[mid + 1] <= item)
            rid = mid + 1;
          else
            end = mid;
        }
      }
      rid = __shfl_sync(mask, rid, 0, lanes_per_row);
      // Only the first entry classifies the row.
      if (rpt_a[rid] != item) {
        if (lane == 0)
          sparse_counts[item] = 0;
        return;
      }
    }

    index_type prod = 0;

    index_type a_begin = rpt_a[rid];
    index_type a_end = rpt_a[rid + 1];

    for (size_t j = size_t(a_begin) + lane; j < a_end; j += lanes_per_row) {
      index_type val_a = col_a[j];
      prod += rpt_b[val_a + 1] - rpt_b[val_a];
    }

    // A row owns an aligned four-lane tile, including the last partial block.
    for (unsigned delta = lanes_per_row / 2; delta > 0; delta /= 2)
      prod += __shfl_xor_sync(mask, prod, delta, lanes_per_row);
    prod = min(max_c_cols, prod);

    if (lane == 0) {
      if (sparse_left) {
        sparse_counts[item] = prod;
        sparse_rows[item] = rid;
      } else {
        prod_per_row[rid] = prod;
      }
      size_t bin = meta::select_bin<Borders...>(prod, unused_bin);
      if (bin != unused_bin) {
        const auto position = atomicAdd(bin_size + bin, 1);
        // Compact short rows from the end. Any other bins will occupy the front.
        if (bin == small_bin)
          permutation[permutation_size - 1 - position] = rid;
      }
    }
  }

  template <typename... Borders>
  static void classify(index_type n_rows, index_type n_cols, index_type work_items, bool sparse_left,
                       const container_t<index_type>& a_col_idx, const container_t<index_type>& a_row_idx,
                       const container_t<index_type>& b_row_idx,
                       thrust::device_ptr<index_type> permutation, index_type permutation_size,
                       thrust::device_ptr<index_type> bin_size,
                       thrust::device_ptr<index_type> sparse_counts, thrust::device_ptr<index_type> sparse_rows,
                       thrust::device_ptr<index_type> prod_per_row, std::tuple<Borders...>) {
    const auto blocks = work_items / rows_per_block + (work_items % rows_per_block != 0);
    util::kernel_call(
        blocks, threads_per_block,
        [rpt_a = a_row_idx.data(), col_a = a_col_idx.data(), rpt_b = b_row_idx.data(),
         n_rows, work_items, sparse_left, bin_size, permutation, permutation_size, sparse_counts, sparse_rows,
         max_c_cols = n_cols, prod_per_row] __device__() {
          const auto item = blockIdx.x * rows_per_block + threadIdx.x / lanes_per_row;
          classify_item<Borders...>(item, n_rows, work_items, sparse_left, max_c_cols,
                                    rpt_a.get(), col_a.get(), rpt_b.get(), bin_size.get(),
                                    permutation.get(), permutation_size, sparse_counts.get(),
                                    sparse_rows.get(), prod_per_row.get());
        });
  }

  // Descriptor storage is passed by value with the launch. The prefix of
  // block counts partitions a single grid, even for very uneven inputs.
  struct compact_input_t {
    const index_type* rows;
    const index_type* columns;
    index_type* permutation;
    index_type* bins;
    index_type n_rows;
    index_type nnz;
    unsigned end_block;
  };

  template <size_t Capacity>
  struct compact_batch_t {
    compact_input_t inputs[Capacity];
    unsigned blocks;

    void add(size_t i, const index_type* rows, const index_type* columns, index_type* permutation,
             index_type* bins, index_type n_rows, index_type nnz) {
      blocks += nnz / rows_per_block + (nnz % rows_per_block != 0);
      inputs[i] = {rows, columns, permutation, bins, n_rows, nnz, blocks};
    }
  };

  template <size_t Capacity, typename... Borders>
  static void classify_batch(const compact_batch_t<Capacity>& batch, const index_type* right_rows,
                             index_type n_cols, std::tuple<Borders...>) {
    static_assert(sizeof(batch) + sizeof(right_rows) + 16 <= 4096);
    util::kernel_call(batch.blocks, threads_per_block, [batch, right_rows, n_cols] __device__() {
      unsigned i = 0, begin = 0;
      while (blockIdx.x >= batch.inputs[i].end_block)
        begin = batch.inputs[i++].end_block;
      const auto& input = batch.inputs[i];
      const auto item = (blockIdx.x - begin) * rows_per_block + threadIdx.x / lanes_per_row;
      auto* perm = input.permutation;
      classify_item<Borders...>(item, input.n_rows, input.nnz, true, n_cols, input.rows, input.columns,
                                right_rows, input.bins, perm, 4 * input.nnz, perm + input.nnz,
                                perm + 2 * input.nnz, nullptr);
    });
  }

  struct prepared_rows_t {
    thrust::device_ptr<index_type> permutation;
    thrust::device_ptr<index_type> device_bins;
    const index_type* host_bins;
  };

  template <typename... Borders>
  row_index_res_t operator()(index_type n_rows, index_type n_cols, index_type left_nnz,
                             const container_t<index_type>& a_col_idx,
                             const container_t<index_type>& a_row_idx,
                             const container_t<index_type>& b_col_idx,
                             const container_t<index_type>& b_row_idx,
                             thrust::device_ptr<index_type> permutation, std::tuple<Borders...> bins,
                             const prepared_rows_t* prepared = nullptr) {
    constexpr size_t bin_count = sizeof...(Borders);
    constexpr size_t unused_bin = meta::max_bin<Borders...> + 1;
    using small_bins = decltype(meta::filter<meta::pwarp_row, Borders...>);
    static_assert(std::tuple_size<small_bins>::value == 1);
    constexpr size_t small_bin = std::tuple_element_t<0, small_bins>::bin_index;

    // At low density, a binary search per entry visits fewer CSR offsets than
    // walking every row. Keep this path within the reusable workspace budget.
    const bool sparse_left = permutation.get() != nullptr && left_nnz != 0 &&
                             left_nnz <= 2048 && left_nnz <= n_rows / 128;
    container_t<index_type> products_per_row;
    if (!sparse_left)
      products_per_row.resize(n_rows + 1, 0);
    // Every slot consumed by a bin is written during the permutation pass.
    // Keep counters in the tail so both temporary arrays share one allocation.
    auto owned_permutation = permutation.get() == nullptr
        ? thrust::uninitialized_allocate_unique_n<index_type>(alloc_type{}, size_t(n_rows) + bin_count)
        : permutation_t(nullptr, typename permutation_t::deleter_type(alloc_type{}, 0));
    if (owned_permutation)
      permutation = owned_permutation.get();
    auto bin_size = prepared ? prepared->device_bins : permutation + n_rows;
    if (!prepared)
      cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);
    // Keep sparse estimates between the front and back permutation regions.
    // Both regions consume at most left_nnz slots each in this path.
    const auto sparse_counts = sparse_left ? permutation + left_nnz : thrust::device_ptr<index_type>{};
    const auto sparse_rows = sparse_left ? sparse_counts + left_nnz : thrust::device_ptr<index_type>{};

    const auto work_items = sparse_left ? left_nnz : n_rows;
    const auto permutation_size = prepared ? 4 * left_nnz : n_rows;
    if (!prepared)
      classify(n_rows, n_cols, work_items, sparse_left, a_col_idx, a_row_idx, b_row_idx,
               permutation, permutation_size, bin_size, sparse_counts, sparse_rows,
               products_per_row.data(), bins);

    thrust::host_vector<index_type> host_bin_size(bin_count);
    if (prepared)
      std::copy_n(prepared->host_bins, bin_count, host_bin_size.begin());
    else
      thrust::copy_n(bin_size, bin_count, host_bin_size.begin());
    bin_offsets_t<bin_count> offsets{};
    index_type larger_rows = 0;
    for (size_t bin = 0; bin < bin_count; ++bin) {
      if (bin == small_bin)
        continue;
      offsets.values[bin] = larger_rows;
      larger_rows += host_bin_size[bin];
    }
    offsets.values[small_bin] = permutation_size - host_bin_size[small_bin];
    thrust::host_vector<index_type> host_bin_offset(offsets.values, offsets.values + bin_count);

    // Zero-size bins mean every row estimate is zero. Any allocated row counts
    // already form CSR offsets for an empty product.
    if (larger_rows == 0 && host_bin_size[small_bin] == 0) {
      return {std::move(products_per_row), {}, std::move(owned_permutation), permutation,
              std::move(host_bin_size), std::move(host_bin_offset), true};
    }

    if (sparse_left)
      products_per_row.resize(n_rows + 1, 0);
    if (larger_rows != 0) {
      cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);
      thrust::for_each(thrust::counting_iterator<index_type>(0),
                       thrust::counting_iterator<index_type>(work_items),
                       [prod_per_row = products_per_row.data(), offsets, bin_size, sparse_left,
                        sparse_counts, sparse_rows, rows_in_bins = permutation] __device__(index_type item) {
                         const auto count = sparse_left ? sparse_counts[item] : prod_per_row[item];
                         const auto bin = meta::select_bin<Borders...>(count, unused_bin);
                         if (bin == unused_bin || bin == small_bin)
                           return;
                         const auto row = sparse_left ? sparse_rows[item] : item;
                         if (sparse_left)
                           prod_per_row[row] = count;
                         const auto position = atomicAdd(bin_size.get() + bin, 1);
                         rows_in_bins[offsets.values[bin] + position] = row;
                       });
    }

    exec_pwarp_row(a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                   permutation, host_bin_offset, host_bin_size, products_per_row,
                   meta::filter<meta::pwarp_row, Borders...>);

    exec_block_row(a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                   permutation, host_bin_offset, host_bin_size, products_per_row,
                   meta::filter<meta::block_row, Borders...>);

    auto global_hash_table_state =
        exec_global_row(n_cols, a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                        permutation, host_bin_offset, host_bin_size, products_per_row,
                        meta::filter<meta::global_row, Borders...>);
    // Short rows and the scan use the default stream. Only the other bins can
    // submit work to independent streams that must finish before the scan.
    if (larger_rows != 0) {
      const auto status = cudaDeviceSynchronize();
      if (status != cudaSuccess)
        throw std::runtime_error(cudaGetErrorString(status));
    }
    thrust::exclusive_scan(products_per_row.begin(), products_per_row.end(),
                           products_per_row.begin());

    return {std::move(products_per_row), std::move(global_hash_table_state),
            std::move(owned_permutation), permutation, std::move(host_bin_size), std::move(host_bin_offset), false};
  }

 private:
  cudaStream_t stream_for_bin(size_t bin) {
    auto& stream = streams[bin];
    if (stream == nullptr) {
      cudaStream_t created = nullptr;
      const auto status = cudaStreamCreate(&created);
      if (status != cudaSuccess)
        throw std::runtime_error(cudaGetErrorString(status));
      stream = created;
    }
    return stream;
  }

  cudaStream_t streams[9]{};
  container_t<index_type> bucket_count;
  container_t<util::bucket_info_t<index_type>> bucket_info;
  container_t<index_type> hash_table;
  container_t<char> storage;
};

}  // namespace nsparse
