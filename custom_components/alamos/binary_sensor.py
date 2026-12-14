"""Binary sensor showing whether an alarm is active."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from . import AlamosConfigEntry
from .const import (
    ATTR_DATA,
    ATTR_FEEDBACK_DEADLINE,
    ATTR_KEYWORD,
    ATTR_SOURCE,
    ATTR_UNIT,
    ATTR_UNITS,
    FEEDBACK_WINDOW,
)
from .entity import AlamosEntity, UnrecordedDataMixin, record_raw_data

ALARM_DESCRIPTION = BinarySensorEntityDescription(
    key="alarm",
    translation_key="alarm",
)


def _text(value: Any) -> str | None:
    """Return a restored attribute as text, None if it is missing."""
    return str(value) if value is not None else None


# Home Assistant requires this exact coroutine signature.
async def async_setup_entry(  # NOSONAR
    hass: HomeAssistant,  # NOSONAR
    entry: AlamosConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensor."""
    entity_class = (
        AlamosAlarmBinarySensor
        if record_raw_data(entry)
        else AlamosAlarmBinarySensorUnrecordedData
    )
    async_add_entities([entity_class(entry, ALARM_DESCRIPTION)])


class AlamosAlarmBinarySensor(AlamosEntity, BinarySensorEntity, RestoreEntity):
    """On while an alarm is active."""

    async def async_added_to_hass(self) -> None:
        """Restore the last alarm, also a running one, after a restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is None or last.state not in (STATE_ON, STATE_OFF):
            return
        attrs = last.attributes
        units = attrs.get(ATTR_UNITS)
        data = attrs.get(ATTR_DATA)
        # The feedback deadline is the start of the alarm plus the window.
        deadline = dt_util.parse_datetime(str(attrs.get(ATTR_FEEDBACK_DEADLINE) or ""))
        self.manager.async_restore_alarm(
            active=last.state == STATE_ON,
            keyword=_text(attrs.get(ATTR_KEYWORD)),
            unit=_text(attrs.get(ATTR_UNIT)),
            units=[str(unit) for unit in units] if isinstance(units, list) else [],
            source=_text(attrs.get(ATTR_SOURCE)),
            data=dict(data) if isinstance(data, dict) else {},
            last_alarm=deadline - FEEDBACK_WINDOW if deadline else None,
        )

    @property
    def is_on(self) -> bool:
        """Return True if an alarm is active."""
        return self.manager.state.active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the data of the last alarm."""
        state = self.manager.state
        return {
            ATTR_KEYWORD: state.keyword,
            ATTR_UNIT: state.unit,
            ATTR_UNITS: state.units,
            ATTR_SOURCE: state.source,
            ATTR_DATA: state.data,
            ATTR_FEEDBACK_DEADLINE: (
                deadline.isoformat()
                if (deadline := self.manager.feedback_deadline)
                else None
            ),
        }


class AlamosAlarmBinarySensorUnrecordedData(
    UnrecordedDataMixin, AlamosAlarmBinarySensor
):
    """Alarm binary sensor without the raw data in the history."""
