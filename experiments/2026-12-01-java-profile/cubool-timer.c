#define _GNU_SOURCE
#include <stdbool.h>
#include <cubool/cubool.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static uint64_t now_ns(void) {
    struct timespec time;
    clock_gettime(CLOCK_MONOTONIC, &time);
    return (uint64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}

#define TIME_API(name, parameters, arguments)                                     \
    static uint64_t name##_calls, name##_ns;                                       \
    cuBool_Status name parameters {                                              \
        static cuBool_Status (*original) parameters;                             \
        if (!original) {                                                         \
            original = (__typeof__(original))dlsym(RTLD_NEXT, #name);              \
            if (!original) abort();                                              \
        }                                                                        \
        const uint64_t start = now_ns();                                          \
        const cuBool_Status status = original arguments;                         \
        name##_ns += now_ns() - start;                                            \
        ++name##_calls;                                                          \
        return status;                                                           \
    }

#define TIME_BINARY(name)                                                        \
    TIME_API(name, (cuBool_Matrix result, cuBool_Matrix left, cuBool_Matrix right, \
                    cuBool_Hints hints), (result, left, right, hints))

TIME_BINARY(cuBool_MxM)
TIME_BINARY(cuBool_Matrix_EWiseAdd)
TIME_BINARY(cuBool_Matrix_EWiseMulInverted)
TIME_API(cuBool_Matrix_Transpose,
         (cuBool_Matrix result, cuBool_Matrix matrix, cuBool_Hints hints), (result, matrix, hints))
TIME_API(cuBool_Matrix_ExtractSubMatrix,
         (cuBool_Matrix result, cuBool_Matrix matrix, cuBool_Index row, cuBool_Index col,
          cuBool_Index nrows, cuBool_Index ncols, cuBool_Hints hints),
         (result, matrix, row, col, nrows, ncols, hints))
TIME_API(cuBool_Matrix_Reduce,
         (cuBool_Vector result, cuBool_Matrix matrix, cuBool_Hints hints), (result, matrix, hints))
TIME_API(cuBool_Vector_ExtractValues,
         (cuBool_Vector vector, cuBool_Index* rows, cuBool_Index* nvals), (vector, rows, nvals))
TIME_API(cuBool_Matrix_ExtractPairs,
         (cuBool_Matrix matrix, cuBool_Index* rows, cuBool_Index* columns, cuBool_Index* nvals),
         (matrix, rows, columns, nvals))
TIME_API(cuBool_Matrix_New, (cuBool_Matrix* matrix, cuBool_Index rows, cuBool_Index columns),
         (matrix, rows, columns))
TIME_API(cuBool_Matrix_Free, (cuBool_Matrix matrix), (matrix))
TIME_API(cuBool_Matrix_Duplicate, (cuBool_Matrix matrix, cuBool_Matrix* duplicate),
         (matrix, duplicate))
TIME_API(cuBool_Matrix_Build,
         (cuBool_Matrix matrix, const cuBool_Index* rows, const cuBool_Index* columns,
          cuBool_Index nvals, cuBool_Hints hints),
         (matrix, rows, columns, nvals, hints))
TIME_API(cuBool_Matrix_Nvals, (cuBool_Matrix matrix, cuBool_Index* nvals), (matrix, nvals))
TIME_API(cuBool_Matrix_SetElement, (cuBool_Matrix matrix, cuBool_Index row, cuBool_Index column),
         (matrix, row, column))

#define REPORT(name) fprintf(stderr, "CUBOOL;%s;%llu;%llu\n", #name,                \
    (unsigned long long)name##_calls, (unsigned long long)name##_ns)

__attribute__((destructor)) static void report(void) {
    REPORT(cuBool_MxM);
    REPORT(cuBool_Matrix_EWiseAdd);
    REPORT(cuBool_Matrix_EWiseMulInverted);
    REPORT(cuBool_Matrix_Transpose);
    REPORT(cuBool_Matrix_ExtractSubMatrix);
    REPORT(cuBool_Matrix_Reduce);
    REPORT(cuBool_Vector_ExtractValues);
    REPORT(cuBool_Matrix_ExtractPairs);
    REPORT(cuBool_Matrix_New);
    REPORT(cuBool_Matrix_Free);
    REPORT(cuBool_Matrix_Duplicate);
    REPORT(cuBool_Matrix_Build);
    REPORT(cuBool_Matrix_Nvals);
    REPORT(cuBool_Matrix_SetElement);
}
