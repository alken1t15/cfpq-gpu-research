#!/usr/bin/env bash
set -euo pipefail
# The CUDA APT repository for the running distribution must already be configured.
apt-get update
# Install the compiler, runtime headers and CCCL.
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  cuda-nvcc-12-4 cuda-cudart-dev-12-4 cuda-cccl-12-4 cuda-driver-dev-12-4
/usr/local/cuda-12.4/bin/nvcc --version
