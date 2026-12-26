#pragma once
#include <stdexcept>
#include <array>
#include <utility>
#include <string>
#include <string_view>

// An explicit list starts from the plain incremental solver.
struct IncrementalOptions {
    bool empty, batch, prefix, share, factor, compact, delta, reuse, project, support, witness, disjoint;

    // Keep the original sweep and default plan stable for reproducibility.
    bool format = false, lazy = false, block = false, borrow = false, middle = false;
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
        constexpr unsigned defaults = (1u << names.size()) - 1;
        constexpr unsigned format_bit = defaults + 1, lazy_bit = format_bit << 1, block_bit = lazy_bit << 1;
        constexpr unsigned borrow_bit = block_bit << 1, middle_bit = borrow_bit << 1;
        if (list == "none") return {};
        unsigned mask = 0;
        for (;;) {
            auto end = list.find(',');
            auto name = list.substr(0, end);
            unsigned bit = name == "all" ? defaults : name == "format" ? format_bit :
                           name == "lazy" ? lazy_bit : name == "block" ? block_bit :
                           name == "borrow" ? borrow_bit : name == "middle" ? middle_bit : 0;
            for (size_t i = 0; i < names.size(); ++i)
                if (name == names[i]) bit = 1u << i;
            if (!bit || (mask & bit))
                throw std::invalid_argument("Unknown or duplicate GPU option: " + std::string(name));
            mask |= bit;
            if (end == list.npos) {
                auto selected = from_mask(mask);
                selected.format = mask & format_bit;
                selected.lazy = mask & lazy_bit;
                selected.block = mask & block_bit;
                selected.borrow = mask & borrow_bit;
                selected.middle = mask & middle_bit;
                return selected;
            }
            list.remove_prefix(end + 1);
        }
    }
};
