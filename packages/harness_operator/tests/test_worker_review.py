"""Cold goal-only traversal through a fresh shipped stdio process."""

import asyncio
import shutil

from launch_support import owner_command, stdio_session

from harness_api import DATABASE_PATH, GoalAPI, WorkAPI
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad",)
CITIES = "København\nAarhus\nOdense\nAalborg\nEsbjerg\n"
BRIEF = "Write cities.txt containing København, Aarhus, Odense, Aalborg, Esbjerg, one per line in that order, with a final newline."


def prepare_review_owner(owner, attempt_id, scratch):
    owner.mkdir(exist_ok=True)
    operator = owner_command(owner, "register", "Builder")
    goal = owner_command(owner, "goal", "create", "--title", "Deliver a city list")
    item = owner_command(
        owner,
        "work",
        "create",
        "--goal-id",
        goal["id"],
        "--revision",
        1,
        "--operator-id",
        operator["id"],
        "--brief",
        BRIEF,
    )
    owner_command(owner, "work", "prepare", item["id"], "--attempt-id", attempt_id)
    work = WorkAPI(owner / DATABASE_PATH)
    work.set_scratch(attempt_id, scratch)
    return work, goal, item


def test_goal_only_stdio_review_uses_saved_artifact_and_audit(tmp_path, cluster):
    owner, scratch = tmp_path / "owner", tmp_path / "scratch"
    scratch.mkdir()
    work, goal, item = prepare_review_owner(owner, "original", scratch)
    work.bind_attempt_execution("original", cluster[0].address, "original-job")
    work.grant_attempt("original", "dummy")
    (scratch / "cities.txt").write_text(CITIES)
    first = work.submit_work_result("original", "dummy", "cities.txt")
    (scratch / "cities.txt").write_text("Changed scratch is not the delivery")
    shutil.rmtree(scratch)
    work.mark_scratch_cleaned("original")
    work.revoke_attempt_grant("original")
    work.create_attempt("newer", item["id"])
    newer = tmp_path / "newer"
    newer.mkdir()
    work.set_scratch("newer", newer)
    work.grant_attempt("newer", "newer-credential")
    (newer / "cities.txt").write_text("Incomplete\n")
    second = work.submit_work_result("newer", "newer-credential", "cities.txt")
    goals = GoalAPI(work.database_path)
    run = goals.start_run()
    args = operator_mcp_arguments(workspace=owner, run_id=run["id"])

    async def review():
        async with stdio_session(args) as session:
            tools = {t.name: t for t in (await session.list_tools()).tools}
            assert {
                "get_goal_work",
                "inspect_attempt_execution",
                "read_work_artifact",
            } <= tools.keys()
            assert "launch_attempt" not in tools and "complete_goal" not in tools
            for name in (
                "get_goal_work",
                "inspect_attempt_execution",
                "read_work_artifact",
            ):
                assert tools[name].annotations.readOnlyHint
                assert tools[name].inputSchema["additionalProperties"] is False
            discovered = await session.call_tool(
                "get_goal_work", {"goal_id": goal["id"]}
            )
            assert not discovered.isError
            entries = discovered.structuredContent["items"][0]["attempts"]
            assert [a["artifact"]["id"] for a in entries] == [first["id"], second["id"]]
            assert discovered.structuredContent["items"][0]["brief"] == BRIEF
            observed = await session.call_tool(
                "inspect_attempt_execution", {"attempt_id": entries[0]["id"]}
            )
            assert (
                not observed.isError
                and observed.structuredContent["inspection"]["availability"]
                == "missing"
            )
            for entry, expected in zip(entries, [CITIES, "Incomplete\n"], strict=True):
                content = await session.call_tool(
                    "read_work_artifact", {"artifact_id": entry["artifact"]["id"]}
                )
                assert not content.isError
                assert content.structuredContent["text"] == expected
                assert content.structuredContent["artifact"] == entry["artifact"]
            denied = await session.call_tool(
                "read_work_artifact",
                {"artifact_id": first["id"], "path": "/runtime/credential"},
            )
            assert denied.isError
            missing = await session.call_tool(
                "read_work_artifact", {"artifact_id": 9999}
            )
            assert missing.isError

    asyncio.run(review())
    saved = goals.get_run(run["id"])
    assert [c["outcome"] for c in saved["calls"]] == ["returned"] * 4 + ["denied"] * 2
    assert saved["calls"][2]["work_read"]["artifact"] == first
    assert "text" not in saved["calls"][2]["work_read"]
    assert saved["calls"][3]["work_read"]["artifact"] == second
    assert saved["calls"][1]["work_read"]["inspection"]["availability"] == "missing"
    assert (
        goals.get_goal(goal["id"])["revision"] == 1
        and goals.get_goal(goal["id"])["status"] == goal["status"]
    )
    assert (
        len(work.list_artifacts(goal["id"])) == 2
        and work.get_attempt_launch("original") is None
    )
    assert not cluster[2] and not cluster[4]["deletes"]
    before = saved

    async def standalone():
        async with stdio_session(operator_mcp_arguments(workspace=owner)) as session:
            assert not {
                "get_goal_work",
                "inspect_attempt_execution",
                "read_work_artifact",
            } & {t.name for t in (await session.list_tools()).tools}
            for tool, arguments in [
                ("get_goal_work", {"goal_id": goal["id"]}),
                ("inspect_attempt_execution", {"attempt_id": "original"}),
                ("read_work_artifact", {"artifact_id": first["id"]}),
            ]:
                assert (await session.call_tool(tool, arguments)).isError

    cluster[4]["reads"].clear()
    asyncio.run(standalone())
    assert goals.get_run(run["id"]) == before and not cluster[4]["reads"]
    assert goals.start_run()["id"] == run["id"] + 1
