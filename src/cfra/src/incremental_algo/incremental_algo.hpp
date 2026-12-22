#pragma once

#include "grammar.hpp"
#include "graph.hpp"
#include "common.hpp"
#include <cstdint>

CflrResult run_cflr_incremental(const CnfGrammar& grammar,
                                const LabeledGraph& graph,
                                bool start_relation_only = false,
                                void (*synchronize)() = nullptr);
