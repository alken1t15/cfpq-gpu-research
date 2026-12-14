#pragma once

#include "common.hpp"
#include "grammar.hpp"
#include "graph.hpp"
#include "matrix_store.hpp"

#include <algorithm>
#include <map>
#include <memory>
#include <string_view>
#include <type_traits>
#include <unordered_map>
#include <unordered_set>

namespace compact_products {
using Rule = std::tuple<std::string, std::string, std::string>;
using Index = cuBool_Index;
using Handle = std::unique_ptr<std::remove_pointer_t<cuBool_Matrix>, decltype(&cuBool_Matrix_Free)>;

inline Handle matrix(Index rows, Index cols) {
    cuBool_Matrix m = nullptr;
    CB_CHECK(cuBool_Matrix_New(&m, rows, cols));
    return Handle(m, &cuBool_Matrix_Free);
}

// A private X in X -> L D, Y -> X R (or X -> D R, Y -> L X)
// only contributes L * delta(D) * R to Y in the *following* round.
// Compile each pair of edges (a,u) and (v,b) from that same rule into
// a query (u,v) and its destination (a,b). Never mix different indices.
struct Group {
    std::string source, target;
    bool publish_first;
    Handle rows{nullptr, &cuBool_Matrix_Free}, cols{nullptr, &cuBool_Matrix_Free};
    std::vector<Index> out_rows, out_cols, flags;
    std::vector<Index> ready_rows, ready_cols;

    void publish(MatrixStore& tmp, Index n) {
        if (ready_rows.empty()) return;
        auto batch = matrix(n, n);
        // Distinct witnesses can reach the same endpoint pair.
        CB_CHECK(cuBool_Matrix_Build(batch.get(), ready_rows.data(), ready_cols.data(),
                                     static_cast<Index>(ready_rows.size()), CUBOOL_HINT_NO));
        if (tmp.is_empty(target)) {
            tmp.replace(target, batch.release());
        } else {
            auto sum = matrix(n, n);
            CB_CHECK(cuBool_Matrix_EWiseAdd(sum.get(), tmp.get(target), batch.get(), CUBOOL_HINT_NO));
            tmp.replace(target, sum.release());
        }
        ready_rows.clear();
        ready_cols.clear();
    }

    bool advance(MatrixStore& delta) {
        if (delta.is_empty(source)) return false;
        CB_CHECK(cuBool_Matrix_ProbeRectangles(delta.get(source), rows.get(), cols.get(),
                                               flags.data(), static_cast<Index>(flags.size())));
        for (size_t i = 0; i < flags.size(); ++i) {
            if (!flags[i]) continue;
            ready_rows.push_back(out_rows[i]);
            ready_cols.push_back(out_cols[i]);
        }
        return !ready_rows.empty();
    }
};

struct Plan {
    bool active = false;
    std::vector<Rule> ordinary;
    std::vector<Group> groups;
};

inline Plan plan(const CnfGrammar& grammar, const LabeledGraph& graph, const std::vector<Rule>& rules,
                 const std::vector<std::pair<std::string, std::string>>& chains) {
    constexpr size_t minimum = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
    if (rules.size() < 2 * minimum) return {};
    cuBool_DeviceCaps caps{};
    CB_CHECK(cuBool_GetDeviceCaps(&caps));
    if (!caps.cudaSupported || caps.managedMem || caps.globalMemoryKiBs <= 0) return {};

    using Symbol = std::string_view;
    const auto& labels = graph.edges_by_label();
    std::unordered_set<Symbol> defined, excluded{grammar.start_symbol()};
    for (const auto& a : grammar.epsilon_rules()) defined.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) defined.insert(a);
    for (const auto& [a, b] : chains) {
        defined.insert(a);
        excluded.insert(b);
    }
    std::unordered_map<Symbol, size_t> user;
    for (size_t i = 0; i < rules.size(); ++i) {
        const auto& [x, b, c] = rules[i];
        if (!defined.insert(x).second) excluded.insert(x);
        if (!user.emplace(b, i).second) excluded.insert(b);
        if (!user.emplace(c, i).second) excluded.insert(c);
    }

