"""Task preparation uses the existing chat/terminal, with isolated draft briefs."""
from tests.node_ts import needs_node, run_ts

MOD = "components/landing/taskBrief.ts"


@needs_node
def test_task_and_reviewer_choices_are_independent_and_resettable():
    got = run_ts(MOD, """
      const start = m.initialBrief();
      const snapshot = JSON.stringify(start);
      const task = m.changeBrief(start, {choice:"use"});
      const reviewer = m.changeBrief(task, {target:"reviewer"});
      const skipped = m.changeBrief(reviewer, {choice:"skip"});
      const removed = m.changeBrief(skipped, {target:"task", choice:null});
      return {start, task, reviewer, skipped, removed, unchanged:snapshot===JSON.stringify(start)};
    """)
    assert got["unchanged"]
    assert got["start"]["choices"] == {"task": None, "reviewer": None}
    assert got["task"]["choices"] == got["reviewer"]["choices"] == {"task": "use", "reviewer": None}
    assert got["skipped"]["choices"] == {"task": "use", "reviewer": "skip"}
    assert got["removed"]["choices"] == {"task": None, "reviewer": "skip"}


@needs_node
def test_plugin_commands_resolve_only_explicit_supported_actions():
    got = run_ts(MOD, """
      return [m.PREPARE, `${m.PREPARE} reviewer`, `${m.PREPARE} use`, `${m.PREPARE} skip`,
        `${m.PREPARE} task`, `${m.PREPARE} use extra`, `${m.PREPARE} shell`, "hello"].map(m.briefCommand);
    """)
    assert got == [{"target":"task"}, {"target":"reviewer"}, {"choice":"use"}, {"choice":"skip"},
                   {"target":"task"}, None, None, None]


@needs_node
def test_each_surface_uses_its_existing_project_and_retains_original_sources():
    got = run_ts(MOD, """
      const start=m.initialBrief();
      const before=JSON.stringify(m.BRIEFS);
      const pending=m.briefText("plugin",start);
      const used=m.briefText("plugin",m.changeBrief(start,{choice:"use"}));
      const skipped=m.briefText("plugin",m.changeBrief(start,{choice:"skip"}));
      return {pending, used, skipped, unchanged:before===JSON.stringify(m.BRIEFS),
        app:m.briefText("app",start), sources:m.BRIEFS.plugin.task.sources};
    """)
    assert got["unchanged"]
    assert "outside context until accepted" in got["pending"]
    assert "tokens queued" in got["used"] and "Nothing sent" in got["used"]
    assert "Existing context stays unchanged" in got["skipped"]
    assert "test/helpers/clock.ts" in got["app"] and "v2 response shape" in got["pending"]
    for source in got["sources"]:
        assert source["name"] in got["used"] and source["quote"] in got["used"]


@needs_node
def test_run_requires_review_and_preserves_rules_even_when_the_brief_is_skipped():
    got = run_ts(MOD, """
      return ["app", "plugin"].map(scope => {
        const start=m.initialBrief();
        const pending=m.changeBrief(start,{run:true},scope);
        const used=m.changeBrief(m.changeBrief(start,{choice:"use"}),{run:true},scope);
        const skipped=m.changeBrief(m.changeBrief(start,{choice:"skip"}),{run:true},scope);
        return {pending:pending.runs, used:used.runs[0], skipped:skipped.runs[0]};
      });
    """)
    for scope in got:
        assert scope["pending"] == []
        assert len(scope["used"]["sources"]) == 2
        assert scope["skipped"]["sources"] == []
        assert scope["skipped"]["tokens"] == 0
        assert scope["used"]["rules"] == scope["skipped"]["rules"]
        assert scope["used"]["result"] != scope["skipped"]["result"]
        assert scope["used"]["included"] is True
        assert scope["skipped"]["included"] is False


@needs_node
def test_recorded_request_is_immutable_and_cannot_be_run_or_rewritten_twice():
    got = run_ts(MOD, """
      const start=m.changeBrief(m.initialBrief(),{choice:"use"});
      const before=JSON.stringify(start);
      const ran=m.changeBrief(start,{run:true});
      const snapshot=JSON.stringify(ran);
      const twice=m.changeBrief(ran,{run:true});
      const edit=m.changeBrief(ran,{choice:"skip"});
      return {unmutated:before===JSON.stringify(start), one:ran.runs.length,
        twice:twice.runs.length, unchanged:snapshot===JSON.stringify(edit)};
    """)
    assert got == {"unmutated": True, "one": 1, "twice": 1, "unchanged": True}


