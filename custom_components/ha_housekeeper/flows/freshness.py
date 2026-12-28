"""Dialoge der Funktion Sensormonitor: eine Konfigurationsseite."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SubentryFlowResult
from homeassistant.helpers import selector

from ..const import (
    CONF_FG_AGE,
    CONF_FG_JUMPS,
    CONF_FG_MAX_JUMP,
    CONF_FG_MODE,
    CONF_FG_SENSORS,
    CONF_FG_UNIT,
    CONF_MOBILE_TARGETS,
    CONF_NAME,
    CONF_TTS_ENTITY,
    CONF_TTS_PLAYER,
    DEFAULT_FG_AGE,
    DEFAULT_FG_MAX_JUMP,
    FG_MODE_REPORTED,
    FG_MODES,
    FG_UNIT_DAYS,
    FG_UNIT_HOURS,
    FG_UNITS,
    clean_instance_name,
    instance_name,
    instance_title,
)
from .common import (
    _POOL_NOTIFY_DEFAULTS,
    _flatten_sections,
    _notify_fields,
    _number,
    _sections_schema,
    _select,
    _suggest,
    _validate_notify,
)

_CLEARABLE = (CONF_MOBILE_TARGETS, CONF_TTS_ENTITY, CONF_TTS_PLAYER)


def _fg_schema(hass, defaults: dict[str, Any]) -> vol.Schema:
    """Die Seite: Überwachung (Sensoren, Höchstalter, Art der Prüfung) und Benachrichtigungen."""
    general: dict[Any, Any] = {
        vol.Optional(CONF_NAME, description=_suggest(CONF_NAME, defaults)): str,
        vol.Required(
            CONF_FG_SENSORS, description=_suggest(CONF_FG_SENSORS, defaults)
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["sensor", "binary_sensor"], multiple=True)
        ),
        vol.Required(
            CONF_FG_AGE, default=defaults.get(CONF_FG_AGE, DEFAULT_FG_AGE)
        ): _number(1, 8760),
        vol.Required(
            CONF_FG_UNIT, default=defaults.get(CONF_FG_UNIT, FG_UNIT_HOURS)
        ): _select(FG_UNITS, "freshness_unit", mode=selector.SelectSelectorMode.DROPDOWN),
        vol.Required(
            CONF_FG_MODE, default=defaults.get(CONF_FG_MODE, FG_MODE_REPORTED)
        ): _select(FG_MODES, "freshness_mode", mode=selector.SelectSelectorMode.LIST),
        vol.Required(
            CONF_FG_JUMPS, default=defaults.get(CONF_FG_JUMPS, False)
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_FG_MAX_JUMP, default=defaults.get(CONF_FG_MAX_JUMP, DEFAULT_FG_MAX_JUMP)
        ): _number(0.001, 1000000, step="any"),
    }
    return _sections_schema(
        general,
        _notify_fields(hass, {**_POOL_NOTIFY_DEFAULTS, **defaults}, with_action=False),
    )


def _validate_fg(flat: dict[str, Any]) -> dict[str, str]:
    errors = _validate_notify(flat, require_method=True)
    if not flat.get(CONF_FG_SENSORS):
        errors["base"] = "no_sensors"
    elif flat.get(CONF_FG_UNIT) == FG_UNIT_DAYS and float(flat.get(CONF_FG_AGE) or 0) > 365:
        errors["base"] = "age_too_long"
    return errors


def fg_data(flat: dict[str, Any]) -> dict[str, Any]:
    """Eingaben speichern; geleerte optionale Felder werden explizit auf None gesetzt."""
    data = {**{key: None for key in _CLEARABLE}, **flat}
    data.pop(CONF_NAME, None)
    data[CONF_FG_AGE] = int(data[CONF_FG_AGE])
    data[CONF_FG_SENSORS] = [str(s) for s in data[CONF_FG_SENSORS]]
    return data


def new_fg_data(flat: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in fg_data(flat).items() if value is not None}


class FreshnessGuardOptions:
    """Konfigurationsseite des Sensormonitors (kein Menü, der Name ist ein Feld)."""

    async def async_step_fg_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        subentry = self._get_reconfigure_subentry()
        defaults = {**self._current, CONF_NAME: instance_name(subentry.title)}
        if user_input is not None:
            flat = _flatten_sections(user_input)
            errors = _validate_fg(flat)
            if not errors:
                name = (flat.get(CONF_NAME) or "").strip()
                self.hass.config_entries.async_update_subentry(
                    self._get_entry(),
                    subentry,
                    title=instance_title(
                        self.hass, self.function_type, clean_instance_name(self.function_type, name)
                    ),
                    data={**subentry.data, **fg_data(flat)},
                )
                return self.async_abort(reason="reconfigure_successful")
            defaults = {**defaults, **flat}
        return self.async_show_form(
            step_id="fg_settings", data_schema=_fg_schema(self.hass, defaults), errors=errors
        )