    using Edges = std::vector<LabeledGraph::Edge>;
    struct Job {
        size_t first, second, cost;
        const Edges *left, *right;
    };
    std::map<std::tuple<Symbol, Symbol, bool>, std::vector<Job>> groups;
    // Each flag uses four bytes of cuBool's 1 MiB probe workspace.
    constexpr size_t per_group = (1u << 20) / sizeof(Index);
    const auto n = graph.num_vertices();
    for (size_t i = 0; i < rules.size(); ++i) {
        const auto& [x, b, c] = rules[i];
        const auto use = user.find(x);
        if (use == user.end() || excluded.contains(x) || labels.contains(x)) continue;
        const auto& [y, u, v] = rules[use->second];
        const bool first = x == v;
        const auto& left = first ? u : b;
        const auto& right = first ? c : v;
        const auto& source = first ? b : c;
        if (defined.contains(left) || defined.contains(right) || !defined.contains(source) ||
            labels.contains(source) || source == x || labels.contains(y) || y == x) continue;
        // An undefined static operand absent from the graph is permanently empty.
        const auto l = labels.find(left), r = labels.find(right);
        const auto* a = l == labels.end() ? nullptr : &l->second;
        const auto* d = r == labels.end() ? nullptr : &r->second;
        size_t cost = 0;
        if (a && d && !d->empty()) {
            // Do not spend more selector space than two full CSR row arrays.
            if (a->size() > std::min<size_t>(per_group, n / 2) / d->size()) continue;
            cost = a->size() * d->size();
        }
        groups[{source, y, first}].push_back({i, use->second, cost, a, d});
    }

    Plan result;
    std::vector<bool> used(rules.size());
    // Two one-entry selector rows per candidate, with two extra final offsets
    // per group. Bound the total candidate count and each probe workspace.
    size_t remaining = std::min<size_t>(1u << 20, size_t(caps.globalMemoryKiBs) * 1024 / (64 * 4 * sizeof(Index)));
    for (auto& [key, jobs] : groups) {
        if (jobs.size() < minimum) continue;
        std::stable_sort(jobs.begin(), jobs.end(), [](const Job& x, const Job& y) { return x.cost < y.cost; });
        const auto& [source, target, first] = key;
        Group g;
        g.source = source;
        g.target = target;
        g.publish_first = first;
        std::vector<Index> ids, from, to;
        for (const auto& job : jobs) {
            if (used[job.first] || used[job.second]) continue;
            if (job.cost > std::min(per_group, remaining) - ids.size()) break;
            used[job.first] = used[job.second] = true;
            if (job.cost == 0) continue;
            for (const auto& a : *job.left) {
                for (const auto& b : *job.right) {
                    ids.push_back(static_cast<Index>(ids.size()));
                    from.push_back(a.dst);
                    to.push_back(b.src);
                    g.out_rows.push_back(a.src);
                    g.out_cols.push_back(b.dst);
                }
            }
        }
        if (ids.empty()) continue;
        const auto count = static_cast<Index>(ids.size());
        const auto build = [&](std::vector<Index>& columns) {
            auto m = matrix(count, n);
            CB_CHECK(cuBool_Matrix_Build(m.get(), ids.data(), columns.data(), count,
                        CUBOOL_HINT_VALUES_SORTED | CUBOOL_HINT_NO_DUPLICATES));
            return m;
        };
        g.rows = build(from);
        g.cols = build(to);
        g.flags.resize(count);
        // Check the backend before dropping any rules. Some CUDA builds
        // (e.g. per-thread default streams) do not provide this primitive.
        if (result.groups.empty()) {
            auto empty = matrix(n, n);
            const auto status = cuBool_Matrix_ProbeRectangles(empty.get(), g.rows.get(), g.cols.get(),
                                                              g.flags.data(), count);
            if (status == CUBOOL_STATUS_NOT_IMPLEMENTED) return {};
            CB_CHECK(status);
        }
        remaining -= count;
        result.groups.push_back(std::move(g));
    }
    if (std::find(used.begin(), used.end(), true) != used.end()) {
        result.active = true;
        for (size_t i = 0; i < rules.size(); ++i)
            if (!used[i]) result.ordinary.push_back(rules[i]);
    }
    return result;
}
} // namespace compact_products
