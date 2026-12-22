#pragma once

#include <nsparse/detail/util.h>
#include <nsparse/detail/bitonic.cuh>

#include <thrust/device_ptr.h>

#include <cuda_runtime.h>
#include <device_launch_parameters.h>
#include <cub/block/block_reduce.cuh>

namespace nsparse {

template <typename T, unsigned block_size>
__global__ void count_unique_global_row(
    const T* sorted, const T* offsets, const T* rows, T* counts) {
  const T begin = offsets[blockIdx.x];
  const T end = offsets[blockIdx.x + 1];
  T count = 0;
  for (size_t j = size_t(begin) + threadIdx.x; j < end; j += block_size) {
    const T value = sorted[j];
    count += value != std::numeric_limits<T>::max() && (j == begin || sorted[j - 1] != value);
  }
  using Reduce = cub::BlockReduce<T, block_size>;
  __shared__ typename Reduce::TempStorage storage;
  const T total = Reduce(storage).Sum(count);
  if (threadIdx.x == 0)
    counts[rows[blockIdx.x]] = total;
}

// Keep the full set of columns through both phases of Boolean SpGEMM.
// Reserve at most 32 KiB of shared memory per block for the set itself.
constexpr unsigned bitmap_max_columns = 32 * 1024 * 8;

template <typename T, unsigned block_size>
__global__ void count_bitmap_rows(
    T words, thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows, thrust::device_ptr<T> bitmap,
    thrust::device_ptr<T> counts) {
  static_assert(sizeof(T) == sizeof(unsigned), "Expected 32-bit indices");
  extern __shared__ unsigned seen[];
  for (T w = threadIdx.x; w < words; w += block_size)
    seen[w] = 0;
  __syncthreads();

  const T row = rows[blockIdx.x];
  const T end_a = rpt_a[row + 1];
  for (size_t j = size_t(rpt_a[row]) + threadIdx.x / warpSize; j < end_a; j += block_size / warpSize) {
    const T inner = col_a[j];
    const T end_b = rpt_b[inner + 1];
    for (size_t k = size_t(rpt_b[inner]) + threadIdx.x % warpSize; k < end_b; k += warpSize) {
      const T col = col_b[k];
      atomicOr(seen + (col >> 5), 1u << (col & 31));
    }
  }
  __syncthreads();

  T count = 0;
  for (T w = threadIdx.x; w < words; w += block_size) {
    const unsigned bits = seen[w];
    bitmap[size_t(blockIdx.x) * words + w] = bits;
    count += __popc(bits);
  }
  using Reduce = cub::BlockReduce<T, block_size>;
  __shared__ typename Reduce::TempStorage storage;
  const T total = Reduce(storage).Sum(count);
  if (threadIdx.x == 0)
    counts[row] = total;
}

template <typename T>
__global__ void count_nz_block_row_large(
    T n_cols, thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<const T> global_table_offsets,
    thrust::device_ptr<T> global_table) {
  __shared__ T next_slot;

  auto rid = blockIdx.x;
  auto wid = threadIdx.x / warpSize;
  auto i = threadIdx.x % warpSize;
  auto warpCount = blockDim.x / warpSize;
  T offset = global_table_offsets[rid];
  T table_sz = global_table_offsets[rid + 1] - offset;

  assert(table_sz <= n_cols);

  if (threadIdx.x == 0) {
    next_slot = 0;
  }

  __syncthreads();

  rid = rows_in_bins[rid];  // permutation

  for (T j = rpt_a[rid] + wid; j < rpt_a[rid + 1]; j += warpCount) {
    T a_col = col_a[j];

    T b_col_begin = rpt_b[a_col];
    T b_col_end = rpt_b[a_col + 1];

    for (T k = b_col_begin + i; k < b_col_end; k += warpSize) {
      T b_col = col_b[k];

      if (table_sz == n_cols) {
        // The column gives its slot directly. The later unique count sets the CSR row size.
        atomicCAS(global_table.get() + offset + b_col, std::numeric_limits<T>::max(), b_col);
      } else {
        global_table[offset + atomicAdd(&next_slot, 1)] = b_col;
      }
    }
  }
}

template <typename T, unsigned int table_sz>
__global__ void count_nz_block_row(
    thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<T> nz_per_row) {
  constexpr T hash_invalidated = std::numeric_limits<T>::max();

  __shared__ T hash_table[table_sz];

  auto rid = blockIdx.x;
  auto wid = threadIdx.x / warpSize;
  auto i = threadIdx.x % warpSize;
  auto warpCount = blockDim.x / warpSize;

  for (auto m = threadIdx.x; m < table_sz; m += blockDim.x) {
    hash_table[m] = hash_invalidated;
  }


  rid = rows_in_bins[rid];  // permutation
  T nz = 0;

  if (threadIdx.x == 0)
    nz_per_row[rid] = 0;

  __syncthreads();

  for (T j = rpt_a[rid] + wid; j < rpt_a[rid + 1]; j += warpCount) {
    T a_col = col_a[j];
    for (T k = rpt_b[a_col] + i; k < rpt_b[a_col + 1]; k += warpSize) {
      T b_col = col_b[k];

      T hash = (b_col * 107) % table_sz;
      T offset = hash;

      while (true) {
        T table_value = hash_table[offset];
        if (table_value == b_col) {
          break;
        } else if (table_value == hash_invalidated) {
          T old_value = atomicCAS(hash_table + offset, hash_invalidated, b_col);
          if (old_value == hash_invalidated) {
            nz++;
            break;
          }
        } else {
          hash = (hash + 1) % table_sz;
          offset = hash;
        }
      }
    }
  }

  atomicAdd(nz_per_row.get() + rid, nz);
}

template <typename T, T pwarp, T block_sz, T max_per_row>
__global__ void count_nz_pwarp_row(
    thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<T> nz_per_row, T n_rows) {
  constexpr T hash_invalidated = std::numeric_limits<T>::max();

  static_assert(block_sz % pwarp == 0);
  static_assert(block_sz >= pwarp);

  auto tid = threadIdx.x + blockDim.x * blockIdx.x;
  __shared__ T hash_table[block_sz / pwarp * max_per_row];

  auto rid = tid / pwarp;
  auto i = tid % pwarp;
  auto local_rid = rid % (blockDim.x / pwarp);

  for (auto j = i; j < max_per_row; j += pwarp) {
    hash_table[local_rid * max_per_row + j] = hash_invalidated;
  }

  __syncwarp();

  if (rid >= n_rows)
    return;

  rid = rows_in_bins[rid];  // permutation
  T nz = 0;

  for (T j = rpt_a[rid] + i; j < rpt_a[rid + 1]; j += pwarp) {
    T a_col = col_a[j];
    for (T k = rpt_b[a_col]; k < rpt_b[a_col + 1]; k++) {
      T b_col = col_b[k];

      T hash = (b_col * 107) % max_per_row;
      T offset = hash + local_rid * max_per_row;

      while (true) {
        T table_value = hash_table[offset];
        if (table_value == b_col) {
          break;
        } else if (table_value == hash_invalidated) {
          T old_value = atomicCAS(hash_table + offset, hash_invalidated, b_col);
          if (old_value == hash_invalidated) {
            nz++;
            break;
          }
        } else {
          hash = (hash + 1) % max_per_row;
          offset = hash + local_rid * max_per_row;
        }
      }
    }
  }

  static_assert(pwarp > 0 && pwarp <= 32 && (pwarp & (pwarp - 1)) == 0);
  // A row owns a complete, aligned group of pwarp lanes. All of its lanes
  // either return together above or participate in this reduction.
  const unsigned mask = (0xffffffffu >> (32 - pwarp))
                        << ((threadIdx.x % 32) / pwarp * pwarp);
  for (auto j = pwarp / 2; j >= 1; j /= 2) {
    nz += __shfl_xor_sync(mask, nz, j, pwarp);
  }

  if (i == 0) {
    nz_per_row[rid] = nz;
  }
}
}  // namespace nsparse
