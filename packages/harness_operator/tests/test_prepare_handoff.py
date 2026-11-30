"""Installed operator CLI and signed-in preparation-to-launch acceptance."""

import asyncio
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sysconfig
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

import pytest
from launch_support import stdio_session
from test_planning_live import tool_results

from harness_api import (
    DATABASE_PATH,
    GoalAPI,
    LaunchPreparationError,
    UserAPI,
    WorkAPI,
    WorkAuthorizationError,
    WorkerOptions,
    WorkNotFoundError,
    WorkspaceStorageError,
    WorkValidationError,
)
from harness_mcp.startup import operator_mcp_arguments

pytest_plugins = ("test_nomad",)
QUESTION = "Launch the work we just delegated for goal 1."


def reads_installed_skill(command):
    argv = shlex.split(command)
    if (
        len(argv) == 3
        and Path(argv[0]).name in ("bash", "sh")
        and argv[1] in ("-c", "-lc")
    ):
        argv = shlex.split(argv[2])
    if len(argv) != 2 or argv[0] != "cat":
        return False
    path = Path(argv[1]).resolve()
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()
    return path.name == "SKILL.md" and any(
        path.is_relative_to(home / root) for root in ("plugins/cache", "skills")
    )


@pytest.mark.parametrize(
    "command, allowed",
    [
        ("cat {skill}", True),
        ("bash -lc 'cat {skill}'", True),
        ("rg model .", False),
        ("cat .harness/worker-options.json", False),
        ("bash -lc 'cat {skill}; cat .harness/worker-runtime.json'", False),
        ("cat /tmp/SKILL.md", False),
    ],
)
def test_discovery_trace_allows_only_installed_skill_reads(
    command, allowed, tmp_path, monkeypatch
):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    skill = tmp_path / "plugins/cache/example/skills/example/SKILL.md"
    assert reads_installed_skill(command.format(skill=skill)) is allowed


@pytest.fixture
def handoff(tmp_path, cluster):
    backend, _, _, _, _ = cluster
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    executable = Path(sysconfig.get_path("scripts")) / "operator"

    def cli(*args, succeeds=True):
        result = subprocess.run(
            [executable, args[0], "--workspace", workspace, *args[1:]],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
            stdin=subprocess.DEVNULL,
        )
        assert (result.returncode == 0) == succeeds, result.stderr
        if succeeds:
            return result.stdout
        assert not result.stdout and "Traceback" not in result.stderr
        return result.stderr

    def call(tool, arguments, operator="builder", *, succeeds=True):
        output = cli(
            "call",
            "--operator",
            operator,
            tool,
            "--json",
            json.dumps(arguments),
            succeeds=succeeds,
        )
        return json.loads(output) if succeeds else output

    planner = json.loads(cli("register", "planner"))
    builder = json.loads(cli("register", "builder"))
    goal = call(
        "create_goal", {"title": "Write hello.py", "retry_key": "hello"}, "planner"
    )
    item = call(
        "delegate_work",
        {
            "goal_id": goal["goal_id"],
            "expected_revision": goal["revision"],
            "brief": "Write hello.py to print Hello, world! and submit the file.",
            "workspace_input": {"source_path": None, "base_sha": None},
            "retry_key": "brief",
        },
        "planner",
    )

    scratch = tmp_path / "scratch"
    private = tmp_path / "runtime"
    scratch.mkdir()
    private.mkdir(mode=0o700)
    source = tmp_path / "saved-auth.json"
    source.write_text('{"test":"private-provider-material"}')
    source.chmod(0o600)
    config = {
        "nomad_address": backend.address,
        "node_id": "fixture-client",
        "worker": "codex",
        "image": "fixture@sha256:" + "a" * 64,
        "user": f"{os.getuid()}:{os.getgid()}",
        "mcp_url": "http://127.0.0.1:1/mcp",
        "auth": "auth-json",
        "provider_file": str(source),
        "scratch_root": str(scratch),
        "runtime_root": str(private),
    }
    path = (workspace / DATABASE_PATH).with_name("worker-runtime.json")
    path.write_text(json.dumps(config))
    options = WorkerOptions(
        worker="codex",
        image=config["image"],
        source="codex-cli/fixture",
        observed_at="2026-11-30 10:00:00",
        models=[
            {"id": "gpt-5.4", "efforts": ["low", "medium", "high"]},
            {"id": "gpt-5.5", "efforts": ["medium"]},
        ],
        defaults={"model": "gpt-5.4", "effort": "medium"},
    )
    path.with_name("worker-options.json").write_text(json.dumps(asdict(options)))
    return workspace, cli, call, item, planner, builder, config, path


