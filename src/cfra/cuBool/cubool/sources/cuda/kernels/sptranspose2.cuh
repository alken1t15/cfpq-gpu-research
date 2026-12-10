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

#ifndef CUBOOL_SPTRANSPOSE2_CUH
#define CUBOOL_SPTRANSPOSE2_CUH

#include <cuda/kernels/bin_search.cuh>
#include <thrust/device_vector.h>
#include <nsparse/matrix.h>

#include <thrust/sort.h>

namespace cubool {
    namespace kernels {

        /**
         * Transpose based on key-value thrust sort for `nvals` level parallelism.
         *
         * @tparam IndexType
         * @tparam AllocType
         */
        template <typename IndexType, typename AllocType>
        class SpTranspose2Functor {
        public:
            template<typename T>
            using ContainerType = thrust::device_vector<T, typename AllocType::template rebind<T>::other>;
            using MatrixType = nsparse::matrix<bool, IndexType, AllocType>;

            /**
             * evaluates r = a^T, were r equals transposed matrix a.
             *
             * @param a Csr matrix
             *
             * @return a^T
             */
            MatrixType operator()(const MatrixType& a) {
                auto nrows = a.m_rows;
                auto ncols = a.m_cols;
                auto nvals = a.m_vals;
                // Sorting needs its own keys. Read the original CSR offsets in place.
                ContainerType<IndexType> rowIndices(a.m_col_index);
                ContainerType<IndexType> colIndices(nvals);

                // Compute column indices of the aT for each value of a matrix
                thrust::for_each(thrust::counting_iterator<IndexType>(0), thrust::counting_iterator<IndexType>(nvals),
                    [aRowIndex = a.m_row_index.data(), nrows,
                     colIndices = colIndices.data()]
                    __device__ (IndexType valueId){
                        IndexType rowId = findNearestRowIdx<IndexType>(valueId, (IndexType) nrows, aRowIndex);
                        colIndices[valueId] = rowId;
                });

                // Equal keys are already in ascending source-row order.
                thrust::stable_sort_by_key(rowIndices.begin(), rowIndices.end(), colIndices.begin());

                ContainerType<IndexType> rowOffsets(size_t(ncols) + 1, IndexType{0});
                thrust::for_each(rowIndices.begin(), rowIndices.end(), [counts = rowOffsets.data()]__device__(IndexType rowId) {
                    atomicAdd((counts + rowId).get(), 1);
                });
                thrust::exclusive_scan(rowOffsets.begin(), rowOffsets.end(), rowOffsets.begin(), IndexType{0});

                assert(colIndices.size() == nvals);
                assert(rowOffsets.size() == ncols + 1);
                assert(rowOffsets.back() == colIndices.size());

                return MatrixType(std::move(colIndices), std::move(rowOffsets), ncols, nrows, nvals);
            }
        };

    }
}

#endif //CUBOOL_SPTRANSPOSE2_CUH
