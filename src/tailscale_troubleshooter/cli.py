"""Command-line entry point for the Tailscale troubleshooter."""

import json
from dataclasses import replace
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel

from tailscale_troubleshooter.configuration import (
    DEFAULT_AGENT_MAX_TURNS,
    DEFAULT_API_MAX_CALLS,
    DEFAULT_API_TIMEOUT,
    MAX_CONFIGURATION_LIMIT,
    ApiWarning,
    ConfigurationAssessment,
    ConfigurationInvestigator,
    create_api_client,
    render_configuration_human,
)
from tailscale_troubleshooter.connectivity import (
    InputError,
    check_tailscale_connection,
    collect_connectivity,
    parse_request,
    render_human,
    render_json,
    render_preflight_human,
    render_preflight_json,
    resolve_target,
    unresolved_connectivity,
)
from tailscale_troubleshooter.debug import (
    ProviderCache,
    TraceCollector,
    debug_enabled,
    render_human_trace,
)
from tailscale_troubleshooter.guidance import render_plain_language
from tailscale_troubleshooter.provider_context import (
    ProviderContextError,
    build_provider_context,
)
from tailscale_troubleshooter.services import (
    DEFAULT_NEBIUS_TIMEOUT,
    nebius_api_key_configured,
    run_configuration_agent,
)
from tailscale_troubleshooter.streaming import AssessmentReporter
from tailscale_troubleshooter.tavily import (
    DEFAULT_TAVILY_MAX_RESULTS,
    DEFAULT_TAVILY_TIMEOUT,
    MAX_TAVILY_LIMIT,
)

AI_SETUP_HELP = (
    "Automatic AI assessment setup:\n"
    "  export NEBIUS_API_KEY='...'\n"
    "  export NEBIUS_MODEL='deepseek-ai/DeepSeek-V4-Flash'\n"
    "Default model: deepseek-ai/DeepSeek-V4-Flash.\n"
    "Default AI timeout: 30 seconds.\n"
    "Automatic API evaluation uses TAILSCALE_API_KEY after ready local preflight.\n"
    "Nebius can request bounded official Tailscale guidance with TAVILY_API_KEY.\n"
    "Local policy analysis can show a review-required ACL or grant fragment; it never\n"
    "applies a policy change.\n"
    "Normal output explains results in plain language; use --debug for technical detail.\n"
    "Diagnosis weighs peer key state, device identity, policy, routes, and host service evidence.\n"
    "Questions accept one Tailscale IP, short device name, or exact MagicDNS FQDN.\n"
    "Device names resolve only from local Tailscale status; public DNS is never queried.\n"
    "Use --debug or TAILSCALE_TROUBLESHOOTER_DEBUG=1 for sanitized provider traces.\n"
    "Interactive terminals show concise assessment progress and safe final text; JSON does not.\n"
    "You can put the same values in a .env file. Tailscale and Nebius settings are\n"
    "read after ready preflight and available API evidence."
)

app = typer.Typer(
    add_completion=False,
    help="Tailscale device connectivity troubleshooting.",
    no_args_is_help=True,
)
console = Console()


class _InteractiveAssessmentRenderer:
    """Keep live assessment output concise and separate from the final panel."""

    def __init__(self) -> None:
        self._streaming_text = False

    def milestone(self, message: str) -> None:
        if self._streaming_text:
            console.print()
            self._streaming_text = False
        console.print(f"[dim]• {message}[/dim]")

    def assistant_text(self, text: str) -> None:
        if not self._streaming_text:
            console.print("[bold green]Assessment[/bold green]")
            self._streaming_text = True
        console.print(text, end="", markup=False, highlight=False)
        console.file.flush()

    def finish(self) -> None:
        if self._streaming_text:
            console.print()
            self._streaming_text = False


def _interactive_reporter(
    json_output: bool,
) -> tuple[AssessmentReporter | None, _InteractiveAssessmentRenderer | None]:
    if json_output or not console.is_terminal:
        return None, None
    renderer = _InteractiveAssessmentRenderer()
    return AssessmentReporter(renderer.milestone, renderer.assistant_text), renderer


