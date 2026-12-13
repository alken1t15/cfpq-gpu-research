#pragma once

#include <nsparse/detail/merge_path.cuh>
#include <nsparse/detail/meta.h>
#include <nsparse/detail/util.h>

#include <new>
#include <type_traits>
#include <thrust/version.h>
#include <thrust/device_ptr.h>
#include <thrust/device_vector.h>
#include <thrust/host_vector.h>
#include <nsparse/unified_allocator.h>

namespace nsparse {

// CSR rows are sorted sets. Use the same walk to count and emit their union.
// With bounded total input, even a single skewed row has bounded serial work.
template <bool emit, typename T>
__global__ void mergeSmallRows(size_t rows, const T* ra, const T* ca,
                               const T* rb, const T* cb, T* rc, T* cc) {
  const size_t row = static_cast<size_t>(blockIdx.x) * blockDim.x + threadIdx.x;
  if (row >= rows) return;
  T i = ra[row], j = rb[row];
  const T end_a = ra[row + 1], end_b = rb[row + 1];
  T pos = emit ? rc[row] : 0;
  while (i < end_a || j < end_b) {
    T value;
    if (j == end_b || (i < end_a && ca[i] < cb[j])) {
      value = ca[i++];
    } else {
      value = cb[j++];
      if (i < end_a && ca[i] == value) ++i;
    }
    if (emit) ::new (cc + pos) T(value);
    ++pos;
  }
  if (!emit) {
    ::new (rc + row) T(pos);  // Includes empty rows.
    if (row == 0) ::new (rc + rows) T(0);  // Last input to the exclusive scan.
  }
}

template <typename index_type, typename alloc_type>
struct unique_merge_functor_t {
  template <typename T>
  using container_t = thrust::device_vector<T, typename alloc_type::template rebind<T>::other>;

