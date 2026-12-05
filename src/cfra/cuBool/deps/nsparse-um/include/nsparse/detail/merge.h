#pragma once

#include <nsparse/detail/merge_path.cuh>
#include <nsparse/detail/meta.h>
#include <nsparse/detail/util.h>

#include <thrust/device_ptr.h>
#include <thrust/device_vector.h>
#include <thrust/host_vector.h>
#include <nsparse/unified_allocator.h>

namespace nsparse {

template <typename index_type, typename alloc_type>
struct unique_merge_functor_t {
  template <typename T>
  using container_t = thrust::device_vector<T, typename alloc_type::template rebind<T>::other>;

  static __device__ bool copy_short_row(index_type size_a, index_type size_b) {
    return (size_a == 0 || size_b == 0) && size_a <= 32 && size_b <= 32;
  }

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

    bin_metadata.resize(2 * bin_count);
    auto bin_size = bin_metadata.data();
    auto bin_offset = bin_size + bin_count;
    cudaMemsetAsync(thrust::raw_pointer_cast(bin_size), 0, sizeof(index_type) * bin_count);
    permutation_buffer.resize(rows);
    container_t<index_type> rpt_c(rows + 1, 0);

    thrust::for_each(thrust::counting_iterator<index_type>(0),
                     thrust::counting_iterator<index_type>(rows),
                     [rpt_a = rpt_a.data(), rpt_b = rpt_b.data(),
                      row_per_bin = bin_size, counts = rpt_c.data()] __device__(index_type rid) {
                       const index_type size_a = rpt_a[rid + 1] - rpt_a[rid];
                       const index_type size_b = rpt_b[rid + 1] - rpt_b[rid];
                       if (copy_short_row(size_a, size_b)) {
                         counts[rid] = size_a + size_b;
                         return;
                       }
                       const index_type items = size_a + size_b;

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
                       const index_type size_a = rpt_a[rid + 1] - rpt_a[rid];
                       const index_type size_b = rpt_b[rid + 1] - rpt_b[rid];
                       if (copy_short_row(size_a, size_b))
                         return;
                       const index_type items = size_a + size_b;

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

    exec_merge_count(rpt_a, col_a, rpt_b, col_b, rpt_c, permutation_buffer, host_offsets, host_sizes,
                     std::tuple<Borders...>{});

    thrust::exclusive_scan(rpt_c.begin(), rpt_c.end(), rpt_c.begin());

    container_t<index_type> col_c(rpt_c.back());

    exec_merge_fill(rpt_a, col_a, rpt_b, col_b, rpt_c, col_c, permutation_buffer, host_offsets,
                    host_sizes, std::tuple<Borders...>{});

    constexpr unsigned block_size = 128;
    const auto blocks = rows / block_size + (rows % block_size != 0);
    if (blocks != 0 && !col_c.empty()) {
      util::kernel_call(blocks, block_size,
          [rows, rpt_a = rpt_a.data(), rpt_b = rpt_b.data(), rpt_c = rpt_c.data(),
           col_a = col_a.data(), col_b = col_b.data(), col_c = col_c.data()] __device__() {
            const size_t row = size_t(blockIdx.x) * blockDim.x + threadIdx.x;
            if (row >= rows)
              return;
            const index_type begin_a = rpt_a[row];
            const index_type begin_b = rpt_b[row];
            const index_type size_a = rpt_a[row + 1] - begin_a;
            const index_type size_b = rpt_b[row + 1] - begin_b;
            if (!copy_short_row(size_a, size_b) || (size_a == 0 && size_b == 0))
              return;
            const auto source = size_a != 0 ? col_a + begin_a : col_b + begin_b;
            const auto target = col_c + rpt_c[row];
            for (index_type i = 0; i < size_a + size_b; ++i)
              target[i] = source[i];
          });
    }

    return {std::move(rpt_c), std::move(col_c)};
  }

 private:
  container_t<index_type> bin_metadata;
  container_t<index_type> permutation_buffer;
};

}  // namespace nsparse
