"""Time the first cuBool initialization with or without a preceding CUDA driver call."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def worker(library, preinit):
    lib = C.CDLL(str(library.resolve(strict=True)))
    def check(code):
        if code:
            raise RuntimeError(code)
    t0 = time.monotonic_ns()
    if preinit:
        driver = C.CDLL("libcuda.so.1")
        check(driver.cuInit(0))
    t1 = time.monotonic_ns()
    check(lib.cuBool_Initialize(0))
    t2 = time.monotonic_ns()
    check(lib.cuBool_Finalize())
    print(json.dumps(dict(preinit=preinit, driver_ns=t1-t0, init_ns=t2-t1, total_ns=t2-t0,
                          library=hashlib.sha256(library.read_bytes()).hexdigest())))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        worker(Path(sys.argv[1]), bool(int(sys.argv[2])))
    else:
        env = dict(os.environ)
        env.pop("LD_PRELOAD", None)
        for i in range(6):
            for flag in (i % 2, 1 - i % 2):
                call = [sys.executable, __file__, sys.argv[1], str(flag)]
                data = json.loads(subprocess.check_output(call, env=env, timeout=30))
                print(json.dumps(dict(pair=i+1, **data)), flush=True)
