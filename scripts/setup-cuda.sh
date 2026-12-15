#!/usr/bin/env bash
set -euo pipefail
# Configure the NVIDIA CUDA APT repository for your Linux distribution first.
apt-get update
# Install the CUDA compiler, runtime headers and CCCL.
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  cuda-nvcc-12-4 cuda-cudart-dev-12-4 cuda-cccl-12-4 cuda-driver-dev-12-4
/usr/local/cuda-12.4/bin/nvcc --version
