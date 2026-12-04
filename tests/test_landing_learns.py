"""Behavior of the task-context concept: review gates, source integrity, and
independent feedback. These checks exercise the pure state used by the demo."""
from tests.node_ts import needs_node, run_ts

MOD = "components/landing/learns.ts"


@needs_node
def test_brief_requires_acceptance_and_existing_context_survives_dismissal():
    got = run_ts(MOD, """
      return m.TASKS.map(task => ({
        base: task.parts.filter(p => !p.proposed).map(p => p.id),
        pending: m.contextFor(task, null).map(p => p.id),
        skipped: m.contextFor(task, "skip").map(p => p.id),
        accepted: m.contextFor(task, "use").map(p => p.id),
        proposals: task.parts.filter(p => p.proposed).map(p => p.id),
      }));
    """)
    for task in got:
        assert task["pending"] == task["skipped"] == task["base"]
        assert set(task["accepted"]) == set(task["base"] + task["proposals"])
        assert task["proposals"]


@needs_node
def test_acceptance_adds_only_the_current_briefs_tokens_without_changing_sources():
    got = run_ts(MOD, """
      const before = JSON.stringify(m.TASKS);
      const totals = m.TASKS.map(task => ({
        pending: m.tokensFor(task, null), skip: m.tokensFor(task, "skip"),
        use: m.tokensFor(task, "use"),
        expected: task.parts.filter(p => p.proposed).reduce((n,p) => n + p.tokens, 0),
      }));
      return { totals, unchanged: before === JSON.stringify(m.TASKS) };
    """)
    assert got["unchanged"]
    for task in got["totals"]:
        assert task["pending"] == task["skip"]
        assert task["use"] - task["pending"] == task["expected"] > 0


@needs_node
def test_feedback_is_scoped_and_independent_across_tasks():
    got = run_ts(MOD, """
      const count = answers => m.LESSONS.map(l => m.tally(l, answers));
      return {
        before: count({}),
        first: count({ refunds: "use" }),
        both: count({ refunds: "use", settings: "skip" }),
        resetFirst: count({ refunds: null, settings: "skip" }),
        unrelated: count({ unknownTask: "use" }),
      };
    """)
    a, b = got["before"]
    assert got["first"] == [{"yes": a["yes"] + 1, "no": 0}, b]
    assert got["both"] == [{"yes": a["yes"] + 1, "no": 0}, {"yes": b["yes"], "no": 1}]
    assert got["resetFirst"] == [a, {"yes": b["yes"], "no": 1}]
    assert got["unrelated"] == got["before"]


@needs_node
def test_different_tasks_propose_different_evidence_with_provenance():
    got = run_ts(MOD, "return m.TASKS.map(t => ({ sources: t.sources, leftOut: t.leftOut }));")
    assert len(got) >= 2
    quotes = []
    for task in got:
        assert {s["origin"] for s in task["sources"]} == {"project", "approved"}
        assert all(s["path"] and s["quote"] for s in task["sources"])
        assert task["leftOut"]
        quotes.append({s["quote"] for s in task["sources"]})
    assert not quotes[0].intersection(quotes[1])


@needs_node
def test_scan_finishes_after_reaching_the_proposed_brief():
    got = run_ts(MOD, """
      return m.TASKS.map(t => ({
        target: m.targetOf(t.parts), proposed: t.parts.findIndex(p => p.proposed),
        scan: m.scanMs(t.parts), play: m.playMs(t.parts),
        expected: m.targetOf(t.parts) * m.STEP_MS + m.HOLD_MS,
        flag: m.FLAG_MS,
      }));
    """)
    for task in got:
        assert task["target"] == task["proposed"] >= 0
        assert task["scan"] == task["expected"]
        assert task["play"] == task["scan"] + task["flag"]
