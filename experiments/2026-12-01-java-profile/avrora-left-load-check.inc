            if (c == "FTh" && a.starts_with("ld_r_FTh_i_")) {
                const auto load = load_columns.find(b);
                if (load != load_columns.end() && !load->second.empty()) {
                    if (!fth_ready) {
                        mark_support(dmc, DM.nvals_of(c), probe_rows, fth_rows);
                        fth_ready = true;
                    }
                    ++checked;
                    if (std::none_of(load->second.begin(), load->second.end(),
                                     [&](cuBool_Index row) { return fth_rows[row]; })) {
                        ++skipped;
                        continue;
                    }
                }
            }