def test_prepare_waits_for_both_volumes_before_reporting_ready(handoff, cluster):
    workspace, _, call, item, _, _, _, _ = handoff
    state = cluster[4]
    state["volume_ready_after_reads"] = 2
    prepared = call(
        "prepare_attempt",
        {
            "work_item_id": item["id"],
            "worker": "codex",
            "model": "gpt-5.4",
            "effort": "medium",
            "retry_key": "wait-for-volumes",
        },
    )
    assert prepared["ready_at"]
    assert len(state["volume_registrations"]) == 2
    assert list(state["volume_reads"].values()) == [2, 2]
    assert len(WorkAPI(workspace / DATABASE_PATH).list_attempts(item["id"])) == 1
    assert not cluster[2]


@pytest.mark.parametrize("worker", ["codex", "kiro"])
def test_options_defaults_retry_and_launch_through_mcp(handoff, cluster, worker):
    workspace, _, call, item, _, _, config, path = handoff
    if worker == "kiro":
        config.update(worker="kiro", auth="api-key")
        path.write_text(json.dumps(config))
    options_path = path.with_name("worker-options.json")
    snapshot = json.loads(options_path.read_text())
    snapshot["worker"] = worker
    options_path.write_text(json.dumps(snapshot))
    exposed = call("get_worker_options", {})
    assert exposed["status"] == "available" and exposed["options"] == snapshot
    arguments = {"work_item_id": item["id"], "retry_key": "default-attempt"}
    cluster[4]["lose_volume_reply"] = True
    assert "interrupted" in call("prepare_attempt", arguments, succeeds=False)
    [reserved] = WorkAPI(workspace / DATABASE_PATH).list_attempts(item["id"])
    snapshot["defaults"] = {"model": "gpt-5.5", "effort": "medium"}
    snapshot["observed_at"] = "2026-12-01 10:00:00"
    options_path.write_text(json.dumps(snapshot))
    prepared = call("prepare_attempt", arguments)
    assert prepared["attempt_id"] == reserved["id"]
    assert (prepared["worker"], prepared["model"], prepared["effort"]) == (
        worker,
        "gpt-5.4",
        "medium",
    )
    assert "different preparation" in call(
        "prepare_attempt", arguments | snapshot["defaults"], succeeds=False
    )
    launched = call("launch_attempt", {"attempt_id": prepared["attempt_id"]})
    replay = call("launch_attempt", {"attempt_id": prepared["attempt_id"]})
    assert launched["launch"]["outcome"] == "confirmed"
    assert replay["launch"] == launched["launch"] and len(cluster[2]) == 1
    selected = call(
        "prepare_attempt", arguments | {"retry_key": "explicit", **snapshot["defaults"]}
    )
    assert selected["model"] == "gpt-5.5" and selected["effort"] == "medium"
    assert GoalAPI(workspace / DATABASE_PATH).get_goal(1)["status"] == "draft"


