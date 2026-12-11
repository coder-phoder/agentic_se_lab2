"""Task 4: control loops on top of the same tool layer. Loaded with --extra-modules task4_agent_types/loops.py

  loop  react          (provided) act-only in practice: the reasoning model thinks hidden, writes no text
  loop  react_thought  A: ReAct with an explicit, visible thought on every tool call
  loop  reflexion      B: after a failed attempt the agent writes a verbal self-critique and keeps it for the next
                       attempt. The evaluator is grounded in what an agent may see: the project's own checks
                       (tests and lint). The hidden tests are never used.

Same tools, same budget for every loop: 30 steps and the same token budget per task. A loop with several
attempts splits it: Reflexion has 3 attempts of 10 steps.
"""
from __future__ import annotations

import copy
import json
from typing import Any

from mini_agent import checks
from mini_agent.agent import LOOPS, SYSTEM_PROMPT, Agent, RunResult

THOUGHT_RULE = ("\n\nEvery tool call has a required `thought` argument. Before you act, write one or two short "
                "sentences there: what you know so far, and why this call is the next step.")
THOUGHT_SCHEMA = {"type": "string", "description": "your reasoning before this action: what you know, why this call"}


class ThoughtTools:
    """The same tools, but every tool call must carry a `thought`. The thought is stripped before the tool runs,
    so the tools do not change. The model's message (with the thought) stays in the transcript."""

    def __init__(self, inner) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "thoughts", [])

    def __getattr__(self, name: str):            # root, submitted, notes_path, calls ...
        return getattr(self._inner, name)

    def __setattr__(self, name: str, value) -> None:   # the loop writes tools.submitted = None
        setattr(self._inner, name, value)

    def schemas(self) -> list[dict]:
        out = copy.deepcopy(self._inner.schemas())
        for spec in out:
            params = spec["function"]["parameters"]
            params["properties"] = {"thought": THOUGHT_SCHEMA, **params.get("properties", {})}
            params["required"] = ["thought"] + [r for r in params.get("required", []) if r != "thought"]
        return out

    def execute(self, name: str, arguments: str):
        try:
            args = json.loads(arguments) if isinstance(arguments, str) and arguments.strip() else {}
        except json.JSONDecodeError:
            return self._inner.execute(name, arguments)      # let the tool layer report the bad JSON
        if isinstance(args, dict):
            self.thoughts.append(str(args.pop("thought", "")))
            arguments = json.dumps(args)
        return self._inner.execute(name, arguments)


class ReactThought(Agent):
    """A: ReAct, thought -> action -> observation, with the thought made explicit and visible."""

    name = "react_thought"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.tools = ThoughtTools(self.tools)
        self.system_prompt = self.system_prompt + THOUGHT_RULE


class Reflexion(ReactThought):
    """B: Reflexion. Attempt -> evaluator (project checks) -> verbal self-critique -> next attempt with the
    critique in the task prompt. Every attempt starts from a fresh conversation and a fresh copy of the project."""

    name = "reflexion"

    def __init__(self, *args: Any, attempts: int = 3, steps_per_attempt: int = 10,
                 test_force_fail: int = 0, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.attempts = int(attempts)
        self.steps_per_attempt = int(steps_per_attempt)
        self.test_force_fail = int(test_force_fail)      # only for the free fake-model check
        self.reflections: list[str] = []

    def task_prompt(self, task: dict) -> str:            # type: ignore[override]
        base = Agent.task_prompt(task)
        if not self.reflections:
            return base
        notes = "\n".join(f"- Attempt {i}: {r}" for i, r in enumerate(self.reflections, 1))
        return (base + "\n\nYour earlier attempts at this same task failed. The project was reset to its start. "
                "Your own notes on what went wrong:\n" + notes)

    # ---- evaluator: only what an agent may see ---------------------------------------------------
    def _evaluate(self, res: RunResult, k: int) -> tuple[bool, str]:
        if k <= self.test_force_fail:
            return False, "forced failure (test)"
        if res.stop_reason != "submitted":
            return False, f"You did not submit before the step limit ({res.stop_reason})."
        tests_ok, tests_out = checks._pytest(self.tools.root)
        if not tests_ok:
            return False, "The project's tests fail after your submission:\n" + str(tests_out)[-1500:]
        lint_ok, lint_out = checks._lint(self.tools.root)
        if not lint_ok:
            return False, "The project's lint check fails after your submission:\n" + str(lint_out)[-800:]
        return True, "The project's own checks (tests and lint) pass."

    def _transcript(self, limit: int = 6000) -> str:
        lines = []
        for m in self.messages:
            if m.role == "assistant":
                for call in m.tool_calls or []:
                    lines.append(f"[step {m.step}] CALL {call['function']['name']}({call['function']['arguments'][:300]})")
            elif m.role == "tool":
                lines.append(f"[step {m.step}] RESULT {str(m.content)[:300]}")
        return "\n".join(lines)[-limit:]

    def _reflect(self, task: dict, feedback: str) -> str:
        prompt = ("You review a failed attempt of a software engineering agent.\n\n"
                  f"TASK:\n{Agent.task_prompt(task)}\n\nWHAT THE CHECK SAID:\n{feedback}\n\n"
                  f"TRANSCRIPT OF THE ATTEMPT (shortened):\n{self._transcript()}\n\n"
                  "Write a short self-critique of at most 120 words: what went wrong, and what the agent should do "
                  "differently in the next attempt. Be concrete. No code blocks.")
        answer = self.llm.chat([{"role": "user", "content": prompt, "kind": "summary"}], tag="reflection")
        return (answer.content or "").strip() or "(no reflection)"

    def run(self, task: dict) -> RunResult:
        snapshot = checks.snapshot_workspace(self.tools.root)
        self.max_steps = self.steps_per_attempt
        self.reflections = []
        results, log = [], []
        for k in range(1, self.attempts + 1):
            if k > 1:
                checks.restore_workspace(self.tools.root, snapshot)
            res = super().run(task)
            passed, feedback = self._evaluate(res, k)
            entry = {"attempt": k, "steps": res.steps, "stop": res.stop_reason, "evaluator_pass": passed}
            results.append(res)
            log.append(entry)
            if passed:
                break
            if k < self.attempts:
                reflection = self._reflect(task, feedback)
                self.reflections.append(reflection)
                entry["reflection"] = reflection[:500]
        last = results[-1]
        last.steps = sum(r.steps for r in results)              # attempts share ONE llm client: usage is cumulative
        last.wall_clock_s = round(sum(r.wall_clock_s for r in results), 2)
        last.tool_calls = sum(r.tool_calls for r in results)
        last.tool_errors = sum(r.tool_errors for r in results)
        last.peak_context_tokens = max(r.peak_context_tokens for r in results)
        last.policy_stats = {**last.policy_stats, "attempts": len(log), "attempt_log": log, "mode": self.name}
        return last


LOOPS[ReactThought.name] = ReactThought
LOOPS[Reflexion.name] = Reflexion
