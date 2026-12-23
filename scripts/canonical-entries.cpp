// Convert the zero-based CFG_bench pair export into the same byte sequence as
// the sorted CFRA diagnostic export. Reject duplicates and out-of-range keys.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    static_assert(std::endian::native == std::endian::little);
    if (argc != 3) return 1;
    const auto vertices = std::stoull(argv[1]);
    const auto count = std::stoull(argv[2]);
    if (vertices == 0 || vertices > UINT32_MAX || count > vertices * vertices) return 2;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::vector<uint64_t> pairs(count);
    for (auto& pair : pairs) {
        uint64_t row, col;
        if (!(std::cin >> row >> col) || row >= vertices || col >= vertices) return 3;
        pair = (row << 32) | col;
    }
    std::cin >> std::ws;
    if (!std::cin.eof() || std::cin.bad()) return 4;
    std::sort(pairs.begin(), pairs.end());
    if (std::adjacent_find(pairs.begin(), pairs.end()) != pairs.end()) return 5;
    for (auto& pair : pairs) pair = (pair << 32) | (pair >> 32);
    if (count) std::cout.write(reinterpret_cast<const char*>(pairs.data()), count * sizeof(uint64_t));
    std::cout.flush();
    return std::cout ? 0 : 6;
}
