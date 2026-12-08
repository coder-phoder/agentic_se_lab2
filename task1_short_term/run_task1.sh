#!/usr/bin/env bash
# Task 1 - reproduce every number.  Run from the lab root folder (agentic_se_lab2/):
#
#   ./task1_short_term/run_task1.sh check     # free: unit tests + fake-model smoke test (no gateway)
#   ./task1_short_term/run_task1.sh measure   # real runs: 4 policies x 7 questions x 3 runs, cache off (~$0.20)
#   ./task1_short_term/run_task1.sh collect   # copy the measured runs into task1_short_term/logs/ (no workspaces)
#   ./task1_short_term/run_task1.sh analyze   # results table, per-question table, budget breakdown, compaction report
#   ./task1_short_term/run_task1.sh all       # measure + collect + analyze
#
# Environment variables (optional): RUNS (default 3), MODEL (default: LAB_CHAT_MODEL from .env = openai.gpt-6-luna)
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
T1="$ROOT/task1_short_term"
RUN_DIR="$ROOT/runs/task1"
RUNS="${RUNS:-3}"
POLICIES="full_replay sliding_window observation_shaping compaction"
PY="uv run python"
MODEL_ARG=""
if [ -n "${MODEL:-}" ]; then MODEL_ARG="--model $MODEL"; fi

step_check() {
  echo "== unit tests (fake model, free)"
  $PY -m pytest "$T1/test_policies.py" -q
  echo "== smoke test: every policy on 2 explore questions with the fake model (free)"
  echo "   expected: the three new policies -> OK stop=submitted; full_replay usually -> FAIL stop=context_limit"
  for policy in $POLICIES; do
    echo "-- $policy"
    $PY -m mini_agent.runner explore --policy "$policy" --model fake --limit 2 \
        --extra-modules task1_short_term/policies.py --run-dir "$ROOT/runs/task1_check" \
        --out "$ROOT/runs/task1_check/results_$policy.json" | grep -E "OK|FAIL|ERROR"
  done
}

step_measure() {
  mkdir -p "$RUN_DIR"
  echo "== measured runs: $RUNS runs per policy, cache off, 4 policies in parallel"
  echo "   live output: tail -f $RUN_DIR/<policy>.out"
  pids=""
  for policy in $POLICIES; do
    $PY -m mini_agent.runner explore --policy "$policy" --runs "$RUNS" --cache-mode off $MODEL_ARG \
        --extra-modules task1_short_term/policies.py --run-dir "$RUN_DIR" \
        --out "$RUN_DIR/results_$policy.json" > "$RUN_DIR/$policy.out" 2>&1 &
    pids="$pids $!"
    echo "   started $policy (pid $!)"
  done
  failed=0
  for pid in $pids; do wait "$pid" || failed=1; done
  for policy in $POLICIES; do echo "-- $policy"; grep -E "OK|FAIL|ERROR" "$RUN_DIR/$policy.out" || true; done
  if [ "$failed" = "1" ]; then echo "!! at least one policy run crashed: see $RUN_DIR/*.out"; exit 1; fi
}

step_collect() {
  mkdir -p "$T1/logs" "$T1/results"
  echo "== copying run directories (without workspaces) to $T1/logs"
  rsync -a --exclude 'workspace*' --exclude '*.out' --exclude 'results_*.json' "$RUN_DIR/" "$T1/logs/"
  cp "$RUN_DIR"/results_*.json "$T1/results/" 2>/dev/null || true
  du -sh "$T1/logs"
}

step_analyze() {
  echo "== results table";       (cd "$T1" && $PY analyze.py)
  echo "== budget breakdown";    (cd "$T1" && $PY budget_breakdown.py)
  echo "== compaction report";   (cd "$T1" && $PY compaction_report.py)
  echo "== extra numbers";      (cd "$T1" && $PY extra_stats.py)
  echo "outputs in $T1/results/"
}

case "${1:-}" in
  check)   step_check ;;
  measure) step_measure ;;
  collect) step_collect ;;
  analyze) step_analyze ;;
  all)     step_measure; step_collect; step_analyze ;;
  *) echo "usage: $0 check|measure|collect|analyze|all"; exit 2 ;;
esac
