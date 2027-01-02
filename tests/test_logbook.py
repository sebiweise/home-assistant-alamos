"""Tests for the logbook descriptions of the Alamos events."""

from collections.abc import Callable
from typing import Any

import pytest

from custom_components.alamos.const import DOMAIN, EVENT_ALARM, EVENT_ALARM_CLEARED
from custom_components.alamos.logbook import async_describe_events
from homeassistant.core import Event, HomeAssistant

from .test_init import _setup


def _describers(hass: HomeAssistant) -> dict[str, Callable[[Event], dict[str, Any]]]:
    describers: dict[str, Callable[[Event], dict[str, Any]]] = {}

    def _collect(domain: str, event_type: str, describe) -> None:
        assert domain == DOMAIN
        describers[event_type] = describe

    async_describe_events(hass, _collect)
    return describers


@pytest.mark.parametrize(
    ("language", "event_type", "data", "message"),
    [
        ("de", EVENT_ALARM, {"keyword": "B3", "unit": "LZ1"}, "Alarm: B3 (LZ1)"),
        ("de", EVENT_ALARM, {"keyword": None, "unit": "LZ1"}, "Alarm: (LZ1)"),
        ("de", EVENT_ALARM, {"keyword": None, "unit": None}, "Alarm"),
        (
            "de",
            EVENT_ALARM,
            {"keyword": "Probealarm", "unit": None, "test": True},
            "Probealarm: Probealarm",
        ),
        ("de", EVENT_ALARM_CLEARED, {"recall": True, "keyword": "F2"}, "Rückalarm: F2"),
        ("de", EVENT_ALARM_CLEARED, {}, "Alarm beendet"),
        (
            "en",
            EVENT_ALARM,
            {"keyword": "B3", "unit": "LZ1"},
            "received an alarm: B3 (LZ1)",
        ),
        (
            "en",
            EVENT_ALARM,
            {"keyword": "B3", "test": True},
            "received a test alarm: B3",
        ),
        ("en", EVENT_ALARM_CLEARED, {"recall": True}, "received a recall"),
        ("fr", EVENT_ALARM_CLEARED, {}, "alarm ended"),
    ],
)
async def test_describe_events(
    hass: HomeAssistant,
    language: str,
    event_type: str,
    data: dict[str, Any],
    message: str,
) -> None:
    """The events get a message in the language of Home Assistant."""
    entry = await _setup(hass)
    hass.config.language = language
    describe = _describers(hass)[event_type]
    description = describe(
        Event(
            event_type, {"config_entry_id": entry.entry_id, "name": "Feuerwehr", **data}
        )
    )
    assert description == {
        "name": "Feuerwehr",
        "message": message,
        "entity_id": "binary_sensor.feuerwehr_alarm",
    }


async def test_describe_event_of_removed_entry(hass: HomeAssistant) -> None:
    """An event of a deleted entry is still described, without entity."""
    hass.config.language = "de"
    describe = _describers(hass)[EVENT_ALARM]
    assert describe(Event(EVENT_ALARM, {"config_entry_id": "gone"})) == {
        "name": "Alamos",
        "message": "Alarm",
    }
