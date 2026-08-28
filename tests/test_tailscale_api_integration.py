"""Read-only, credential-gated Tailscale API integration coverage."""

import os

import pytest

from tailscale_troubleshooter.configuration import TailscaleApiClient


@pytest.mark.tailscale_api_integration
def test_can_list_devices_with_explicit_credentials() -> None:
    api_key = os.getenv("TAILSCALE_API_KEY")
    tailnet = os.getenv("TAILSCALE_TAILNET")
    if not api_key or not tailnet:
        pytest.skip("TAILSCALE_API_KEY and TAILSCALE_TAILNET are required")

    devices = TailscaleApiClient(tailnet, api_key, 10).list_devices()

    assert isinstance(devices, list)
