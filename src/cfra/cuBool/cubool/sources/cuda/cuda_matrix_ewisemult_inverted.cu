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
#include <cuda/kernels/spewisemultinverted.cuh>

namespace cubool {

    bool tryCudaDifferenceUnion(MatrixBase& dst, const MatrixBase& input,
                                const MatrixBase& base, const MatrixBase& tail) {
        auto* out = dynamic_cast<CudaMatrix*>(&dst);
        const auto* a = dynamic_cast<const CudaMatrix*>(&input);
        const auto* b = dynamic_cast<const CudaMatrix*>(&base);
        const auto* c = dynamic_cast<const CudaMatrix*>(&tail);
        if (!out || !a || !b || !c || a->isMatrixEmpty() || b->isMatrixEmpty() || c->isMatrixEmpty())
            return false;
        kernels::SpVectorEWiseMultInverted<index, CudaMatrix::DeviceAlloc<index>> difference;
        difference.subtractBoth(out->mMatrixImpl, a->mMatrixImpl, b->mMatrixImpl, c->mMatrixImpl);
        return true;
    }

    void CudaMatrix::eWiseMultInverted(const MatrixBase& aBase, const MatrixBase& bBase, bool checkTime) {
        auto a = dynamic_cast<const CudaMatrix*>(&aBase);
        auto b = dynamic_cast<const CudaMatrix*>(&bBase);

        CHECK_RAISE_ERROR(a != nullptr, InvalidArgument, "Passed matrix does not belong to csr matrix class");
        CHECK_RAISE_ERROR(b != nullptr, InvalidArgument, "Passed matrix does not belong to csr matrix class");

        index M = this->getNrows();
        index N = this->getNcols();


        assert(a->getNrows() == M);
        assert(a->getNcols() == N);

        assert(b->getNrows() == M);
        assert(b->getNcols() == N);

        if (a->isMatrixEmpty()) {
            this->clearAndResizeStorageToDim();
            return;
        }

        if (b->isMatrixEmpty()) {
            if (this != a)
                this->clone(aBase);
            return;
        }

        kernels::SpVectorEWiseMultInverted<index, DeviceAlloc<index>> spFunctor;
        spFunctor(mMatrixImpl, a->mMatrixImpl, b->mMatrixImpl);
    }

}// namespace cubool
