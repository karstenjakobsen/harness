"""Slice 32: the audit names the skills a worker received and why its calls were denied."""

import asyncio

from launch_support import call_named
from test_worker import worker_session

from harness_api import (
    DATABASE_PATH,
    GoalAPI,
    OperatorAPI,
    SkillAPI,
    SkillCatalog,
    SkillReference,
    SkillSource,
    WorkAPI,
)

MANIFEST = (
    "kind: skill\nid: handoff\nrevision: 1\nname: Handoff\n"
    "description: Save the requested file\nauthor: Owner\n"
)


def test_worker_skill_reads_and_denial_reasons_reach_the_audit_and_graph(tmp_path):
    path = tmp_path / DATABASE_PATH
    operator = OperatorAPI(path).register_operator("Builder")
    goals = GoalAPI(path)
    goal = goals.create_goal("Create cities.txt", status="active")
    SkillAPI(path).import_catalog(
        SkillCatalog("a" * 40, (SkillSource("skills/handoff", MANIFEST, "Submit."),))
    )
    work = WorkAPI(path)
    item = work.create_work_item(
        goal["id"],
        1,
        operator["id"],
        "Write cities.txt.",
        skills=[SkillReference(id="handoff", revision=1)],
    )
    attempt = work.create_attempt("city-worker", item["id"])["id"]
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    (scratch / "cities.txt").write_text("Aarhus\n")
    work.set_scratch(attempt, scratch)
    work.grant_attempt(attempt, "city-credential")

    async def worker():
        async with worker_session(work) as (session, _, _):
            for name, arguments, denied in (
                ("read_skill", {"id": "handoff", "revision": 1}, False),
                ("read_skill", {"id": "ponytail", "revision": 1}, True),
                ("submit_work_result", {"relative_path": "cities.txt"}, False),
                ("submit_work_result", {"relative_path": "other.txt"}, True),
                ("get_work_brief", {"unexpected": 1}, True),  # No code exists.
            ):
                assert (await session.call_tool(name, arguments)).isError is denied

    asyncio.run(worker())
    expected = [
        ("read_skill", None, [{"id": "handoff", "revision": 1}]),
        ("read_skill", "skill_not_in_catalog", None),
        ("submit_work_result", None, None),
        ("submit_work_result", "path_already_submitted", None),
        ("get_work_brief", None, None),
    ]

    def shape(calls):
        # The client's own tools/list for schema validation is not part of this case.
        return [
            (c["tool"], c["reason"], c["returned_skills"])
            for c in calls
            if c["tool"] != "tools/list"
        ]

    listed = call_named(tmp_path, "list_worker_calls", {"attempt_id": attempt})
    assert shape(listed["calls"]) == expected
    assert [c["outcome"] for c in listed["calls"]][-1] == "denied"

    (entry,) = [
        e
        for e in goals.get_goal_activity(goal["id"])["timeline"]
        if e.get("tool") == "list_worker_calls"
    ]
    saved = goals.get_run(entry["run_id"])["calls"][entry["sequence"] - 1]
    assert shape(saved["work_read"]["calls"]) == expected

    graph = call_named(tmp_path, "get_goal_graph", {"goal_id": goal["id"]})
    nodes = {n["id"]: n for n in graph["nodes"]}
    links = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
    worker_nodes = [n for n in nodes.values() if n["type"] == "worker_call"]
    assert shape(n["data"] for n in worker_nodes) == expected
    by_tool = {(n["data"]["tool"], n["data"]["reason"]): n["id"] for n in worker_nodes}
    assert (
        by_tool[("read_skill", None)],
        "skill:handoff:1",
        "returned_skill",
    ) in links
    assert not any(
        e[0] == by_tool[("read_skill", "skill_not_in_catalog")]
        and e[2] == "returned_skill"
        for e in links
    )
