#!/usr/bin/env bash
# prepare_data.sh -- L1 connectome data one-command pipeline
#
# download/synthesize → build subgraph (signed W) + baseline graphs → validate
#
# Usage:
# bash scripts/prepare_data.sh # default mock source + small scale (runs in a bare environment)
# SOURCE=cave bash scripts/prepare_data.sh # pull real v783 via CAVEclient
# SCALE=full bash scripts/prepare_data.sh # full graph (needs real data + scientific environment)
set -e

SOURCE="${SOURCE:-mock}"
SCALE="${SCALE:-small}"
NNEURONS="${NNEURONS:-1200}"

echo "================================================"
echo " L1 data pipeline source=$SOURCE scale=$SCALE"
echo "================================================"

echo ""
echo "[1/3] Fetching connectome aggregate tables ..."
if [ "$SOURCE" = "mock" ]; then
  python3 scripts/download_connectome.py --source mock --n-neurons "$NNEURONS"
else
  python3 scripts/download_connectome.py --source "$SOURCE" --version 783
fi

echo ""
echo "[2/3] Building subgraph W + baseline graphs ..."
python3 scripts/build_connectome.py --scale "$SCALE" --baselines

echo ""
echo "[3/3] Validating graph outputs (L1 exit criteria) ..."
python3 scripts/validate_data.py

echo ""
echo "L1 data preparation complete"
echo " outputs in data/connectome/ (walk_${SCALE}.{pt,json} + baselines)"
