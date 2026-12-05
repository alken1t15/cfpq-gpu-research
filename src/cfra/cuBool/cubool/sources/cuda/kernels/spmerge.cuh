/**********************************************************************************/
/* MIT License                                                                    */
/*                                                                                */
/* Copyright (c) 2020, 2021 JetBrains-Research                                    */
/*                                                                                */
/* Permission is hereby granted, free of charge, to any person obtaining a copy   */
/* of this software and associated documentation files (the "Software"), to deal  */
/* in the Software without restriction, including without limitation the rights   */
/* to use, copy, modify, merge, publish, distribute, sublicense, and/or sell      */
/* copies of the Software, and to permit persons to whom the Software is          */
/* furnished to do so, subject to the following conditions:                       */
/*                                                                                */
/* The above copyright notice and this permission notice shall be included in all */
/* copies or substantial portions of the Software.                                */
/*                                                                                */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR     */
/* IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,       */
/* FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE    */
/* AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER         */
/* LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,  */
/* OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE  */
/* SOFTWARE.                                                                      */
/**********************************************************************************/

#ifndef CUBOOL_SPMERGE_CUH
#define CUBOOL_SPMERGE_CUH

#include <core/config.hpp>
#include <nsparse/matrix.h>
#include <nsparse/detail/merge.h>

#include <cuda/kernels/bin_search.cuh>
#include <thrust/set_operations.h>

namespace cubool {
    namespace kernels {

        template <typename IndexType, typename AllocType>
        struct SpDisjointMergeFunctor {
            using MatrixType = nsparse::matrix<bool, IndexType, AllocType>;
            using ContainerType = thrust::device_vector<IndexType, AllocType>;
            static constexpr unsigned blockSize = 128;

            template <unsigned lanesPerRow>
            static __device__ void scatter(const IndexType* cols, IndexType begin, IndexType end,
                                           const IndexType* other, IndexType otherBegin, IndexType otherEnd,
                                           IndexType* output, unsigned lane) {
                for (size_t pos = size_t(begin) + lane; pos < end; pos += lanesPerRow) {
                    const IndexType col = cols[pos];
                    auto first = otherBegin;
                    auto last = otherEnd;
                    while (first < last) {
                        const auto mid = first + (last - first) / 2;
                        if (other[mid] < col)
                            first = mid + 1;
                        else
                            last = mid;
                    }
                    // Sum the ranks in the two row segments, including their preceding rows.
                    output[pos + first] = col;
                }
            }

            MatrixType operator()(const MatrixType& a, const MatrixType& b) {
                // In sparse matrices most rows have little or no work. Keep cooperative
                // rows for denser inputs, where the per-row loops can be longer.
                return a.m_vals + b.m_vals <= a.m_rows ? merge<1>(a, b) : merge<4>(a, b);
            }

            template <unsigned lanesPerRow>
            static MatrixType merge(const MatrixType& a, const MatrixType& b) {
                const auto rows = a.m_rows;
                const auto nvals = a.m_vals + b.m_vals;
                ContainerType rowOffsets(size_t(rows) + 1);
                ContainerType columns(nvals);
                const auto* aOffsets = thrust::raw_pointer_cast(a.m_row_index.data());
                const auto* bOffsets = thrust::raw_pointer_cast(b.m_row_index.data());
                const auto* aCols = thrust::raw_pointer_cast(a.m_col_index.data());
                const auto* bCols = thrust::raw_pointer_cast(b.m_col_index.data());
                auto* outOffsets = thrust::raw_pointer_cast(rowOffsets.data());
                auto* outCols = thrust::raw_pointer_cast(columns.data());

                constexpr unsigned rowsPerBlock = blockSize / lanesPerRow;
                const auto blocks = rows / rowsPerBlock + (rows % rowsPerBlock != 0);
                nsparse::util::kernel_call(blocks, blockSize, [=] __device__() {
                    const auto tid = size_t(blockIdx.x) * blockDim.x + threadIdx.x;
                    const auto row = tid / lanesPerRow;
                    if (row >= rows)
                        return;
                    const unsigned lane = threadIdx.x % lanesPerRow;
                    const auto aBegin = aOffsets[row];
                    const auto aEnd = aOffsets[row + 1];
                    const auto bBegin = bOffsets[row];
                    const auto bEnd = bOffsets[row + 1];
                    if (lane == 0) {
                        outOffsets[row] = aBegin + bBegin;
                        if (row + 1 == rows)
                            outOffsets[row + 1] = nvals;
                    }
                    scatter<lanesPerRow>(aCols, aBegin, aEnd, bCols, bBegin, bEnd, outCols, lane);
                    scatter<lanesPerRow>(bCols, bBegin, bEnd, aCols, aBegin, aEnd, outCols, lane);
                });
                return MatrixType(std::move(columns), std::move(rowOffsets), rows, a.m_cols, nvals);
            }
        };

#if CUBOOL_USE_NSPARSE_MERGE_FUNCTOR
        template <typename IndexType, typename AllocType>
        class SpMergeFunctor {
        public:
            using MatrixType = nsparse::matrix<bool, IndexType, typename AllocType::template rebind<IndexType>::other>;

