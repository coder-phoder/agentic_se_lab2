"""Step 1 of cost_report: price every call ourselves and compare with the gateway's cost_usd."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRICES = json.loads((ROOT / "pricing.json").read_text(encoding="utf-8"))["models"]


def call_cost(model, prompt, cached, completion):
    """USD for one call: uncached input + cached input + output (prices are per 1M tokens)."""
    p = PRICES[model]
    return ((prompt - cached) * p["input_per_1m"]
            + cached * p["cached_input_per_1m"]
            + completion * p["output_per_1m"]) / 1_000_000


def main(path):
    mine = 0.0
    gateway = 0.0
    calls = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            usage = rec.get("usage")
            if not usage:
                continue
            calls += 1
            if rec.get("from_cache"):
                continue  # answered from .llm_cache: never sent, costs 0
            mine += call_cost(rec["model"], usage["prompt_tokens"],
                              usage.get("cached_prompt_tokens", 0),
                              usage["completion_tokens"])
            gateway += usage.get("cost_usd") or 0.0
    diff = (mine - gateway) / gateway * 100 if gateway else 0.0
    print(f"calls: {calls}")
    print(f"our price (pricing.json): ${mine:.6f}")
    print(f"gateway cost_usd:         ${gateway:.6f}")
    print(f"difference:               {diff:+.2f}%")


if __name__ == "__main__":
    main(sys.argv[1])
