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
#include <array>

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

    bool tryCudaSharedRight(MatrixBase* const* results, const MatrixBase* const* left,
                            const MatrixBase& right, size_t count) {
#ifdef CUDA_API_PER_THREAD_DEFAULT_STREAM
        return false;
#else
        using Spgemm = nsparse::spgemm_functor_t<bool, index, CudaMatrix::DeviceAlloc<index>>;
        const auto* b = dynamic_cast<const CudaMatrix*>(&right);
        if (!b || b->isMatrixEmpty())
            return false;

        constexpr auto limit = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
        std::array<CudaMatrix*, limit> destinations;
        std::array<const CudaMatrix*, limit> inputs;
        const auto counter_count = count * Spgemm::bin_count;
        size_t workspace_slots = counter_count;
        for (size_t i = 0; i < count; ++i) {
            inputs[i] = dynamic_cast<const CudaMatrix*>(left[i]);
            destinations[i] = dynamic_cast<CudaMatrix*>(results[i]);
            if (!inputs[i] || !destinations[i])
                return false;
            const auto nnz = inputs[i]->mMatrixImpl.m_vals;
            if (nnz == 0 || nnz > 2048 || nnz > inputs[i]->getNrows() / 128 ||
                Spgemm::workspace_bytes(inputs[i]->getNrows()) > (1u << 20))
                return false;
            // Front and back permutations each need at most nnz slots. The
            // estimates and their row indices occupy the two sections in between.
            workspace_slots += 4 * nnz;
        }

        auto workspace = b->mInstance.acquireSpgemmWorkspace(workspace_slots * sizeof(index));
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
            Spgemm::CompactBatch<limit> batch{};
            check(cudaMemsetAsync(counters.get(), 0, counter_bytes));
            for (size_t i = 0; i < count; ++i) {
                const auto offset = i * Spgemm::bin_count;
                prepared[i] = {permutation, counters + offset, host_bins.data() + offset};
                const auto& a = inputs[i]->mMatrixImpl;
                batch.add(i, a.m_row_index.data().get(), a.m_col_index.data().get(), permutation.get(),
                          prepared[i].device_bins.get(), a.m_rows, a.m_vals);
                permutation += 4 * a.m_vals;
            }
            Spgemm::prepare_batch<limit>(batch, b->mMatrixImpl);
            check(cudaGetLastError());
            check(cudaMemcpy(host_bins.data(), counters.get(), counter_bytes, cudaMemcpyDeviceToHost));
            for (size_t i = 0; i < count; ++i) {
                Spgemm spgemm;
                spgemm.accumulate(destinations[i]->mMatrixImpl, inputs[i]->mMatrixImpl, b->mMatrixImpl,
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
