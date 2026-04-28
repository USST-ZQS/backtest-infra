#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${ROOT_DIR}/third_party/backtrader"
REPO_URL="https://github.com/mementum/backtrader"

mkdir -p "${ROOT_DIR}/third_party"

if [ -d "${TARGET_DIR}/.git" ]; then
  echo "Updating Backtrader source in ${TARGET_DIR}"
  git -C "${TARGET_DIR}" fetch --depth 1 origin
  git -C "${TARGET_DIR}" checkout FETCH_HEAD
else
  echo "Cloning Backtrader source into ${TARGET_DIR}"
  git clone --depth 1 "${REPO_URL}" "${TARGET_DIR}"
fi

echo "Backtrader source ready: ${TARGET_DIR}"