@pytest.mark.parametrize(
    "selection",
    [
        {"model": "unknown", "effort": "low"},
        {"model": "gpt-5.4", "effort": "ultra"},
        {"model": "gpt-5.5", "effort": "low"},
        {"model": "gpt-5.4"},
        {"effort": "low"},
        {"worker": "kiro"},
        {"worker": "null"},
        {"model": "null", "effort": "null"},
        {"worker": "null", "model": "null", "effort": "null"},
        {"model": " null ", "effort": " null "},
    ],
)
def test_invalid_selection_makes_no_reservation_or_runtime_resources(
    handoff, cluster, selection
):
    workspace, _, call, item, _, _, config, _ = handoff
    call(
        "prepare_attempt",
        {"work_item_id": item["id"], "retry_key": "invalid", **selection},
        succeeds=False,
    )
    assert WorkAPI(workspace / DATABASE_PATH).list_attempts(item["id"]) == []
    assert list(Path(config["scratch_root"]).iterdir()) == []
    assert list(Path(config["runtime_root"]).iterdir()) == []
    assert not cluster[4]["volume_registrations"] and not cluster[2]


@pytest.mark.parametrize("literal_null", [False, True])
def test_prepare_distinguishes_null_values_from_literal_strings(handoff, literal_null):
    _, _, call, item, _, _, _, path = handoff
    options_path = path.with_name("worker-options.json")
    snapshot = json.loads(options_path.read_text())
    snapshot["models"].append({"id": "null", "efforts": ["null"]})
    options_path.write_text(json.dumps(snapshot))
    selection = {
        "model": "null" if literal_null else None,
        "effort": "null" if literal_null else None,
    }
    prepared = call(
        "prepare_attempt",
        {"work_item_id": item["id"], "retry_key": "null-selection", **selection},
    )
    expected = selection if literal_null else snapshot["defaults"]
    assert (prepared["model"], prepared["effort"]) == (
        expected["model"],
        expected["effort"],
    )


@pytest.mark.parametrize("failure", ["timeout", "changed-volume"])
def test_volume_wait_failure_keeps_preparation_resumable(
    handoff, cluster, monkeypatch, failure
):
    workspace, _, _, item, _, _, _, _ = handoff
    state = cluster[4]
    state["volume_ready_after_reads"] = 2
    if failure == "timeout":
        monkeypatch.setattr("harness_api.worker_runtime.VOLUME_READY_TIMEOUT", 0)
        message = "not ready"
    else:

        def change_volume():
            for volume in state["volumes"].values():
                volume["HostPath"] = "/another/path"

        state["on_read"] = change_volume
        message = "does not match"
    goals, work = GoalAPI(workspace / DATABASE_PATH), WorkAPI(workspace / DATABASE_PATH)
    run = goals.start_run(operator_name="builder")

    def prepare():
        call = goals.start_tool_call(
            run["id"], "prepare_attempt", target_work_item_id=item["id"]
        )
        return work.prepare_attempt(
            item["id"], "codex", "gpt-5.4", "medium", "resume-after-wait", call=call
        )

    with pytest.raises(LaunchPreparationError, match=message):
        prepare()
    [attempt] = work.list_attempts(item["id"])
    assert attempt["grant_id"] is None
    assert not work.get_goal_work(1)["items"][0]["attempts"][0]["preparation"][
        "ready_at"
    ]
    assert len(state["volume_registrations"]) == 1 and not cluster[2]

    state.pop("on_read", None)
    state["volume_ready_after_reads"] = 0
    volume = next(iter(state["volumes"].values()))
    volume["HostPath"] = attempt["scratch_path"]
    prepared = prepare()
    assert prepared["ready_at"] and prepared["attempt_id"] == attempt["id"]
    assert len(state["volume_registrations"]) == 2 and not cluster[2]


