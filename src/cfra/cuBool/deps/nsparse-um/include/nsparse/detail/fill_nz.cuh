#pragma once

#include <thrust/device_ptr.h>

#include <nsparse/detail/bitonic.cuh>

#include <cuda_runtime.h>
#include <device_launch_parameters.h>
#include <cub/block/block_scan.cuh>

namespace nsparse {

template <typename T, unsigned block_size>
__global__ void filter_hash_table(thrust::device_ptr<const T> row_index,
                                  thrust::device_ptr<const T> hash_table,
                                  thrust::device_ptr<const T> hash_table_offsets,
                                  thrust::device_ptr<const T> rows_in_table,
                                  thrust::device_ptr<T> col_index) {
  constexpr T hash_invalidated = std::numeric_limits<T>::max();
  auto i = blockIdx.x;
  T hash_table_size = hash_table_offsets[i + 1] - hash_table_offsets[i];
  T hash_table_offset = hash_table_offsets[i];

  T row_id = rows_in_table[i];
  T col_offset = row_index[row_id];
  T expected_size = row_index[row_id + 1] - col_offset;

  if (expected_size == hash_table_size) {
    for (size_t j = threadIdx.x; j < hash_table_size; j += block_size)
      col_index[col_offset + j] = hash_table[hash_table_offset + j];
    return;
  }

  using Scan = cub::BlockScan<T, block_size>;
  __shared__ typename Scan::TempStorage storage;
  T written = 0;
  for (size_t chunk = 0; chunk < hash_table_size; chunk += block_size) {
    const size_t j = chunk + threadIdx.x;
    const T value = j < hash_table_size ? hash_table[hash_table_offset + j] : hash_invalidated;
    const T keep = value != hash_invalidated &&
                   (j == 0 || hash_table[hash_table_offset + j - 1] != value);
    T position, total;
    Scan(storage).ExclusiveSum(keep, position, total);
    if (keep)
      col_index[col_offset + written + position] = value;
    written += total;
    __syncthreads();
  }
  assert(written == expected_size);
}

template <typename T>
__global__ void fill_nz_block_row_global(
    thrust::device_ptr<const T> rpt_c, thrust::device_ptr<const T> col_c,
    thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<T> rows_col,
    thrust::device_ptr<const T> rows_col_offset) {
  constexpr T hash_invalidated = std::numeric_limits<T>::max();

  auto rid = blockIdx.x;
  auto wid = threadIdx.x / warpSize;
  auto i = threadIdx.x % warpSize;
  auto warpCount = blockDim.x / warpSize;

  rid = rows_in_bins[rid];  // permutation

  const auto global_col_offset = rows_col_offset[rid];
  const auto global_next_col_offset = rows_col_offset[rid + 1];

  T* hash_table = rows_col.get() + global_col_offset;
  const T table_sz = global_next_col_offset - global_col_offset;

  T nz = 0;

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
}

template <typename T, unsigned int table_sz>
__global__ void fill_nz_block_row(
    thrust::device_ptr<const T> rpt_c, thrust::device_ptr<const T> col_c,
    thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<T> rows_col,
    thrust::device_ptr<const T> rows_col_offset) {
  constexpr T hash_invalidated = std::numeric_limits<T>::max();

  __shared__ T hash_table[table_sz];

  auto rid = blockIdx.x;
  auto wid = threadIdx.x / warpSize;
  auto i = threadIdx.x % warpSize;
  auto warpCount = blockDim.x / warpSize;

  for (auto m = threadIdx.x; m < table_sz; m += blockDim.x) {
    hash_table[m] = hash_invalidated;
  }

  __syncthreads();

  rid = rows_in_bins[rid];  // permutation

  const auto global_col_offset = rows_col_offset[rid];

  T nz = 0;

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

  bitonic_sort_shared<T, table_sz>(cooperative_groups::this_thread_block(), hash_table);

  for (auto i = threadIdx.x; i < table_sz; i += blockDim.x) {
    T val = hash_table[i];
    if (val != hash_invalidated) {
      rows_col[global_col_offset + i] = val;
    }
  }
}

template <typename T, unsigned lanes_per_row, unsigned columns_per_slot>
__global__ void copy_small_row_columns(thrust::device_ptr<const T> sorted,
                                       thrust::device_ptr<const T> rows_in_bins,
                                       thrust::device_ptr<const T> offsets,
                                       thrust::device_ptr<T> columns, T n_rows) {
  const size_t tid = size_t(blockIdx.x) * blockDim.x + threadIdx.x;
  const size_t slot = tid / lanes_per_row;
  if (slot >= n_rows)
    return;

  const T row = rows_in_bins[slot];
  const T begin = offsets[row];
  const T length = offsets[row + 1] - begin;
  for (T j = tid % lanes_per_row; j < length; j += lanes_per_row)
    columns[begin + j] = sorted[slot * columns_per_slot + j];
}

template <typename T, T pwarp, T block_sz, T max_per_row>
__global__ void fill_nz_pwarp_row(
    thrust::device_ptr<const T> rpt_c, thrust::device_ptr<const T> col_c,
    thrust::device_ptr<const T> rpt_a, thrust::device_ptr<const T> col_a,
    thrust::device_ptr<const T> rpt_b, thrust::device_ptr<const T> col_b,
    thrust::device_ptr<const T> rows_in_bins, thrust::device_ptr<T> rows_col,
    thrust::device_ptr<const T> rows_col_offset, T n_rows) {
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

  // Creating a tile is collective over the parent block.
  const auto tile =
      cooperative_groups::tiled_partition<pwarp>(cooperative_groups::this_thread_block());

  if (rid >= n_rows)
    return;

  rid = rows_in_bins[rid];  // permutation

  const auto global_col_offset = rows_col_offset[rid];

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

  bitonic_sort_shared<T, max_per_row>(tile, hash_table + local_rid * max_per_row);

  for (auto j = i; j < max_per_row; j += pwarp) {
    T val = hash_table[local_rid * max_per_row + j];
    if (val != hash_invalidated) {
      rows_col[global_col_offset + j] = val;
    }
  }
}

}  // namespace nsparse
