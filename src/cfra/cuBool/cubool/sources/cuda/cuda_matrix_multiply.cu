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

#include <cuda/cuda_matrix.hpp>
#include <nsparse/spgemm.h>
#include <algorithm>
#include <array>

#include <cuda/kernels/row_union.cuh>

namespace cubool {

    void CudaMatrix::multiply(const MatrixBase& aBase, const MatrixBase& bBase, bool accumulate, bool checkTime) {
        auto a = dynamic_cast<const CudaMatrix*>(&aBase);
        auto b = dynamic_cast<const CudaMatrix*>(&bBase);

        CHECK_RAISE_ERROR(a != nullptr, InvalidArgument, "Passed matrix does not belong to csr matrix class");
        CHECK_RAISE_ERROR(b != nullptr, InvalidArgument, "Passed matrix does not belong to csr matrix class");

        index M = a->getNrows();
        index N = b->getNcols();

        assert(this->getNrows() == M);
        assert(this->getNcols() == N);

        if (!accumulate && (this == a || this == b)) {
            // Keep both operands intact until the product is ready.
            CudaMatrix temporary(M, N, mInstance);
            temporary.multiply(aBase, bBase, false, checkTime);
            mMatrixImpl = std::move(temporary.mMatrixImpl);
            return;
        }

        if (!accumulate && !this->isMatrixEmpty())
            mMatrixImpl = MatrixImplType{};

        if (a->isMatrixEmpty() || b->isMatrixEmpty()) {
            // An empty product leaves the accumulated matrix unchanged.
            return;
        }

        // SpGEMM needs the destination CSR only when it has values to merge.
        using Spgemm = nsparse::spgemm_functor_t<bool, index, DeviceAlloc<index>>;
        Spgemm spgemmFunctor;
#ifndef CUDA_API_PER_THREAD_DEFAULT_STREAM
        // Every kernel still using the scratch buffer after a successful call is on the
        // legacy stream. Other count streams have completed before the scan.
        auto workspace = mInstance.acquireSpgemmWorkspace(Spgemm::workspace_bytes(M));
        if (workspace.data != nullptr) {
            try {
                spgemmFunctor.accumulate(mMatrixImpl, a->mMatrixImpl, b->mMatrixImpl,
                                         thrust::device_pointer_cast(static_cast<index*>(workspace.data)));
            } catch (...) {
                cudaDeviceSynchronize();
                throw;
            }
            return;
        }
#endif
        spgemmFunctor.accumulate(mMatrixImpl, a->mMatrixImpl, b->mMatrixImpl);
    }

    // One block per rectangle. Selectors are compact CSR lists of endpoints,
    // so the Cartesian products never need to be materialized.
    static __global__ void probeRectanglesKernel(const index* offsets, const index* cols,
            const index* leftOffsets, const index* left, const index* rightOffsets,
            const index* right, index* flags) {
        const auto q = blockIdx.x;
        const auto a = leftOffsets[q], b = rightOffsets[q];
        const auto width = rightOffsets[q + 1] - b;
        const auto pairs = static_cast<unsigned long long>(leftOffsets[q + 1] - a) * width;
        bool found = false;
        for (unsigned long long p = threadIdx.x; p < pairs && !found; p += blockDim.x) {
            const auto row = left[a + p / width];
            const auto target = right[b + p % width];
            auto lo = offsets[row];
            const auto end = offsets[row + 1];
            auto hi = end;
            while (lo < hi) {
                const auto mid = lo + (hi - lo) / 2;
                if (cols[mid] < target)
                    lo = mid + 1;
                else
                    hi = mid;
            }
            found = lo < end && cols[lo] == target;
        }
        const int hit = __syncthreads_or(found);
        if (threadIdx.x == 0)
            flags[q] = hit != 0;
    }