            /**
             * evaluates r = a + b, where '+' is boolean semiring plus operation
             *
             * @param a Csr matrix
             * @param b Csr matrix
             *
             * @return a + b
             */
            MatrixType operator()(const MatrixType& a, const MatrixType& b) {
                using namespace nsparse::meta;
                constexpr size_t max = std::numeric_limits<size_t>::max();

                assert(a.m_rows == b.m_rows);
                assert(a.m_cols == b.m_cols);

                IndexType rows = a.m_rows;
                IndexType cols = a.m_cols;

                constexpr auto config_merge =
                    make_bin_seq<
                        bin_info_t<merge_conf_t<128>, 64, max>,
                        bin_info_t<merge_conf_t<64>, 32, 64>,
                        bin_info_t<merge_conf_t<32>, 0, 32>
                    >;

                auto merge_res = uniqueMergeFunctor(a.m_row_index, a.m_col_index, b.m_row_index, b.m_col_index, config_merge);

                auto& rpt_result = merge_res.first;
                auto& col_result = merge_res.second;
                IndexType vals = col_result.size();

                assert(rpt_result.size() == rows + 1);
                assert(col_result.size() == rpt_result.back());

                return MatrixType(std::move(col_result), std::move(rpt_result), rows, cols, vals);
            }

        private:
            nsparse::unique_merge_functor_t<IndexType, AllocType> uniqueMergeFunctor;
        };
#else
        template <typename IndexType, typename AllocType>
        class SpMergeFunctor {
        public:
            template<typename T>
            using ContainerType = thrust::device_vector<T, typename AllocType::template rebind<T>::other>;
            using MatrixType = nsparse::matrix<bool, IndexType, AllocType>;
            using LargeIndexType = unsigned long;

            static void fillIndices(const MatrixType& m, ContainerType<LargeIndexType>& out) {
                thrust::for_each(thrust::counting_iterator<IndexType>(0), thrust::counting_iterator<IndexType>(m.m_vals),
                        [rowOffset=m.m_row_index.data(), colIndex=m.m_col_index.data(),
                         outIndices=out.data(), nrows=m.m_rows, ncols=m.m_cols] __device__ (IndexType valueId) {
                    LargeIndexType row = findNearestRowIdx<index>(valueId, nrows, rowOffset);
                    LargeIndexType col = colIndex[valueId];
                    LargeIndexType index = row * ncols + col;
                    outIndices[valueId] = index;
                });
            }

            MatrixType operator()(const MatrixType& a, const MatrixType& b) {
                auto aNvals = a.m_vals;
                auto bNvals = b.m_vals;
                auto worst = aNvals + bNvals;

                // Allocate memory for the worst case scenario
                ContainerType<LargeIndexType> inputA(aNvals);
                ContainerType<LargeIndexType> inputB(bNvals);

                fillIndices(a, inputA);
                fillIndices(b, inputB);

                ContainerType<LargeIndexType> intersected(worst);

                auto out = thrust::set_union(inputA.begin(), inputA.end(),
                                             inputB.begin(), inputB.end(),
                                             intersected.begin());

                // Count result nvals count
                auto nvals = thrust::distance(intersected.begin(), out);

                ContainerType<index> rowOffsetTmp(a.m_rows + 1);
                ContainerType<index> colIndex(nvals);

                thrust::fill(rowOffsetTmp.begin(), rowOffsetTmp.end(), 0);

                thrust::for_each(thrust::counting_iterator<IndexType>(0), thrust::counting_iterator<IndexType>(nvals),
                        [rowOffset=rowOffsetTmp.data(), colIndex=colIndex.data(), intersected=intersected.data(),
                         nrows=a.m_rows, ncols=a.m_cols] __device__ (IndexType valueId) {
                    LargeIndexType i = intersected[valueId];
                    LargeIndexType row = i / ncols;
                    LargeIndexType col = i % ncols;
                    atomicAdd((rowOffset + row).get(), 1);
                    colIndex[valueId] = (IndexType) col;
                });

                ContainerType<index> rowOffset(a.m_rows + 1);
                thrust::exclusive_scan(rowOffsetTmp.begin(), rowOffsetTmp.end(), rowOffset.begin(), 0, thrust::plus<index>());

                assert(nvals == rowOffset.back());

                return MatrixType(std::move(colIndex), std::move(rowOffset), a.m_rows, a.m_cols, nvals);
            }
        };

#endif

    }
}




#endif //CUBOOL_SPMERGE_CUH
