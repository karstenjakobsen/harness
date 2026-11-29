"""Shared explicit stdio startup arguments for operator and programmatic callers."""

from pathlib import Path


def operator_mcp_arguments(
    *,
    workspace: Path,
    run_id: int | None = None,
    operator_name: str | None = None,
    completion_grant_id: int | None = None,
    definition_grant_id: int | None = None,
    launch_grant_id: int | None = None,
    launch_config: Path | None = None,
) -> list[str]:
    args = ["-P", "-m", "harness_mcp.server", "--workspace", str(workspace.resolve())]
    for name, value in (
        ("run-id", run_id),
        ("operator", operator_name),
        ("completion-grant", completion_grant_id),
        ("definition-grant", definition_grant_id),
        ("launch-grant", launch_grant_id),
        ("launch-config", launch_config.resolve() if launch_config else None),
    ):
        if value is not None:
            args.extend(["--" + name, str(value)])
    return args
