    // The right operand must remain equal to the input store relation.
    std::unordered_map<std::string, std::vector<cuBool_Index>> store_rows;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (a.starts_with("Al_store_i_") && b == "Al" && c.starts_with("store_i_"))
            store_rows.try_emplace(c);
    }
    for (const auto& a : grammar.epsilon_rules()) store_rows.erase(a);
    for (const auto& [a, b] : grammar.terminal_rules()) store_rows.erase(a);
    for (const auto& [a, b] : grammar.simple_rules()) store_rows.erase(a);
    for (const auto& [a, b, c] : grammar.complex_rules()) store_rows.erase(a);
    for (auto& [label, rows] : store_rows) {
        const auto edges = graph.edges_by_label().find(label);
        if (edges == graph.edges_by_label().end()) continue;
        rows.reserve(edges->second.size());
        for (const auto& edge : edges->second) rows.push_back(edge.src);
        std::sort(rows.begin(), rows.end());
        rows.erase(std::unique(rows.begin(), rows.end()), rows.end());
    }
    std::vector<unsigned char> al_columns(store_rows.empty() ? 0 : n);
    std::vector<cuBool_Index> al_rows, al_cols;
    uint64_t checked = 0, skipped = 0;
