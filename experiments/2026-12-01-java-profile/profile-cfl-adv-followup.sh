set -eu
workspace=$PWD
out="$workspace/data/flpq-all/cfl-adv-perf"
exec 9>"$workspace/data/flpq-all/overnight-count-host-bins.lock"
flock 9
repo=/root/cfpq-homka/CFG_bench
bin="$repo/build/cfg_bench"
perf=/usr/lib/linux-tools/5.15.0-202-generic/perf
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
cd "$repo"
cfg="$workspace/data/flpq-all/cfg-bench-inputs/unigraph_3/case.csv"
"$perf" record -e cpu-clock -F 199 -o "$out/unigraph_3-flat.perf.data" -- "$bin" -t -a CFL_adv -efbl -c "$cfg" > "$out/unigraph_3-flat.stdout" 2> "$out/unigraph_3-flat.stderr"
"$perf" report -i "$out/unigraph_3-flat.perf.data" --stdio --no-children --sort symbol,dso --percent-limit 1 > "$out/unigraph_3-flat.report"
grep -E 'Result:.*\[OK\]' "$out/unigraph_3-flat.stdout"
cfg="$workspace/data/flpq-all/cfg-bench-inputs/luindex/case.csv"
for flags in -efbl -efl -efb; do
  for repeat in 1 2 3; do
    timeout 90 "$bin" -t -a CFL_adv "$flags" -c "$cfg" > "$out/luindex$flags-$repeat.stdout" 2> "$out/luindex$flags-$repeat.stderr"
    grep -E 'Result:.*\[OK\]' "$out/luindex$flags-$repeat.stdout"
  done
done
