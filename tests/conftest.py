"""Pytest support for opt-in provider integration tests."""

import pytest


def pytest_addoption(parser) -> None:
    parser.addoption(
        "--run-nebius-integration",
        action="store_true",
        default=False,
        help="run credential-gated Nebius integration tests",
    )


def pytest_collection_modifyitems(config, items) -> None:
    if config.getoption("--run-nebius-integration"):
        return
    skip = pytest.mark.skip(reason="pass --run-nebius-integration to run")
    for item in items:
        if "nebius_integration" in item.keywords:
            item.add_marker(skip)
