#pragma once

#include "compact_products.hpp"
#include <algorithm>
#include <map>
#include <vector>

namespace product_options {
using compact_products::matrix;
using Index = cuBool_Index;

struct Stats {
    size_t reversed = 0, deferred = 0, blocks = 0, packed = 0;
};

inline Index count(cuBool_Matrix m) {
    Index result = 0;
    CB_CHECK(cuBool_Matrix_Nvals(m, &result));
    return result;
}

// cuBool stores CSR. Multiplication in column orientation is (B^T A^T)^T.
// Include both conversions and the final union in the solver timer.
inline void column_product(MatrixStore& tmp, const std::string& symbol,
                           cuBool_Matrix a, cuBool_Matrix b) {
    const auto n = tmp.n();
    auto at = matrix(n, n), bt = matrix(n, n), ct = matrix(n, n), c = matrix(n, n);
    CB_CHECK(cuBool_Matrix_Transpose(at.get(), a, CUBOOL_HINT_NO));
    CB_CHECK(cuBool_Matrix_Transpose(bt.get(), b, CUBOOL_HINT_NO));
    CB_CHECK(cuBool_MxM(ct.get(), bt.get(), at.get(), CUBOOL_HINT_NO));
    CB_CHECK(cuBool_Matrix_Transpose(c.get(), ct.get(), CUBOOL_HINT_NO));
    if (tmp.is_empty(symbol)) {
        tmp.replace(symbol, c.release());
    } else {
        auto sum = matrix(n, n);
        CB_CHECK(cuBool_Matrix_EWiseAdd(sum.get(), tmp.get(symbol), c.get(), CUBOOL_HINT_NO));
        tmp.replace(symbol, sum.release());
    }
}

struct Piece {
    cuBool_Matrix a, b;
    Index na, nb;
};

// A block column/row pair has its own range of inner vertex IDs.
// [A0 A1 ...] [B0; B1; ...] = union_i Ai Bi, without cross terms.
// Only group within one immutable delta phase and one output symbol.
class Blocks {
    std::map<std::string, std::vector<Piece>> pending;
    static constexpr Index max_inner = 1u << 20;
    static constexpr Index max_entries = 8192;
    static constexpr size_t width = 16;

    struct Coordinates {
        std::vector<Index> rows, cols;
        void append(cuBool_Matrix m, Index size, Index offset, bool left) {
            const size_t start = rows.size();
            rows.resize(start + size);
            cols.resize(start + size);
            Index actual = size;
            CB_CHECK(cuBool_Matrix_ExtractPairs(m, rows.data() + start, cols.data() + start, &actual));
            if (actual != size) throw std::runtime_error("Block operand changed during a phase");
            auto& inner = left ? cols : rows;
            for (size_t j = start; j < inner.size(); ++j) inner[j] += offset;
        }
        void build(cuBool_Matrix m) {
            CB_CHECK(cuBool_Matrix_Build(m, rows.data(), cols.data(),
                                         static_cast<Index>(rows.size()), CUBOOL_HINT_NO));
        }
    };

public:
    bool queue(Index n, const std::string& output, Piece p) {
        if (!n || n > max_inner / 2 || !p.na || !p.nb ||
            p.na > max_entries || p.nb > max_entries) return false;
        pending[output].push_back(p);
        return true;
    }

    template<class Single>
    void finish(MatrixStore& tmp, Stats& stats, Single single) {
        const Index n = tmp.n();
        for (const auto& [symbol, pieces] : pending) {
            const auto limit = std::min<size_t>(width, max_inner / n);
            for (size_t i = 0; i < pieces.size(); i += limit) {
                const auto k = std::min(limit, pieces.size() - i);
                if (k == 1) {
                    single(tmp, symbol, pieces[i].a, pieces[i].b, pieces[i].na);
                    continue;
                }
                Coordinates left, right;
                for (Index j = 0; j < k; ++j) {
                    const auto& p = pieces[i + j];
                    left.append(p.a, p.na, n * j, true);
                    right.append(p.b, p.nb, n * j, false);
                }
                auto a = matrix(n, n * k), b = matrix(n * k, n);
                left.build(a.get());
                right.build(b.get());
                CB_CHECK(cuBool_MxM(tmp.get_ensure(symbol), a.get(), b.get(), CUBOOL_HINT_ACCUMULATE));
                tmp.invalidate(symbol);
                ++stats.blocks;
                stats.packed += k;
            }
        }
        // Keep symbol strings alive until the single-product batches finish.
    }
    void clear() { pending.clear(); }
};
} // namespace product_options
