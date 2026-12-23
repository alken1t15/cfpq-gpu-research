set -eu
w=$1
e=experiments/2026-12-11-cfra-architecture
cuda=${CUDA_HOME:-/usr/local/cuda-12.4}
cu=src/cfra/cuBool/cubool
flags=(-std=c++14 -I"$cu/sources" -I"$cu/include" -I"$cuda/include" -L"$cuda/lib64" -Wl,-rpath,"$cuda/lib64")
case "${2:-}" in
  "") ;;
  --two-slots) flags+=(-DTWO_SLOTS) ;;
  *) exit 2 ;;
esac
g++-11 "${flags[@]}" -DFAKE_CUDA "$e/check-spare.cpp" "$w/new/instance.o" -lcudart -o "$w/check-pressure"
"$w/check-pressure"
g++-11 "${flags[@]}" "$e/check-spare.cpp" -L"$w/new" -lcubool -lcudart -o "$w/check-device"
exec 9>data/flpq-all/overnight-count-host-bins.lock
flock 9
sha256sum -c "$w/binaries.sha256"
env -u LD_PRELOAD LD_LIBRARY_PATH="$PWD/$w/new" "$w/check-device"
