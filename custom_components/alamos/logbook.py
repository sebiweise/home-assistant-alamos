"""Describe the Alamos bus events in the logbook."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.logbook import (
    LOGBOOK_ENTRY_ENTITY_ID,
    LOGBOOK_ENTRY_MESSAGE,
    LOGBOOK_ENTRY_NAME,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_KEYWORD,
    ATTR_RECALL,
    ATTR_TEST,
    ATTR_UNIT,
    DOMAIN,
    EVENT_ALARM,
    EVENT_ALARM_CLEARED,
)

# Logbook descriptions have no translation files, so the texts follow the
# language of Home Assistant: German or, for every other language, English.
MESSAGES: dict[str, dict[str, str]] = {
    "de": {
        "alarm": "Alarm",
        "test_alarm": "Probealarm",
        "recall": "Rückalarm",
        "cleared": "Alarm beendet",
    },
    "en": {
        "alarm": "received an alarm",
        "test_alarm": "received a test alarm",
        "recall": "received a recall",
        "cleared": "alarm ended",
    },
}


def _message(kind: str, data: dict[str, Any], language: str) -> str:
    """Build the message, e.g. "Alarm: B3 (LZ1)"."""
    text = MESSAGES["de" if language.startswith("de") else "en"][kind]
    keyword, unit = data.get(ATTR_KEYWORD), data.get(ATTR_UNIT)
    details = " ".join(
        part for part in (keyword, f"({unit})" if unit else None) if part
    )
    return f"{text}: {details}" if details else text


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, Any]]], None],
) -> None:
    """Describe the alarm and cleared events."""

    @callback
    def _describe(event: Event) -> dict[str, Any]:
        data = event.data
        if event.event_type == EVENT_ALARM:
            kind = "test_alarm" if data.get(ATTR_TEST) else "alarm"
        else:
            kind = "recall" if data.get(ATTR_RECALL) else "cleared"
        description: dict[str, Any] = {
            LOGBOOK_ENTRY_NAME: data.get("name") or "Alamos",
            LOGBOOK_ENTRY_MESSAGE: _message(kind, data, hass.config.language),
        }
        # Link the entry to the alarm sensor of the config entry.
        if entity_id := er.async_get(hass).async_get_entity_id(
            "binary_sensor", DOMAIN, f"{data.get(ATTR_CONFIG_ENTRY_ID)}_alarm"
        ):
            description[LOGBOOK_ENTRY_ENTITY_ID] = entity_id
        return description

    async_describe_event(DOMAIN, EVENT_ALARM, _describe)
    async_describe_event(DOMAIN, EVENT_ALARM_CLEARED, _describe)
