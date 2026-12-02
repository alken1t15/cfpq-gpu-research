    // The left operand must remain equal to the input load relation.
    std::unordered_map<std::string, std::vector<cuBool_Index>> load_columns;
    for (const auto& [a, b, c] : grammar.complex_rules()) {
        if (a.starts_with("ld_r_FTh_i_") && b.starts_with("load_r_i_") && c == "FTh")
            load_columns.try_emplace(b);
    }
    for (const auto& a : grammar.epsilon_rules()) load_columns.erase(a);
    for (const auto& [a, b] : grammar.terminal_rules()) load_columns.erase(a);
    for (const auto& [a, b] : grammar.simple_rules()) load_columns.erase(a);
    for (const auto& [a, b, c] : grammar.complex_rules()) load_columns.erase(a);
    for (auto& [label, columns] : load_columns) {
        const auto edges = graph.edges_by_label().find(label);
        if (edges == graph.edges_by_label().end()) continue;
        columns.reserve(edges->second.size());
        for (const auto& edge : edges->second) columns.push_back(edge.dst);
        std::sort(columns.begin(), columns.end());
        columns.erase(std::unique(columns.begin(), columns.end()), columns.end());
    }
    std::vector<unsigned char> fth_rows(load_columns.empty() ? 0 : n);
    uint64_t checked = 0, skipped = 0;
