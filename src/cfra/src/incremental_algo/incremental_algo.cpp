#include "incremental_algo.hpp"
#include "compact_products.hpp"
#include "product_options.hpp"
#include "shared_middle.hpp"
#include <cstdlib>
#include <iostream>
#include "matrix_store.hpp"

#include <cubool/cubool.h>
#include <algorithm>
#include <array>
#include <map>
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

using BinaryRule = std::tuple<std::string, std::string, std::string>;

// Factor A -> L_i C_i | L_i D_i, D_i -> C_i A, when each D_i is private.
// F = union_i L_i C_i gives exactly F | F A by distributivity. Reuse one
// retired symbol as F so MatrixStore and the delta loops need no new entries.
std::vector<BinaryRule> factor_recursive_products(
        const CnfGrammar& grammar, const LabeledGraph& graph, const std::vector<BinaryRule>& rules,
        std::vector<std::pair<std::string, std::string>>& chains) {
    using Symbol = std::string_view;
    std::unordered_set<Symbol> blocked{grammar.start_symbol()};
    for (const auto& a : grammar.epsilon_rules()) blocked.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) blocked.insert(a);
    for (const auto& [a, b] : chains) {
        blocked.insert(a);
        blocked.insert(b);
    }

    std::unordered_map<Symbol, const BinaryRule*> definitions;
    std::unordered_set<Symbol> used;
    for (const auto& [a, b, c] : rules) {
        if (!used.insert(b).second) blocked.insert(b);
        if (!used.insert(c).second) blocked.insert(c);
    }
    for (const auto& rule : rules) {
        const auto& a = std::get<0>(rule);
        if (!definitions.try_emplace(a, &rule).second) blocked.insert(a);
    }

    using Key = std::tuple<Symbol, Symbol, Symbol>;
    std::map<Key, const BinaryRule*> direct;
    for (const auto& rule : rules) direct.try_emplace(rule, &rule);
    struct Match {
        const BinaryRule* direct;
        const BinaryRule* recursive;
        const BinaryRule* intermediate;
    };
    std::map<Symbol, std::vector<Match>> groups;
    for (const auto& rule : rules) {
        const auto& [a, left, d] = rule;
        const auto def = definitions.find(d);
        if (def == definitions.end() || blocked.contains(d) || graph.edges_by_label().contains(d)) continue;
        const auto& [symbol, middle, tail] = *def->second;
        if (tail != a) continue;
        const auto entry = direct.find(Key{a, left, middle});
        if (entry != direct.end())
            groups[a].push_back({entry->second, &rule, def->second});
    }

    std::unordered_set<const BinaryRule*> removed;
    std::unordered_map<const BinaryRule*, Symbol> redirect;
    std::vector<BinaryRule> result;
    for (const auto& [a, matches] : groups) {
        if (matches.size() < 2) continue;
        const auto& hub = std::get<0>(*matches.front().intermediate);
        for (const auto& m : matches) {
            removed.insert(m.recursive);
            removed.insert(m.intermediate);
            redirect.emplace(m.direct, hub);
        }
        chains.emplace_back(a, hub);
        result.emplace_back(a, hub, a);
    }
    if (removed.empty()) return {};
    for (const auto& rule : rules) {
        if (removed.contains(&rule)) continue;
        const auto it = redirect.find(&rule);
        if (it == redirect.end()) result.push_back(rule);
        else result.emplace_back(it->second, std::get<1>(rule), std::get<2>(rule));
    }
    return result;
}

// If two internal symbols have just the same binary definition, they
// start empty and receive the same contributions in both delta phases.
// Use one representative for their products, accumulated pairs and deltas.
std::vector<BinaryRule> share_definitions(const CnfGrammar& grammar,
                                          const LabeledGraph& graph,
                                          const std::vector<BinaryRule>& rules) {
    std::unordered_set<std::string_view> excluded{grammar.start_symbol()};
    for (const auto& a : grammar.epsilon_rules()) excluded.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) excluded.insert(a);
    for (const auto& [a, b] : grammar.simple_rules()) {
        excluded.insert(a);
        excluded.insert(b); // Only binary consumers are rewritten below.
    }
    std::unordered_set<std::string_view> defined;
    for (const auto& [a, b, c] : rules)
        if (!defined.insert(a).second) excluded.insert(a);

    using Operands = std::pair<std::string_view, std::string_view>;
    std::map<Operands, std::string_view> first;
    std::unordered_map<std::string_view, std::string_view> aliases;
    for (const auto& [a, b, c] : rules) {
        if (excluded.contains(a) || graph.edges_by_label().contains(a)) continue;
        const auto [it, inserted] = first.try_emplace(Operands{b, c}, a);
        if (!inserted) aliases.emplace(a, it->second);
    }
    if (aliases.empty()) return {};

    std::vector<BinaryRule> shared;
    shared.reserve(rules.size() - aliases.size());
    const auto canonical = [&](std::string_view name) {
        const auto it = aliases.find(name);
        return it == aliases.end() ? name : it->second;
    };
    for (const auto& [a, b, c] : rules)
        if (!aliases.contains(a)) shared.emplace_back(a, canonical(b), canonical(c));
    return shared;
}

