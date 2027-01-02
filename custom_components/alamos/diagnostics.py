"""Diagnostics for the Alamos integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.core import HomeAssistant

from . import AlamosConfigEntry, entry_webhook_count
from .const import CONF_ADDITIONAL_WEBHOOK_IDS, CONF_API_KEY, CONF_WEBHOOK_ID

# The webhook IDs are the only secret of the webhook URLs.
TO_REDACT = {CONF_API_KEY, CONF_WEBHOOK_ID, CONF_ADDITIONAL_WEBHOOK_IDS}


def _raw_data(data: dict[str, Any]) -> dict[str, Any]:
    """Describe raw webhook data without its values.

    The values may contain the address of the incident or personal data;
    the parameter names are enough to check the parameter options.
    """
    return {"keys": sorted(str(key) for key in data), "values": REDACTED}


# Home Assistant requires this exact coroutine signature.
async def async_get_config_entry_diagnostics(  # NOSONAR
    hass: HomeAssistant,  # NOSONAR
    entry: AlamosConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    runtime = entry.runtime_data
    manager = runtime.manager
    state = manager.state
    deadline = manager.feedback_deadline
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "minor_version": entry.minor_version,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "webhook_count": entry_webhook_count(entry),
        "api_configured": runtime.client is not None,
        "alarm": {
            "active": state.active,
            "keyword": state.keyword,
            "unit": state.unit,
            "units": list(state.units),
            "source": state.source,
            "data": _raw_data(state.data),
            "last_alarm": state.last_alarm.isoformat() if state.last_alarm else None,
            "last_cleared": (
                state.last_cleared.isoformat() if state.last_cleared else None
            ),
            "feedback_deadline": deadline.isoformat() if deadline else None,
            "alarm_count": state.alarm_count,
            "webhook_counts": dict(state.webhook_counts),
            "alarm_webhooks": sorted(state.alarm_webhooks),
        },
        "last_feedback": (
            {
                "mode": state.feedback.mode,
                "result": state.feedback.result,
                "timestamp": state.feedback.timestamp.isoformat(),
            }
            if state.feedback
            else None
        ),
        "last_webhook": (
            {
                "timestamp": state.last_webhook.timestamp.isoformat(),
                "webhook": state.last_webhook.webhook,
                "method": state.last_webhook.method,
                "result": state.last_webhook.result,
                "data": _raw_data(state.last_webhook.data),
            }
            if state.last_webhook
            else None
        ),
    }
