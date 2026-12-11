#pragma once

#include <cassert>
#include <nsparse/matrix.h>

#include <nsparse/detail/merge.h>

#include <nsparse/detail/merge_path.cuh>

#include <thrust/iterator/counting_iterator.h>
#include <thrust/scan.h>
#include <thrust/transform.h>

#include <nsparse/detail/count_nz.h>
#include <nsparse/detail/fill_nz.h>
#include <nsparse/unified_allocator.h>

namespace nsparse {

    template<typename ValueType, typename IndexType, typename AllocType>
    struct spgemm_functor_t;

    template<typename index_type, typename alloc_type>
    struct spgemm_functor_t<bool, index_type, alloc_type> {
        using matrix_t = matrix<bool, index_type, alloc_type>;
        using index_vector = thrust::device_vector<index_type, alloc_type>;

        matrix_t operator()(const matrix_t& c, const matrix_t& a, const matrix_t& b) {
            bool unchanged = false;
            auto result = compute(c, a, b, unchanged);
            if (unchanged)
                return c;
            return result;
        }

        void accumulate(matrix_t& c, const matrix_t& a, const matrix_t& b) {
            bool unchanged = false;
            auto result = compute(c, a, b, unchanged);
            if (!unchanged)
                c = std::move(result);
        }

        static std::pair<index_vector, index_vector> singleton_product(const matrix_t& a, const matrix_t& b) {
            index_vector offsets(size_t(a.m_rows) + 1, 0);
            const auto begin = thrust::counting_iterator<index_type>(0);
            thrust::transform(begin, begin + a.m_rows, offsets.begin(),
                [a_offsets = thrust::raw_pointer_cast(a.m_row_index.data()),
                 a_columns = thrust::raw_pointer_cast(a.m_col_index.data()),
                 b_offsets = thrust::raw_pointer_cast(b.m_row_index.data()),
                 inner = b.m_rows] __device__(index_type row) -> index_type {
                    auto first = a_offsets[row];
                    auto last = a_offsets[row + 1];
                    if (first == last)
                        return 0;

                    // B contains only (k, j). Its end-of-row offsets are 0 before k and 1 from k onward.
                    index_type low = 0;
                    index_type high = inner;
                    while (low < high) {
                        auto mid = low + (high - low) / 2;
                        if (b_offsets[mid + 1] == 0)
                            low = mid + 1;
                        else
                            high = mid;
                    }

                    const auto end = last;
                    while (first < last) {
                        auto mid = first + (last - first) / 2;
                        if (a_columns[mid] < low)
                            first = mid + 1;
                        else
                            last = mid;
                    }
                    return first < end && a_columns[first] == low;
                });

            thrust::exclusive_scan(offsets.begin(), offsets.end(), offsets.begin());
            const index_type nvals = offsets.back();
            index_vector columns(nvals);
            if (nvals != 0) {
                thrust::transform(begin, begin + nvals, columns.begin(),
                    [column = b.m_col_index.data()] __device__(index_type) -> index_type { return column[0]; });
            }
            return {std::move(offsets), std::move(columns)};
        }

    private:
        matrix_t compute(const matrix_t& c, const matrix_t& a, const matrix_t& b, bool& unchanged) {
            assert(a.m_cols == b.m_rows);
            assert(c.m_vals == 0 || (c.m_rows == a.m_rows && c.m_cols == b.m_cols));

            index_type rows = a.m_rows;
            index_type cols = b.m_cols;

            if (b.m_vals == 1) {
                auto product = singleton_product(a, b);
                return merge_product(c, std::move(product.first), std::move(product.second), rows, cols, unchanged);
            }

            constexpr size_t max = std::numeric_limits<size_t>::max();

            using namespace meta;
            constexpr auto config_find_nz = make_bin_seq<bin_info_t<nz_conf_t<global_row, 1024>, 4096, max>,
                    bin_info_t<nz_conf_t<block_row, 512>, 2048, 4096>,
                    bin_info_t<nz_conf_t<block_row, 256>, 1024, 2048>,
                    bin_info_t<nz_conf_t<block_row, 128>, 512, 1024>,
                    bin_info_t<nz_conf_t<block_row, 128>, 256, 512>,
                    bin_info_t<nz_conf_t<block_row, 128>, 128, 256>,
                    bin_info_t<nz_conf_t<block_row, 64>, 64, 128>,
                    bin_info_t<nz_conf_t<block_row, 32>, 32, 64>,
                    bin_info_t<nz_conf_t<pwarp_row, 256>, 0, 32>>;

            typename count_nz_functor_t<index_type, alloc_type>::row_index_res_t res =
                    count_nz_functor(rows, cols, a.m_col_index, a.m_row_index, b.m_col_index, b.m_row_index,
                                     config_find_nz);

            auto col_index = fill_nz_functor(a.m_col_index, a.m_row_index, b.m_col_index, b.m_row_index,
                                            res, config_find_nz);

            if (!col_index.empty())
                reuse_global_hash_table(res.row_index, col_index, res.global_hash_table_state);

            //    validate_order<index_type><<<rows, 128>>>(res.row_index.data(), col_index.data());
            //    validate_order<index_type><<<rows, 128>>>(c.m_row_index.data(), c.m_col_index.data());

            return merge_product(c, std::move(res.row_index), std::move(col_index), rows, cols, unchanged);
        }

        matrix_t merge_product(const matrix_t& c, index_vector offsets, index_vector columns,
                               index_type rows, index_type cols, bool& unchanged) {
            if (columns.empty() && c.m_vals != 0) {
                unchanged = true;
                return {};
            }
            if (c.m_vals == 0) {
                auto vals = columns.size();
                return {std::move(columns), std::move(offsets), rows, cols, (index_type) vals};
            }

            using namespace meta;
            constexpr auto config_merge =
                    make_bin_seq<
                        bin_info_t<merge_conf_t<128>, 64, std::numeric_limits<size_t>::max()>,
                        bin_info_t<merge_conf_t<64>, 32, 64>,
                        bin_info_t<merge_conf_t<32>, 0, 32>>;

            auto merge_res = unique_merge_functor(offsets, columns, c.m_row_index, c.m_col_index, config_merge);

            auto &rpt_result = merge_res.first;
            auto &col_result = merge_res.second;

            assert(rpt_result.size() == rows + 1);
            assert(col_result.size() == rpt_result.back());
            index_type vals = col_result.size();

            return {std::move(col_result), std::move(rpt_result), rows, cols, vals};
        }

        count_nz_functor_t<index_type, alloc_type> count_nz_functor{};
        fill_nz_functor_t<index_type, alloc_type> fill_nz_functor{};
        unique_merge_functor_t<index_type, alloc_type> unique_merge_functor{};
    };

}  // namespace nsparse
