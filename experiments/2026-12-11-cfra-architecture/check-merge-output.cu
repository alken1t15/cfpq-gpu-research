// Exercise the actual small-merge functor with poisoned allocations. Capture the
// offsets before their first read by the scan, and verify both returned addresses.
#include <cuda_runtime.h>
#include <thrust/device_malloc_allocator.h>
#include <thrust/host_vector.h>
#include <thrust/for_each.h>
#include <thrust/iterator/counting_iterator.h>
#include <nsparse/detail/merge.h>
#include <algorithm>
#include <iostream>
#include <set>
#include <stdexcept>
#include <vector>

using U = unsigned;
using Row = std::set<U>;
using Rows = std::vector<Row>;
static int pattern;
static bool tracing;
static std::vector<U*> allocations;
static std::vector<U> counts;

static void check(bool valid) {
    if (!valid) throw std::runtime_error("small merge coverage check failed");
}

template<class T>
struct TestAlloc : thrust::device_malloc_allocator<T> {
    template<class V> struct rebind { using other = TestAlloc<V>; };

    thrust::device_ptr<T> allocate(size_t n) {
        auto p = thrust::device_malloc_allocator<T>::allocate(n);
        if (tracing && n) {
            allocations.push_back(p.get());
            if (pattern >= 0)
                check(cudaMemsetAsync(p.get(), pattern, n * sizeof(T)) == cudaSuccess);
        }
        return p;
    }

    bool tryScanRowOffsets(U* data, size_t n) const {
        check(allocations.size() == 1 && data == allocations.front());
        counts.resize(n);
        check(cudaMemcpy(counts.data(), data, n * sizeof(U), cudaMemcpyDeviceToHost) == cudaSuccess);
        return false; // Let the production fallback scan the same storage.
    }
};

struct CSR {
    std::vector<U> offsets{0}, cols;
    explicit CSR(const Rows& rows) {
        for (auto& row : rows) {
            cols.insert(cols.end(), row.begin(), row.end());
            offsets.push_back(cols.size());
        }
    }
};

static void verify(const Rows& a, const Rows& b) {
    using namespace nsparse::meta;
    using Alloc = TestAlloc<U>;
    using Vec = thrust::device_vector<U, Alloc>;
    constexpr auto config = make_bin_seq<bin_info_t<merge_conf_t<128>, 64, SIZE_MAX>,
                                         bin_info_t<merge_conf_t<64>, 32, 64>,
                                         bin_info_t<merge_conf_t<32>, 0, 32>>;
    Rows expected = a;
    for (size_t i = 0; i < a.size(); ++i)
        expected[i].insert(b[i].begin(), b[i].end());
    CSR left(a), right(b), result(expected);
    Vec ra(left.offsets), ca(left.cols), rb(right.offsets), cb(right.cols);
    check(ca.size() + cb.size() <= 8192);
    nsparse::unique_merge_functor_t<U, Alloc> merge;
    counts.clear();
    allocations.clear();
    tracing = true;
    auto output = merge(ra, ca, rb, cb, config);
    tracing = false;
    check(cudaDeviceSynchronize() == cudaSuccess);
    check(counts.size() == a.size() + 1 && counts.back() == 0);
    for (size_t i = 0; i < a.size(); ++i) check(counts[i] == expected[i].size());
    check(allocations.size() == (result.cols.empty() ? 1u : 2u));
    check(output.first.data().get() == allocations[0]);
    if (!result.cols.empty()) check(output.second.data().get() == allocations[1]);
    thrust::host_vector<U> offsets = output.first, cols = output.second;
    check(offsets.size() == result.offsets.size() && cols.size() == result.cols.size());
    check(std::equal(offsets.begin(), offsets.end(), result.offsets.begin()));
    check(std::equal(cols.begin(), cols.end(), result.cols.begin()));
}

int main() {
    unsigned checks = 0;
    for (int fill : {-1, 0x55, 0xa5, 0xff}) {
        pattern = fill;
        for (U rows : {1, 127, 128, 129, 16385}) {
            for (U mode = 0; mode < 7; ++mode) {
                Rows a(rows), b(rows);
                if (mode == 1 || mode == 2) {
                    for (U i = 0; i < 8192; ++i) (mode == 1 ? a : b).back().insert(i);
                } else if (mode == 3) {
                    for (U i = 0; i < 4096; ++i) a[i % rows].insert(i);
                    b = a;
                } else if (mode == 4 || mode == 5) {
                    a.back().insert(mode == 4 ? 0 : 8191);
                    for (U i = 0; i < 8191; ++i) b.back().insert(i);
                } else if (mode == 6) {
                    a[rows / 2] = {0, 2, 4};
                    b[rows / 2] = {0, 1, 3};
                }
                verify(a, b);
                ++checks;
            }
        }
    }
    std::cout << checks << " full CSR checks passed, including counts before scan and addresses\n";
}
