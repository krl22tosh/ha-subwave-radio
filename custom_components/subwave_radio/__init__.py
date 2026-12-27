"""The SUB/WAVE Radio integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SubwaveApiClient, SubwaveRequestError
from .const import (
    ATTR_ENTRY_ID,
    ATTR_MINUTES,
    ATTR_NAME,
    ATTR_PERSONA_ID,
    ATTR_SHOW_ID,
    ATTR_TEXT,
    ATTR_UNTIL,
    CONF_ADMIN_PASSWORD,
    CONF_ADMIN_USERNAME,
    CONF_PASSWORD,
    CONF_URL,
    DOMAIN,
    MAX_REQUEST_LENGTH,
    OVERRIDE_MAX_MINUTES,
    OVERRIDE_MIN_MINUTES,
    PLATFORMS,
    SERVICE_CLEAR_SHOW_OVERRIDE,
    SERVICE_LIKE_TRACK,
    SERVICE_REQUEST_SONG,
    SERVICE_SELECT_DJ,
    SERVICE_SELECT_SHOW,
    SERVICE_SKIP_TRACK,
)
from .coordinator import SubwaveDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

SERVICE_REQUEST_SONG_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TEXT): vol.All(
            cv.string, vol.Length(min=1, max=MAX_REQUEST_LENGTH)
        ),
        vol.Optional(ATTR_NAME): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SERVICE_LIKE_TRACK_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SERVICE_SKIP_TRACK_SCHEMA = SERVICE_LIKE_TRACK_SCHEMA
SERVICE_CLEAR_SHOW_OVERRIDE_SCHEMA = SERVICE_LIKE_TRACK_SCHEMA

SERVICE_SELECT_SHOW_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_SHOW_ID, default=None): vol.Any(None, cv.string),
        vol.Optional(ATTR_UNTIL, default="schedule-change"): vol.In(
            ["fixed", "schedule-change"]
        ),
        vol.Optional(ATTR_MINUTES): vol.All(
            vol.Coerce(int),
            vol.Range(min=OVERRIDE_MIN_MINUTES, max=OVERRIDE_MAX_MINUTES),
        ),
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SERVICE_SELECT_DJ_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_PERSONA_ID): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SUB/WAVE Radio from a config entry."""
    session = async_get_clientsession(hass)
    client = SubwaveApiClient(
        session=session,
        base_url=entry.data[CONF_URL],
        password=entry.data.get(CONF_PASSWORD),
        admin_username=entry.options.get(
            CONF_ADMIN_USERNAME, entry.data.get(CONF_ADMIN_USERNAME)
        ),
        admin_password=entry.options.get(
            CONF_ADMIN_PASSWORD, entry.data.get(CONF_ADMIN_PASSWORD)
        ),
    )

    coordinator = SubwaveDataUpdateCoordinator(hass, client, entry)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        # Station server down at startup: still create entities (unavailable)
        # and let the coordinator's poll interval revive them when the
        # station returns, instead of the entry sitting in setup-retry
        # with only restored orphan entities.
        _LOGGER.warning(
            "SUB/WAVE station unreachable at setup; entities will stay "
            "unavailable until the station server is back"
        )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _async_register_services(hass)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload integration when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if not hass.data.get(DOMAIN):
            for service in (
                SERVICE_REQUEST_SONG,
                SERVICE_LIKE_TRACK,
                SERVICE_SKIP_TRACK,
                SERVICE_SELECT_SHOW,
                SERVICE_CLEAR_SHOW_OVERRIDE,
                SERVICE_SELECT_DJ,
            ):
                hass.services.async_remove(DOMAIN, service)
    return unload_ok


def _resolve_coordinators(
    hass: HomeAssistant, entry_id: str | None
) -> list[SubwaveDataUpdateCoordinator]:
    entries: dict[str, Any] = hass.data.get(DOMAIN, {})
    if not entries:
        raise HomeAssistantError("No SUB/WAVE Radio stations are configured.")
    if entry_id:
        coordinator = entries.get(entry_id)
        if coordinator is None:
            raise HomeAssistantError(f"Unknown SUB/WAVE config entry: {entry_id}")
        return [coordinator]
    return list(entries.values())


