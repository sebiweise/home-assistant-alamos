"""Tests for the Alamos diagnostics."""

import json

from custom_components.alamos import entry_webhook_ids
from custom_components.alamos.diagnostics import async_get_config_entry_diagnostics
from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant

from .test_init import WEBHOOK_ID, _setup


async def test_diagnostics(hass: HomeAssistant, hass_client_no_auth) -> None:
    """Diagnostics show the state but no secrets or raw values."""
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    await client.post(
        f"/api/webhook/{WEBHOOK_ID}",
        json={"keyword": "B3", "unit": "LZ1", "address": "Musterstraße 1"},
    )
    await hass.async_block_till_done()

    result = await async_get_config_entry_diagnostics(hass, entry)
    dumped = json.dumps(result)
    assert "secret" not in dumped
    assert "Musterstraße" not in dumped
    for webhook_id in entry_webhook_ids(entry):
        assert webhook_id not in dumped

    assert result["entry"]["options"]["api_key"] == REDACTED
    assert result["entry"]["data"]["webhook_id"] == REDACTED
    assert result["entry"]["data"]["additional_webhook_ids"] == REDACTED
    assert result["api_configured"] is True
    assert result["webhook_count"] == 1
    alarm = result["alarm"]
    assert alarm["active"] is True
    assert alarm["keyword"] == "B3"
    assert alarm["units"] == ["LZ1"]
    assert alarm["alarm_count"] == 1
    assert alarm["data"] == {"keys": ["address", "keyword", "unit"], "values": REDACTED}
    assert result["last_webhook"]["result"] == "ok"
    assert result["last_webhook"]["method"] == "POST"
    assert result["last_feedback"] is None


async def test_diagnostics_without_alarm(hass: HomeAssistant) -> None:
    """Diagnostics work before the first webhook."""
    entry = await _setup(hass, api_key="")
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["api_configured"] is False
    assert result["alarm"]["active"] is False
    assert result["alarm"]["last_alarm"] is None
    assert result["last_webhook"] is None
