#include <cub/device/device_scan.cuh>
#include <cstdio>
int main() {
    unsigned* ptr = nullptr;
    for (int rows: {1, 128, 2048, 262143, 1721418, 2097152, 4194305}) {
        size_t bytes = 0;
        auto status = cub::DeviceScan::ExclusiveSum(nullptr, bytes, ptr, ptr, rows + 1);
        if (status != cudaSuccess) return 1;
        printf("%d %zu\n", rows, bytes);
    }
}
