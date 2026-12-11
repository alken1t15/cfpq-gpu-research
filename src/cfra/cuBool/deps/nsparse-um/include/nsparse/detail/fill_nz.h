#include <thrust/host_vector.h>
#pragma once
#include <nsparse/detail/fill_nz.cuh>
#include <nsparse/detail/util.h>
#include <nsparse/detail/meta.h>
#include <nsparse/detail/count_nz.h>

#include <iostream>
#include <thrust/device_ptr.h>
#include <thrust/device_vector.h>
#include <utility>

namespace nsparse {

template <typename index_type, typename alloc_type>
struct fill_nz_functor_t {
  template <typename T>
  using container_t = thrust::device_vector<T, typename alloc_type::template rebind<T>::other>;

  template <typename... Borders>
  void exec_pwarp_row(
      const container_t<index_type>& a_col_idx, const container_t<index_type>& a_row_idx,
      const container_t<index_type>& b_col_idx, const container_t<index_type>& b_row_idx,
      thrust::device_ptr<const index_type> permutation, const thrust::host_vector<index_type>& bin_offset,
      const thrust::host_vector<index_type>& bin_size, container_t<index_type>& col_idx,
      const container_t<index_type>& row_idx, std::tuple<Borders...>) {
    constexpr index_type pwarp = 4;
    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0
             ? fill_nz_pwarp_row<index_type, pwarp, Borders::config_t::block_size, Borders::max_border>
             <<<util::div(bin_size[Borders::bin_index] * pwarp, (uint)Borders::config_t::block_size), Borders::config_t::block_size>>>(
                 a_row_idx.data(), a_col_idx.data(),
                 b_row_idx.data(), b_col_idx.data(),
                 permutation + bin_offset[Borders::bin_index], col_idx.data(),
                 row_idx.data(), bin_size[Borders::bin_index])
             : void()));
  }

  template <typename... Borders>
  void exec_block_row(
      const container_t<index_type>& a_col_idx, const container_t<index_type>& a_row_idx,
      const container_t<index_type>& b_col_idx, const container_t<index_type>& b_row_idx,
      thrust::device_ptr<const index_type> permutation, const thrust::host_vector<index_type>& bin_offset,
      const thrust::host_vector<index_type>& bin_size, container_t<index_type>& col_idx,
      const container_t<index_type>& row_idx, std::tuple<Borders...>) {
    static_assert(meta::all_of<(Borders::config_t::block_size % 32 == 0)...>);

    EXPAND_SIDE_EFFECTS(
        (bin_size[Borders::bin_index] > 0 ? fill_nz_block_row<index_type, Borders::max_border>
             <<<(index_type)bin_size[Borders::bin_index], Borders::config_t::block_size>>>(
                 a_row_idx.data(), a_col_idx.data(),
                 b_row_idx.data(), b_col_idx.data(),
                 permutation + bin_offset[Borders::bin_index], col_idx.data(),
                 row_idx.data())
                                          : void()));
  }

  template <typename... Borders>
  container_t<index_type> operator()(const container_t<index_type>& a_col_idx,
                                     const container_t<index_type>& a_row_idx,
                                     const container_t<index_type>& b_col_idx,
                                     const container_t<index_type>& b_row_idx,
                                     const typename count_nz_functor_t<index_type, alloc_type>::row_index_res_t& count,
                                     std::tuple<Borders...>) {
    if (count.known_empty)
      return {};

    const bool direct_rows = count.permutation.get() == nullptr;
    const index_type values_count = direct_rows ? count.direct_nvals : index_type(count.row_index.back());
    if (values_count == 0)
      return {};

    container_t<index_type> col_idx(values_count, std::numeric_limits<index_type>::max());

    if (direct_rows) {
      using small_bins = decltype(meta::filter<meta::pwarp_row, Borders...>);
      using small_bin = std::tuple_element_t<0, small_bins>;
      constexpr index_type lanes_per_row = 4;
      constexpr index_type block_size = small_bin::config_t::block_size;
      const auto rows = static_cast<index_type>(count.row_index.size() - 1);
      fill_nz_pwarp_row<index_type, lanes_per_row, block_size, small_bin::max_border, true>
          <<<util::div(rows, block_size / lanes_per_row), block_size>>>(
              a_row_idx.data(), a_col_idx.data(), b_row_idx.data(), b_col_idx.data(),
              {}, col_idx.data(), count.row_index.data(), rows);
      return col_idx;
    }

    // The candidate count bounds the number of unique columns in each row.
    // Reuse the count phase's bins. Global rows are copied from its sorted buffer.
    exec_pwarp_row(a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                   count.permutation, count.bin_offsets, count.bin_sizes, col_idx, count.row_index,
                   meta::filter<meta::pwarp_row, Borders...>);

    exec_block_row(a_col_idx, a_row_idx, b_col_idx, b_row_idx,
                   count.permutation, count.bin_offsets, count.bin_sizes, col_idx, count.row_index,
                   meta::filter<meta::block_row, Borders...>);

    return col_idx;
  }
};

template <typename index_type, typename alloc_type>
void reuse_global_hash_table(
    const thrust::device_vector<index_type, alloc_type>& row_idx,
    thrust::device_vector<index_type, alloc_type>& col_idx,
    const typename count_nz_functor_t<index_type, alloc_type>::global_hash_table_state_t& state) {
  constexpr index_type block_sz = 256;
  auto hashed_row_count = state.hashed_row_indices.size();

  if (hashed_row_count > 0) {
    filter_hash_table<index_type, block_sz><<<hashed_row_count, block_sz>>>(
        row_idx.data(), state.hash_table.data(), state.hashed_row_offsets.data(),
        state.hashed_row_indices.data(), col_idx.data());
  }
}

}  // namespace nsparse
