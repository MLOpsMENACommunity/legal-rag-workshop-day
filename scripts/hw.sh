#!/usr/bin/env bash
# Decide whether this machine runs the GPU or the CPU build.
# Usage: scripts/hw.sh auto|cpu|gpu   ->   prints "<cpu|gpu> <reason>"
#
# auto picks gpu only when nvidia-smi works AND Docker can use the GPU,
# because the GPU build is only useful if the containers can reach the card.
want="${1:-auto}"

case "$want" in
  cpu) echo "cpu forced with HW=cpu"; exit 0 ;;
  gpu) echo "gpu forced with HW=gpu"; exit 0 ;;
  auto) ;;
  *) echo "cpu unknown HW=$want, falling back to cpu"; exit 0 ;;
esac

if [ "$(uname -s)" = "Darwin" ]; then
  echo "cpu macOS has no CUDA"; exit 0
fi
if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi -L >/dev/null 2>&1; then
  echo "cpu no working nvidia-smi"; exit 0
fi
if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
  echo "cpu nvidia-smi works but Docker is not running"; exit 0
fi
if docker info 2>/dev/null | grep -qi 'runtimes:.*nvidia'; then
  echo "gpu nvidia-smi works and Docker has the nvidia runtime"; exit 0
fi
if timeout 60 docker run --rm --gpus all busybox nvidia-smi -L >/dev/null 2>&1; then
  echo "gpu nvidia-smi works and docker run --gpus all succeeds"; exit 0
fi
echo "cpu nvidia-smi works but Docker cannot use the GPU (install the NVIDIA Container Toolkit)"
