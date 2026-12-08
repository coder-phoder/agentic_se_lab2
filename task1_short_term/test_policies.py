"""Offline checks for the Task 1 policies (free: uses the fake model, no gateway).

    python -m pytest task1_short_term/test_policies.py -q

What is checked:
  - every policy keeps the head (system prompt + task) and never separates a tool call from its result
    (the same check the gateway / fake model applies: common.fake_model.check_messages)
  - P1 keeps exactly the last k steps
  - P2 keeps every step, shrinks observations and replaces duplicated file reads
  - P3 compacts above the threshold, the summary has STATE / NEXT STEPS / LEARNINGS, the history is
    replaced in place, and the notes file (scratchpad) is back in the context after compaction
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.fake_model import check_messages  # noqa: E402
from common.llm_client import LLMClient  # noqa: E402
from mini_agent.policies import POLICIES, Message, PolicyContext  # noqa: E402

import task1_short_term.policies as task1  # noqa: E402,F401  (registers the policies)

FILE_TEXT = "\n".join(f"{i:>5} | line {i} of some python file with content" for i in range(1, 121))


def build_messages(steps: int, read_same_file: bool = False) -> list[Message]:
    messages = [Message(role="system", content="You are an agent.", kind="system"),
                Message(role="user", content="TASK-ID: t\nFind things.", kind="task")]
    for step in range(1, steps + 1):
        path = "src/a.py" if read_same_file else f"src/file_{step}.py"
        call = {"id": f"call_{step}", "type": "function",
                "function": {"name": "read_file", "arguments": json.dumps({"path": path})}}
        messages.append(Message(role="assistant", content=None, kind="assistant", tool_calls=[call], step=step))
        content = json.dumps({"ok": True, "output": {"path": path, "start_line": 1, "content": FILE_TEXT}})
        messages.append(Message(role="tool", content=content, kind="observation", tool_call_id=f"call_{step}",
                                step=step))
    return messages


def make_ctx(tmp_path: Path, notes: str = "") -> PolicyContext:
    notes_file = tmp_path / "notes.md"
    notes_file.write_text(notes, encoding="utf-8")
    llm = LLMClient(model="fake:explore", log_path=tmp_path / "llm.jsonl", cache_mode="off")
    return PolicyContext(llm=llm, notes_read=lambda: notes_file.read_text(encoding="utf-8"),
                         notes_write=lambda text: notes_file.write_text(text, encoding="utf-8"), log=llm.log)


def api(messages: list[Message]) -> list[dict]:
    return [m.to_api() for m in messages]


def test_all_registered():
    for name in ("full_replay", "sliding_window", "observation_shaping", "compaction"):
        assert name in POLICIES


def test_sliding_window_keeps_last_k(tmp_path):
    messages = build_messages(10)
    policy = POLICIES["sliding_window"](make_ctx(tmp_path), keep_last=3, max_context=None)
    sent = policy.prepare(messages, 11)
    check_messages(api(sent))
    assert sent[0].kind == "system" and sent[1].kind == "task"
    assert sorted({m.step for m in sent[2:]}) == [8, 9, 10]
    assert len(messages) == 22                      # history untouched
    assert policy.stats()["max_steps_dropped"] == 7


def test_observation_shaping_keeps_steps_and_shrinks(tmp_path):
    messages = build_messages(6)
    policy = POLICIES["observation_shaping"](make_ctx(tmp_path))
    sent = policy.prepare(messages, 7)
    check_messages(api(sent))
    assert {m.step for m in sent if m.role == "tool"} == {1, 2, 3, 4, 5, 6}
    assert sum(m.tokens for m in sent) < sum(m.tokens for m in messages)
    assert messages[3].content.startswith('{"ok"')  # original history unchanged


def test_observation_shaping_removes_duplicate_reads(tmp_path):
    messages = build_messages(4, read_same_file=True)
    policy = POLICIES["observation_shaping"](make_ctx(tmp_path))
    sent = policy.prepare(messages, 5)
    tools = [m for m in sent if m.role == "tool"]
    assert sum("duplicate" in m.content for m in tools) == 3
    assert "duplicate" not in tools[-1].content


def test_compaction_summary_and_scratchpad_survive(tmp_path):
    ctx = make_ctx(tmp_path, notes="CONFIRMED: src/lumen/transforms/foo.py matches")
    policy = POLICIES["compaction"](ctx, threshold=1500)
    messages = build_messages(8)
    sent = policy.prepare(messages, 9)
    check_messages(api(sent))
    assert policy.stats()["compactions"] == 1
    kinds = [m.kind for m in messages]
    assert kinds[:2] == ["system", "task"] and "policy_note" in kinds
    assert "assistant" not in kinds and "observation" not in kinds       # dropped for good (in place)
    summary = next(m for m in messages if m.kind == "summary").content
    for field_name in ("STATE:", "NEXT STEPS:", "LEARNINGS:"):
        assert field_name in summary
    scratch = next(m for m in messages if m.kind == "scratchpad").content
    assert "src/lumen/transforms/foo.py" in scratch
    log = [json.loads(line) for line in (tmp_path / "llm.jsonl").read_text().splitlines()]
    assert any(e.get("type") == "compaction" for e in log)
    assert any(e.get("tag") == "compaction" for e in log)                 # the summary call is logged


def test_compaction_not_below_threshold(tmp_path):
    policy = POLICIES["compaction"](make_ctx(tmp_path), threshold=100_000)
    messages = build_messages(3)
    sent = policy.prepare(messages, 4)
    check_messages(api(sent))
    assert policy.stats()["compactions"] == 0
    assert len([m for m in sent if m.role == "tool"]) == 3
