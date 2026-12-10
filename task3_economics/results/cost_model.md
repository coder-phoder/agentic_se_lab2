# The cost model (Lecture 7), as computed here

cost per successful task = T1 + T2 + T3 + T4

- **T1 model calls, net of caching (measured).** Every call is priced from the tokens the gateway reported:
  (prompt - cached) x input + cached x cached input + output x output price, prices from pricing.json. A call replayed from
  .llm_cache costs 0. T1 is the cost of the successful task runs divided by the number of successes. Task 2 memory-model
  calls (memory_llm.jsonl) and Task 1 compaction calls are included.
- **T2 tools and infrastructure (time measured, price estimated).** Wall-clock hours of the successful runs x
  $0.15/h (compute).
- **T3 retry amplification (measured).** What failed runs and failed attempts add per success:
  (T1 + T2 of ALL runs) / successes - (T1 + T2).
- **T4 human review and rework (estimated).** 10 min review per reviewed attempt +
  10 min rework per task that fails in the end, at $60.0/h, divided by successes.
  Reviewed attempts in this report: **the final output of every task run (for a cascade the last model, for retries the last attempt)**.

Estimated, not measured: the compute price, the engineer rate and the review and rework minutes (shared estimates from pricing.json).
