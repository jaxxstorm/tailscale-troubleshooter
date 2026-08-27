"""Command-line entry point for the Tailscale troubleshooter."""

from dataclasses import replace
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel

from tailscale_troubleshooter.connectivity import (
    InputError,
    check_tailscale_connection,
    collect_connectivity,
    parse_request,
    render_human,
    render_json,
    render_preflight_human,
    render_preflight_json,
)
from tailscale_troubleshooter.services import evaluate_evidence

AI_SETUP_HELP = (
    "Optional AI summary setup:\n"
    "  export NEBIUS_API_KEY='...'\n"
    "  export NEBIUS_MODEL='meta-llama/Llama-3.3-70B-Instruct-fast'\n"
    "Default model: meta-llama/Llama-3.3-70B-Instruct-fast.\n"
    "Default AI timeout: 10 seconds.\n"
    "You can put the same values in a .env file. They are read only with --allow-ai."
)

app = typer.Typer(
    add_completion=False,
    help="Tailscale device connectivity troubleshooting.",
    no_args_is_help=True,
)
console = Console()


@app.command(epilog=AI_SETUP_HELP)
def evaluate(
    question: Annotated[
        str,
        typer.Argument(help="Quote a connectivity question containing one IP target."),
    ],
    port: Annotated[
        int | None, typer.Option(help="TCP port to check after Tailscale ping.")
    ] = None,
    tailnet: Annotated[
        str | None, typer.Option(help="Require this local tailnet before probing.")
    ] = None,
    timeout: Annotated[
        float,
        typer.Option(help="Timeout in seconds for each local probe (maximum 30)."),
    ] = 5.0,
    json_output: Annotated[
        bool, typer.Option("--json", help="Render the local evidence as JSON.")
    ] = False,
    allow_ai: Annotated[
        bool,
        typer.Option(
            help="Allow an optional Nebius evidence summary after local checks."
        ),
    ] = False,
    model: Annotated[
        str | None, typer.Option(help="Nebius model override used with --allow-ai.")
    ] = None,
    ai_timeout: Annotated[
        float,
        typer.Option(help="Nebius request timeout in seconds (maximum 30)."),
    ] = 10.0,
) -> None:
    """Check local reachability for one target without diagnosing root cause."""
    try:
        request = parse_request(question, port=port, timeout=timeout)
    except InputError as exc:
        raise typer.BadParameter(str(exc), param_hint="question") from None

    preflight = check_tailscale_connection(timeout=timeout, expected_tailnet=tailnet)
    if not preflight.ready:
        if json_output:
            console.print(render_preflight_json(preflight), markup=False)
        else:
            console.print(
                Panel.fit(
                    render_preflight_human(preflight), title="Local Tailscale state"
                )
            )
        raise typer.Exit(1)

    evaluation = replace(collect_connectivity(request), preflight=preflight)
    if allow_ai:
        model_evaluation = evaluate_evidence(
            [evaluation.tailscale_ping, evaluation.tcp], model=model, timeout=ai_timeout
        )
        evaluation = replace(
            evaluation,
            ai_summary=model_evaluation.summary,
            ai_warning=model_evaluation.warning,
        )

    if json_output:
        console.print(render_json(evaluation), markup=False)
    else:
        console.print(Panel.fit(render_human(evaluation), title="Connectivity result"))
    raise typer.Exit(evaluation.exit_code)


def main() -> None:
    """Run the command-line application."""
    app()
