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

#ifndef CUBOOL_SPEWISEMULTINVERTED_CUH
#define CUBOOL_SPEWISEMULTINVERTED_CUH

#include <nsparse/detail/util.h>
#include <nsparse/matrix.h>
#include <thrust/scan.h>

namespace cubool {
    namespace kernels {

        template <typename IndexType, typename AllocType>
        struct SpVectorEWiseMultInverted {
            template<typename T>
            using ContainerType = thrust::device_vector<T, typename AllocType::template rebind<T>::other>;
            using MatrixType = nsparse::matrix<bool, IndexType, AllocType>;
            static constexpr unsigned blockSize = 128;

            static __device__ bool contains(const IndexType* cols, IndexType first,
                                            IndexType last, IndexType col) {
                const auto end = last;
                while (first < last) {
                    const auto mid = first + (last - first) / 2;
                    if (cols[mid] < col)
                        first = mid + 1;
                    else
                        last = mid;
                }
                return first != end && cols[first] == col;
            }

            void operator()(MatrixType& result, const MatrixType& a, const MatrixType& b) {
                // One full tile of candidates per row on average justifies a whole warp.
                if (a.m_vals / 4 >= a.m_rows)
                    apply<32>(result, a, b);
                else
                    apply<4>(result, a, b);
            }

            void subtractBoth(MatrixType& result, const MatrixType& a, const MatrixType& b, const MatrixType& c) {
                if (a.m_vals / 4 >= a.m_rows)
                    apply<32, true>(result, a, b, &c);
                else
                    apply<4, true>(result, a, b, &c);
            }

            template<unsigned lanesPerRow, bool HasTail = false>
            static void apply(MatrixType& result, const MatrixType& a, const MatrixType& b,
                              const MatrixType* tail = nullptr) {
                static_assert(lanesPerRow == 4 || lanesPerRow == 32, "Invalid difference group width");
                const bool inplace = &result == &a;
                const auto offsetCount = size_t(a.m_rows) + 1;
                ContainerType<IndexType> offsets(offsetCount + inplace, 0);
                const auto rows = a.m_rows;
                constexpr unsigned rowsPerBlock = blockSize / lanesPerRow;
                const auto blocks = rows / rowsPerBlock + (rows % rowsPerBlock != 0);

                IndexType nvals;
                if (inplace) {
                    // Keep the removal count after the zero sentinel for the scan.
                    launch<false, true, lanesPerRow, HasTail>(a, b, tail, offsets, nullptr, blocks);
                    const IndexType removed = offsets.back();
                    if (removed == 0)
                        return;
                    nvals = a.m_vals - removed;
                    offsets.resize(offsetCount);
                    if (nvals != 0)
                        nsparse::util::scan_row_offsets(offsets);
                } else {
                    launch<false, false, lanesPerRow, HasTail>(a, b, tail, offsets, nullptr, blocks);
                    nsparse::util::scan_row_offsets(offsets);
                    nvals = offsets.back();
                }
                ContainerType<IndexType> columns(nvals);
                if (nvals != 0)
                    launch<true, false, lanesPerRow, HasTail>(a, b, tail, offsets, thrust::raw_pointer_cast(columns.data()), blocks);

                result = MatrixType(std::move(columns), std::move(offsets), rows, a.m_cols, nvals);
            }

            // CUDA extended device lambdas require an accessible enclosing function.
            template<bool Fill, bool CountRemoved, unsigned lanesPerRow, bool HasTail>
            static void launch(const MatrixType& a, const MatrixType& b, const MatrixType* tail,
                               ContainerType<IndexType>& offsets, IndexType* columns,
                               IndexType blocks) {
                if (blocks == 0)
                    return;
                const auto rows = a.m_rows;
                const auto* aOffsets = thrust::raw_pointer_cast(a.m_row_index.data());
                const auto* bOffsets = thrust::raw_pointer_cast(b.m_row_index.data());
                const auto* aCols = thrust::raw_pointer_cast(a.m_col_index.data());
                const auto* bCols = thrust::raw_pointer_cast(b.m_col_index.data());
                const auto* cOffsets = HasTail ? thrust::raw_pointer_cast(tail->m_row_index.data()) : nullptr;
                const auto* cCols = HasTail ? thrust::raw_pointer_cast(tail->m_col_index.data()) : nullptr;
                auto* outOffsets = thrust::raw_pointer_cast(offsets.data());
                nsparse::util::kernel_call(blocks, blockSize, [=] __device__() {
                    const auto tid = size_t(blockIdx.x) * blockDim.x + threadIdx.x;
                    const auto row = tid / lanesPerRow;
                    if (row >= rows)
                        return;
                    const unsigned lane = threadIdx.x % lanesPerRow;
                    const auto begin = aOffsets[row];
                    const auto end = aOffsets[row + 1];
                    const auto bBegin = bOffsets[row];
                    const auto bEnd = bOffsets[row + 1];
                    const auto cBegin = HasTail ? cOffsets[row] : 0;
                    const auto cEnd = HasTail ? cOffsets[row + 1] : 0;
                    if (Fill) {
                        // Difference only deletes keys. The scan already tells us
                        // which rows vanished and which survived without changes.
                        const auto first = outOffsets[row];
                        const auto kept = outOffsets[row + 1] - first;
                        if (kept == 0)
                            return;
                        if (kept == end - begin) {
                            for (size_t j = size_t(begin) + lane; j < end; j += lanesPerRow)
                                columns[first + (j - begin)] = aCols[j];
                            return;
                        }
                    } else if (begin == end || (bBegin == bEnd && cBegin == cEnd)) {
                        if (lane == 0)
                            outOffsets[row] = end - begin;
                        return;
                    }

                    const unsigned tileShift = (threadIdx.x % 32) - lane;
                    const unsigned mask = (0xffffffffu >> (32 - lanesPerRow)) << tileShift;
                    if (Fill) {
                        auto out = outOffsets[row];
                        for (size_t base = begin; base < end; base += lanesPerRow) {
                            const auto j = base + lane;
                            const bool keep = j < end && !contains(bCols, bBegin, bEnd, aCols[j]) &&
                                (!HasTail || !contains(cCols, cBegin, cEnd, aCols[j]));
                            const unsigned keepMask = (__ballot_sync(mask, keep) & mask) >> tileShift;
                            if (keep)
                                columns[out + __popc(keepMask & ((1u << lane) - 1))] = aCols[j];
                            out += __popc(keepMask);
                        }
                    } else {
                        IndexType count = 0;
                        for (size_t j = size_t(begin) + lane; j < end; j += lanesPerRow)
                            count += !contains(bCols, bBegin, bEnd, aCols[j]) &&
                                (!HasTail || !contains(cCols, cBegin, cEnd, aCols[j]));
                        for (unsigned delta = lanesPerRow / 2; delta > 0; delta /= 2)
                            count += __shfl_xor_sync(mask, count, delta, lanesPerRow);
                        if (lane == 0) {
                            outOffsets[row] = count;
                            if (CountRemoved && count != end - begin)
                                atomicAdd(outOffsets + size_t(rows) + 1, end - begin - count);
                        }
                    }
                });
            }
        };

    }
}

#endif //CUBOOL_SPEWISEMULTINVERTED_CUH
