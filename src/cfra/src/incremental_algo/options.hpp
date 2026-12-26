#pragma once
#include <stdexcept>
#include <array>
#include <utility>
#include <string>
#include <string_view>

// An explicit list starts from the plain incremental solver.
struct IncrementalOptions {
    bool empty, batch, prefix, share, factor, compact, delta, reuse, project, support, witness, disjoint;

    static constexpr std::array names = {"empty", "batch", "prefix", "share", "factor", "compact",
                                         "delta", "reuse", "project", "support", "witness", "disjoint"};

    static IncrementalOptions from_mask(unsigned mask) {
        IncrementalOptions flags{};
        bool* fields[] = {&flags.empty, &flags.batch, &flags.prefix, &flags.share, &flags.factor, &flags.compact,
                          &flags.delta, &flags.reuse, &flags.project, &flags.support, &flags.witness, &flags.disjoint};
        static_assert(std::size(fields) == names.size());
        for (size_t i = 0; i < names.size(); ++i) *fields[i] = mask & (1u << i);
        return flags;
    }

    static IncrementalOptions parse(std::string_view list) {
        if (list == "all") return from_mask((1u << names.size()) - 1);
        if (list == "none") return {};
        unsigned mask = 0;
        for (;;) {
            auto end = list.find(',');
            auto name = list.substr(0, end);
            unsigned bit = 0;
            for (size_t i = 0; i < names.size(); ++i)
                if (name == names[i]) bit = 1u << i;
            if (!bit || (mask & bit))
                throw std::invalid_argument("Unknown or duplicate GPU option: " + std::string(name));
            mask |= bit;
            if (end == list.npos) return from_mask(mask);
            list.remove_prefix(end + 1);
        }
    }
};
