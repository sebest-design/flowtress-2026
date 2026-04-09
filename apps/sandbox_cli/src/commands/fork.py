"""
Fork command - spawn N parallel sandboxes each running a Claude Code agent.
"""

import os
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..modules.fork_runner import run_fork_swarm

console = Console()


@click.command()
@click.option("--repo", required=True, help="Git repo URL to clone into each sandbox")
@click.option("--branch", default="main", help="Branch to clone")
@click.option("--forks", default=3, type=int, help="Number of parallel agent forks")
@click.option(
    "--model",
    default="sonnet",
    type=click.Choice(["opus", "sonnet", "haiku"]),
    help="Claude model",
)
@click.option("--prompt", required=True, help="Task prompt for each agent")
@click.option("--template", default=None, help="E2B sandbox template")
@click.option("--timeout", default=1800, type=int, help="Per-fork timeout in seconds")
def fork(repo, branch, forks, model, prompt, template, timeout):
    """
    Spawn N parallel sandboxes, each running a Claude Code agent.

    Each fork creates an isolated E2B sandbox, clones the repo, installs
    Claude Code, and executes the agent with the given prompt. All forks
    run concurrently and results are collected when they complete.

    Examples:
        sbx fork --repo https://github.com/org/repo --prompt "Fix all lint errors" --forks 5

        sbx fork --repo https://github.com/org/repo --branch dev --model opus \\
            --prompt "Refactor auth module" --template agent-sandbox-dev-node22
    """
    # Validate ANTHROPIC_API_KEY
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print(
            "[red]Error: ANTHROPIC_API_KEY environment variable is required.[/red]\n"
            "[dim]Set it with: export ANTHROPIC_API_KEY=sk-...[/dim]"
        )
        raise click.Abort()

    # Print configuration header
    config_text = (
        f"[cyan]Repository:[/cyan]  {repo}\n"
        f"[cyan]Branch:[/cyan]      {branch}\n"
        f"[cyan]Forks:[/cyan]       {forks}\n"
        f"[cyan]Model:[/cyan]       {model}\n"
        f"[cyan]Template:[/cyan]    {template or 'default'}\n"
        f"[cyan]Timeout:[/cyan]     {timeout}s\n"
        f"[cyan]Prompt:[/cyan]      {prompt}"
    )
    console.print(Panel(config_text, title="Fork Swarm Configuration", border_style="blue"))
    console.print()

    # Build environment variables for sandboxes
    envs = {"ANTHROPIC_API_KEY": api_key}

    try:
        console.print(f"[yellow]Launching {forks} parallel forks...[/yellow]\n")
        results = run_fork_swarm(
            repo=repo,
            branch=branch,
            forks=forks,
            model=model,
            prompt=prompt,
            template=template,
            timeout=timeout,
            envs=envs,
        )
    except KeyboardInterrupt:
        console.print("\n[red]Interrupted - all sandboxes have been killed.[/red]")
        raise click.Abort()

    # Print summary table
    table = Table(title="Fork Results")
    table.add_column("Fork ID", style="cyan", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("Duration", style="yellow", no_wrap=True)
    table.add_column("Summary", max_width=80)

    succeeded = 0
    failed = 0

    for r in sorted(results, key=lambda x: x["fork_id"]):
        # Format status with color
        if r["status"] == "success":
            status_str = "[green]success[/green]"
            succeeded += 1
        else:
            status_str = f"[red]{r['status']}[/red]"
            failed += 1

        # Build summary: first 120 chars of output or error
        if r["output"]:
            summary = r["output"].strip().replace("\n", " ")[:120]
            if len(r["output"].strip()) > 120:
                summary += "..."
        elif r["error"]:
            summary = f"[red]{r['error'][:120]}[/red]"
        else:
            summary = "[dim]No output[/dim]"

        duration_str = f"{r['duration']}s"

        table.add_row(r["fork_id"], status_str, duration_str, summary)

    console.print()
    console.print(table)

    # Print totals
    console.print()
    console.print(
        f"[green]{succeeded} succeeded[/green] / "
        f"[red]{failed} failed[/red] / "
        f"{len(results)} total forks"
    )
    console.print(f"[dim]Logs written to sandboxes/logs/fork-*/fork.log[/dim]")