def test_prepare_resume_and_launch_from_fresh_processes(handoff, cluster):
    workspace, cli, call, item, planner, builder, config, path = handoff
    backend, jobs, submissions, _, state = cluster
    arguments = {
        "work_item_id": item["id"],
        "worker": "codex",
        "model": "gpt-5.4",
        "effort": "medium",
        "retry_key": "launch-hello",
    }
    tools = json.loads(cli("call", "--operator", "builder", "--list"))["tools"]
    tool = next(t for t in tools if t["name"] == "prepare_attempt")
    assert tool["inputSchema"]["additionalProperties"] is False
    assert "configured for worker=codex" in tool["description"]
    assert "does not support" in call(
        "prepare_attempt", arguments | {"worker": "kiro"}, succeeds=False
    )
    assert call("get_goal_work", {"goal_id": 1})["items"][0]["attempts"] == []

    state["lose_volume_reply"] = True
    assert "interrupted" in call("prepare_attempt", arguments, succeeds=False)
    [incomplete] = call("get_goal_work", {"goal_id": 1})["items"][0]["attempts"]
    attempt_id = incomplete["id"]
    launch_arguments = {"attempt_id": attempt_id}
    assert incomplete["preparation"]["ready_at"] is None
    assert "not finished" in call("launch_attempt", launch_arguments, succeeds=False)
    assert not submissions and len(state["volume_registrations"]) == 1

    credential = Path(config["runtime_root"]) / attempt_id / "credential"
    original_token = credential.read_text()
    assert credential.stat().st_mode & 0o777 == 0o600
    path.write_text(json.dumps(config | {"nomad_address": "http://127.0.0.1:1"}))
    assert "destination differs" in call("prepare_attempt", arguments, succeeds=False)
    path.write_text(json.dumps(config | {"nomad_address": backend.address}))
    volume = next(iter(state["volumes"].values()))
    for key, bad_value in (
        ("NodeID", "another-client"),
        ("HostPath", "/another/path"),
        (
            "RequestedCapabilities",
            [
                {
                    "AttachmentMode": "file-system",
                    "AccessMode": "single-node-reader-only",
                }
            ],
        ),
    ):
        original = volume[key]
        volume[key] = bad_value
        assert "does not match" in call("prepare_attempt", arguments, succeeds=False)
        volume[key] = original
    assert len(state["volume_registrations"]) == 1 and not submissions

    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(lambda _: call("prepare_attempt", arguments), range(2))
    assert first == second and first["attempt_id"] == attempt_id and first["ready_at"]
    assert first["originating_call"] == incomplete["preparation"]["originating_call"]
    assert first["ready_call"] != first["originating_call"]
    assert (
        credential.read_text() == original_token
        and len(state["volume_registrations"]) == 2
    )
    assert {v["NodeID"] for v in state["volumes"].values()} == {"fixture-client"}
    assert {v["HostPath"] for v in state["volumes"].values()} == {
        str(Path(config["scratch_root"]) / attempt_id),
        str(credential.parent),
    }
    assert not submissions and not state["deletes"]
    assert "different preparation" in call(
        "prepare_attempt", arguments | {"effort": "high"}, succeeds=False
    )
    assert (
        WorkAPI(workspace / DATABASE_PATH).resolve_attempt(original_token)["id"]
        == attempt_id
    )

    launched = call("launch_attempt", launch_arguments)
    replay = call("launch_attempt", launch_arguments)
    assert launched["launch"]["outcome"] == "confirmed"
    assert replay["launch"] == launched["launch"] and replay["recovered"]
    assert len(submissions) == len(jobs) == 1
    group = jobs[attempt_id]["TaskGroups"][0]
    assert group["Constraints"] == [
        {"LTarget": "${node.unique.id}", "Operand": "=", "RTarget": "fixture-client"}
    ]
    [reviewed_item] = call("get_goal_work", {"goal_id": 1})["items"]
    [attempt] = reviewed_item["attempts"]
    assert reviewed_item["id"] == item["id"] and attempt["id"] == attempt_id
    for tool, reference, operator in (
        ("delegate_work", reviewed_item["committing_call"], planner),
        ("prepare_attempt", attempt["preparation"]["ready_call"], builder),
        ("launch_attempt", attempt["launch"]["originating_call"], builder),
    ):
        audit = call("get_run", {"run_id": reference["run_id"]})
        (record,) = [
            entry
            for entry in audit["calls"]
            if entry["sequence"] == reference["sequence"]
        ]
        assert record["tool"] == tool and record["outcome"] == "returned"
        assert audit["operator_id"] == operator["id"]
        assert original_token not in json.dumps(
            audit
        ) and "private-provider-material" not in json.dumps(audit)
    assert GoalAPI(workspace / DATABASE_PATH).get_goal(1)["status"] == "draft"
    print(
        "Cold fixture: one brief, one attempt, two verified volumes, one job submission and three attributable decisions."
    )


