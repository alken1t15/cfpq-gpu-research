#include "graph.hpp"

#include <fstream>
#include <sstream>
#include <stdexcept>
#include <algorithm>
#include <charconv>
#include <iostream>
#include <limits>

static VertexId parse_cfg_number(const std::string& token, VertexId limit,
                                 size_t line_number) {
    VertexId number;
    const auto end = token.data() + token.size();
    const auto [tail, error] = std::from_chars(token.data(), end, number);
    if (error != std::errc{} || tail != end || number > limit)
        throw std::runtime_error("Invalid CFG_bench graph number at line " + std::to_string(line_number));
    return number;
}

LabeledGraph LabeledGraph::load(const std::string& path, bool cfg_bench_input) {
    LabeledGraph g;
    std::ifstream fin(path);
    if (!fin.is_open())
        throw std::runtime_error("Cannot open graph file: " + path);

    std::string line;
    VertexId max_id = 0;
    size_t line_number = 0;

    while (std::getline(fin, line)) {
        ++line_number;
        while (!line.empty() && (line.back() == '\r' || line.back() == '\n'))
            line.pop_back();
        if (line.empty()) continue;

        std::istringstream iss(line);
        VertexId src, dst;
        std::string label;
        if (cfg_bench_input) {
            std::string from, to, index, extra;
            if (!(iss >> from)) continue;
            if (!(iss >> to >> label))
                throw std::runtime_error("Incomplete CFG_bench graph edge at line " + std::to_string(line_number));
            const auto max_vertex = std::numeric_limits<VertexId>::max() - 1;
            src = parse_cfg_number(from, max_vertex, line_number);
            dst = parse_cfg_number(to, max_vertex, line_number);
            const auto block = iss >> index
                ? parse_cfg_number(index, std::numeric_limits<int>::max(), line_number)
                : 0;
            if (iss >> extra)
                throw std::runtime_error("Extra CFG_bench graph field at line " + std::to_string(line_number));
            if (label.ends_with("_i"))
                label += "_" + std::to_string(block);
        } else if (!(iss >> src >> dst >> label)) {
            std::cerr << "Warning: skipping malformed line: " << line << "\n";
            continue;
        }

        g.edges_by_label_[label].push_back({src, dst});
        g.labels_.insert(label);
        max_id = std::max(max_id, std::max(src, dst));
    }

    if (cfg_bench_input && g.edges_by_label_.empty())
        throw std::runtime_error("CFG_bench graph must contain at least one edge");
    g.num_vertices_ = max_id + 1;
    uint64_t total_edges = 0;
    for (auto& [_, edges] : g.edges_by_label_)
        total_edges += edges.size();

    std::cout << "Graph: " << g.num_vertices_ << " vertices, "
              << g.labels_.size() << " labels, "
              << total_edges << " edges\n";

    return g;
}
