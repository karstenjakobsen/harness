from pathlib import Path

import click

from ..local_setup import PROVIDERS, SetupError, setup_workspace


@click.command()
@click.option(
    "--workspace",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd,
    show_default="current directory",
    help="Workspace to make ready for local workers.",
)
@click.option(
    "--worker",
    type=click.Choice(PROVIDERS),
    default="kiro",
    show_default=True,
    help="Worker to configure. Setup builds both worker images.",
)
@click.option(
    "--replace",
    is_flag=True,
    help="Allow replacing the saved runtime or supplied keys.",
)
def setup(workspace: Path, worker: str, replace: bool) -> None:
    """Prepare Nomad, worker images, and worker MCP for a local workspace."""
    click.secho("Harness worker setup", fg="cyan", bold=True, err=True)
    click.echo(f"  {workspace.resolve()}", err=True)

    def progress(message: str) -> None:
        click.echo(f"  {click.style('›', fg='cyan')} {message}", err=True)

    try:
        runtime, images, config, unit = setup_workspace(
            workspace,
            worker,
            replace=replace,
            progress=progress,
        )
    except (SetupError, OSError) as error:
        raise click.ClickException(str(error)) from error

    click.echo()
    click.secho("Ready to prepare and launch workers", fg="green", bold=True)
    for label, value in (
        ("Worker", runtime.worker.title()),
        ("Runtime", config),
        ("Nomad", runtime.nomad_address),
        ("Node", runtime.node_id),
        ("Worker MCP", runtime.mcp_url),
        ("Service", unit),
        *((f"{name.title()} image", image) for name, image in images.items()),
    ):
        click.echo(f"  {click.style(label.ljust(12), bold=True)} {value}")