@pytest.mark.parametrize("change", ["revoked", "replaced"])
def test_unusable_staged_credential_blocks_launch_and_preparation_replay(
    handoff, cluster, change
):
    workspace, _, call, item, _, _, config, _ = handoff
    db = workspace / DATABASE_PATH
    work = WorkAPI(db)
    arguments = {
        "work_item_id": item["id"],
        "worker": "codex",
        "model": "gpt-5.4",
        "effort": "medium",
        "retry_key": "launch-hello",
    }
    prepared = call("prepare_attempt", arguments)
    attempt_id = prepared["attempt_id"]
    staged = Path(config["runtime_root"]) / attempt_id / "credential"
    token = staged.read_text()
    if change == "revoked":
        work.revoke_attempt_grant(attempt_id)
    else:
        work.issue_attempt_credential(attempt_id, staged.parent / "replacement")
    grant_id = work.get_attempt(attempt_id)["grant_id"]
    _, jobs, submissions, _, state = cluster
    state["reads"].clear()

    for tool, inputs in (
        ("launch_attempt", {"attempt_id": attempt_id}),
        ("prepare_attempt", arguments),
    ):
        error = call(tool, inputs, succeeds=False)
        assert "active grant" in error
        assert token not in error
    assert work.get_attempt_launch(attempt_id) is None
    assert work.get_attempt(attempt_id)["grant_id"] == grant_id
    assert staged.read_text() == token
    assert not jobs and not submissions and not state["reads"]
    assert len(state["volume_registrations"]) == 2
    [reviewed_item] = work.get_goal_work(1)["items"]
    [attempt] = reviewed_item["attempts"]
    assert attempt["preparation"] == prepared


def test_prepare_denied_from_scoped_advisory_and_revoked_named_sessions(
    handoff, cluster
):
    workspace, _, _, item, planner, _, _, _ = handoff
    db = workspace / DATABASE_PATH
    goals, work = GoalAPI(db), WorkAPI(db)
    grant = work.grant_delegation(1, planner["id"])
    scoped = goals.start_run(delegation_grant_id=grant["id"])
    advisory = goals.start_run()
    named = goals.start_run(operator_name="planner")
    arguments = {
        "work_item_id": item["id"],
        "worker": "codex",
        "model": "gpt-5.4",
        "effort": "medium",
        "retry_key": "denied",
    }

    async def check():
        for run in (scoped, advisory, named):
            args = operator_mcp_arguments(workspace=workspace, run_id=run["id"])
            async with stdio_session(args) as session:
                if run == named:
                    from harness_api import OperatorAPI

                    assert "prepare_attempt" in {
                        t.name for t in (await session.list_tools()).tools
                    }
                    operators = OperatorAPI(db)
                    operators.unregister_operator(planner["id"])
                    operators.register_operator("planner")
                assert "prepare_attempt" not in {
                    t.name for t in (await session.list_tools()).tools
                }
                assert (await session.call_tool("prepare_attempt", arguments)).isError
                if run == scoped:
                    work.withdraw_delegation(grant["id"])
                    work.grant_delegation(1, planner["id"])
                    assert (
                        await session.call_tool("prepare_attempt", arguments)
                    ).isError
            for record in goals.get_run(run["id"])["calls"]:
                assert (
                    record["outcome"] == "denied"
                    and record["prepared_attempt_id"] is None
                )

    asyncio.run(check())
    assert not work.list_attempts(item["id"])
    assert not cluster[4]["volume_registrations"] and not cluster[2]


