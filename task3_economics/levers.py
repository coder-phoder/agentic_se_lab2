"""Task 3 levers, loaded with --extra-modules task3_economics/levers.py

  loop   cascade           cheap model first; escalate to a stronger model on a signal the agent can see
  loop   retry_sequential  n attempts in ONE conversation ("an external check still fails")
  loop   retry_independent n attempts, each with a fresh conversation and a fresh copy of the project
  policy blocked_window    sliding window whose start moves only every `block` steps (prefix caching)

The hidden check (the oracle) is used only by the two retry loops, as a measurement instrument.
The agent never sees the hidden tests or their output. The cascade signal uses only visible checks.
"""
from __future__ import annotations

import time
from typing import Any

from common.llm_client import LLMClient, tools_tokens
from mini_agent import checks
from mini_agent.agent import LOOPS, Agent, RunResult
from mini_agent.policies import POLICIES, ContextPolicy, Message

RETRY_MESSAGE = ("An external check still fails. The task is not solved yet. "
                 "Keep working on it, and call `submit` again when you are done.")


def _oracle(task: dict, workspace) -> bool:
    """The hidden check of the bench task. Measurement instrument only."""
    return bool(checks.check_bench(task, workspace)["success"])


def _merge(results: list[RunResult], info: dict, usage_is_cumulative: bool = False) -> RunResult:
    """One RunResult for several attempts: counters are summed, the last attempt decides stop reason.
    usage_is_cumulative: all attempts used the same LLM client, whose usage counters already add up."""
    last = results[-1]
    last.steps = sum(r.steps for r in results)
    fields = ["wall_clock_s", "tool_calls", "tool_errors"]
    if not usage_is_cumulative:
        fields += ["prompt_tokens", "completion_tokens", "cached_prompt_tokens", "calls", "cache_hits"]
    for field in fields:
        setattr(last, field, sum(getattr(r, field) for r in results))
    last.peak_context_tokens = max(r.peak_context_tokens for r in results)
    last.policy_stats = {**last.policy_stats, **info}
    return last


# ===================================================================== lever 1: cascade

