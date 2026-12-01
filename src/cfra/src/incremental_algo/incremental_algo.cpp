#include "incremental_algo.hpp"
#include "matrix_store.hpp"

#include <cubool/cubool.h>
#include <algorithm>
#include <unordered_map>
#include <chrono>
#include <stdexcept>

CflrResult run_cflr_incremental(const CnfGrammar& grammar,
                                const LabeledGraph& graph)
{
    auto t0 = std::chrono::high_resolution_clock::now();
    cuBool_Index n = static_cast<cuBool_Index>(graph.num_vertices());

    MatrixStore M(n);
    MatrixStore DM(n);

    for (auto& [label, edges] : graph.edges_by_label()) {
        if (edges.empty()) continue;
        std::vector<cuBool_Index> rows(edges.size()), cols(edges.size());
        for (size_t i = 0; i < edges.size(); i++) {
            rows[i] = edges[i].src;
            cols[i] = edges[i].dst;
        }
        cuBool_Matrix m = M.get_ensure(label);
        CB_CHECK(cuBool_Matrix_Build(m, rows.data(), cols.data(),
                 static_cast<cuBool_Index>(edges.size()), CUBOOL_HINT_NO));
        M.invalidate(label);
    }

    std::unordered_map<std::string, std::vector<std::string>> nt_terms;
    for (auto& [nt, term] : grammar.terminal_rules())
        nt_terms[nt].push_back(term);

    for (auto& [nt, terms] : nt_terms) {
        std::vector<cuBool_Index> rows, cols;
        for (auto& term : terms) {
            auto it = graph.edges_by_label().find(term);
            if (it == graph.edges_by_label().end()) continue;
            for (auto& e : it->second) {
                rows.push_back(e.src);
                cols.push_back(e.dst);
            }
        }
        cuBool_Matrix m = DM.get_ensure(nt);
        if (!rows.empty()) {
            CB_CHECK(cuBool_Matrix_Build(m, rows.data(), cols.data(),
                     static_cast<cuBool_Index>(rows.size()), CUBOOL_HINT_NO));
            DM.invalidate(nt);
        }
    }

    for (auto& nt : grammar.epsilon_rules()) {
        cuBool_Matrix m = DM.get_ensure(nt);
        for (cuBool_Index i = 0; i < n; i++)
            CB_CHECK(cuBool_Matrix_SetElement(m, i, i));
        DM.invalidate(nt);
    }

    for (auto& [a, b, c] : grammar.complex_rules()) {
        if (!graph.edges_by_label().count(b) || !DM.is_empty(b)) continue;
        cuBool_Matrix dup;
        CB_CHECK(cuBool_Matrix_Duplicate(M.get(b), &dup));
        DM.replace(b, dup);
    }

    for (auto& [a, b, c] : grammar.complex_rules()) {
        if (!graph.edges_by_label().count(c) || !DM.is_empty(c)) continue;
        cuBool_Matrix dup;
        CB_CHECK(cuBool_Matrix_Duplicate(M.get(c), &dup));
        DM.replace(c, dup);
    }

    for (auto& nt : grammar.nonterminals()) {
        DM.get_ensure(nt);
        M.get_ensure(nt);
    }

    // A store label is immutable only if no rule can add pairs to it.
    std::unordered_map<std::string, std::vector<cuBool_Index>> store_columns;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (a.starts_with("st_PTh_i_") && b.starts_with("store_i_") && c == "PTh")
            store_columns.try_emplace(b);
    }
    if (!store_columns.empty()) {
        for (const auto& a : grammar.epsilon_rules()) store_columns.erase(a);
        for (const auto& [a, b] : grammar.terminal_rules()) store_columns.erase(a);
        for (const auto& [a, b] : grammar.simple_rules()) store_columns.erase(a);
        for (const auto& [a, b, c] : grammar.complex_rules()) store_columns.erase(a);
        for (auto& [label, columns] : store_columns) {
            const auto edges = graph.edges_by_label().find(label);
            if (edges == graph.edges_by_label().end()) continue;
            columns.reserve(edges->second.size());
            for (const auto& edge : edges->second) columns.push_back(edge.dst);
            std::sort(columns.begin(), columns.end());
            columns.erase(std::unique(columns.begin(), columns.end()), columns.end());
        }
    }
    std::vector<unsigned char> active_rows(store_columns.empty() ? 0 : n);
    std::vector<cuBool_Index> probe_rows, probe_cols;

    int iter = 0;
    while (true) {
        iter++;

        MatrixStore tmp(n);
        bool rows_ready = false;

        for (auto& [a, b, c] : grammar.complex_rules()) {
            if (M.is_empty(b) || DM.is_empty(c)) continue;

            cuBool_Matrix mb = M.get(b);
            cuBool_Matrix dmc = DM.get(c);
            if (!mb || !dmc) continue;

            if (c == "PTh" && a.starts_with("st_PTh_i_")) {
                const auto store = store_columns.find(b);
                if (store != store_columns.end() && !store->second.empty()) {
                    if (!rows_ready) {
                        std::fill(active_rows.begin(), active_rows.end(), 0);
                        auto count = DM.nvals_of(c);
                        probe_rows.resize(count);
                        probe_cols.resize(count);
                        CB_CHECK(cuBool_Matrix_ExtractPairs(dmc, probe_rows.data(),
                                                         probe_cols.data(), &count));
                        for (cuBool_Index i = 0; i < count; ++i) active_rows[probe_rows[i]] = 1;
                        rows_ready = true;
                    }
                    // A boolean product has no witnesses when the supports are disjoint.
                    if (std::none_of(store->second.begin(), store->second.end(),
                                     [&](cuBool_Index row) { return active_rows[row]; }))
                        continue;
                }
            }

            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), mb, dmc, CUBOOL_HINT_ACCUMULATE));
            tmp.invalidate(a);
        }

        for (auto& nt : grammar.nonterminals()) {
            if (DM.is_empty(nt)) continue;

            cuBool_Matrix dm = DM.get(nt);
            cuBool_Matrix ma = M.get(nt);
            if (!dm || !ma) continue;

            cuBool_Index old_nv = M.nvals_of(nt);

            cuBool_Matrix merged;
            CB_CHECK(cuBool_Matrix_New(&merged, n, n));
            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ma, dm, CUBOOL_HINT_NO));
            M.replace(nt, merged);

            cuBool_Index new_nv = M.nvals_of(nt);
        }

        for (auto& [a, b, c] : grammar.complex_rules()) {
            if (DM.is_empty(b) || M.is_empty(c)) continue;

            cuBool_Matrix dmb = DM.get(b);
            cuBool_Matrix mc = M.get(c);
            if (!dmb || !mc) continue;

            CB_CHECK(cuBool_MxM(tmp.get_ensure(a), dmb, mc, CUBOOL_HINT_ACCUMULATE));
            tmp.invalidate(a);
        }

        for (auto& [a, b] : grammar.simple_rules()) {
            if (DM.is_empty(b)) continue;

            cuBool_Matrix dmb = DM.get(b);
            if (!dmb) continue;

            cuBool_Matrix ta = tmp.get_ensure(a);
            cuBool_Matrix merged;
            CB_CHECK(cuBool_Matrix_New(&merged, n, n));
            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ta, dmb, CUBOOL_HINT_NO));
            tmp.replace(a, merged);
        }

        DM.clear();
        uint64_t dm_total = 0;

        for (auto& nt : grammar.nonterminals()) {
            if (tmp.is_empty(nt)) continue;

            cuBool_Matrix t = tmp.get(nt);
            cuBool_Matrix ma = M.get(nt);
            if (!t || !ma) continue;

            cuBool_Matrix diff;
            CB_CHECK(cuBool_Matrix_New(&diff, n, n));
            CB_CHECK(cuBool_Matrix_EWiseMulInverted(diff, t, ma, CUBOOL_HINT_NO));

            cuBool_Index dnv = 0;
            CB_CHECK(cuBool_Matrix_Nvals(diff, &dnv));

            if (dnv > 0) {
                DM.replace(nt, diff);
                dm_total += dnv;
            } else {
                cuBool_Matrix_Free(diff);
            }
        }

        if (dm_total == 0) {
            break;
        }
    }

    auto t1 = std::chrono::high_resolution_clock::now();
    double elapsed = std::chrono::duration<double>(t1 - t0).count();

    CflrResult result;
    result.start_nvals  = M.nvals_of(grammar.start_symbol());
    result.total_nvals  = M.total_nvals();
    result.iterations   = iter;
    result.elapsed_secs = elapsed;

    return result;
}