def test_preparation_validates_before_provisioning_and_rolls_back_readiness(
    handoff, cluster
):
    workspace, _, _, item, planner, _, config, _ = handoff
    db = workspace / DATABASE_PATH
    goals, work = GoalAPI(db), WorkAPI(db)
    run = goals.start_run(operator_name="builder")
    repository_item = work.create_work_item(
        1,
        1,
        planner["id"],
        "Repository input",
        source_path=workspace,
        base_sha="a" * 40,
    )

    def prepare(work_item_id, *, target=None, key="retry"):
        call = goals.start_tool_call(
            run["id"],
            "prepare_attempt",
            target_work_item_id=target if target is not None else work_item_id,
        )
        return work.prepare_attempt(
            work_item_id, "codex", "gpt-5.4", "medium", key, call=call
        )

    with pytest.raises(WorkAuthorizationError, match="matching call"):
        prepare(item["id"], target=repository_item["id"])
    with pytest.raises(WorkNotFoundError):
        prepare(12345)
    foreign = UserAPI(db).create_user("other-owner")
    foreign_goal = goals.create_goal("Foreign goal")
    foreign_item = work.create_work_item(
        foreign_goal["id"], 1, planner["id"], "Foreign brief"
    )
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute(
            "UPDATE goals SET owner_user_id = ? WHERE id = ?",
            (foreign["id"], foreign_goal["id"]),
        )
    with pytest.raises(WorkNotFoundError):
        prepare(foreign_item["id"])
    with pytest.raises(
        WorkValidationError, match="Repository workspace input is unsupported"
    ):
        prepare(repository_item["id"])
    assert not list(Path(config["scratch_root"]).iterdir())
    assert not cluster[4]["volume_registrations"]

    # Fail inside readiness after credential activation would otherwise commit.
    with closing(sqlite3.connect(db)) as connection:
        connection.execute(
            """CREATE TRIGGER fail_ready BEFORE UPDATE ON attempt_preparations
               BEGIN SELECT RAISE(ABORT, 'test rollback'); END"""
        )
    with pytest.raises(WorkspaceStorageError):
        prepare(item["id"])
    [attempt] = WorkAPI(db).list_attempts(item["id"])
    assert attempt["grant_id"] is None
    credential = Path(config["runtime_root"]) / attempt["id"] / "credential"
    token = credential.read_text()
    assert len(cluster[4]["volume_registrations"]) == 2

    with closing(sqlite3.connect(db)) as connection:
        connection.execute("DROP TRIGGER fail_ready")
    resumed = prepare(item["id"])
    assert resumed["attempt_id"] == attempt["id"]
    assert resumed["originating_call"] != resumed["ready_call"]
    assert (
        credential.read_text() == token
        and WorkAPI(db).resolve_attempt(token)["id"] == attempt["id"]
    )
    second = prepare(item["id"], key="deliberate-second")
    assert second["attempt_id"] != attempt["id"]
    assert len(list(Path(config["scratch_root"]).iterdir())) == 2
    assert len(cluster[4]["volume_registrations"]) == 4

    goals.complete_goal(1, 1, confirmation="The owner completed this goal.")
    with pytest.raises(WorkAuthorizationError, match="no longer open"):
        prepare(item["id"])
    goals.update_goal(1, title="A new revision")
    with pytest.raises(WorkAuthorizationError, match="stale goal revision"):
        prepare(item["id"])
    assert len(work.list_attempts(item["id"])) == 2 and not cluster[2]


