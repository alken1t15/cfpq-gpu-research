#pragma once

#include "compact_products.hpp"
#include <algorithm>
#include <map>
#include <vector>

namespace product_options {
using compact_products::matrix;
using Index = cuBool_Index;

struct Stats {
    size_t ell_products = 0, deferred = 0, blocks = 0, packed = 0, fallbacks = 0;
};

inline Index count(cuBool_Matrix m) {
    Index result = 0;
    CB_CHECK(cuBool_Matrix_Nvals(m, &result));
    return result;
}

inline bool try_union(MatrixStore& tmp, const std::string& symbol, const cuBool_Matrix* left,
                      const cuBool_Matrix* right, Index count) {
    auto status = cuBool_MxM_TryRowUnion(tmp.get_ensure(symbol), left, right, count);
    if (status == CUBOOL_STATUS_NOT_IMPLEMENTED) return false;
    CB_CHECK(status);
    tmp.invalidate(symbol);
    return true;
}

struct Piece {
    cuBool_Matrix a, b;
    Index na, nb;
};

// Group by output only within an immutable phase. Keep symbol strings alive
// until the ordinary batch queue has consumed any singleton or overflow.
class Blocks {
    std::map<std::string, std::vector<Piece>> pending;
    static constexpr Index max_entries = 8192;
    static constexpr size_t width = CUBOOL_MXM_SHARED_RIGHT_LIMIT;

public:
    bool queue(Index n, const std::string& output, Piece p) {
        if (!n || !p.na || !p.nb || p.na > max_entries || p.nb > max_entries) return false;
        pending[output].push_back(p);
        return true;
    }

    template<class Single>
    void finish(MatrixStore& tmp, Stats& stats, Single single) {
        if (pending.empty()) return;
        const auto limit = std::min<size_t>(width, (1u << 20) / tmp.n());
        for (const auto& [symbol, pieces] : pending) {
            for (size_t i = 0; i < pieces.size(); i += limit) {
                const auto k = std::min(limit, pieces.size() - i);
                if (k > 1) {
                    cuBool_Matrix left[width], right[width];
                    for (size_t j = 0; j < k; ++j) {
                        left[j] = pieces[i + j].a;
                        right[j] = pieces[i + j].b;
                    }
                    if (try_union(tmp, symbol, left, right, static_cast<Index>(k))) {
                        ++stats.blocks;
                        stats.packed += k;
                        continue;
                    }
                    ++stats.fallbacks;
                }
                for (size_t j = 0; j < k; ++j) {
                    const auto& p = pieces[i + j];
                    single(tmp, symbol, p.a, p.b, p.na);
                }
            }
        }
    }
    void clear() { pending.clear(); }
};
} // namespace product_options
