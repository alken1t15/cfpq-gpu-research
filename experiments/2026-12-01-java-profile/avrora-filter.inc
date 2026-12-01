    // Keep only store labels whose matrices cannot be updated by any rule.
    std::unordered_map<std::string, std::vector<cuBool_Index>> store_columns;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (a.starts_with("st_PTh_i_") && b.starts_with("store_i_") && c == "PTh")
            store_columns.try_emplace(b);
    }
    for (const auto& a : grammar.epsilon_rules()) store_columns.erase(a);
    for (const auto& [a, b] : grammar.terminal_rules()) store_columns.erase(a);
    for (const auto& [a, b] : grammar.simple_rules()) store_columns.erase(a);
    for (const auto& [a, b, c] : grammar.complex_rules()) store_columns.erase(a);
    for (auto& [label, columns] : store_columns) {
        auto it = graph.edges_by_label().find(label);
        if (it == graph.edges_by_label().end()) continue;
        for (const auto& edge : it->second) columns.push_back(edge.dst);
        std::sort(columns.begin(), columns.end());
        columns.erase(std::unique(columns.begin(), columns.end()), columns.end());
    }
    std::vector<unsigned char> active_rows(n);
    std::vector<cuBool_Index> probe_rows, probe_cols;
    uint64_t checked = 0, skipped = 0;
