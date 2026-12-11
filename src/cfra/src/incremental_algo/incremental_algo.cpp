#include "incremental_algo.hpp"
#include "matrix_store.hpp"

#include <cubool/cubool.h>
#include <algorithm>
#include <memory>
#include <string_view>
#include <unordered_map>
#include <unordered_set>
#include <chrono>
#include <stdexcept>
#include <type_traits>

namespace {

bool is_name_push(const std::string& a, const std::string& b, const std::string& c) {
    return c == "S" && ((a.starts_with("S#psh_i_") && b.starts_with("psh_i_")) ||
                        (a.starts_with("S#vpsh_i_") && b.starts_with("vpsh_i_")));
}

struct EndpointProjection {
    std::unordered_set<std::string> symbols;
    std::vector<cuBool_Index> endpoints;
};

struct NamePopSupport {
    std::unordered_set<std::string_view> left_operands;
    std::unordered_map<std::string_view, std::vector<cuBool_Index>> right_rows;
};

NamePopSupport name_pop_support(const CnfGrammar& grammar, const LabeledGraph& graph) {
    const auto& rules = grammar.complex_rules();
    if (std::none_of(rules.begin(), rules.end(), [](const auto& rule) {
            const auto& [a, b, c] = rule;
            return is_name_push(a, b, c);
        })) return {};

    std::unordered_map<std::string_view, size_t> definitions;
    for (const auto& a : grammar.epsilon_rules()) ++definitions[a];
    for (const auto& [a, b] : grammar.terminal_rules()) ++definitions[a];
    for (const auto& [a, b] : grammar.simple_rules()) ++definitions[a];
    for (const auto& [a, b, c] : rules) ++definitions[a];

    NamePopSupport support;
    for (const auto& [a, b, c] : rules) {
        if (is_name_push(a, b, c) && definitions.at(a) == 1 && !definitions.contains(b) &&
            !graph.edges_by_label().contains(a)) {
            support.left_operands.insert(a);
        }
    }

    for (const auto& [a, b, c] : rules) {
        if (!support.left_operands.contains(b) || definitions.contains(c) ||
            !(c.starts_with("pp_i_") || c.starts_with("vpp_i_")) || support.right_rows.contains(c))
            continue;
        const auto edges = graph.edges_by_label().find(c);
        if (edges == graph.edges_by_label().end() || edges->second.empty()) continue;
        auto& rows = support.right_rows[c];
        rows.reserve(edges->second.size());
        for (const auto& edge : edges->second) rows.push_back(edge.src);
        std::sort(rows.begin(), rows.end());
        rows.erase(std::unique(rows.begin(), rows.end()), rows.end());
    }
    return support;
}

EndpointProjection name_endpoint_projection(const CnfGrammar& grammar, const LabeledGraph& graph) {
    EndpointProjection projection;
    auto& symbols = projection.symbols;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (is_name_push(a, b, c)) symbols.insert(a);
    }
    if (symbols.empty()) return {};
    symbols.insert("S");
    if (symbols.contains(grammar.start_symbol())) return {};
    for (const auto& symbol : symbols) {
        if (graph.edges_by_label().contains(symbol)) return {};
    }

    std::unordered_set<std::string> derived;
    for (const auto& a : grammar.epsilon_rules()) derived.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) {
        if (symbols.contains(a)) return {};
        derived.insert(a);
    }
    for (const auto& [a, b] : grammar.simple_rules()) {
        if (symbols.contains(a) || symbols.contains(b)) return {};
        derived.insert(a);
    }
    for (const auto& [a, b, c] : grammar.complex_rules()) derived.insert(a);

    std::unordered_set<std::string> consumers;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (symbols.contains(a)) {
            // A restricted endpoint must come from the right operand.
            if (symbols.contains(b) || !symbols.contains(c)) return {};
        } else if (symbols.contains(c)) {
            return {};
        } else if (symbols.contains(b)) {
            // The right operand must stay fixed so its active rows are known at import.
            if (derived.contains(c)) return {};
            consumers.insert(c);
        }
    }

    auto& endpoints = projection.endpoints;
    for (const auto& label : consumers) {
        const auto edges = graph.edges_by_label().find(label);
        if (edges == graph.edges_by_label().end()) continue;
        for (const auto& edge : edges->second) endpoints.push_back(edge.src);
    }
    std::sort(endpoints.begin(), endpoints.end());
    endpoints.erase(std::unique(endpoints.begin(), endpoints.end()), endpoints.end());
    if (endpoints.size() == graph.num_vertices()) return {};
    return projection;
}

} // namespace

