"""Task 1 - short-term memory: three context policies for the mini agent.

P0  full_replay          provided baseline (mini_agent/policies.py), not redefined here
P1  sliding_window       system prompt + task + the last k steps
P2  observation_shaping  every step, but tool results rewritten into short structured text
P3  compaction           above a token threshold the model writes a summary (STATE / NEXT STEPS /
                         LEARNINGS), everything before it is dropped, and the agent's notes file
                         (scratchpad) is re-read and put back into the context

Load with:
    python -m mini_agent.runner explore --policy sliding_window \
        --extra-modules task1_short_term/policies.py

None of the classes changes the agent loop or tools.py. P1 and P2 only return filtered/shortened
copies (the history stays complete). P3 changes the history in place (messages[:] = ...), which is
what makes compaction permanent.
"""

from __future__ import annotations

import dataclasses
import json
import re
from typing import Any

from common.llm_client import count_tokens, tools_tokens
from mini_agent.policies import POLICIES, ContextPolicy, Message
from mini_agent.tools import TOOL_SPECS

# Kinds that always stay in the context ("the head" of the conversation).
HEAD_KINDS = {"system", "memory", "task", "policy_note"}


def schema_tokens() -> int:
    """Tokens of the tool schemas, counted exactly like the agent counts them (agent.py)."""
    schemas = [{"type": "function", "function": {"name": n, "description": d, "parameters": p}}
               for n, (d, p) in TOOL_SPECS.items()]
    return tools_tokens(schemas)


def context_tokens(messages: list[Message]) -> int:
    """Size of a request as the agent measures it against --context-limit."""
    return sum(m.tokens for m in messages) + schema_tokens()


def split_head(messages: list[Message]) -> tuple[list[Message], list[Message]]:
    """Head = system/memory/task messages before the first step; body = everything else."""
    head, body = [], []
    for m in messages:
        if not body and m.step == 0 and m.kind in HEAD_KINDS:
            head.append(m)
        else:
            body.append(m)
    return head, body


def steps_of(body: list[Message]) -> list[int]:
    """Step numbers in order of appearance (one step = one model call + its tool results)."""
    seen: list[int] = []
    for m in body:
        if m.step not in seen:
            seen.append(m.step)
    return seen


def tool_names(messages: list[Message]) -> dict[str, tuple[str, dict]]:
    """tool_call_id -> (tool name, parsed arguments), taken from the assistant messages."""
    names: dict[str, tuple[str, dict]] = {}
    for m in messages:
        for call in m.tool_calls:
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            names[call["id"]] = (call["function"]["name"], args if isinstance(args, dict) else {})
    return names


# =========================================================================== P1 sliding window

class SlidingWindow(ContextPolicy):
    """P1: keep the head (system prompt, task) and the last `keep_last` steps.

    What is dropped: every assistant message and every tool result of the steps before the window.
    The drop is not permanent (the history stays complete); it only affects the request.
    Steps are cut along step boundaries, so a tool call never loses its result.

    Optional guard (`max_context`, default 7600): if the window still does not fit, more of the oldest
    steps inside the window are dropped, but the newest step is always kept. If the newest step alone
    does not fit, the request is sent as it is and the agent stops with context_limit (that is a real
    limitation of P1, not hidden).
    """

    name = "sliding_window"

    def __init__(self, ctx, keep_last: int = 4, max_context: int | None = 7600, **options: Any) -> None:
        super().__init__(ctx, **options)
        self.keep_last = int(keep_last)
        self.max_context = max_context
        self.calls = 0
        self.calls_with_drop = 0
        self.max_steps_dropped = 0
        self.guard_drops = 0

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        self.calls += 1
        head, body = split_head(messages)
        steps = steps_of(body)
        window = steps[-self.keep_last:] if self.keep_last > 0 else []
        while self.max_context and len(window) > 1 and \
                context_tokens(head + [m for m in body if m.step in window]) > self.max_context:
            window = window[1:]
            self.guard_drops += 1
        kept = [m for m in body if m.step in window]
        dropped = len(steps) - len(window)
        if dropped:
            self.calls_with_drop += 1
            self.max_steps_dropped = max(self.max_steps_dropped, dropped)
        return head + kept

    def stats(self) -> dict:
        return {"policy": self.name, "keep_last": self.keep_last, "max_context": self.max_context,
                "calls": self.calls, "calls_with_drop": self.calls_with_drop,
                "max_steps_dropped": self.max_steps_dropped, "guard_drops": self.guard_drops}