  template <typename... Borders>
  void exec_merge_count(const container_t<index_type>& rpt_a, const container_t<index_type>& col_a,
                        const container_t<index_type>& rpt_b, const container_t<index_type>& col_b,
                        container_t<index_type>& rpt_c,
                        const container_t<index_type>& permutation_buffer,
                        const index_type* bin_offset,
                        const index_type* bin_size, std::tuple<Borders...>) {
    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0
             ? merge_path_count<index_type, Borders::config_t::block_size>
             <<<(index_type)bin_size[Borders::bin_index], Borders::config_t::block_size>>>(
                 rpt_a.data(), col_a.data(), rpt_b.data(), col_b.data(), rpt_c.data(),
                 permutation_buffer.data() + bin_offset[Borders::bin_index])
             : void()));
  }

  template <typename... Borders>
  void exec_merge_fill(const container_t<index_type>& rpt_a, const container_t<index_type>& col_a,
                       const container_t<index_type>& rpt_b, const container_t<index_type>& col_b,
                       const container_t<index_type>& rpt_c, container_t<index_type>& col_c,
                       const container_t<index_type>& permutation_buffer,
                       const index_type* bin_offset,
                       const index_type* bin_size, std::tuple<Borders...>) {
    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0
             ? merge_path_fill<index_type, Borders::config_t::block_size>
             <<<(index_type)bin_size[Borders::bin_index], Borders::config_t::block_size>>>(
                 rpt_a.data(), col_a.data(), rpt_b.data(), col_b.data(), rpt_c.data(), col_c.data(),
                 permutation_buffer.data() + bin_offset[Borders::bin_index])
             : void()));
  }

  template <typename... Borders>
  std::pair<container_t<index_type>, container_t<index_type>> operator()(
      const container_t<index_type>& rpt_a,
      const container_t<index_type>& col_a,
      const container_t<index_type>& rpt_b,
      const container_t<index_type>& col_b, std::tuple<Borders...>) {
    assert(rpt_a.size() == rpt_b.size());
    assert(rpt_a.size() > 0);

    constexpr size_t bin_count = sizeof...(Borders);
    constexpr size_t unused_bin = meta::max_bin<Borders...> + 1;

    auto rows = rpt_a.size() - 1;

    // Skip bin metadata, the row permutation and the scan of bin sizes.
    // The branch depends only on host-side sizes, with no extra readback.
    constexpr size_t small_limit = 8192;
    if (rows && col_a.size() <= small_limit && col_b.size() <= small_limit - col_a.size()) {
      constexpr unsigned threads = 128;
      const auto blocks = static_cast<unsigned>((rows + threads - 1) / threads);
      small_merge_output counts(rows + 1);
      mergeSmallRows<false, index_type><<<blocks, threads>>>(
          rows, rpt_a.data().get(), col_a.data().get(), rpt_b.data().get(), col_b.data().get(),
          counts.storage(), nullptr);
      auto rpt_c = counts.finish();
      util::scan_row_offsets(rpt_c);
      // Both passes walk the same immutable rows. The second constructs exactly
      // [rpt_c[row], rpt_c[row + 1]) for each row, without reading the output.
      small_merge_output columns(rpt_c.back());
      mergeSmallRows<true, index_type><<<blocks, threads>>>(
          rows, rpt_a.data().get(), col_a.data().get(), rpt_b.data().get(), col_b.data().get(),
          rpt_c.data().get(), columns.storage());
      return {std::move(rpt_c), columns.finish()};
    }

    bin_metadata.resize(2 * bin_count);
    auto bin_size = bin_metadata.data();
    auto bin_offset = bin_size + bin_count;
    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);
    permutation_buffer.resize(rows);

    thrust::for_each(thrust::counting_iterator<index_type>(0),
                     thrust::counting_iterator<index_type>(rows),
                     [rpt_a = rpt_a.data(), rpt_b = rpt_b.data(),
                      row_per_bin = bin_size] __device__(index_type rid) {
                       index_type items = rpt_a[rid + 1] - rpt_a[rid] + rpt_b[rid + 1] - rpt_b[rid];

                       size_t bin = meta::select_bin<Borders...>(items, unused_bin);
                       if (bin != unused_bin)
                         atomicAdd(row_per_bin.get() + bin, 1);
                     });

    thrust::exclusive_scan(bin_size, bin_size + bin_count, bin_offset);

    thrust::fill(bin_size, bin_size + bin_count, 0);

    thrust::for_each(thrust::counting_iterator<index_type>(0),
                     thrust::counting_iterator<index_type>(rows),
                     [rpt_a = rpt_a.data(), rpt_b = rpt_b.data(), bin_size,
                      rows_in_bins = permutation_buffer.data(),
                      bin_offset] __device__(index_type rid) {
                       index_type items = rpt_a[rid + 1] - rpt_a[rid] + rpt_b[rid + 1] - rpt_b[rid];

                       size_t bin = meta::select_bin<Borders...>(items, unused_bin);

                       if (bin == unused_bin)
                         return;

                       auto curr_bin_size = atomicAdd(bin_size.get() + bin, 1);
                       rows_in_bins[bin_offset[bin] + curr_bin_size] = rid;
                     });

    // Both launch phases use the same metadata after row permutation.
    const thrust::host_vector<index_type> host_metadata = bin_metadata;
    const auto host_sizes = host_metadata.data();
    const auto host_offsets = host_sizes + bin_count;
    container_t<index_type> rpt_c(rows + 1, 0);

    exec_merge_count(rpt_a, col_a, rpt_b, col_b, rpt_c, permutation_buffer, host_offsets, host_sizes,
                     std::tuple<Borders...>{});

    util::scan_row_offsets(rpt_c);

    container_t<index_type> col_c(rpt_c.back());

    exec_merge_fill(rpt_a, col_a, rpt_b, col_b, rpt_c, col_c, permutation_buffer, host_offsets,
                    host_sizes, std::tuple<Borders...>{});

    return {std::move(rpt_c), std::move(col_c)};
  }

 private:
  // Thrust 2.3.2 (CUDA 12.4) has no public no-init constructor. Keep the
  // protected storage access local to the two kernels that construct every
  // element. Other versions keep the ordinary initialized vector path.
  class small_merge_output : private container_t<index_type> {
    using vector_type = container_t<index_type>;
    static_assert(std::is_unsigned<index_type>::value, "CSR index must be unsigned");
    const size_t count;

   public:
    explicit small_merge_output(size_t n) : count(n) {
#if THRUST_VERSION == 200302
      if (n) this->m_storage.allocate(n);
#else
      this->resize(n);
#endif
    }

    index_type* storage() {
#if THRUST_VERSION == 200302
      return count ? this->m_storage.data().get() : nullptr;
#else
      return count ? this->data().get() : nullptr;
#endif
    }

    vector_type finish() {
#if THRUST_VERSION == 200302
      // The writer is queued in the same stream as subsequent readers.
      this->m_size = count;
#endif
      return std::move(static_cast<vector_type&>(*this));
    }
  };

  container_t<index_type> bin_metadata;
  container_t<index_type> permutation_buffer;
};

}  // namespace nsparse
