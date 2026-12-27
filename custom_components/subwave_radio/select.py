"""Select platform for SUB/WAVE Radio show and DJ controls."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SubwaveRequestError
from .const import DOMAIN, SCHEDULED_PROGRAMMING
from .coordinator import SubwaveDataUpdateCoordinator
from .entity import SubwaveEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SUB/WAVE Radio selects."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SubwaveShowSelect(coordinator),
            SubwaveDjSelect(coordinator),
        ]
    )


class SubwaveShowSelect(SubwaveEntity, SelectEntity):
    """Pin a show until the schedule changes, or return to the schedule.

    Options come from the station's public /api/schedule roster. Selecting
    a show posts a schedule override (admin); selecting
    "Scheduled programming" clears any override.
    """

    _attr_translation_key = "show"
    _attr_icon = "mdi:calendar-star"

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "show_select")

    @property
    def options(self) -> list[str]:
        """Return scheduled programming plus every show name."""
        names = [SCHEDULED_PROGRAMMING]
        if self.coordinator.data:
            names.extend(show["name"] for show in self.coordinator.data.shows)
        return names

    @property
    def current_option(self) -> str | None:
        """Return the pinned show, else scheduled programming."""
        data = self.coordinator.data
        if not data:
            return None
        override = data.schedule_override or {}
        pinned_id = override.get("showId")
        if pinned_id:
            for show in data.shows:
                if show["id"] == pinned_id:
                    return show["name"]
        return SCHEDULED_PROGRAMMING

    async def async_select_option(self, option: str) -> None:
        """Pin the chosen show or clear the override."""
        client = self.coordinator.client
        try:
            if option == SCHEDULED_PROGRAMMING:
                await client.async_clear_show_override()
            else:
                show_id = next(
                    (
                        show["id"]
                        for show in (self.coordinator.data.shows if self.coordinator.data else [])
                        if show["name"] == option
                    ),
                    None,
                )
                if show_id is None:
                    raise HomeAssistantError(f"Unknown SUB/WAVE show: {option}")
                await client.async_select_show(
                    show_id, until="schedule-change"
                )
        except SubwaveRequestError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()


class SubwaveDjSelect(SubwaveEntity, SelectEntity):
    """Select the operator-chosen DJ persona.

    Options come from the station's public /api/personas roster. A live
    show's own persona still takes precedence on air; this sets the
    persona used outside shows (activePersonaId).
    """

    _attr_translation_key = "dj"
    _attr_icon = "mdi:account-music"

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "dj_select")

    @property
    def options(self) -> list[str]:
        """Return every DJ persona name."""
        if not self.coordinator.data:
            return []
        return [persona["name"] for persona in self.coordinator.data.personas]

    @property
    def current_option(self) -> str | None:
        """Return the active persona name."""
        data = self.coordinator.data
        if not data or not data.active_persona_id:
            return None
        for persona in data.personas:
            if persona["id"] == data.active_persona_id:
                return persona["name"]
        return None

    async def async_select_option(self, option: str) -> None:
        """Set the active DJ persona."""
        persona_id = next(
            (
                persona["id"]
                for persona in (
                    self.coordinator.data.personas if self.coordinator.data else []
                )
                if persona["name"] == option
            ),
            None,
        )
        if persona_id is None:
            raise HomeAssistantError(f"Unknown SUB/WAVE DJ: {option}")
        try:
            await self.coordinator.client.async_select_dj(persona_id)
        except SubwaveRequestError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