// For X -> L S with a fixed partial function L, row i of L * delta(S)
// copies at most one row of delta(S). Different rounds thus give disjoint
// pairs for X. If X only feeds Y -> X R with fixed R, no round needs old X.
std::unordered_set<std::string_view> delta_only_symbols(
        const CnfGrammar& grammar, const LabeledGraph& graph, const std::vector<BinaryRule>& rules) {
    const auto& derived = grammar.nonterminals();
    const auto& labels = graph.edges_by_label();
    std::unordered_set<std::string_view> excluded{grammar.start_symbol()};
    for (const auto& a : grammar.epsilon_rules()) excluded.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) excluded.insert(a);
    for (const auto& [a, b] : grammar.simple_rules()) {
        excluded.insert(a);
        excluded.insert(b);
    }

    std::unordered_set<std::string_view> defined;
    for (const auto& [a, b, c] : rules) {
        if (!defined.insert(a).second) excluded.insert(a);
        excluded.insert(c);
        if (derived.contains(c)) excluded.insert(b);
    }

    std::unordered_set<std::string_view> result;
    std::unordered_map<std::string_view, bool> functional;
    for (const auto& [x, left, source] : rules) {
        if (excluded.contains(x) || labels.contains(x) || derived.contains(left) ||
            labels.contains(source) || !derived.contains(source)) continue;
        const auto edges = labels.find(left);
        if (edges == labels.end()) continue;
        auto [it, first] = functional.try_emplace(left, true);
        if (first) {
            std::unordered_map<VertexId, VertexId> targets;
            for (const auto& edge : edges->second) {
                const auto [pos, added] = targets.try_emplace(edge.src, edge.dst);
                if (!added && pos->second != edge.dst) {
                    it->second = false;
                    break;
                }
            }
        }
        if (it->second) result.insert(x);
    }
    return result;
}

bool uses_java_tail(const std::string& a, const std::string& b, const std::string& c) {
    return b == "Al" && (c.starts_with("st_PTh_i_") || c.starts_with("ld_r_FTh_i_")) && a == "Al_" + c;
}

std::vector<BinaryRule> reuse_java_prefixes(const CnfGrammar& grammar, const LabeledGraph& graph) {
    const auto& original = grammar.complex_rules();
    if (std::none_of(original.begin(), original.end(), [](const auto& rule) {
            return std::apply(uses_java_tail, rule);
        })) return {};

    std::unordered_map<std::string, const BinaryRule*> unique_definition;
    for (const auto& rule : original) {
        const auto [it, inserted] = unique_definition.try_emplace(std::get<0>(rule), &rule);
        if (!inserted) it->second = nullptr;
    }
    for (const auto& a : grammar.epsilon_rules()) unique_definition.erase(a);
    for (const auto& [a, b] : grammar.simple_rules()) unique_definition.erase(a);
    for (const auto& [a, b] : grammar.terminal_rules()) unique_definition.erase(a);
    const auto definition = [&](const std::string& symbol) -> const BinaryRule* {
        if (graph.edges_by_label().contains(symbol)) return nullptr;
        const auto it = unique_definition.find(symbol);
        return it == unique_definition.end() ? nullptr : it->second;
    };

    auto rules = original;
    std::unordered_set<std::string> unused_tails;
    for (auto& [a, b, c] : rules) {
        if (!uses_java_tail(a, b, c)) continue;
        const auto* tail_rule = definition(c);
        if (!tail_rule) continue;
        const auto& [tail, middle, right] = *tail_rule;
        const bool store = tail.starts_with("st_PTh_i_");
        const auto middle_family = store ? "store_i_" : "load_r_i_";
        const auto right_symbol = store ? "PTh" : "FTh";
        if (!middle.starts_with(middle_family) || right != right_symbol) continue;
        const auto prefix = "Al_" + middle;
        const auto* prefix_rule = definition(prefix);
        if (!prefix_rule || *prefix_rule != BinaryRule{prefix, b, middle}) continue;
        // Al * (middle * right) = (Al * middle) * right.
        unused_tails.insert(c);
        b = prefix;
        c = right;
    }
    if (unused_tails.empty()) return {};
    for (const auto& [a, b, c] : rules) {
        unused_tails.erase(b);
        unused_tails.erase(c);
    }
    for (const auto& [a, b] : grammar.simple_rules()) unused_tails.erase(b);
    unused_tails.erase(grammar.start_symbol());
    std::erase_if(rules, [&](const auto& rule) { return unused_tails.contains(std::get<0>(rule)); });
    return rules;
}