    bool probeCudaRectangles(const MatrixBase& middle, const MatrixBase& rows,
                             const MatrixBase& columns, index* flags, size_t count) {
#ifdef CUDA_API_PER_THREAD_DEFAULT_STREAM
        return false;
#else
        const auto* d = dynamic_cast<const CudaMatrix*>(&middle);
        const auto* a = dynamic_cast<const CudaMatrix*>(&rows);
        const auto* b = dynamic_cast<const CudaMatrix*>(&columns);
        if (!d || !a || !b || &d->mInstance != &a->mInstance || &d->mInstance != &b->mInstance)
            return false;
        if (d->isMatrixEmpty() || a->isMatrixEmpty() || b->isMatrixEmpty()) {
            std::fill_n(flags, count, 0);
            return true;
        }
        const auto bytes = count * sizeof(index);
        auto workspace = d->mInstance.acquireSpgemmWorkspace(bytes);
        if (!workspace.data)
            return false;
        auto* output = static_cast<index*>(workspace.data);
        const auto& delta = d->mMatrixImpl;
        const auto& lhs = a->mMatrixImpl;
        const auto& rhs = b->mMatrixImpl;
        probeRectanglesKernel<<<static_cast<unsigned>(count), 128>>>(
            delta.m_row_index.data().get(), delta.m_col_index.data().get(),
            lhs.m_row_index.data().get(), lhs.m_col_index.data().get(),
            rhs.m_row_index.data().get(), rhs.m_col_index.data().get(), output);
        auto status = cudaGetLastError();
        if (status == cudaSuccess)
            status = cudaMemcpy(flags, output, bytes, cudaMemcpyDeviceToHost);
        if (status != cudaSuccess)
            throw std::runtime_error(cudaGetErrorString(status));
        return true;
#endif
    }

    bool tryCudaBatch(MatrixBase* const* results, const MatrixBase* const* left,
                      const MatrixBase* const* right, size_t count) {
#ifdef CUDA_API_PER_THREAD_DEFAULT_STREAM
        return false;
#else
        using Spgemm = nsparse::spgemm_functor_t<bool, index, CudaMatrix::DeviceAlloc<index>>;
        constexpr auto limit = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
        std::array<CudaMatrix*, limit> destinations;
        std::array<const CudaMatrix*, limit> inputs, rights;
        const auto counter_count = count * Spgemm::bin_count;
        size_t workspace_slots = counter_count;
        for (size_t i = 0; i < count; ++i) {
            inputs[i] = dynamic_cast<const CudaMatrix*>(left[i]);
            destinations[i] = dynamic_cast<CudaMatrix*>(results[i]);
            rights[i] = dynamic_cast<const CudaMatrix*>(right[i]);
            if (!inputs[i] || !destinations[i] || !rights[i] || rights[i]->isMatrixEmpty())
                return false;
            const auto nnz = inputs[i]->mMatrixImpl.m_vals;
            if (nnz == 0 || nnz > 2048 || nnz > inputs[i]->getNrows() / 128 ||
                Spgemm::workspace_bytes(inputs[i]->getNrows()) > (1u << 20))
                return false;
            // Front and back permutations each need at most nnz slots. The
            // estimates and their row indices occupy the two sections in between.
            workspace_slots += 4 * nnz;
        }

        auto workspace = inputs[0]->mInstance.acquireSpgemmWorkspace(workspace_slots * sizeof(index));
        if (!workspace.data)
            return false;

        const auto counters = thrust::device_pointer_cast(static_cast<index*>(workspace.data));
        std::array<index, limit * Spgemm::bin_count> host_bins;
        std::array<Spgemm::PreparedRows, limit> prepared;
        auto permutation = counters + counter_count;
        try {
            auto check = [](cudaError_t status) {
                if (status != cudaSuccess)
                    throw std::runtime_error(cudaGetErrorString(status));
            };
            const auto counter_bytes = counter_count * sizeof(index);
            check(cudaMemsetAsync(counters.get(), 0, counter_bytes));
            for (size_t i = 0; i < count; ++i) {
                const auto offset = i * Spgemm::bin_count;
                prepared[i] = {permutation, counters + offset, host_bins.data() + offset};
                Spgemm::prepare(inputs[i]->mMatrixImpl, rights[i]->mMatrixImpl, prepared[i]);
                permutation += 4 * inputs[i]->mMatrixImpl.m_vals;
            }
            check(cudaMemcpy(host_bins.data(), counters.get(), counter_bytes, cudaMemcpyDeviceToHost));
            for (size_t i = 0; i < count; ++i) {
                Spgemm spgemm;
                spgemm.accumulate(destinations[i]->mMatrixImpl, inputs[i]->mMatrixImpl, rights[i]->mMatrixImpl,
                                  prepared[i].permutation, &prepared[i]);
            }
        } catch (...) {
            cudaDeviceSynchronize();
            throw;
        }
        return true;
#endif
    }

}// namespace cubool
