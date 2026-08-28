"""Pytest support for opt-in provider integration tests."""

import pytest


def pytest_addoption(parser) -> None:
    parser.addoption(
        "--run-nebius-integration",
        action="store_true",
        default=False,
        help="run credential-gated Nebius integration tests",
    )
    parser.addoption(
        "--run-tailscale-api-integration",
        action="store_true",
        default=False,
        help="run credential-gated read-only Tailscale API integration tests",
    )
    parser.addoption(
        "--run-tavily-integration",
        action="store_true",
        default=False,
        help="run credential-gated Tavily integration tests",
    )


def pytest_collection_modifyitems(config, items) -> None:
    for item in items:
        if "nebius_integration" in item.keywords and not config.getoption(
            "--run-nebius-integration"
        ):
            item.add_marker(
                pytest.mark.skip(reason="pass --run-nebius-integration to run")
            )
        if "tailscale_api_integration" in item.keywords and not config.getoption(
            "--run-tailscale-api-integration"
        ):
            item.add_marker(
                pytest.mark.skip(reason="pass --run-tailscale-api-integration to run")
            )
        if "tavily_integration" in item.keywords and not config.getoption(
            "--run-tavily-integration"
        ):
            item.add_marker(
                pytest.mark.skip(reason="pass --run-tavily-integration to run")
            )
