#pragma once

#include <cuda/cuda_matrix.hpp>
#include <limits>
#include <stdexcept>

namespace cubool {
namespace row_union {
    // All pointers describe immutable CSR arrays on this CUDA device. Passing
    // this small table by value avoids materializing either block matrix.
    struct Product {
        const index *ar, *ac, *br, *bc;
    };
    struct Batch {
        Product products[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
        index rightBase[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
        unsigned count;
    };
    constexpr unsigned width = 8;
    constexpr unsigned threads = 128;

    // Pack [A0 ... Ak] and [B0; ...; Bk] directly from their CSR inputs.
    // The horizontal row offset is the sum of input row offsets. The vertical
    // offsets are shifted by the number of entries in preceding blocks.
    static __global__ void pack(Batch batch, index rows, index inner,
                                index* ar, index* ac, index* br, index* bc, index rightNnz) {
        const index row = blockIdx.x * blockDim.x + threadIdx.x;
        if (row <= rows) {
            index pos = 0;
            for (unsigned k = 0; k < batch.count; ++k)
                pos += batch.products[k].ar[row];
            ar[row] = pos;
            if (row < rows) {
                for (unsigned k = 0; k < batch.count; ++k) {
                    const Product p = batch.products[k];
                    for (index j = p.ar[row]; j < p.ar[row + 1]; ++j)
                        ac[pos++] = k * inner + p.ac[j];
                }
            }
        }
        if (row < inner * batch.count) {
            const index k = row / inner;
            const index local = row % inner;
            const Product p = batch.products[k];
            const index base = batch.rightBase[k];
            br[row] = base + p.br[local];
            for (index j = p.br[local]; j < p.br[local + 1]; ++j)
                bc[base + j] = p.bc[j];
        } else if (row == inner * batch.count) {
            br[row] = rightNnz;
        }
    }

    // Fixed-width, column-major ELL scratch. No cross terms: an inner index
    // obtained from A_i is always resolved against B_i in the same descriptor.
    static __global__ void gather(Batch batch, index rows, index* lengths, index* ell) {
        const index row = blockIdx.x * blockDim.x + threadIdx.x;
        if (row >= rows) return;
        index keys[width];
        constexpr index empty = ~index(0);
        #pragma unroll
        for (unsigned j = 0; j < width; ++j) keys[j] = empty;
        unsigned visits = 0;
        bool overflow = false;
        for (unsigned k = 0; k < batch.count && !overflow; ++k) {
            const Product p = batch.products[k];
            const index end = p.ar[row + 1];
            for (index i = p.ar[row]; i < end && !overflow; ++i) {
                if (++visits > 512) { overflow = true; break; }
                const index middle = p.ac[i];
                const index last = p.br[middle + 1];
                for (index j = p.br[middle]; j < last; ++j) {
                    if (++visits > 512) { overflow = true; break; }
                    // Insert into a sorted register set, dropping duplicates.
                    index carry = p.bc[j];
                    #pragma unroll
                    for (unsigned t = 0; t < width; ++t) {
                        const index old = keys[t];
                        keys[t] = min(old, carry);
                        carry = old == carry ? empty : max(old, carry);
                    }
                    if (carry != empty) { overflow = true; break; }
                }
            }
        }
        if (overflow) atomicExch(lengths + rows + 1, 1u);
        index count = 0;
        #pragma unroll
        for (unsigned j = 0; j < width; ++j) {
            if (keys[j] != empty) {
                ell[j * rows + row] = keys[j];
                ++count;
            }
        }
        lengths[row] = count;
    }

    static __global__ void store(index rows, const index* offsets, const index* ell,
                                 index* outRows, index* outCols) {
        const index row = blockIdx.x * blockDim.x + threadIdx.x;
        if (row > rows) return;
        const index begin = offsets[row];
        outRows[row] = begin;
        if (row < rows)
            for (index j = 0; j < offsets[row + 1] - begin; ++j)
                outCols[begin + j] = ell[j * rows + row];
    }

    inline void check(cudaError_t status) {
        if (status != cudaSuccess) throw std::runtime_error(cudaGetErrorString(status));
    }
} // namespace row_union

bool tryCudaRowUnion(MatrixBase& result, const MatrixBase* const* left,
                     const MatrixBase* const* right, size_t count) {
#ifdef CUDA_API_PER_THREAD_DEFAULT_STREAM
    return false;
#else
    using namespace row_union;
    auto* out = dynamic_cast<CudaMatrix*>(&result);
    if (!out || !out->getNrows() || count > CUBOOL_MXM_SHARED_RIGHT_LIMIT) return false;
    const auto rows = out->getNrows();
    const size_t bytes = (size_t(rows) * (width + 1) + 2) * sizeof(index);
    Batch batch{};
    index inner = 0, leftNnz = 0, rightNnz = 0;
    size_t maxOutput = out->getNvals();
    for (size_t i = 0; i < count; ++i) {
        auto* a = dynamic_cast<const CudaMatrix*>(left[i]);
        auto* b = dynamic_cast<const CudaMatrix*>(right[i]);
        if (!a || !b || &out->mInstance != &a->mInstance || &out->mInstance != &b->mInstance)
            return false;
        if (a->isMatrixEmpty() || b->isMatrixEmpty()) continue;
        const auto& x = a->mMatrixImpl;
        const auto& y = b->mMatrixImpl;
        if (count > 1) {
            if ((inner && inner != x.m_cols) || x.m_vals > 8192 || y.m_vals > 8192)
                return false;
            inner = x.m_cols;
            batch.rightBase[batch.count] = rightNnz;
            leftNnz += x.m_vals;
            rightNnz += y.m_vals;
            maxOutput += size_t(x.m_vals) * y.m_vals;
        }
        batch.products[batch.count++] = {x.m_row_index.data().get(), x.m_col_index.data().get(),
                                         y.m_row_index.data().get(), y.m_col_index.data().get()};
    }
    if (!batch.count) return true;
    if (batch.count > 1) {
        // Bound both row tables and all column indices before allocating.
        // Disjoint inner ranges prevent cross terms, including repeated inputs.
        if (!inner || rows > (1u << 20) || inner > (1u << 20) / batch.count ||
            maxOutput > std::numeric_limits<index>::max()) return false;
        const index span = inner * batch.count;
        CudaMatrix a(rows, span, out->mInstance), b(span, out->getNcols(), out->mInstance);
        const auto init = [](CudaMatrix& m, index nnz) {
            auto& csr = m.mMatrixImpl;
            csr.m_rows = m.getNrows();
            csr.m_cols = m.getNcols();
            csr.m_vals = nnz;
            csr.m_row_index.resize(csr.m_rows + 1);
            csr.m_col_index.resize(nnz);
        };
        init(a, leftNnz);
        init(b, rightNnz);
        auto& x = a.mMatrixImpl;
        auto& y = b.mMatrixImpl;
        pack<<<(std::max(rows, span) + threads) / threads, threads>>>(batch, rows, inner,
            x.m_row_index.data().get(), x.m_col_index.data().get(),
            y.m_row_index.data().get(), y.m_col_index.data().get(), rightNnz);
        check(cudaGetLastError());
        out->multiply(a, b, true, false);
        return true;
    }
    if (bytes > (1u << 20)) return false;
    auto work = out->mInstance.acquireSpgemmWorkspace(bytes);
    if (!work.data) return false;
    auto* offsets = static_cast<index*>(work.data);
    auto* ell = offsets + rows + 2;
    check(cudaMemsetAsync(offsets + rows, 0, 2 * sizeof(index)));
    gather<<<(rows + threads - 1) / threads, threads>>>(batch, rows, offsets, ell);
    check(cudaGetLastError());
    if (!out->mInstance.tryScanRowOffsets(offsets, rows + 1)) return false;
    index status[2];
    check(cudaMemcpy(status, offsets + rows, sizeof(status), cudaMemcpyDeviceToHost));
    // No change to result until the entire batch has passed the width test.
    if (status[1]) return false;
    if (!status[0]) return true;
    if (out->getNvals() > std::numeric_limits<index>::max() - status[0]) return false;
    CudaMatrix product(rows, out->getNcols(), out->mInstance);
    auto& csr = product.mMatrixImpl;
    csr.m_rows = rows;
    csr.m_cols = out->getNcols();
    csr.m_vals = status[0];
    csr.m_row_index.resize(rows + 1);
    csr.m_col_index.resize(csr.m_vals);
    store<<<(rows + threads) / threads, threads>>>(rows, offsets, ell,
        csr.m_row_index.data().get(), csr.m_col_index.data().get());
    check(cudaGetLastError());
    if (out->isMatrixEmpty())
        out->mMatrixImpl = std::move(csr);
    else
        out->eWiseAdd(*out, product, false);
    return true;
#endif
}
} // namespace cubool
