"""Add NVTX host intervals only to a temporary diagnostic binary, using the installed cuBool."""
import argparse
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = runpy.run_path(str(HERE / "check-compact-indexed.py"))
R = CHECK["R"]


def mark(code):
    insert = R["insert_once"]
    code = insert(code, "        iter++;", '''        iter++;
        const nvtx3::scoped_range round_range{"round"};''')
    for phase, args in [("M*D", "mb, dmc, M.nvals_of(b)"), ("D*M", "dmb, mc, DM.nvals_of(b)")]:
        key = f"            schedule_product(tmp, a, {args});"
        code = insert(code, key, f'''            const std::string desc = "op|product|{phase}|" + a + "=" + b + "*" + c;
            const nvtx3::scoped_range call_range{{desc.c_str()}};
''' + key)
    end = "        finish_phase(tmp);"
    if code.count(end) != 2:
        raise ValueError("Phase count")
    code = code.replace(end, '        { const nvtx3::scoped_range flush_range{"op|flush"}; finish_phase(tmp); }')
    code = insert(code, "const nvtx3::scoped_range range{nt.c_str()};",
                  'const nvtx3::scoped_range range{("op|merge|" + nt).c_str()};')
    diff = "            CB_CHECK(cuBool_Matrix_EWiseMulInverted(diff, t, ma, CUBOOL_HINT_NO));"
    code = insert(code, diff, '            { const nvtx3::scoped_range range{("op|difference|" + nt).c_str()};\n'
                  + diff + "\n            }")
    for stmt, label in [("group.publish(tmp, n);", "publish"), ("pending |= group.advance(DM);", "probe")]:
        if code.count(stmt) != (2 if label == "publish" else 1):
            raise ValueError(stmt)
        code = code.replace(stmt, f'{{ const nvtx3::scoped_range call_range{{"op|{label}"}}; {stmt} }}')
    return code


def main():
    relink = R["relink"]
    globals_ = relink.__globals__
    original = globals_["instrument"]

    def instrument(name, code, enabled):
        code = original(name, code, enabled)
        return mark(code) if name == "incremental_algo/incremental_algo.cpp" else code

    globals_["instrument"] = instrument
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--out", type=Path, required=True)
        parser.add_argument("--graphs", nargs="+", required=True)
        args = parser.parse_args()
        args.profile = True
        CHECK["large"](args)
    finally:
        globals_["instrument"] = original


if __name__ == "__main__":
    main()