# =========================================================================== P2 observation shaping

def _cap(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 40)].rstrip() + f"\n[... {len(text) - limit + 40} chars cut by policy]"


def shape_observation(tool: str, args: dict, raw: str, limit: int) -> str:
    """Rewrites one tool result (JSON from tools.py) into short plain text of at most `limit` chars."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return _cap(raw or "", limit)
    if not isinstance(data, dict):
        return _cap(raw, limit)
    if not data.get("ok", True):
        return _cap(f"{tool} ERROR: {data.get('error')}", limit)
    out = data.get("output")
    cut = " (tool output was already truncated)" if data.get("truncated") else ""

    if tool == "read_file" and isinstance(out, dict):
        lines = []
        for line in str(out.get("content", "")).splitlines():
            number, _, text = line.partition(" | ")
            if text.strip():                       # blank lines carry no information
                lines.append(f"{number.strip()}|{text.rstrip()}")
        note = " [file continues]" if out.get("note") else ""
        return _cap(f"read_file {out.get('path')} from line {out.get('start_line', 1)}{note}{cut}:\n"
                    + "\n".join(lines), limit)

    if tool == "list_files" and isinstance(out, dict):
        groups: dict[str, list[str]] = {}
        for path in out.get("files", []):
            folder, _, name = path.rpartition("/")
            groups.setdefault(folder or ".", []).append(name)
        body = "\n".join(f"{folder}/: {', '.join(names)}" for folder, names in groups.items())
        return _cap(f"list_files ({out.get('count')} files){cut}:\n{body}", limit)

    if tool == "search_code" and isinstance(out, dict):
        groups = {}
        for match in out.get("matches", []):
            path, _, rest = match.partition(":")
            number, _, text = rest.partition(":")
            groups.setdefault(path, []).append(f"{number}: {text.strip()}")
        body = "\n".join(f"{p}\n  " + "\n  ".join(hits) for p, hits in groups.items())
        return _cap(f"search_code {args.get('pattern')!r}: {out.get('total_matches')} matches in "
                    f"{len(groups)} files{cut}\n{body}", limit)

    if tool == "run_command" and isinstance(out, dict):
        lines = [l for l in str(out.get("output", "")).splitlines() if l.strip()]
        tail = "\n".join(lines[-25:])             # test runners print the summary at the end
        return _cap(f"run_command {args.get('command')!r} exit={out.get('exit_code')}{cut}:\n{tail}", limit)

    if tool == "notes_read" and isinstance(out, dict):
        return _cap("notes:\n" + str(out.get("notes", "")), max(limit, 2000))   # notes are never shrunk much

    text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
    return _cap(f"{tool}: {text}", limit)


class ObservationShaping(ContextPolicy):
    """P2: keep every step, but shrink what the tools returned.

    - every tool result becomes short plain text instead of JSON (no escaped newlines, no line-number
      padding, no blank lines; list_files grouped per folder; search_code grouped per file;
      run_command keeps exit code and the last 25 lines)
    - duplicated file content: if the same file range was read again later, the older copy is replaced
      by a one-line pointer to the newer read
    - caps: the last `recent_steps` steps share `recent_chars` characters per step; older observations
      get `old_chars` characters each
    - guard: if the request still exceeds `max_context` tokens, the older caps are lowered step by step
      (600 -> 250 -> 100 chars). Nothing is ever deleted, every step stays visible.
    Only copies are returned: the full history (and the log of what really came back) stays intact.
    """

    name = "observation_shaping"

    def __init__(self, ctx, recent_steps: int = 2, recent_chars: int = 9000, old_chars: int = 600,
                 max_context: int = 7600, **options: Any) -> None:
        super().__init__(ctx, **options)
        self.recent_steps = int(recent_steps)
        self.recent_chars = int(recent_chars)
        self.old_chars = int(old_chars)
        self.max_context = int(max_context)
        self.calls = 0
        self.raw_tokens = 0
        self.shaped_tokens = 0
        self.duplicates_removed = 0
        self.guard_levels_used = 0

    def _shape(self, messages: list[Message], old_cap: int) -> list[Message]:
        names = tool_names(messages)
        head, body = split_head(messages)
        steps = steps_of(body)
        recent = set(steps[-self.recent_steps:])
        obs_per_step: dict[int, int] = {}
        for m in body:
            if m.role == "tool":
                obs_per_step[m.step] = obs_per_step.get(m.step, 0) + 1

        # newest read of every (path, start_line): older reads of the same range are duplicates
        newest_read: dict[tuple, int] = {}
        for index, m in enumerate(body):
            tool, args = names.get(m.tool_call_id or "", ("", {}))
            if m.role == "tool" and tool == "read_file":
                newest_read[(args.get("path"), args.get("start_line", 1))] = index

        shaped: list[Message] = []
        for index, m in enumerate(body):
            if m.role != "tool":
                shaped.append(m)
                continue
            tool, args = names.get(m.tool_call_id or "", ("unknown", {}))
            key = (args.get("path"), args.get("start_line", 1))
            if tool == "read_file" and newest_read.get(key, index) != index:
                content = (f"read_file {args.get('path')}: duplicate, the same lines were read again later "
                           "(see the newer result)")
                self.duplicates_removed += 1
            else:
                limit = (max(600, self.recent_chars // max(1, obs_per_step.get(m.step, 1)))
                         if m.step in recent else old_cap)
                content = shape_observation(tool, args, m.content or "", limit)
            shaped.append(dataclasses.replace(m, content=content))
        return head + shaped

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        self.calls += 1
        result = self._shape(messages, self.old_chars)
        for level, cap in enumerate((250, 100), start=1):
            if context_tokens(result) <= self.max_context:
                break
            result = self._shape(messages, cap)
            self.guard_levels_used = max(self.guard_levels_used, level)
        self.raw_tokens += sum(m.tokens for m in messages if m.role == "tool")
        self.shaped_tokens += sum(m.tokens for m in result if m.role == "tool")
        return result

    def stats(self) -> dict:
        saved = 1 - self.shaped_tokens / self.raw_tokens if self.raw_tokens else 0.0
        return {"policy": self.name, "calls": self.calls, "observation_tokens_raw": self.raw_tokens,
                "observation_tokens_sent": self.shaped_tokens, "observation_savings": round(saved, 3),
                "duplicates_removed": self.duplicates_removed, "guard_levels_used": self.guard_levels_used,
                "recent_steps": self.recent_steps, "recent_chars": self.recent_chars, "old_chars": self.old_chars}


# =========================================================================== P3 compaction + scratchpad

SCRATCHPAD_INSTRUCTION = (
    "Context management is active: when your context gets full, older messages are replaced by a summary. "
    "Your notes file survives this. Whenever you confirm a fact you will need for the final answer "
    "(a file that matches, a value, a partial result list), save it with `notes_write` (it replaces the "
    "whole file, so always write the complete list). After a compaction your notes are shown to you again.")

SUMMARY_PROMPT = """You are compacting the working memory of a software engineering agent.
The transcript below will be DELETED. Only your summary and the agent's notes file stay.
Write the summary in exactly this format, with all three headings:

STATE: what the task is, what has been done and confirmed so far, with exact file paths, names and
values found (these are needed for the final answer). Include partial results lists completely.
NEXT STEPS: the concrete next actions (which files or patterns are still unchecked).
LEARNINGS: facts about the repository and the tools that avoid repeating mistakes.

Be specific and complete but short (at most 350 words). No other text.

=== TRANSCRIPT ===
"""

REQUIRED_FIELDS = ("STATE:", "NEXT STEPS:", "LEARNINGS:")


def render_transcript(messages: list[Message], obs_chars: int) -> str:
    """Plain-text version of the transcript for the summary call (tool results capped to obs_chars)."""
    names = tool_names(messages)
    lines: list[str] = []
    for m in messages:
        if m.kind == "system":
            continue
        if m.role == "tool":
            tool, args = names.get(m.tool_call_id or "", ("tool", {}))
            lines.append(f"[step {m.step}] RESULT of {tool}: " + shape_observation(tool, args, m.content or "",
                                                                                     obs_chars))
        elif m.role == "assistant":
            calls = ", ".join(f"{c['function']['name']}({c['function']['arguments']})" for c in m.tool_calls)
            text = (m.content or "").strip()
            lines.append(f"[step {m.step}] AGENT: {text} {('CALLS: ' + calls) if calls else ''}".strip())
        else:
            lines.append(f"[{m.kind or m.role}] {m.content}")
    return "\n".join(lines)


class Compaction(ContextPolicy):
    """P3: compaction above a token threshold, combined with a file-based scratchpad.

    - at the start a short instruction tells the agent to keep its findings in the notes file
      (`notes_write`), because the notes survive compaction
    - before a call whose context would exceed `threshold` tokens, the model is asked (side call, tag
      "compaction") for a summary with STATE / NEXT STEPS / LEARNINGS. Missing headings are added with
      "(not provided)", so the three required fields always exist (and are counted in stats)
    - the history is replaced in place: head + summary + scratchpad. Everything before is gone for good
    - the scratchpad message holds the current content of the notes file, read from disk right after
      the compaction (ctx.notes_read). That is how the notes survive
    - every compaction is logged ("type": "compaction") with the dropped messages, the summary and the
      notes, so the compaction loss can be analysed afterwards (compaction_report.py)
    The summary call is made with the same LLM client, so its tokens count into the task's usage.
    """

    name = "compaction"

    def __init__(self, ctx, threshold: int = 5500, summary_input_limit: int = 7000, notes_chars: int = 3000,
                 **options: Any) -> None:
        super().__init__(ctx, **options)
        self.threshold = int(threshold)
        self.summary_input_limit = int(summary_input_limit)
        self.notes_chars = int(notes_chars)
        self.compactions = 0
        self.missing_fields = 0
        self.summary_tokens: list[int] = []
        self.dropped_tokens = 0
        self.scratchpad_restored = 0
        self.instructed = False

    def _summarise(self, messages: list[Message]) -> tuple[str, int]:
        for obs_chars in (1500, 700, 300, 120):
            text = render_transcript(messages, obs_chars)
            if count_tokens(SUMMARY_PROMPT + text) <= self.summary_input_limit:
                break
        else:
            text = text[-self.summary_input_limit * 3:]   # keep the newest part (about 3 chars per token)
        answer = self.ctx.llm.chat([{"role": "user", "content": SUMMARY_PROMPT + text}], tag="compaction")
        summary = (answer.content or "").strip()
        missing = [f for f in REQUIRED_FIELDS if f not in summary]
        for field_name in missing:
            summary += f"\n{field_name} (not provided)"
        return summary, len(missing)

    def prepare(self, messages: list[Message], step: int) -> list[Message]:
        if not self.instructed:
            head, body = split_head(messages)
            messages[:] = head + [Message(role="user", content=SCRATCHPAD_INSTRUCTION, kind="policy_note")] + body
            self.instructed = True

        if context_tokens(messages) <= self.threshold:
            return list(messages)

        head, body = split_head(messages)
        if all(m.kind in ("summary", "scratchpad") for m in body):
            return list(messages)   # nothing new since the last compaction: compacting again cannot help
        summary, missing = self._summarise(messages)
        notes = (self.ctx.notes_read() or "").strip()
        self.compactions += 1
        self.missing_fields += missing
        self.summary_tokens.append(count_tokens(summary))
        self.dropped_tokens += sum(m.tokens for m in body)

        new_body = [Message(role="user", kind="summary", step=0,
                            content=f"[Compaction {self.compactions}: the earlier conversation was replaced by "
                                    f"this summary]\n{summary}")]
        if notes:
            shown = notes if len(notes) <= self.notes_chars else (
                notes[: self.notes_chars] + "\n[... notes continue, call notes_read for the rest]")
            new_body.append(Message(role="user", kind="scratchpad", step=0,
                                    content="Your notes file (scratchpad), re-read after compaction:\n" + shown))
            self.scratchpad_restored += 1
        self.ctx.log({"type": "compaction", "tag": f"step{step}", "compaction": self.compactions,
                      "context_before": context_tokens(messages),
                      "dropped_messages": [{"role": m.role, "kind": m.kind, "step": m.step,
                                            "tokens": m.tokens, "content": (m.content or "")[:4000],
                                            "tool_calls": m.tool_calls} for m in body],
                      "summary": summary, "missing_fields": missing, "notes": notes})
        messages[:] = head + new_body
        self.ctx.log({"type": "compaction_done", "compaction": self.compactions,
                      "context_after": context_tokens(messages)})
        return list(messages)

    def stats(self) -> dict:
        return {"policy": self.name, "threshold": self.threshold, "compactions": self.compactions,
                "missing_summary_fields": self.missing_fields, "summary_tokens": self.summary_tokens,
                "dropped_tokens": self.dropped_tokens, "scratchpad_restored": self.scratchpad_restored}


POLICIES[SlidingWindow.name] = SlidingWindow
POLICIES[ObservationShaping.name] = ObservationShaping
POLICIES[Compaction.name] = Compaction
