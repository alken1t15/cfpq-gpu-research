#!/usr/bin/env bash
set -euo pipefail

# Supply directories containing the two Release libraries and a new output directory.
cpu=$(realpath -e "$1")
gpu=$(realpath -e "$2")
out=$(realpath -m "$3")
mkdir "$out"
source_dir=src/cfra/cuBool
gtest="$source_dir/deps/gtest/googletest"
tests=(matrix_ewiseadd matrix_ewisemult matrix_extract_vector matrix_kronecker
       matrix_reduce matrix_sub_matrix vector_ewiseadd vector_ewisemult vector_mxv
       vector_sub_vector vector_vxm)
g++-13 -O2 -pthread -I"$gtest/include" -I"$gtest" -c "$gtest/src/gtest-all.cc" -o "$out/gtest.o"
for name in "${tests[@]}"; do
    g++-13 -O2 -pthread -I"$gtest/include" -I"$source_dir/cubool/utils" -I"$source_dir/cubool/include" \
        "$source_dir/cubool/tests/test_$name.cpp" "$out/gtest.o" -L"$gpu" -lcubool -o "$out/test_$name"
done

unset LD_PRELOAD
sha256sum "$cpu/libcubool.so" "$gpu/libcubool.so" >"$out/libraries.txt"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
failed=0
for mode in cpu cuda; do
    if [[ $mode == cpu ]]; then
        lib=$cpu
        filter='*Fallback'
    else
        lib=$gpu
        filter='*-*Fallback:*Managed'
    fi
    for name in "${tests[@]}"; do
        binary="$out/test_$name"
        log="$out/expanded-$mode-test_$name.log"
        LD_LIBRARY_PATH="$lib" ldd "$binary" | grep -F "libcubool.so => $lib/libcubool.so "
        status=0
        timeout 600s env LD_LIBRARY_PATH="$lib" "$binary" --gtest_filter="$filter" --gtest_color=no \
            >"$log" 2>&1 || status=$?
        if [[ $status != 0 ]] || ! grep -Eq '^\[  PASSED  \] [1-9][0-9]* tests?\.' "$log"; then
            failed=1
        fi
        printf '%s\t%s\t%s\n' "$mode" "test_$name" "$status" >>"$out/expanded.tsv"
    done
done
exit "$failed"