@needs_node
def test_reviewer_receives_this_tasks_result_with_open_verification_attached():
    got = run_ts(MOD, """
      let s=m.changeBrief(m.initialBrief(),{choice:"use"});
      s=m.changeBrief(s,{run:true});
      const result=s.runs[0].result;
      s=m.changeBrief(s,{target:"reviewer"});
      const proposal=m.briefFor("app",s);
      s=m.changeBrief(s,{choice:"use"});
      s=m.changeBrief(s,{run:true});
      return {result,proposal,review:s.runs[1]};
    """)
    assert got["proposal"]["sources"][1]["quote"] == got["result"]
    assert "full-suite verification is still open" in got["result"]
    assert "Review stays open" in got["review"]["result"]
    assert got["review"]["target"] == "reviewer"
    assert "full exploration" in got["proposal"]["leftOut"]


@needs_node
def test_related_task_uses_recorded_work_and_retains_task_scoped_feedback():
    got = run_ts(MOD, """
      const start=m.initialBrief();
      const early=m.changeBrief(start,{next:true});
      let kept=m.changeBrief(start,{choice:"use"});
      kept=m.changeBrief(kept,{choice:"use"});
      const feedback=m.feedbackLine(kept);
      kept=m.changeBrief(kept,{run:true});
      const result=kept.runs[0].result;
      kept=m.changeBrief(kept,{next:true});
      let skipped=m.changeBrief(start,{choice:"skip"});
      skipped=m.changeBrief(skipped,{run:true});
      skipped=m.changeBrief(skipped,{next:true});
      return {early:early.taskIndex,kept,feedback,result,
        proposal:m.briefFor("app",kept), skipProposal:m.briefFor("app",skipped)};
    """)
    assert got["early"] == 0
    assert got["kept"]["taskIndex"] == 1
    assert got["kept"]["choices"] == {"task": None, "reviewer": None}
    assert got["kept"]["decisions"]["0-task"] == "use"
    assert "4 related briefs kept" in got["feedback"]
    assert got["proposal"]["sources"][1]["quote"] == got["result"]
    assert "progress bar" in got["proposal"]["title"]
    assert "does not become a global rule" in got["skipProposal"]["why"]


@needs_node
def test_automatic_delivery_waits_1500ms_and_holds_until_the_agent_and_review_are_done():
    got = run_ts(MOD, """
      const q=new m.BriefDelivery(); q.stage("task-0",100);
      const early=q.claim(1599,false,false);
      const thinking=q.claim(1600,true,false);
      const reviewing=q.claim(2000,false,true);
      const send=q.claim(2400,false,false);
      return {delay:m.BRIEF_SEND_DELAY,early,thinking,reviewing,send,
        duplicate:q.claim(2500,false,false)};
    """)
    assert got == {"delay": 1500, "early": False, "thinking": False,
                   "reviewing": False, "send": True, "duplicate": False}


@needs_node
def test_removing_or_replacing_a_staged_draft_invalidates_its_deadline():
    got = run_ts(MOD, """
      const q=new m.BriefDelivery(); q.stage("task-0",0);
      q.stage(null,500);
      const removed=q.claim(2000,false,false);
      q.stage("reviewer-0",2100);
      const replacementEarly=q.claim(3599,false,false);
      const replacement=q.claim(3600,false,false);
      q.stage(null,3700); q.stage("reviewer-0",4000);
      return {removed,replacementEarly,replacement,rearmedEarly:q.claim(5499,false,false),
        rearmed:q.claim(5500,false,false)};
    """)
    assert got == {"removed": False, "replacementEarly": False, "replacement": True,
                   "rearmedEarly": False, "rearmed": True}


@needs_node
def test_duplicate_acceptance_keeps_the_deadline_and_a_busy_race_can_retry():
    got = run_ts(MOD, """
      const q=new m.BriefDelivery(); q.stage("task-0",0); q.stage("task-0",800);
      const first=q.claim(1500,false,false);
      q.retry();
      return {first,retry:q.claim(1600,false,false),duplicate:q.claim(1700,false,false)};
    """)
    assert got == {"first": True, "retry": True, "duplicate": False}
