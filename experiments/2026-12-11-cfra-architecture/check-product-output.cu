// Compare the real SpGEMM output buffer with a CPU set union. Record the
// allocation after the row scan and vary its previous contents.
#include <cuda_runtime.h>
#include <thrust/device_malloc_allocator.h>
#include <thrust/host_vector.h>
#include <thrust/for_each.h>
#include <thrust/iterator/counting_iterator.h>
#include <nsparse/spgemm.h>
#include <algorithm>
#include <iostream>
#include <set>
#include <string>
#include <stdexcept>
#include <vector>

using U = unsigned;
using Row = std::set<U>;
using Rows = std::vector<Row>;
static int pattern;
static bool after_scan;
static bool check_rows;
static size_t row_slots;
static void* row_storage;
static std::vector<U> before_scan;
static void* recorded;
static size_t length;

static void check(bool valid) {
    if (!valid) throw std::runtime_error("product output coverage failed");
}

template<class T>
struct TestAlloc : thrust::device_malloc_allocator<T> {
    template<class V> struct rebind { using other = TestAlloc<V>; };

    thrust::device_ptr<T> allocate(size_t n) {
        auto p = thrust::device_malloc_allocator<T>::allocate(n);
        if (row_slots && n == row_slots && !row_storage && sizeof(T) == sizeof(U)) {
            row_storage = p.get();
            if (pattern >= 0)
                check(cudaMemsetAsync(row_storage, pattern, sizeof(T) * n) == cudaSuccess);
        }
        if (after_scan && n) {
            check(!recorded);
            recorded = p.get();
            length = n;
            if (pattern >= 0)
                check(cudaMemsetAsync(recorded, pattern, sizeof(T) * n) == cudaSuccess);
        }
        return p;
    }

    bool tryScanRowOffsets(U* data, size_t n) const {
        if (check_rows) {
            check(data == row_storage && n == row_slots);
            before_scan.resize(n);
            check(cudaMemcpy(before_scan.data(), data, n * sizeof(U), cudaMemcpyDeviceToHost) == cudaSuccess);
        }
        after_scan = true;
        return false;
    }
};

using Alloc = TestAlloc<U>;
using Vec = thrust::device_vector<U, Alloc>;
using Matrix = nsparse::matrix<bool, U, Alloc>;
using Product = nsparse::spgemm_functor_t<bool, U, Alloc>;

struct CSR {
    std::vector<U> offsets{0}, cols;
    explicit CSR(const Rows& rows) {
        for (auto& row : rows) {
            cols.insert(cols.end(), row.begin(), row.end());
            offsets.push_back(cols.size());
        }
    }
    Matrix upload(U width) const {
        return {Vec(cols), Vec(offsets), U(offsets.size() - 1), width, U(cols.size())};
    }
};

static void verify_one(const Rows& left, const Rows& right, U width, bool workspace, bool prepared) {
    Rows expected(left.size());
    for (size_t i = 0; i < left.size(); ++i)
        for (U j : left[i]) expected[i].insert(right[j].begin(), right[j].end());
    CSR ref(expected);
    Matrix a = CSR(left).upload(right.size()), b = CSR(right).upload(width), result;
    Vec temp(workspace ? Product::workspace_bytes(a.m_rows) / sizeof(U) : 0);
    Product product;
    recorded = nullptr;
    length = 0;
    row_slots = check_rows ? left.size() + 1 : 0;
    row_storage = nullptr;
    before_scan.clear();
    if (prepared) {
        check(a.m_vals && a.m_vals <= 2048 && a.m_vals <= a.m_rows / 128);
        U bins[Product::bin_count]{};
        auto device = temp.data() + a.m_rows;
        Product::PreparedRows batch{temp.data(), device, bins};
        check(cudaMemsetAsync(device.get(), 0, sizeof(bins)) == cudaSuccess);
        Product::prepare(a, b, batch);
        check(cudaMemcpy(bins, device.get(), sizeof(bins), cudaMemcpyDeviceToHost) == cudaSuccess);
        product.accumulate(result, a, b, temp.data(), &batch);
    } else {
        product.accumulate(result, a, b, temp.data());
    }
    row_slots = 0;
    after_scan = false;
    check(cudaDeviceSynchronize() == cudaSuccess);
    if (check_rows) {
        if (!ref.cols.empty()) {
            check(before_scan.size() == left.size() + 1 && before_scan.back() == 0);
            for (size_t i = 0; i < left.size(); ++i)
                check(before_scan[i] == expected[i].size());
        } else {
            check(before_scan.empty());
            check(result.is_zero_dim() == workspace);
        }
        check(result.m_row_index.data().get() == row_storage);
    }
    check(length == ref.cols.size() && result.m_vals == length);
    check(result.m_col_index.data().get() == recorded);
    if (result.is_zero_dim()) {
        check(ref.cols.empty());
        return;
    }
    check(result.m_rows == left.size() && result.m_cols == width);
    thrust::host_vector<U> offsets = result.m_row_index, cols = result.m_col_index;
    check(offsets.size() == ref.offsets.size() && cols.size() == ref.cols.size());
    check(std::equal(offsets.begin(), offsets.end(), ref.offsets.begin()));
    check(std::equal(cols.begin(), cols.end(), ref.cols.begin()));
}

static unsigned prepared_checks;

static void verify(const Rows& a, const Rows& b, U width, bool workspace) {
    verify_one(a, b, width, workspace, false);
    if (check_rows && workspace) {
        verify_one(a, b, width, true, true);
        ++prepared_checks;
    }
}

int main(int argc, char** argv) {
    check_rows = argc == 2 && std::string(argv[1]) == "--rows";
    unsigned checks = 0;
    for (int fill : {-1, 0x55, 0xa5, 0xff}) {
        pattern = fill;
        for (bool sparse : {false, true}) {
            for (U n : {0, 1, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257,
                         511, 512, 513, 1023, 1024, 1025, 2047, 2048, 2049, 4095, 4096,
                         4097, 65536, 65537}) {
                Rows a(sparse ? 2048 : 3), b(2);
                for (U j = 0; j < n; ++j) b[0].insert(j);
                a.back() = {0};
                verify(a, b, std::max(n, 1u), sparse);
                ++checks;
                // Duplicate runs and incomplete direct tables at the width limit.
                if (n > 1) b[0].erase(n / 2);
                b[1] = b[0];
                a.back().insert(1);
                verify(a, b, std::max(n, 1u), sparse);
                ++checks;
            }
            // Mixed bins, repeated candidates across 256-key chunks and
            // a partial block of short rows. Leave some output rows empty.
            Rows a(sparse ? 16384 : 80), b(6);
            b[0] = {0, 65536};
            b[1] = {0};
            for (U j = 0; j < 65; ++j) a[j] = {0};
            for (U j = 0; j < 129; ++j) b[2].insert(j * 256);
            for (U j = 0; j < 5000; ++j) b[3].insert(j);
            b[4] = b[3];
            a[65] = {0, 1};
            a[66] = {2};
            a[67] = {3};
            a[68] = {3, 4};
            a[69] = {5};
            a.back() = {1};
            verify(a, b, 65537, sparse);
            ++checks;
        }
    }
    if (check_rows) {
        check(prepared_checks == 228);
        std::cout << prepared_checks << " prepared products and row counts before scan passed\n";
    }
    std::cout << checks << " products passed, including CSR contents and allocation addresses\n";
}
