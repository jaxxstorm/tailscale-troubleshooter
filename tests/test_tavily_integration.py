"""Credential-gated Tavily integration coverage."""

import os

import pytest

from tailscale_troubleshooter.tavily import TavilyDocumentationClient


@pytest.mark.tavily_integration
def test_tavily_returns_official_acl_documentation() -> None:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        pytest.skip("TAVILY_API_KEY is required")

    sources = TavilyDocumentationClient(api_key, 10, 1).search_acl_documentation()

    assert sources
    assert sources[0].url.startswith("https://tailscale.com/")
