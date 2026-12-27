"""Constants for the SUB/WAVE Radio integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "subwave_radio"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.MEDIA_PLAYER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.TEXT,
]

CONF_URL = "url"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ADMIN_USERNAME = "admin_username"
CONF_ADMIN_PASSWORD = "admin_password"

DEFAULT_NAME = "SUB/WAVE Radio"
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 120
MAX_REQUEST_LENGTH = 280

# SUB/WAVE HTTP API endpoints (relative to station base URL)
API_HEALTH = "/api/health"
API_NOW_PLAYING = "/api/now-playing"
API_STATE = "/api/state"
API_SESSION = "/api/session"
API_SCHEDULE = "/api/schedule"
API_REQUEST = "/api/request"
API_LIKE = "/api/like"
API_STATION_AUTH = "/api/station-auth"
API_ARTWORK_CURRENT = "/api/artwork/current"
API_PERSONAS = "/api/personas"
API_DJ_SKIP = "/api/dj/skip"
API_SCHEDULE_OVERRIDE = "/api/schedule/override"
API_SETTINGS = "/api/settings"
DEFAULT_STREAM_MOUNT = "/stream.mp3"

# Services
SERVICE_REQUEST_SONG = "request_song"
SERVICE_LIKE_TRACK = "like_track"
SERVICE_SKIP_TRACK = "skip_track"
SERVICE_SELECT_SHOW = "select_show"
SERVICE_CLEAR_SHOW_OVERRIDE = "clear_show_override"
SERVICE_SELECT_DJ = "select_dj"

ATTR_TEXT = "text"
ATTR_NAME = "name"
ATTR_ENTRY_ID = "entry_id"
ATTR_SHOW_ID = "show_id"
ATTR_PERSONA_ID = "persona_id"
ATTR_MINUTES = "minutes"
ATTR_UNTIL = "until"

# Schedule override window limits enforced by the station API.
OVERRIDE_MIN_MINUTES = 15
OVERRIDE_MAX_MINUTES = 720
SCHEDULED_PROGRAMMING = "Scheduled programming"
