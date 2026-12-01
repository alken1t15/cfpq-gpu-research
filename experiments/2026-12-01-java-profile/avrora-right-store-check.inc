            if (b == "Al" && a.starts_with("Al_store_i_")) {
                const auto store = store_rows.find(c);
                if (store != store_rows.end() && !store->second.empty()) {
                    if (!al_ready) {
                        std::fill(al_columns.begin(), al_columns.end(), 0);
                        auto count = DM.nvals_of(b);
                        al_rows.resize(count);
                        al_cols.resize(count);
                        CB_CHECK(cuBool_Matrix_ExtractPairs(dmb, al_rows.data(),
                                                         al_cols.data(), &count));
                        for (cuBool_Index i = 0; i < count; ++i) al_columns[al_cols[i]] = 1;
                        al_ready = true;
                    }
                    ++checked;
                    if (std::none_of(store->second.begin(), store->second.end(),
                                     [&](cuBool_Index row) { return al_columns[row]; })) {
                        ++skipped;
                        continue;
                    }
                }
            }