// A private X in X -> L D, Y -> X R (or X -> D R, Y -> L X) can
// contribute only through L D R. The static selectors for a rule contain
// the columns of L and rows of R. Their Cartesian product stays implicit.
struct WitnessGroup {
    using Handle = std::unique_ptr<std::remove_pointer_t<cuBool_Matrix>, decltype(&cuBool_Matrix_Free)>;
    std::string source;
    Handle rows{nullptr, &cuBool_Matrix_Free}, columns{nullptr, &cuBool_Matrix_Free};
    std::vector<size_t> rules;
    std::vector<cuBool_Index> flags;
};

std::vector<WitnessGroup> plan_witnesses(const CnfGrammar& grammar, const LabeledGraph& graph,
        const std::vector<BinaryRule>& rules, const std::vector<std::pair<std::string, std::string>>& chains,
        const std::vector<compact_products::Group>& compact) {
    using Symbol = std::string_view;
    constexpr size_t min_group = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
    if (rules.size() < min_group * 2) return {};
    const auto& labels = graph.edges_by_label();
    const auto& derived = grammar.nonterminals();
    std::unordered_set<Symbol> excluded{grammar.start_symbol()}, defined;
    // A compact group still consumes its source and defines its target.
    // Neither can be treated as private by this second planning pass.
    for (const auto& group : compact) {
        excluded.insert(group.source);
        excluded.insert(group.target);
    }
    for (const auto& a : grammar.epsilon_rules()) excluded.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) excluded.insert(a);
    for (const auto& [a, b] : chains) {
        excluded.insert(a);
        excluded.insert(b);
    }
    std::unordered_map<Symbol, const BinaryRule*> consumer;
    for (const auto& rule : rules) {
        const auto& [a, b, c] = rule;
        if (!defined.insert(a).second) excluded.insert(a);
        if (!consumer.try_emplace(b, &rule).second) excluded.insert(b);
        if (!consumer.try_emplace(c, &rule).second) excluded.insert(c);
    }

    using Edges = std::vector<LabeledGraph::Edge>;
    struct Query { size_t rule; const Edges* left; const Edges* right; };
    std::map<std::string, std::vector<Query>> groups;
    for (size_t i = 0; i < rules.size(); ++i) {
        const auto& [x, b, c] = rules[i];
        const auto it = consumer.find(x);
        if (excluded.contains(x) || it == consumer.end() || labels.contains(x)) continue;
        const auto& [y, u, v] = *it->second;
        const auto& left = x == u ? b : u;
        const auto& right = x == u ? v : c;
        const auto& source = x == u ? c : b;
        if (derived.contains(left) || derived.contains(right) || !derived.contains(source) ||
            labels.contains(source)) continue;
        const auto l = labels.find(left), r = labels.find(right);
        if (l == labels.end() || r == labels.end() || l->second.empty() || r->second.empty()) continue;
        groups[source].push_back({i, &l->second, &r->second});
    }

    // Limit preprocessing and probes even for large or skewed grammars.
    // Unselected rules continue to use the ordinary scheduler.
    size_t remaining = 1u << 20;
    constexpr size_t max_rectangle = 128u * 1024;
    std::vector<WitnessGroup> result;
    for (const auto& [source, queries] : groups) {
        if (queries.size() < min_group || remaining < min_group) continue;
        WitnessGroup group;
        group.source = source;
        std::vector<cuBool_Index> starts, ends, lrow, lcol, rrow, rcol;
        const auto gather = [](const Edges& edges, auto field, auto& indices) {
            indices.clear();
            for (const auto& edge : edges) indices.push_back(edge.*field);
            std::sort(indices.begin(), indices.end());
            indices.erase(std::unique(indices.begin(), indices.end()), indices.end());
        };
        size_t cost = 0;
        for (const auto& q : queries) {
            if (q.left->size() > max_rectangle || q.right->size() > max_rectangle) continue;
            gather(*q.left, &LabeledGraph::Edge::dst, starts);
            gather(*q.right, &LabeledGraph::Edge::src, ends);
            if (starts.size() > std::min(max_rectangle, remaining - cost) / ends.size()) continue;
            cost += starts.size() * ends.size();
            const auto id = static_cast<cuBool_Index>(group.rules.size());
            group.rules.push_back(q.rule);
            lrow.insert(lrow.end(), starts.size(), id);
            lcol.insert(lcol.end(), starts.begin(), starts.end());
            rrow.insert(rrow.end(), ends.size(), id);
            rcol.insert(rcol.end(), ends.begin(), ends.end());
        }
        if (group.rules.size() < min_group) continue;
        const auto count = static_cast<cuBool_Index>(group.rules.size());
        const auto build = [&](auto& handle, auto& row, auto& col) {
            cuBool_Matrix matrix = nullptr;
            CB_CHECK(cuBool_Matrix_New(&matrix, count, graph.num_vertices()));
            handle.reset(matrix);
            CB_CHECK(cuBool_Matrix_Build(matrix, row.data(), col.data(),
                     static_cast<cuBool_Index>(row.size()), CUBOOL_HINT_VALUES_SORTED | CUBOOL_HINT_NO_DUPLICATES));
        };
        build(group.rows, lrow, lcol);
        build(group.columns, rrow, rcol);
        group.flags.resize(count);
        remaining -= cost;
        result.push_back(std::move(group));
    }
    return result;
}

