#pragma once

#include "compact_products.hpp"

// Reassociate a family of private products before the existing selector planner.
// X_i = (L_i P) (Q R_i), P <- X_i P or Q <- Q X_i. Keep the two
// directions separate, but share D = P Q across both. This is valid for
// the start relation only: names of internal matrices are repurposed.
namespace shared_middle {
using compact_products::Rule;

inline std::vector<Rule> plan(const CnfGrammar& grammar, const LabeledGraph& graph,
                              const std::vector<Rule>& rules,
                              const std::vector<std::pair<std::string, std::string>>& chains,
                              size_t& folded) {
    constexpr size_t minimum = CUBOOL_MXM_SHARED_RIGHT_LIMIT;
    if (rules.size() < 4 * minimum) return {};
    using Name = std::string_view;
    const auto& labels = graph.edges_by_label();
    std::unordered_set<Name> fixed{grammar.start_symbol()}, defined;
    for (const auto& a : grammar.epsilon_rules()) defined.insert(a);
    for (const auto& [a, b] : grammar.terminal_rules()) defined.insert(a);
    for (const auto& [a, b] : chains) {
        defined.insert(a);
        fixed.insert(b);
    }
    std::unordered_map<Name, const Rule*> definition;
    std::unordered_set<Name> uses;
    for (const auto& r : rules) {
        const auto& [a, b, c] = r;
        if (!defined.insert(a).second) fixed.insert(a);
        if (!uses.insert(b).second) fixed.insert(b);
        if (!uses.insert(c).second) fixed.insert(c);
        definition.emplace(a, &r);
    }
    const auto private_rule = [&](const std::string& name) -> const Rule* {
        if (fixed.contains(name) || labels.contains(name)) return nullptr;
        const auto pos = definition.find(name);
        return pos == definition.end() ? nullptr : pos->second;
    };

    struct Match { const Rule *parent, *product, *left, *right; };
    using Key = std::tuple<Name, Name, bool>;
    std::map<Key, std::vector<Match>> families;
    for (const auto& r : rules) {
        const auto& [target, b, c] = r;
        if ((target == b) == (target == c)) continue;
        const bool prefix = target == c;
        const Rule* product = private_rule(prefix ? b : c);
        if (!product) continue;
        const Rule* left = private_rule(std::get<1>(*product));
        const Rule* right = private_rule(std::get<2>(*product));
        if (!left || !right) continue;
        const auto& [u, l, p] = *left;
        const auto& [v, q, h] = *right;
        // P and Q must survive every replacement. Require that neither can
        // itself be a private node and that both outside operands are static.
        if (p == q || (prefix ? p : q) != target || !defined.contains(p) || !defined.contains(q)
            || private_rule(p) || private_rule(q) || labels.contains(p) || labels.contains(q)
            || defined.contains(l) || defined.contains(h)) continue;
        families[{p, q, prefix}].push_back({&r, product, left, right});
    }

    std::map<std::pair<Name, Name>, Name> middles;
    std::unordered_set<const Rule*> removed;
    std::vector<Rule> result;
    for (const auto& [key, matches] : families) {
        if (matches.size() < minimum) continue;
        size_t eligible = 0;
        const auto limit = std::min<size_t>(graph.num_vertices() / 2, (1u << 20) / sizeof(cuBool_Index));
        for (const auto& m : matches) {
            const auto l = labels.find(std::get<1>(*m.left));
            const auto r = labels.find(std::get<2>(*m.right));
            if (l != labels.end() && r != labels.end() && !r->second.empty() &&
                l->second.size() <= limit / r->second.size()) ++eligible;
        }
        if (eligible < minimum) continue;
        const auto& [p, q, prefix] = key;
        const auto& head = matches.front();
        // One-use definitions make all retired triples disjoint. Use their
        // original names so the grammar's nonterminal set stays sufficient.
        const auto& hub = std::get<0>(*head.product);
        const auto [it, fresh] = middles.try_emplace({p, q}, std::get<0>(*head.right));
        const auto middle = it->second;
        if (fresh) result.emplace_back(middle, p, q);
        if (prefix) result.emplace_back(p, hub, p);
        else result.emplace_back(q, q, hub);
        for (const auto& m : matches) {
            removed.insert({m.parent, m.product, m.left, m.right});
            const auto& [w, l, ignored] = *m.left;
            const auto& h = std::get<2>(*m.right);
            // An undefined static label has no edges in any iteration.
            if (!labels.contains(l) || !labels.contains(h)) continue;
            result.emplace_back(w, middle, h);
            result.emplace_back(hub, l, w);
        }
        folded += matches.size();
    }
    if (removed.empty()) return {};
    for (const auto& rule : rules)
        if (!removed.contains(&rule)) result.push_back(rule);
    return result;
}
} // namespace shared_middle