def _async_register_services(hass: HomeAssistant) -> None:
    """Register domain services if not already registered."""
    if not hass.services.has_service(DOMAIN, SERVICE_REQUEST_SONG):

        async def handle_request_song(call: ServiceCall) -> None:
            text: str = call.data[ATTR_TEXT]
            requester: str | None = call.data.get(ATTR_NAME)
            entry_id: str | None = call.data.get(ATTR_ENTRY_ID)

            # Resolve Home Assistant user name if requester was not explicitly passed
            if not requester and call.context.user_id:
                user = await hass.auth.async_get_user(call.context.user_id)
                if user and user.name:
                    requester = user.name.split()[0]

            for coordinator in _resolve_coordinators(hass, entry_id):
                try:
                    await coordinator.client.async_request_song(
                        text=text, name=requester
                    )
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_REQUEST_SONG,
            handle_request_song,
            schema=SERVICE_REQUEST_SONG_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LIKE_TRACK):

        async def handle_like_track(call: ServiceCall) -> None:
            entry_id: str | None = call.data.get(ATTR_ENTRY_ID)
            for coordinator in _resolve_coordinators(hass, entry_id):
                try:
                    await coordinator.client.async_like_track()
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_LIKE_TRACK,
            handle_like_track,
            schema=SERVICE_LIKE_TRACK_SCHEMA,
        )


    if not hass.services.has_service(DOMAIN, SERVICE_SKIP_TRACK):

        async def handle_skip_track(call: ServiceCall) -> None:
            for coordinator in _resolve_coordinators(
                hass, call.data.get(ATTR_ENTRY_ID)
            ):
                expect_id = None
                if coordinator.data:
                    expect_id = coordinator.data.now_playing.get(
                        "subsonic_id"
                    ) or coordinator.data.now_playing.get("subsonicId")
                try:
                    await coordinator.client.async_skip_track(expect_id)
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_SKIP_TRACK,
            handle_skip_track,
            schema=SERVICE_SKIP_TRACK_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SELECT_SHOW):

        async def handle_select_show(call: ServiceCall) -> None:
            until: str = call.data.get(ATTR_UNTIL, "schedule-change")
            minutes: int | None = call.data.get(ATTR_MINUTES)
            if until == "fixed" and minutes is None:
                raise HomeAssistantError(
                    "minutes is required when until is 'fixed' "
                    f"({OVERRIDE_MIN_MINUTES}-{OVERRIDE_MAX_MINUTES})."
                )
            for coordinator in _resolve_coordinators(
                hass, call.data.get(ATTR_ENTRY_ID)
            ):
                try:
                    await coordinator.client.async_select_show(
                        call.data.get(ATTR_SHOW_ID),
                        minutes=minutes,
                        until=until,
                    )
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_SELECT_SHOW,
            handle_select_show,
            schema=SERVICE_SELECT_SHOW_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_CLEAR_SHOW_OVERRIDE):

        async def handle_clear_show_override(call: ServiceCall) -> None:
            for coordinator in _resolve_coordinators(
                hass, call.data.get(ATTR_ENTRY_ID)
            ):
                try:
                    await coordinator.client.async_clear_show_override()
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_CLEAR_SHOW_OVERRIDE,
            handle_clear_show_override,
            schema=SERVICE_CLEAR_SHOW_OVERRIDE_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SELECT_DJ):

        async def handle_select_dj(call: ServiceCall) -> None:
            for coordinator in _resolve_coordinators(
                hass, call.data.get(ATTR_ENTRY_ID)
            ):
                try:
                    await coordinator.client.async_select_dj(
                        call.data[ATTR_PERSONA_ID]
                    )
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_SELECT_DJ,
            handle_select_dj,
            schema=SERVICE_SELECT_DJ_SCHEMA,
        )