@pytest.mark.live
def test_goal_start_approval_delegates_prepares_and_launches(
    handoff, cluster, tmp_path
):
    workspace, cli, _, _, _, _, _, _ = handoff
    plan_trace = tmp_path / "offer-start.jsonl"
    offer = cli(
        "ask",
        "--operator",
        "builder",
        "--trace-file",
        plan_trace,
        "Save a goal to create an executable hello.sh Bash script that prints "
        "Hello, World! and exits 0. Tell me its ID.",
    )
    [(_, goal)] = tool_results(plan_trace, "create_goal")
    work = WorkAPI(workspace / DATABASE_PATH)
    assert work.get_goal_work(goal["goal_id"])["items"] == []
    assert re.search(r"\b(?:start|begin|launch)\b.*\?", offer, re.IGNORECASE), offer
    assert any(
        skill["id"] == "goal-planning" and skill["revision"] == 3
        for _, skill in tool_results(plan_trace, "read_skill")
    )

    start_trace = tmp_path / "approved-start.jsonl"
    reply = cli(
        "ask",
        "--operator",
        "builder",
        "--trace-file",
        start_trace,
        f"For goal {goal['goal_id']}, your previous reply was:\n{offer}\n"
        "My answer: yes, start now.",
    )
    [(_, item)] = tool_results(start_trace, "delegate_work")
    [(prepare_arguments, prepared)] = tool_results(start_trace, "prepare_attempt")
    [(launch_arguments, launched)] = tool_results(start_trace, "launch_attempt")
    assert item["goal_id"] == goal["goal_id"]
    assert prepare_arguments["work_item_id"] == item["id"]
    assert prepared["ready_at"]
    assert launch_arguments == {"attempt_id": prepared["attempt_id"]}
    assert launched["launch"]["outcome"] == "confirmed"
    [saved] = work.get_goal_work(goal["goal_id"])["items"]
    assert [attempt["id"] for attempt in saved["attempts"]] == [prepared["attempt_id"]]
    assert len(cluster[2]) == 1
    assert GoalAPI(workspace / DATABASE_PATH).get_goal(goal["goal_id"])["status"] in (
        "draft",
        "active",
    )
    print(f"Goal saved and offered start:\n{offer}\nApproval launched work:\n{reply}")


@pytest.mark.live
@pytest.mark.parametrize("options_available", [True, False])
def test_named_ask_prepares_and_launches_existing_brief(
    handoff, cluster, tmp_path, options_available
):
    workspace, cli, _, item, _, builder, _, path = handoff
    if not options_available:
        path.with_name("worker-options.json").unlink()
    trace = tmp_path / "prepare-launch.jsonl"
    request = "Start work on goal 1."
    reply = cli("ask", "--operator", "builder", "--trace-file", trace, request)
    reads = tool_results(trace, "get_worker_options")
    assert reads
    options = reads[-1][1]
    commands = [
        json.loads(line).get("item", {}) for line in trace.read_text().splitlines()
    ]
    assert all(
        reads_installed_skill(item["command"])
        for item in commands
        if item.get("type") == "command_execution"
    )
    if not options_available:
        assert options["status"] == "unavailable"
        assert "setup" in reply.casefold()
        assert not cluster[2] and not WorkAPI(workspace / DATABASE_PATH).list_attempts(
            item["id"]
        )
        print(f"Unavailable options: zero attempts or jobs; no shell lookup.\n{reply}")
        return
    assert options["status"] == "available"
    [(prepare_arguments, prepared)] = tool_results(trace, "prepare_attempt")
    [(launch_arguments, launched)] = tool_results(trace, "launch_attempt")
    assert prepare_arguments["work_item_id"] == item["id"]
    assert launch_arguments == {"attempt_id": prepared["attempt_id"]}
    assert prepared["ready_at"] and prepared["operator_id"] == builder["id"]
    assert any(
        model["id"] == prepared["model"] and prepared["effort"] in model["efforts"]
        for model in options["options"]["models"]
    )
    assert launched["launch"]["outcome"] == "confirmed"
    assert launched["launch"] == WorkAPI(workspace / DATABASE_PATH).get_attempt_launch(
        prepared["attempt_id"]
    )
    assert len(cluster[2]) == 1 and len(cluster[4]["volume_registrations"]) == 2
    assert re.search(
        r"\b(?:accepted|acceptance|confirmed|confirmation|submitted|registered|launched|queued|dispatched)\b",
        reply,
        re.IGNORECASE,
    ), reply
    assert not re.search(
        r"\b(?:worker (?:has )?completed|goal (?:is )?complete[d]?)\b",
        reply,
        re.IGNORECASE,
    ), reply
    assert not re.search(
        r"\b(?:launch|submission) (?:was |is )?(?:rejected|unconfirmed|failed)\b",
        reply,
        re.IGNORECASE,
    ), reply
    assert GoalAPI(workspace / DATABASE_PATH).get_goal(1)["status"] == "draft"
    print(
        f"Signed-in request: {request}\n{reply.strip()}\nFixture confirmed one scheduler submission; MCP options supplied model and effort."
    )
