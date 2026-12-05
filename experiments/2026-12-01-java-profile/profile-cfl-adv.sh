set -eu
workspace=$PWD
out="$workspace/data/flpq-all/cfl-adv-perf"
mkdir "$out"
exec 9>"$workspace/data/flpq-all/overnight-count-host-bins.lock"
flock 9
repo=/root/cfpq-homka/CFG_bench
bin="$repo/build/cfg_bench"
perf=/usr/lib/linux-tools/5.15.0-202-generic/perf
export LD_LIBRARY_PATH=/root/cfpq-homka/local/lib
cd "$repo"
git rev-parse HEAD > "$out/source.txt"
sha256sum "$bin" > "$out/sha256.txt"
for case in luindex xz unigraph_3; do
  cfg="$workspace/data/flpq-all/cfg-bench-inputs/$case/case.csv"
  "$perf" stat -x ';' -e task-clock,cycles,instructions,cache-references,cache-misses -o "$out/$case.stat" -- "$bin" -t -a CFL_adv -efbl -c "$cfg" > "$out/$case.stat.stdout" 2> "$out/$case.stat.stderr"
  "$perf" record -e cpu-clock -F 499 --call-graph dwarf -o "$out/$case.perf.data" -- "$bin" -t -a CFL_adv -efbl -c "$cfg" > "$out/$case.record.stdout" 2> "$out/$case.record.stderr"
  "$perf" report -i "$out/$case.perf.data" --stdio --no-children --sort symbol,dso --percent-limit 1 > "$out/$case.report"
  grep -E 'Result:.*\[OK\]' "$out/$case.stat.stdout" "$out/$case.record.stdout"
done
