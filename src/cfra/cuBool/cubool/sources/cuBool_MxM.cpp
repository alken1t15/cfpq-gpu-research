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

#include <cuBool_Common.hpp>

cuBool_Status cuBool_Matrix_ProbeRectangles(
        cuBool_Matrix middle, cuBool_Matrix rows, cuBool_Matrix columns,
        cuBool_Index* flags, cuBool_Index count) {
    CUBOOL_BEGIN_BODY
    CUBOOL_VALIDATE_LIBRARY
    CUBOOL_ARG_NOT_NULL(middle)
    CUBOOL_ARG_NOT_NULL(rows)
    CUBOOL_ARG_NOT_NULL(columns)
    CUBOOL_ARG_NOT_NULL(flags)
    if (!reinterpret_cast<const cubool::Matrix*>(middle)->probeRectangles(
            *reinterpret_cast<const cubool::Matrix*>(rows),
            *reinterpret_cast<const cubool::Matrix*>(columns), flags, count))
        return CUBOOL_STATUS_NOT_IMPLEMENTED;
    CUBOOL_END_BODY
}

cuBool_Status cuBool_MxM(
        cuBool_Matrix result,
        cuBool_Matrix left,
        cuBool_Matrix right,
        cuBool_Hints  hints) {
    CUBOOL_BEGIN_BODY
    CUBOOL_VALIDATE_LIBRARY
    CUBOOL_ARG_NOT_NULL(result)
    CUBOOL_ARG_NOT_NULL(left)
    CUBOOL_ARG_NOT_NULL(right)
    auto resultM = (cubool::Matrix*) result;
    auto leftM   = (cubool::Matrix*) left;
    auto rightM  = (cubool::Matrix*) right;
    resultM->multiply(*leftM, *rightM, hints & CUBOOL_HINT_ACCUMULATE, hints & CUBOOL_HINT_TIME_CHECK);
    CUBOOL_END_BODY
}

cuBool_Status cuBool_MxM_TryRowUnion(
        cuBool_Matrix result, const cuBool_Matrix* left, const cuBool_Matrix* right, cuBool_Index count) {
    CUBOOL_BEGIN_BODY
    CUBOOL_VALIDATE_LIBRARY
    CUBOOL_ARG_NOT_NULL(result)
    CUBOOL_ARG_NOT_NULL(left)
    CUBOOL_ARG_NOT_NULL(right)
    CHECK_RAISE_ERROR(count && count <= CUBOOL_MXM_SHARED_RIGHT_LIMIT, InvalidArgument, "Invalid row union size");
    const cubool::Matrix* a[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
    const cubool::Matrix* b[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
    for (cuBool_Index i = 0; i < count; ++i) {
        CUBOOL_ARG_NOT_NULL(left[i])
        CUBOOL_ARG_NOT_NULL(right[i])
        a[i] = reinterpret_cast<const cubool::Matrix*>(left[i]);
        b[i] = reinterpret_cast<const cubool::Matrix*>(right[i]);
    }
    if (!reinterpret_cast<cubool::Matrix*>(result)->tryRowUnion(a, b, count))
        return CUBOOL_STATUS_NOT_IMPLEMENTED;
    CUBOOL_END_BODY
}

cuBool_Status cuBool_MxM_AccumulateSharedRight(
        const cuBool_Matrix* result, const cuBool_Matrix* left, cuBool_Matrix right, cuBool_Index count) {
    cuBool_Matrix rights[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
    for (auto& entry : rights)
        entry = right;
    return cuBool_MxM_AccumulateBatch(result, left, rights, count);
}

cuBool_Status cuBool_MxM_AccumulateBatch(
        const cuBool_Matrix* result, const cuBool_Matrix* left, const cuBool_Matrix* right, cuBool_Index count) {
    CUBOOL_BEGIN_BODY
    CUBOOL_VALIDATE_LIBRARY
    CHECK_RAISE_ERROR(count <= CUBOOL_MXM_SHARED_RIGHT_LIMIT, InvalidArgument, "Too many products in MxM batch");
    if (count != 0) {
        CUBOOL_ARG_NOT_NULL(result)
        CUBOOL_ARG_NOT_NULL(left)
        CUBOOL_ARG_NOT_NULL(right)
        cubool::Matrix* destinations[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
        const cubool::Matrix* inputs[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
        const cubool::Matrix* rights[CUBOOL_MXM_SHARED_RIGHT_LIMIT];
        for (cuBool_Index i = 0; i < count; ++i) {
            CUBOOL_ARG_NOT_NULL(result[i])
            CUBOOL_ARG_NOT_NULL(left[i])
            CUBOOL_ARG_NOT_NULL(right[i])
            rights[i] = reinterpret_cast<const cubool::Matrix*>(right[i]);
            destinations[i] = reinterpret_cast<cubool::Matrix*>(result[i]);
            inputs[i] = reinterpret_cast<const cubool::Matrix*>(left[i]);
        }
        cubool::Matrix::accumulateBatch(destinations, inputs, rights, count);
    }
    CUBOOL_END_BODY
}