CflrResult run_cflr_incremental(const CnfGrammar& grammar,
                                const LabeledGraph& graph,
                                bool start_relation_only)
{
    auto t0 = std::chrono::high_resolution_clock::now();
    cuBool_Index n = static_cast<cuBool_Index>(graph.num_vertices());

    MatrixStore M(n);
    MatrixStore DM(n);

    std::unordered_set<std::string_view> matrix_labels;
    if (start_relation_only) {
        matrix_labels.insert(grammar.start_symbol());
        matrix_labels.insert(grammar.nonterminals().begin(), grammar.nonterminals().end());
        for (const auto& [a, b, c] : grammar.complex_rules()) {
            matrix_labels.insert(b);
            matrix_labels.insert(c);
        }
    }
    for (auto& [label, edges] : graph.edges_by_label()) {
        // Terminal productions read their labelled edges directly from the graph below.
        if (edges.empty() || (start_relation_only && !matrix_labels.contains(label))) continue;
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

    const auto projection = start_relation_only ? name_endpoint_projection(grammar, graph) : EndpointProjection{};
    for (auto& nt : grammar.epsilon_rules()) {
        cuBool_Matrix m = DM.get_ensure(nt);
        if (projection.symbols.contains(nt)) {
            for (const auto i : projection.endpoints)
                CB_CHECK(cuBool_Matrix_SetElement(m, i, i));
        } else {
            for (cuBool_Index i = 0; i < n; i++)
                CB_CHECK(cuBool_Matrix_SetElement(m, i, i));
        }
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

    // Keep input-label supports only when no rule can add pairs to the label.
    std::unordered_map<std::string, std::vector<cuBool_Index>> left_operand_columns;
    std::unordered_map<std::string, std::vector<cuBool_Index>> right_operand_rows;
    const auto is_indexed_return = [](const std::string& a, const std::string& b, const std::string& c) {
        return b == "A" && a.starts_with("AR_i_") && c.starts_with("ret_i_");
    };
    bool has_fth_filter = false;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (is_name_push(a, b, c))
            left_operand_columns.try_emplace(b);
        if (a.starts_with("st_PTh_i_") && b.starts_with("store_i_") && c == "PTh")
            left_operand_columns.try_emplace(b);
        if (a.starts_with("ld_r_FTh_i_") && b.starts_with("load_r_i_") && c == "FTh") {
            left_operand_columns.try_emplace(b);
            has_fth_filter = true;
        }
        if (is_indexed_return(a, b, c) ||
            (b == "Al" && ((a.starts_with("Al_store_i_") && c.starts_with("store_i_")) ||
                           (a.starts_with("Al_load_r_i_") && c.starts_with("load_r_i_")))))
            right_operand_rows.try_emplace(c);
    }
    if (!left_operand_columns.empty() || !right_operand_rows.empty()) {
        const auto erase_mutable = [&](const std::string& symbol) {
            left_operand_columns.erase(symbol);
            right_operand_rows.erase(symbol);
        };
        for (const auto& a : grammar.epsilon_rules()) erase_mutable(a);
        for (const auto& [a, b] : grammar.terminal_rules()) erase_mutable(a);
        for (const auto& [a, b] : grammar.simple_rules()) erase_mutable(a);
        for (const auto& [a, b, c] : grammar.complex_rules()) erase_mutable(a);
        const auto fill_support = [&](auto& supports, auto endpoint) {
            for (auto& [label, indices] : supports) {
                const auto edges = graph.edges_by_label().find(label);
                if (edges == graph.edges_by_label().end()) continue;
                indices.reserve(edges->second.size());
                for (const auto& edge : edges->second) indices.push_back(endpoint(edge));
                std::sort(indices.begin(), indices.end());
                indices.erase(std::unique(indices.begin(), indices.end()), indices.end());
            }
        };
        fill_support(left_operand_columns, [](const auto& edge) { return edge.dst; });
        fill_support(right_operand_rows, [](const auto& edge) { return edge.src; });
    }
    const bool has_name_push_support = std::any_of(left_operand_columns.begin(), left_operand_columns.end(),
        [](const auto& entry) {
            return (entry.first.starts_with("psh_i_") || entry.first.starts_with("vpsh_i_")) &&
                   !entry.second.empty();
        });
    std::vector<unsigned char> name_push_rows(has_name_push_support ? n : 0);
    const auto pop_support = name_pop_support(grammar, graph);
    std::vector<unsigned char> previous_s_columns(pop_support.right_rows.empty() ? 0 : n);
    const auto s_delta = std::string("S");
    std::unique_ptr<std::remove_pointer_t<cuBool_Vector>, decltype(&cuBool_Vector_Free)>
        name_push_row_vector(nullptr, &cuBool_Vector_Free);
    if (has_name_push_support || !previous_s_columns.empty()) {
        cuBool_Vector vector = nullptr;
        CB_CHECK(cuBool_Vector_New(&vector, n));
        name_push_row_vector.reset(vector);
    }
    std::vector<unsigned char> active_rows(left_operand_columns.empty() ? 0 : n);
    std::vector<unsigned char> fth_rows(has_fth_filter && !left_operand_columns.empty() ? n : 0);
    const bool has_alias_support = std::any_of(right_operand_rows.begin(), right_operand_rows.end(),
        [](const auto& entry) { return !entry.first.starts_with("ret_i_") && !entry.second.empty(); });
    std::vector<unsigned char> active_columns(has_alias_support ? n : 0);
    const bool has_return_support = std::any_of(right_operand_rows.begin(), right_operand_rows.end(),
        [](const auto& entry) { return entry.first.starts_with("ret_i_") && !entry.second.empty(); });
    std::vector<unsigned char> return_columns(has_return_support ? n : 0);
    std::vector<cuBool_Index> probe_rows, probe_cols;
    const auto mark_support = [&](cuBool_Matrix matrix, cuBool_Index count,
                                  const std::vector<cuBool_Index>& indices,
                                  std::vector<unsigned char>& active) {
        std::fill(active.begin(), active.end(), 0);
        probe_rows.resize(count);
        probe_cols.resize(count);
        CB_CHECK(cuBool_Matrix_ExtractPairs(matrix, probe_rows.data(), probe_cols.data(), &count));
        for (cuBool_Index i = 0; i < count; ++i) active[indices[i]] = 1;
    };

    int iter = 0;
    while (true) {
        iter++;

        MatrixStore tmp(n);
        bool rows_ready = false;
        bool fth_ready = false;
        bool name_push_ready = false;
        const bool merge_creates_s = has_name_push_support && M.is_empty("S");

        for (auto& [a, b, c] : grammar.complex_rules()) {
            if (M.is_empty(b) || DM.is_empty(c)) continue;

            cuBool_Matrix mb = M.get(b);
            cuBool_Matrix dmc = DM.get(c);
            if (!mb || !dmc) continue;

            const bool filter_fth = c == "FTh" && a.starts_with("ld_r_FTh_i_") &&
                                    b.starts_with("load_r_i_");
            if (has_name_push_support && is_name_push(a, b, c)) {
                const auto support = left_operand_columns.find(b);
                if (support != left_operand_columns.end() && !support->second.empty()) {
                    if (!name_push_ready) {
                        const auto vector = name_push_row_vector.get();
                        CB_CHECK(cuBool_Matrix_Reduce(vector, dmc, CUBOOL_HINT_NO));
                        cuBool_Index count = 0;
                        CB_CHECK(cuBool_Vector_Nvals(vector, &count));
                        probe_rows.resize(count);
                        CB_CHECK(cuBool_Vector_ExtractValues(vector, probe_rows.data(), &count));
                        std::fill(name_push_rows.begin(), name_push_rows.end(), 0);
                        for (const auto row : probe_rows) name_push_rows[row] = 1;
                        name_push_ready = true;
                    }
                    if (std::none_of(support->second.begin(), support->second.end(),
                                     [&](cuBool_Index row) { return name_push_rows[row]; }))
                        continue;
                }
            }
            if (filter_fth || (c == "PTh" && a.starts_with("st_PTh_i_") && b.starts_with("store_i_"))) {
                const auto support = left_operand_columns.find(b);
                if (support != left_operand_columns.end() && !support->second.empty()) {
                    auto& active = filter_fth ? fth_rows : active_rows;
                    auto& ready = filter_fth ? fth_ready : rows_ready;
                    if (!ready) {
                        mark_support(dmc, DM.nvals_of(c), probe_rows, active);
                        ready = true;
                    }
                    // A boolean product has no witnesses when the supports are disjoint.
                    if (std::none_of(support->second.begin(), support->second.end(),
                                     [&](cuBool_Index row) { return active[row]; }))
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
            // After the first iteration, DM was computed as tmp minus the current M.
            const auto hints = iter > 1 ? CUBOOL_HINT_INPUTS_DISJOINT : CUBOOL_HINT_NO;
            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ma, dm, hints));
            M.replace(nt, merged);

            cuBool_Index new_nv = M.nvals_of(nt);
        }

        bool columns_ready = false;
        bool return_columns_ready = false;
        for (auto& [a, b, c] : grammar.complex_rules()) {
            if (DM.is_empty(b) || M.is_empty(c)) continue;

            cuBool_Matrix dmb = DM.get(b);
            cuBool_Matrix mc = M.get(c);
            if (!dmb || !mc) continue;

            const bool filter_return = has_return_support && is_indexed_return(a, b, c);
            if (iter > 2 && !previous_s_columns.empty() && pop_support.left_operands.contains(b)) {
                const auto support = pop_support.right_rows.find(c);
                // This delta was produced by immutable push edges times the preceding delta of S.
                // Removing known pairs cannot introduce columns outside that delta's support.
                if (support != pop_support.right_rows.end() &&
                    std::none_of(support->second.begin(), support->second.end(),
                                 [&](cuBool_Index row) { return previous_s_columns[row]; }))
                    continue;
            }
            if (merge_creates_s && name_push_ready && is_name_push(a, b, c)) {
                const auto support = left_operand_columns.find(b);
                // Before the merge S was empty. Its complete row support now equals that of the delta.
                // The columns of the left delta are a subset of the immutable input label's columns.
                if (support != left_operand_columns.end() && !support->second.empty() &&
                    std::none_of(support->second.begin(), support->second.end(),
                                 [&](cuBool_Index row) { return name_push_rows[row]; }))
                    continue;
            }
            if (filter_return ||
                (b == "Al" && ((a.starts_with("Al_store_i_") && c.starts_with("store_i_")) ||
                               (a.starts_with("Al_load_r_i_") && c.starts_with("load_r_i_"))))) {
                const auto support = right_operand_rows.find(c);
                if (support != right_operand_rows.end() && !support->second.empty()) {
                    auto& active = filter_return ? return_columns : active_columns;
                    auto& ready = filter_return ? return_columns_ready : columns_ready;
                    if (!ready) {
                        mark_support(dmb, DM.nvals_of(b), probe_cols, active);
                        ready = true;
                    }
                    if (std::none_of(support->second.begin(), support->second.end(),
                                     [&](cuBool_Index row) { return active[row]; }))
                        continue;
                }
            }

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

        if (iter >= 2 && !previous_s_columns.empty()) {
            std::fill(previous_s_columns.begin(), previous_s_columns.end(), 0);
            if (!DM.is_empty(s_delta)) {
                const auto vector = name_push_row_vector.get();
                CB_CHECK(cuBool_Matrix_Reduce(vector, DM.get(s_delta), CUBOOL_HINT_TRANSPOSE));
                cuBool_Index count = 0;
                CB_CHECK(cuBool_Vector_Nvals(vector, &count));
                probe_cols.resize(count);
                CB_CHECK(cuBool_Vector_ExtractValues(vector, probe_cols.data(), &count));
                for (cuBool_Index i = 0; i < count; ++i) previous_s_columns[probe_cols[i]] = 1;
            }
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
