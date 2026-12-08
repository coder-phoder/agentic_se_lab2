#!/usr/bin/env bash
# Task 2 - reproduce every number.  Run from the lab root folder (agentic_se_lab2/):
#
#   ./task2_long_term/run_task2.sh check     # free: unit tests + all four mechanisms with the fake model
#   ./task2_long_term/run_task2.sh measure   # real runs: 4 mechanisms x 6 sequence tasks x 2 runs, cache off
#   ./task2_long_term/run_task2.sh collect   # copy the runs into task2_long_term/logs/ + memory_dump/
#   ./task2_long_term/run_task2.sh analyze   # every table in task2_long_term/results/
#   ./task2_long_term/run_task2.sh all       # measure + collect + analyze
#
# Optional: RUNS (default 2), MODEL (default: LAB_CHAT_MODEL from .env = openai.gpt-6-luna)
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
T2="$ROOT/task2_long_term"
RUN_DIR="$ROOT/runs/task2"
RUNS="${RUNS:-2}"
MEMORIES="none m1_file m2_store m2_guarded"
PY="uv run python"
MODEL_ARG=""
if [ -n "${MODEL:-}" ]; then MODEL_ARG="--model $MODEL"; fi

step_check() {
  echo "== unit tests (free)"
  $PY -m pytest "$T2/test_memory.py" -q -p no:cacheprovider
  echo "== smoke test: the six sequence tasks with every mechanism and the fake model (free)"
  echo "   expected: 6 lines with OK for every mechanism"
  rm -rf "$ROOT/runs/task2_check"
  for memory in $MEMORIES; do
    echo "-- $memory"
    $PY -m mini_agent.runner sequence --memory "$memory" --model fake \
        --extra-modules task2_long_term/memory.py --run-dir "$ROOT/runs/task2_check" \
        --out "$ROOT/runs/task2_check/results_$memory.json" | grep -E "OK|FAIL|ERROR|changed"
  done
}

step_measure() {
  mkdir -p "$RUN_DIR"
  echo "== measured runs: $RUNS runs per mechanism, cache off, 4 mechanisms in parallel"
  echo "   live output: tail -f $RUN_DIR/<mechanism>.out"
  pids=""
  for memory in $MEMORIES; do
    $PY -m mini_agent.runner sequence --memory "$memory" --runs "$RUNS" --cache-mode off $MODEL_ARG \
        --extra-modules task2_long_term/memory.py --run-dir "$RUN_DIR" \
        --out "$RUN_DIR/results_$memory.json" > "$RUN_DIR/$memory.out" 2>&1 &
    pids="$pids $!"
    echo "   started $memory (pid $!)"
  done
  failed=0
  for pid in $pids; do wait "$pid" || failed=1; done
  for memory in $MEMORIES; do echo "-- $memory"; grep -E "OK|FAIL|ERROR|changed" "$RUN_DIR/$memory.out" || true; done
  if [ "$failed" = "1" ]; then echo "!! at least one mechanism crashed: see $RUN_DIR/*.out"; exit 1; fi
}

step_collect() {
  mkdir -p "$T2/logs" "$T2/results" "$T2/memory_dump"
  echo "== copying run directories (without workspaces) to $T2/logs"
  rsync -a --exclude 'workspace*' --exclude '*.out' --exclude 'results_*.json' "$RUN_DIR/" "$T2/logs/"
  cp "$RUN_DIR"/results_*.json "$T2/results/" 2>/dev/null || true
  echo "== final memory stores to $T2/memory_dump"
  for dir in "$RUN_DIR"/sequence_full_replay_m*_react_*_run*; do
    if [ -f "$dir/memory_dump.json" ]; then
      cp "$dir/memory_dump.json" "$T2/memory_dump/$(basename "$dir").json"
    fi
  done
  ls "$T2/memory_dump"
  du -sh "$T2/logs"
}

step_analyze() {
  (cd "$T2" && $PY analyze.py)
  echo "outputs in $T2/results/"
}

case "${1:-}" in
  check)   step_check ;;
  measure) step_measure ;;
  collect) step_collect ;;
  analyze) step_analyze ;;
  all)     step_measure; step_collect; step_analyze ;;
  *) echo "usage: $0 check|measure|collect|analyze|all"; exit 2 ;;
esac