class Cascade(Agent):
    """Tier 1 (the model of --model) tries the task. If the signal fires, the project is reset and
    tier 2 (`escalate_model`) tries again from scratch with a fresh conversation.

    Signal (only what an agent may see): the task was not submitted, or the project's own checks
    (tests and lint, the same ones run_checks.sh runs) fail in the final workspace."""

    name = "cascade"

    def __init__(self, *args: Any, escalate_model: str = "openai.gpt-6-luna",
                 test_force_escalate: bool = False, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.escalate_model = escalate_model
        self.test_force_escalate = test_force_escalate  # only for the free fake-model check

    def _signal(self, result: RunResult) -> str | None:
        if self.test_force_escalate:
            return "forced (test)"
        if result.stop_reason != "submitted":
            return f"not submitted ({result.stop_reason})"
        tests_ok, _ = checks._pytest(self.tools.root)
        if not tests_ok:
            return "project tests fail"
        lint_ok, _ = checks._lint(self.tools.root)
        if not lint_ok:
            return "lint fails"
        return None

    def run(self, task: dict) -> RunResult:
        snapshot = checks.snapshot_workspace(self.tools.root)
        tier1_llm = self.llm
        first = super().run(task)
        reason = self._signal(first)
        info = {"attempts": 1, "escalated": reason is not None, "escalation_reason": reason,
                "tier1_model": tier1_llm.model, "tier2_model": None}
        if reason is None:
            return _merge([first], info)

        checks.restore_workspace(self.tools.root, snapshot)
        self.llm = LLMClient(model=self.escalate_model, log_path=tier1_llm.log_path,  # same llm.jsonl
                             cache_mode=tier1_llm.cache_mode, cache_salt=f"{tier1_llm.cache_salt}|tier2",
                             run_id=tier1_llm.run_id)
        second = super().run(task)
        info.update({"attempts": 2, "tier2_model": self.escalate_model})
        return _merge([first, second], info)


# ============================================================ the retry measurement

class RetryIndependent(Agent):
    """n independent attempts: fresh conversation and fresh project every time. The oracle decides
    whether an attempt failed; with it, the success rate is pass@n."""

    name = "retry_independent"

    def __init__(self, *args: Any, attempts: int = 3, steps_per_attempt: int = 15,
                 test_force_retries: int = 0, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.attempts = int(attempts)
        self.steps_per_attempt = int(steps_per_attempt)
        self.test_force_retries = int(test_force_retries)  # only for the free fake-model check

    def run(self, task: dict) -> RunResult:
        snapshot = checks.snapshot_workspace(self.tools.root)
        self.max_steps = self.steps_per_attempt
        results, log = [], []
        for k in range(1, self.attempts + 1):
            if k > 1:
                checks.restore_workspace(self.tools.root, snapshot)
            res = super().run(task)
            ok = _oracle(task, self.tools.root) and k > self.test_force_retries
            results.append(res)
            log.append({"attempt": k, "steps": res.steps, "stop": res.stop_reason, "oracle_success": ok})
            if ok:
                break
        return _merge(results, {"attempts": len(results), "attempt_log": log, "mode": self.name},
                      usage_is_cumulative=True)


class RetrySequential(Agent):
    """n attempts in the SAME conversation and the same project. After a failed attempt the agent is
    only told that an external check still fails (no test name, no output)."""

    name = "retry_sequential"

    def __init__(self, *args: Any, attempts: int = 3, steps_per_attempt: int = 15,
                 test_force_retries: int = 0, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.attempts = int(attempts)
        self.steps_per_attempt = int(steps_per_attempt)
        self.test_force_retries = int(test_force_retries)

    def _steps(self, schemas: list, first_step: int, result: RunResult) -> tuple[str, int]:
        """Runs up to steps_per_attempt steps on the existing conversation (same logic as Agent.run)."""
        nudges, step = 0, first_step
        for step in range(first_step + 1, first_step + self.steps_per_attempt + 1):
            result.steps = step
            self.prepare_step(step)
            if self.llm.usage.prompt_tokens > self.max_prompt_tokens:
                return "token_budget", step
            to_send = self.policy.prepare(self.messages, step)
            result.peak_context_tokens = max(result.peak_context_tokens,
                                             sum(m.tokens for m in to_send) + tools_tokens(schemas))
            answer = self.llm.chat([m.to_api() for m in to_send], tools=schemas, tag=f"step{step}")
            self.messages.append(Message(role="assistant", content=answer.content, kind="assistant",
                                         tool_calls=answer.tool_calls, step=step))
            if not answer.tool_calls:
                nudges += 1
                if nudges > 2:
                    return "no_tool_call", step
                self.messages.append(Message(role="user", kind="observation", step=step,
                                             content="You did not call a tool. Call a tool, or call `submit` "
                                                     "if you are done."))
                continue
            for call in answer.tool_calls:
                name, arguments = call["function"]["name"], call["function"]["arguments"]
                tool_result = self.tools.execute(name, arguments)
                result.tool_calls += 1
                result.tool_errors += 0 if tool_result.ok else 1
                self.messages.append(Message(role="tool", content=tool_result.to_content(), kind="observation",
                                             tool_call_id=call["id"], step=step))
                self.memory.observe({"step": step, "tool": name, "arguments": arguments,
                                     "ok": tool_result.ok, "observation": tool_result.to_content()})
            if self.tools.submitted is not None:
                return "submitted", step
        return "max_steps", step

    def run(self, task: dict) -> RunResult:
        started = time.time()
        result = RunResult(task_id=task["id"])
        self.tools.submitted = None
        self.messages = [Message(role="system", content=self.system_prompt, kind="system")]
        remembered = self.memory.start_task(task)
        if remembered:
            self.messages.append(Message(role="user", content=f"What you know from earlier tasks:\n{remembered}",
                                         kind="memory"))
        self.messages.append(Message(role="user", content=self.task_prompt(task), kind="task"))
        schemas = self.tools.schemas()

        log, step = [], 0
        for k in range(1, self.attempts + 1):
            if k > 1:  # same conversation, same project: only a short message is added
                self.messages.append(Message(role="user", content=RETRY_MESSAGE, kind="task"))
                self.tools.submitted = None
            before = step
            result.stop_reason, step = self._steps(schemas, step, result)
            ok = _oracle(task, self.tools.root) and k > self.test_force_retries
            log.append({"attempt": k, "steps": step - before, "stop": result.stop_reason, "oracle_success": ok})
            if ok or result.stop_reason == "token_budget":
                break

        result.submitted = self.tools.submitted
        result.wall_clock_s = round(time.time() - started, 2)
        result.prompt_tokens = self.llm.usage.prompt_tokens
        result.completion_tokens = self.llm.usage.completion_tokens
        result.cached_prompt_tokens = self.llm.usage.cached_prompt_tokens
        result.calls = self.llm.usage.calls
        result.cache_hits = self.llm.usage.cache_hits
        result.policy_stats = {**self.policy.stats(), "attempts": len(log), "attempt_log": log, "mode": self.name}
        result.memory_stats = self.memory.stats()
        self.memory.finish_task(task, [m.to_api() for m in self.messages], result.as_dict())
        return result


# ====================================================== lever 2: prefix caching, blocked window

class BlockedWindow(ContextPolicy):
    """Like a sliding window over the last `keep_last` steps, but the window start moves only every
    `block` steps. In between, every request is the previous request plus one new step, so the start of
    the prompt repeats and the gateway can serve it from its prefix cache. The price: the window holds
    keep_last .. keep_last+block-1 steps, i.e. a few more tokens per call.

    Guard (`max_context`, tokens of messages): if the window does not fit the explore context window,
    the oldest steps of the window are dropped for this call only."""

    name = "blocked_window"

    def __init__(self, ctx, keep_last: int = 4, block: int = 4, max_context: int | None = 7000,
                 **options: Any) -> None:
        super().__init__(ctx, **options)
        self.keep_last, self.block, self.max_context = int(keep_last), int(block), max_context
        self.calls = self.calls_with_drop = self.guard_drops = 0

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        self.calls += 1
        head = [m for m in messages if m.step == 0]
        body = [m for m in messages if m.step > 0]
        steps = sorted({m.step for m in body})
        drop = max(0, (len(steps) - self.keep_last) // self.block * self.block)
        window = steps[drop:]
        while self.max_context and len(window) > 1 and \
                sum(m.tokens for m in head) + sum(m.tokens for m in body if m.step in window) > self.max_context:
            window = window[1:]
            self.guard_drops += 1
        if len(window) < len(steps):
            self.calls_with_drop += 1
        return head + [m for m in body if m.step in window]

    def stats(self) -> dict:
        return {"policy": self.name, "keep_last": self.keep_last, "block": self.block,
                "calls": self.calls, "calls_with_drop": self.calls_with_drop, "guard_drops": self.guard_drops}


LOOPS[Cascade.name] = Cascade
LOOPS[RetryIndependent.name] = RetryIndependent
LOOPS[RetrySequential.name] = RetrySequential
POLICIES[BlockedWindow.name] = BlockedWindow