@app.command(epilog=AI_SETUP_HELP)
def evaluate(
    question: Annotated[
        str,
        typer.Argument(
            help="Quote a connectivity question containing one Tailscale IP or device name."
        ),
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
    debug: Annotated[
        bool,
        typer.Option(
            "--debug",
            help="Emit sanitized provider timing and cache trace data (or set TAILSCALE_TROUBLESHOOTER_DEBUG=1).",
        ),
    ] = False,
    api_timeout: Annotated[
        float,
        typer.Option(help="Tailscale API request timeout in seconds (maximum 30)."),
    ] = DEFAULT_API_TIMEOUT,
    api_max_calls: Annotated[
        int,
        typer.Option(help="Maximum read-only Tailscale API calls (maximum 10)."),
    ] = DEFAULT_API_MAX_CALLS,
    agent_max_turns: Annotated[
        int,
        typer.Option(help="Maximum Nebius configuration-agent turns (maximum 10)."),
    ] = DEFAULT_AGENT_MAX_TURNS,
    model: Annotated[
        str | None,
        typer.Option(help="Nebius model override when NEBIUS_API_KEY is set."),
    ] = None,
    ai_timeout: Annotated[
        float,
        typer.Option(help="Nebius request timeout in seconds (maximum 30)."),
    ] = DEFAULT_NEBIUS_TIMEOUT,
    tavily_timeout: Annotated[
        float,
        typer.Option(help="Tavily request timeout in seconds (maximum 30)."),
    ] = DEFAULT_TAVILY_TIMEOUT,
    tavily_max_results: Annotated[
        int,
        typer.Option(help="Maximum official Tavily sources (maximum 10)."),
    ] = DEFAULT_TAVILY_MAX_RESULTS,
) -> None:
    """Check local reachability for one target without diagnosing root cause."""
    try:
        request = parse_request(question, port=port, timeout=timeout)
        if not 1 <= api_max_calls <= MAX_CONFIGURATION_LIMIT:
            raise InputError("API call limit must be between 1 and 10")
        if not 1 <= agent_max_turns <= MAX_CONFIGURATION_LIMIT:
            raise InputError("agent turn limit must be between 1 and 10")
        if not 0 < api_timeout <= 30:
            raise InputError("API timeout must be greater than 0 and at most 30")
        if not 0 < tavily_timeout <= 30:
            raise InputError("Tavily timeout must be greater than 0 and at most 30")
        if not 1 <= tavily_max_results <= MAX_TAVILY_LIMIT:
            raise InputError("Tavily result limit must be between 1 and 10")
    except InputError as exc:
        raise typer.BadParameter(str(exc), param_hint="question") from None

    debug_active = debug_enabled(debug)
    trace = TraceCollector() if debug_active else None
    cache = ProviderCache() if trace else None
    reporter, renderer = _interactive_reporter(json_output)
    preflight = check_tailscale_connection(timeout=timeout, expected_tailnet=tailnet)
    if not preflight.ready:
        if trace:
            trace.record(
                "tavily", "skipped", detail={"reason": "local_preflight_not_ready"}
            )
            trace.record(
                "nebius", "skipped", detail={"reason": "local_preflight_not_ready"}
            )
        if json_output:
            payload = json.loads(render_preflight_json(preflight))
            if trace:
                payload["debug_trace"] = trace.public_events()
            console.print(json.dumps(payload, indent=2, sort_keys=True), markup=False)
        else:
            console.print(
                Panel.fit(
                    render_preflight_human(preflight), title="Local Tailscale state"
                )
            )
            if trace:
                Console(stderr=True).print(render_human_trace(trace), markup=False)
        raise typer.Exit(1)

    resolved_request, resolution_reason = resolve_target(request, preflight)
    if resolution_reason:
        if trace:
            trace.record(
                "tavily", "skipped", detail={"reason": "target_name_unresolved"}
            )
            trace.record(
                "nebius", "skipped", detail={"reason": "target_name_unresolved"}
            )
        evaluation = replace(
            unresolved_connectivity(request, resolution_reason), preflight=preflight
        )
        if json_output:
            payload = json.loads(render_json(evaluation))
            if trace:
                payload["debug_trace"] = trace.public_events()
            console.print(json.dumps(payload, indent=2, sort_keys=True), markup=False)
        else:
            output = (
                render_human(evaluation)
                if debug_active
                else render_plain_language(evaluation, None)
            )
            console.print(Panel.fit(output, title="Connectivity result"))
            if trace:
                Console(stderr=True).print(render_human_trace(trace), markup=False)
        raise typer.Exit(evaluation.exit_code)
    assert resolved_request is not None
    request = resolved_request

    evaluation = replace(collect_connectivity(request), preflight=preflight)
    if reporter:
        reporter.milestone("Checked requested connectivity.")
    assessment: ConfigurationAssessment | None = None
    configuration_started = False
    client, warning = create_api_client(preflight, timeout=api_timeout)
    assessment = ConfigurationAssessment()
    if warning:
        assessment.warnings.append(warning)
        if trace:
            trace.record("tavily", "skipped", detail={"reason": "api_unavailable"})
            trace.record(
                "nebius",
                "skipped",
                detail={"reason": "api_unavailable"},
            )
    elif client:
        configuration_started = True
        if reporter:
            reporter.milestone("Collecting Tailscale configuration evidence.")
        investigator = ConfigurationInvestigator(
            client, preflight, request, api_max_calls
        )
        assessment = investigator.initial_evidence()
        if reporter and assessment.policy_analysis:
            reporter.milestone("Evaluated local Tailscale access policy.")
        if not evaluation.exit_code and trace:
            trace.record(
                "tavily", "skipped", detail={"reason": "connectivity_established"}
            )
        if nebius_api_key_configured():
            try:
                diagnostic_context = build_provider_context(
                    request,
                    (evaluation.tailscale_ping, evaluation.tcp),
                    assessment,
                    (
                        investigator.provider_diagnostics()
                        if callable(getattr(investigator, "provider_diagnostics", None))
                        else {}
                    ),
                )
            except ProviderContextError as exc:
                assessment.warnings.append(
                    ApiWarning(
                        exc.args[0], "Provider diagnostic context was unavailable."
                    )
                )
                if trace:
                    trace.record("nebius", "skipped", detail={"reason": exc.args[0]})
                diagnostic_context = None
            if diagnostic_context is not None:
                try:
                    assessment = run_configuration_agent(
                        investigator,
                        assessment,
                        model=model,
                        timeout=ai_timeout,
                        max_turns=agent_max_turns,
                        trace=trace,
                        cache=cache,
                        reporter=reporter,
                        probes=(evaluation.tailscale_ping, evaluation.tcp),
                        documentation_timeout=tavily_timeout,
                        documentation_max_results=tavily_max_results,
                        diagnostic_context=diagnostic_context,
                    )
                except KeyboardInterrupt:
                    if renderer:
                        renderer.finish()
                    if not json_output:
                        console.print("[red]Interrupted.[/red]")
                    raise typer.Exit(130) from None
        elif trace:
            trace.record("nebius", "key_lookup")
            trace.record("nebius", "skipped", detail={"reason": "unconfigured"})

    if reporter and configuration_started:
        reporter.milestone("Configuration assessment complete.")
    if renderer:
        renderer.finish()
    if json_output:
        payload = json.loads(render_json(evaluation))
        if assessment:
            payload["configuration_assessment"] = assessment.public_dict()
        if trace:
            payload["debug_trace"] = trace.public_events()
        console.print(json.dumps(payload, indent=2, sort_keys=True), markup=False)
    else:
        if debug_active:
            output = render_human(evaluation)
            if assessment:
                output = f"{output}\n\n{render_configuration_human(assessment)}"
        else:
            output = render_plain_language(evaluation, assessment)
        console.print(Panel.fit(output, title="Connectivity result"))
        if trace:
            Console(stderr=True).print(render_human_trace(trace), markup=False)
    raise typer.Exit(evaluation.exit_code)


def main() -> None:
    """Run the command-line application."""
    app()
