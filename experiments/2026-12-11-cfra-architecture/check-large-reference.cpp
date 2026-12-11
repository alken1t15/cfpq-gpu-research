// Read the zero-based FLPQ_Data Matrix Market body on stdin, then compare
// each little-endian (uint32 row, uint32 column) export without a Python set.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

int main(int argc, char** argv) {
    static_assert(std::endian::native == std::endian::little);
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (argc < 3) return 1;
    const auto count = std::stoull(argv[1]);
    std::string header;
    std::getline(std::cin, header);
    if (header != "%%MatrixMarket matrix coordinate pattern general") return 2;
    while (std::cin.peek() == '%') std::getline(std::cin, header);
    uint64_t rows, cols, size;
    if (!(std::cin >> rows >> cols >> size) || rows != cols || rows > UINT32_MAX ||
        size != count) return 3;
    std::vector<uint64_t> pairs(count);
    for (auto& key : pairs) {
        uint64_t i, j;
        if (!(std::cin >> i >> j) || i >= rows || j >= cols) return 4;
        key = (i << 32) | j;
    }
    std::cin >> std::ws;
    if (!std::cin.eof()) return 5;
    std::sort(pairs.begin(), pairs.end());
    if (std::adjacent_find(pairs.begin(), pairs.end()) != pairs.end()) return 6;
    for (int file = 2; file < argc; ++file) {
        std::ifstream input(argv[file], std::ios::binary);
        if (!input) return 7;
        for (auto key : pairs) {
            uint32_t ij[2];
            if (!input.read(reinterpret_cast<char*>(ij), sizeof(ij)) ||
                ij[0] != (key >> 32) || ij[1] != uint32_t(key)) {
                std::cerr << "Mismatch in " << argv[file] << " at expected pair "
                          << (key >> 32) << ' ' << uint32_t(key) << '\n';
                return 8;
            }
        }
        if (input.peek() != EOF || input.bad()) return 9;
    }
}