struct EndpointProjection {
    std::unordered_set<std::string> symbols;
    std::vector<cuBool_Index> endpoints;
};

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
                                bool start_relation_only,
                                void (*synchronize)(),
                                IncrementalOptions options,
                                std::vector<uint64_t>* coordinates)
{
    using SolverClock = std::chrono::steady_clock;
    if (synchronize) synchronize();
    const auto t0 = SolverClock::now();
    cuBool_Index n = static_cast<cuBool_Index>(graph.num_vertices());

    MatrixStore M(n);
    MatrixStore DM(n);
    const auto rewritten = start_relation_only && options.prefix ? reuse_java_prefixes(grammar, graph) : std::vector<BinaryRule>{};
    const auto& planned = rewritten.empty() ? grammar.complex_rules() : rewritten;
    const auto shared = start_relation_only && options.share ? share_definitions(grammar, graph, planned) : std::vector<BinaryRule>{};
    const auto& distinct = shared.empty() ? planned : shared;
    auto chains = grammar.simple_rules();
    const auto factored = start_relation_only && options.factor ? factor_recursive_products(grammar, graph, distinct, chains)
                                              : std::vector<BinaryRule>{};
    const auto& before_middle = factored.empty() ? distinct : factored;
    size_t folded = 0;
    const auto middle = start_relation_only && options.middle
        ? shared_middle::plan(grammar, graph, before_middle, chains, folded) : std::vector<BinaryRule>{};
    const auto& full_rules = middle.empty() ? before_middle : middle;
    auto compact = start_relation_only && options.compact ? compact_products::plan(grammar, graph, full_rules, chains)
                                       : compact_products::Plan{};
    const auto& complex_rules = compact.active ? compact.ordinary : full_rules;
    const auto delta_only = start_relation_only && options.delta ? delta_only_symbols(grammar, graph, full_rules)
                                                : std::unordered_set<std::string_view>{};
    // Keep the measured distinct-output path when Java relation prefixes are reused.
    const bool reuse_delta_storage = options.reuse && rewritten.empty();
    // The solver plan determines which raw terminal matrices to build.
    // Charge planning to the solver, while keeping input upload outside its timer.
    SolverClock::duration planning_time{};
    if (synchronize) planning_time = SolverClock::now() - t0;

    std::unordered_set<std::string_view> matrix_labels;
    if (start_relation_only) {
        matrix_labels.insert(grammar.start_symbol());
        matrix_labels.insert(grammar.nonterminals().begin(), grammar.nonterminals().end());
        for (const auto& [a, b, c] : complex_rules) {
            matrix_labels.insert(b);
            matrix_labels.insert(c);
        }
    }
    if (options.middle && std::getenv("CFRA_OPTION_STATS")) {
        size_t inputs = 0, probes = 0;
        for (const auto& [label, edges] : graph.edges_by_label())
            inputs += !edges.empty() && (!start_relation_only || matrix_labels.contains(label));
        for (const auto& group : compact.groups) probes += group.flags.size();
        std::cerr << "SharedMiddle: " << folded << " " << inputs << " " << probes << "\n";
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

    SolverClock::time_point solver_start;
    if (synchronize) {
        synchronize();
        solver_start = SolverClock::now();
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

    const auto projection = start_relation_only && options.project ? name_endpoint_projection(grammar, graph) : EndpointProjection{};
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

    // A raw label outside the nonterminal set is immutable. Its first delta
    // equals M exactly. Keep M as the only owner and redirect reads in round 1.
    // Symbols which can be written by a rule still need independent storage.
    std::unordered_set<std::string_view> initial_labels;
    const auto seed_label = [&](const std::string& symbol) {
        if (!graph.edges_by_label().count(symbol) || !DM.is_empty(symbol)) return;
        if (options.borrow && !grammar.nonterminals().contains(symbol)) {
            initial_labels.insert(symbol);
            return;
        }
        cuBool_Matrix dup;
        CB_CHECK(cuBool_Matrix_Duplicate(M.get(symbol), &dup));
        DM.replace(symbol, dup);
    };
    for (const auto& rule : complex_rules) seed_label(std::get<1>(rule));
    for (const auto& rule : complex_rules) seed_label(std::get<2>(rule));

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
    for (const auto& [a, b, c] : complex_rules) {
        if (!options.support) break;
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
        for (const auto& [a, b, c] : complex_rules) erase_mutable(a);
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
    std::unique_ptr<std::remove_pointer_t<cuBool_Vector>, decltype(&cuBool_Vector_Free)>
        name_push_row_vector(nullptr, &cuBool_Vector_Free);
    if (has_name_push_support) {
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

    struct Product {
        const std::string* symbol;
        cuBool_Matrix left;
    };
    struct SharedRight {
        cuBool_Matrix right;
        std::vector<Product> products;
    };
    std::unordered_map<cuBool_Matrix, size_t> by_right;
    std::vector<SharedRight> groups;
    product_options::Stats stats;
    product_options::Blocks blocks;
    // Keep requests within the shared 1 MiB device scratch budget.
    const bool fits_rows = n && size_t(n) * 9 + 2 <= (1u << 18);
    MatrixStore tail(n);
    // M and tail borrow a delta until every second-phase reader has finished.
    std::unordered_map<std::string, MatrixStore*> pending_moves;
    size_t transferred = 0;
    const auto materialize = [&](const std::string& nt) {
        if (!tail.get(nt)) return;
        auto sum = compact_products::matrix(n, n);
        CB_CHECK(cuBool_Matrix_EWiseAdd(sum.get(), M.get(nt), tail.get(nt),
                 options.disjoint ? CUBOOL_HINT_INPUTS_DISJOINT : CUBOOL_HINT_NO));
        M.replace(nt, sum.release());
        tail.replace(nt, nullptr);
    };
    const auto single_product = [&](MatrixStore& tmp, const std::string& symbol, cuBool_Matrix left,
                                      cuBool_Matrix right, cuBool_Index left_nnz) {
        if (options.format && fits_rows && left_nnz >= 64 && left_nnz <= 32u * n) {
            const auto right_nnz = product_options::count(right);
            if (right_nnz && right_nnz <= left_nnz / 4) {
                // ELL is only a speculative output format. When a row is too
                // wide the original CSR inputs and accumulator are still valid.
                if (product_options::try_union(tmp, symbol, &left, &right, 1)) {
                    ++stats.ell_products;
                    return;
                }
                ++stats.fallbacks;
            }
        }
        if (!options.batch || left_nnz > 2048 || left_nnz > n / 128 || n > (1u << 18) - 9) {
            CB_CHECK(cuBool_MxM(tmp.get_ensure(symbol), left, right, CUBOOL_HINT_ACCUMULATE));
            tmp.invalidate(symbol);
            return;
        }
        const auto [it, inserted] = by_right.try_emplace(right, groups.size());
        if (inserted)
            groups.push_back({right, {}});
        groups[it->second].products.push_back({&symbol, left});
    };
    const auto schedule_product = [&](MatrixStore& tmp, const std::string& symbol, cuBool_Matrix left,
                                      cuBool_Matrix right, cuBool_Index left_nnz) {
        if (options.block && n <= (1u << 19) && blocks.queue(n, symbol, {left, right, left_nnz, product_options::count(right)}))
            return;
        single_product(tmp, symbol, left, right, left_nnz);
    };
    const auto finish_phase = [&](MatrixStore& tmp) {
        if (options.block) blocks.finish(tmp, stats, single_product);
        // The operands belong to M and DM. All writes are unions into tmp.
        // Finish reading this version of M before merging or releasing a delta.
        constexpr size_t limit = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
        std::array<cuBool_Matrix, limit> results, left, right;
        size_t used = 0;
        const auto flush = [&](bool shared) {
            if (used == 1) {
                CB_CHECK(cuBool_MxM(results[0], left[0], right[0], CUBOOL_HINT_ACCUMULATE));
            } else if (shared) {
                CB_CHECK(cuBool_MxM_AccumulateSharedRight(results.data(), left.data(), right[0],
                                                         static_cast<cuBool_Index>(used)));
            } else {
                CB_CHECK(cuBool_MxM_AccumulateBatch(results.data(), left.data(), right.data(),
                                                   static_cast<cuBool_Index>(used)));
            }
            used = 0;
        };
        const auto append = [&](const Product& product, cuBool_Matrix rhs) {
            results[used] = tmp.get_ensure(*product.symbol);
            tmp.invalidate(*product.symbol);
            left[used] = product.left;
            right[used++] = rhs;
        };
        // Keep shared-right batches intact. A singleton (including the last
        // element of a group of 16k+1) can share its readback with other tails.
        // Only unions into tmp change order. No input is updated in this phase.
        for (const auto& group : groups) {
            const auto count = group.products.size();
            const auto end = count - (count % limit == 1);
            for (size_t i = 0; i < end; ++i) {
                append(group.products[i], group.right);
                if (used == limit || i + 1 == end)
                    flush(true);
            }
        }
        for (const auto& group : groups) {
            if (group.products.size() % limit == 1) {
                append(group.products.back(), group.right);
                if (used == limit)
                    flush(false);
            }
        }
        if (used != 0)
            flush(false);
        groups.clear();
        by_right.clear();
        if (options.block) blocks.clear();
    };

    auto witnesses = start_relation_only && options.witness ? plan_witnesses(grammar, graph, complex_rules, chains, compact.groups)
                                         : std::vector<WitnessGroup>{};
    std::vector<unsigned char> skip(witnesses.empty() ? 0 : complex_rules.size());

    int iter = 0;
    const auto delta_source = [&](const std::string& symbol) -> MatrixStore& {
        return iter == 1 && initial_labels.contains(symbol) ? M : DM;
    };
    while (true) {
        iter++;

        MatrixStore tmp(n);
        // A probe refers only to the current DM. L and R have deltas only
        // in round one, when M(D) starts empty and can receive only DM(D).
        std::fill(skip.begin(), skip.end(), 0);
        for (auto& group : witnesses) {
            auto& source = delta_source(group.source);
            if (source.is_empty(group.source)) continue;
            const auto status = cuBool_Matrix_ProbeRectangles(source.get(group.source),
                    group.rows.get(), group.columns.get(), group.flags.data(),
                    static_cast<cuBool_Index>(group.flags.size()));
            if (status == CUBOOL_STATUS_NOT_IMPLEMENTED) continue;
            CB_CHECK(status);
            for (size_t j = 0; j < group.rules.size(); ++j)
                skip[group.rules[j]] = !group.flags[j];
        }

        bool rows_ready = false;
        bool fth_ready = false;
        bool name_push_ready = false;

        for (size_t i = 0; i < complex_rules.size(); ++i) {
            if (!skip.empty() && skip[i]) continue;
            const auto& [a, b, c] = complex_rules[i];
            auto& right_delta = delta_source(c);
            if (options.empty && (M.is_empty(b) || right_delta.is_empty(c))) continue;

            cuBool_Matrix mb = M.get(b);
            cuBool_Matrix dmc = right_delta.get(c);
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
                        mark_support(dmc, right_delta.nvals_of(c), probe_rows, active);
                        ready = true;
                    }
                    // A boolean product has no witnesses when the supports are disjoint.
                    if (std::none_of(support->second.begin(), support->second.end(),
                                     [&](cuBool_Index row) { return active[row]; }))
                        continue;
                }
            }

            schedule_product(tmp, a, mb, dmc, M.nvals_of(b));
            if (options.lazy && tail.get(b))
                schedule_product(tmp, a, tail.get(b), dmc, tail.nvals_of(b));
        }
        finish_phase(tmp);
        for (auto& group : compact.groups)
            if (group.publish_first) group.publish(tmp, n);

        for (auto& nt : grammar.nonterminals()) {
            if (options.empty && (DM.is_empty(nt))) continue;
            if (delta_only.contains(nt)) continue;

            cuBool_Matrix dm = DM.get(nt);
            cuBool_Matrix ma = M.get(nt);
            if (!dm || !ma) continue;

            // Empty + delta is delta. No duplicate CSR, even on the first round.
            if (options.lazy && M.is_empty(nt) && !DM.is_empty(nt)) {
                pending_moves.emplace(nt, &M);
                continue;
            }
            // Only later deltas are disjoint from all previously stored chunks.
            // Keep at most one small tail. Neither phase may mutate its operands.
            if (options.lazy && iter > 1 && !DM.is_empty(nt)) {
                if (DM.nvals_of(nt) + uint64_t(tail.nvals_of(nt)) <= M.nvals_of(nt) / 4) {
                    if (tail.get(nt)) {
                        auto sum = compact_products::matrix(n, n);
                        CB_CHECK(cuBool_Matrix_EWiseAdd(sum.get(), tail.get(nt), dm,
                                 options.disjoint ? CUBOOL_HINT_INPUTS_DISJOINT : CUBOOL_HINT_NO));
                        tail.replace(nt, sum.release());
                    } else {
                        pending_moves.emplace(nt, &tail);
                    }
                    ++stats.deferred;
                    continue;
                }
                materialize(nt);
                ma = M.get(nt);
            }

            cuBool_Matrix merged;
            CB_CHECK(cuBool_Matrix_New(&merged, n, n));
            // After the first iteration, DM was computed as tmp minus the current M.
            const auto hints = options.disjoint && iter > 1 ? CUBOOL_HINT_INPUTS_DISJOINT : CUBOOL_HINT_NO;
            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ma, dm, hints));
            M.replace(nt, merged);

        }

        bool columns_ready = false;
        bool return_columns_ready = false;
        for (size_t i = 0; i < complex_rules.size(); ++i) {
            if (!skip.empty() && skip[i]) continue;
            const auto& [a, b, c] = complex_rules[i];
            auto& left_delta = delta_source(b);
            if (options.empty && left_delta.is_empty(b)) continue;
            const auto move = options.lazy ? pending_moves.find(c) : pending_moves.end();
            const auto* borrowed = move == pending_moves.end() ? nullptr : move->second;
            const auto& base = borrowed == &M ? DM : M;
            if (options.empty && base.is_empty(c)) continue;

            cuBool_Matrix dmb = left_delta.get(b);
            cuBool_Matrix mc = base.get(c);
            if (!dmb || !mc) continue;

            const bool filter_return = has_return_support && is_indexed_return(a, b, c);
            if (filter_return ||
                (b == "Al" && ((a.starts_with("Al_store_i_") && c.starts_with("store_i_")) ||
                               (a.starts_with("Al_load_r_i_") && c.starts_with("load_r_i_"))))) {
                const auto support = right_operand_rows.find(c);
                if (support != right_operand_rows.end() && !support->second.empty()) {
                    auto& active = filter_return ? return_columns : active_columns;
                    auto& ready = filter_return ? return_columns_ready : columns_ready;
                    if (!ready) {
                        mark_support(dmb, left_delta.nvals_of(b), probe_cols, active);
                        ready = true;
                    }
                    if (std::none_of(support->second.begin(), support->second.end(),
                                     [&](cuBool_Index row) { return active[row]; }))
                        continue;
                }
            }

            schedule_product(tmp, a, dmb, mc, left_delta.nvals_of(b));
            if (options.lazy) {
                auto extra = borrowed == &tail ? DM.get(c) : tail.get(c);
                if (extra) schedule_product(tmp, a, dmb, extra, left_delta.nvals_of(b));
            }
        }
        finish_phase(tmp);
        for (auto& group : compact.groups)
            if (!group.publish_first) group.publish(tmp, n);

        // Both phases have read the current delta. Save only its contributions
        // through private intermediates for the matching phase one round later.
        bool pending = false;
        for (auto& group : compact.groups)
            pending |= group.advance(delta_source(group.source));

        for (const auto& [a, b] : chains) {
            auto& left_delta = delta_source(b);
            if (options.empty && left_delta.is_empty(b)) continue;

            cuBool_Matrix dmb = left_delta.get(b);
            if (!dmb) continue;

            cuBool_Matrix ta = tmp.get_ensure(a);
            cuBool_Matrix merged;
            CB_CHECK(cuBool_Matrix_New(&merged, n, n));
            CB_CHECK(cuBool_Matrix_EWiseAdd(merged, ta, dmb, CUBOOL_HINT_NO));
            tmp.replace(a, merged);
        }

        // This is the first point after products, witnesses and unary rules at
        // which transferring ownership cannot invalidate a live DM operand.
        transferred += pending_moves.size();
        for (const auto& [symbol, destination] : pending_moves)
            DM.move_to(*destination, symbol);
        pending_moves.clear();
        DM.clear();
        uint64_t dm_total = 0;

        for (auto& nt : grammar.nonterminals()) {
            if (options.empty && (tmp.is_empty(nt))) continue;
            if (delta_only.contains(nt)) {
                dm_total += tmp.nvals_of(nt);
                tmp.move_to(DM, nt);
                continue;
            }

            cuBool_Matrix t = tmp.get(nt);
            cuBool_Matrix ma = M.get(nt);
            if (!t || !ma) continue;

            std::unique_ptr<std::remove_pointer_t<cuBool_Matrix>, decltype(&cuBool_Matrix_Free)>
                separate_output(nullptr, &cuBool_Matrix_Free);
            cuBool_Matrix diff = t;
            if (!reuse_delta_storage) {
                CB_CHECK(cuBool_Matrix_New(&diff, n, n));
                separate_output.reset(diff);
            }

            // Count survivors against both chunks before scanning row offsets.
            if (options.lazy && tail.get(nt)) {
                CB_CHECK(cuBool_Matrix_DifferenceUnion(diff, t, ma, tail.get(nt)));
            } else {
                CB_CHECK(cuBool_Matrix_EWiseMulInverted(diff, t, ma, CUBOOL_HINT_NO));
            }
            cuBool_Index dnv = 0;
            CB_CHECK(cuBool_Matrix_Nvals(diff, &dnv));
            if (dnv == 0) continue;

            if (reuse_delta_storage) {
                tmp.move_to(DM, nt);
            } else {
                DM.replace(nt, diff);
                separate_output.release();
            }
            dm_total += dnv;
        }

        if (dm_total == 0 && !pending) {
            break;
        }
    }

    if (options.lazy)
        for (const auto& nt : grammar.nonterminals()) materialize(nt);

    double solver_elapsed = 0;
    if (synchronize) {
        synchronize();
        solver_elapsed = std::chrono::duration<double>(planning_time + (SolverClock::now() - solver_start)).count();
    }
    auto t1 = SolverClock::now();
    double elapsed = std::chrono::duration<double>(t1 - t0).count();

    if (std::getenv("CFRA_OPTION_STATS")) {
        if (options.borrow) std::cerr << "BorrowedLabels: " << initial_labels.size() << "\n";
        std::cerr << "OptionStats: " << stats.ell_products << " " << stats.deferred << " "
                  << stats.blocks << " " << stats.packed << "\n";
        std::cerr << "DeltaTransfers: " << transferred << "\n";
        std::cerr << "RowFallbacks: " << stats.fallbacks << "\n";
    }
    CflrResult result;
    result.start_nvals  = M.nvals_of(grammar.start_symbol());
    result.total_nvals  = M.total_nvals();
    result.iterations   = iter;
    result.solver_secs  = solver_elapsed;
    result.elapsed_secs = elapsed;
    if (coordinates) {
        cuBool_Index count = result.start_nvals;
        std::vector<cuBool_Index> rows(count), cols(count);
        if (count)
            CB_CHECK(cuBool_Matrix_ExtractPairs(M.get(grammar.start_symbol()), rows.data(), cols.data(), &count));
        if (count != result.start_nvals) throw std::runtime_error("Incomplete coordinate export");
        coordinates->resize(count);
        for (size_t i = 0; i < count; ++i)
            (*coordinates)[i] = (uint64_t(rows[i]) << 32) | cols[i];
    }

    return result;
}
