"""Tests für die Funktion Aktualitätswächter."""

import asyncio
from datetime import timedelta

from homeassistant.core import CoreState, HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_fire_time_changed,
    async_mock_service,
)

from .helpers import is_menu, make_entry, new_instance, reconfigure, sectioned
from custom_components.ha_housekeeper.const import DOMAIN
from custom_components.ha_housekeeper.freshness_guard import (
    format_age, format_value, jump_kind, last_seen,
)
from custom_components.ha_housekeeper.issues import collect_references

SENSOR = "sensor.wasserzaehler"
OTHER = "sensor.heizung"
ATTRS = {"friendly_name": "Wasserzähler", "unit_of_measurement": "m³"}
BASE = {
    "function_type": "freshness_guard", "name": "Zähler", "freshness_sensors": [SENSOR],
    "max_age": 24, "max_age_unit": "hours", "check_mode": "reported",
    "mobile_enabled": True, "mobile_targets": ["mobile_app_phone"],
    "tts_enabled": False, "persistent_enabled": False,
}
START = "2026-01-05 12:00:00+01:00"


async def _setup(hass: HomeAssistant, freezer, value="123.4", **over):
    freezer.move_to(START)
    hass.config.language = "en"
    push = async_mock_service(hass, "notify", "mobile_app_phone")
    hass.states.async_set(SENSOR, value, ATTRS)
    entry = make_entry(domain=DOMAIN, title="Zähler", data={**BASE, **over})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.hub_id)
    await hass.async_block_till_done()
    return entry, hass.data[DOMAIN][entry.entry_id], push


async def _advance(hass, freezer, **delta) -> None:
    freezer.tick(timedelta(**delta))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    # der Zeitgeber-Task wird nicht verfolgt: die Schleife kurz weiterlaufen lassen
    for _ in range(5):
        await asyncio.sleep(0)
    await hass.async_block_till_done()


def _messages(push):
    return [c.data["message"] for c in push if c.data["message"] != "clear_notification"]


def _entity(hass, platform, key, entry):
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")


# --- reine Funktionen ------------------------------------------------------------------------


def test_format_age() -> None:
    text = {"day": "d", "hour": "h", "minute": "min"}
    assert format_age(timedelta(days=3, hours=4, minutes=5), text) == "3 d 4 h"
    assert format_age(timedelta(hours=5, minutes=30), text) == "5 h"
    assert format_age(timedelta(minutes=20), text) == "20 min"


def test_last_seen_by_mode() -> None:
    now = dt_util.utcnow()
    state = State(SENSOR, "1", last_changed=now - timedelta(hours=5), last_reported=now)
    assert last_seen(None, "reported") is None
    assert last_seen(state, "reported") == now                          # hat gemeldet
    assert last_seen(state, "changed") == now - timedelta(hours=5)      # Wert geändert
    gone = State(SENSOR, "unavailable", last_changed=now - timedelta(hours=9), last_reported=now)
    assert last_seen(gone, "reported") == now - timedelta(hours=9)      # nicht verfügbar: seit wann


# --- Controller --------------------------------------------------------------------------------


async def test_silent_sensor_is_reported_once_and_cleared_when_it_reports(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    await _advance(hass, freezer, hours=23)
    assert not ctrl.stale and not _messages(push)                         # noch jung
    await _advance(hass, freezer, hours=2)
    assert list(ctrl.stale) == [SENSOR]
    (message,) = _messages(push)
    assert "Zähler" in message and "Wasserzähler" in message and "1 d 1 h" in message
    assert "no report" in message
    # weitere Prüfungen ändern nichts, es gibt keine zweite Meldung
    await _advance(hass, freezer, minutes=30)
    assert len(_messages(push)) == 1
    # der Sensor meldet wieder (gleicher Wert): Entwarnung sofort
    hass.states.async_set(SENSOR, "123.4", ATTRS)
    await hass.async_block_till_done()
    assert not ctrl.stale
    assert push[-1].data["message"] == "clear_notification" and len(_messages(push)) == 1


async def test_entities(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    problem = _entity(hass, "binary_sensor", "freshness_problem", entry)
    count = _entity(hass, "sensor", "freshness_stale", entry)
    assert hass.states.get(problem).state == "off" and hass.states.get(count).state == "0"
    await _advance(hass, freezer, hours=25)
    assert hass.states.get(problem).state == "on"
    assert hass.states.get(problem).attributes["sensors"] == [SENSOR]
    assert hass.states.get(count).state == "1"
    assert hass.states.get(count).attributes["sensors"] == ["Wasserzähler"]
    assert SENSOR in hass.states.get(count).attributes["last_seen"]
    button = _entity(hass, "button", "freshness_check_now", entry)
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    assert len(_messages(push)) == 1


async def test_changed_mode_ignores_reports_with_the_same_value(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, check_mode="changed")
    await _advance(hass, freezer, hours=20)
    hass.states.async_set(SENSOR, "123.4", ATTRS)                         # nur gemeldet, nicht geändert
    await _advance(hass, freezer, hours=5)
    assert list(ctrl.stale) == [SENSOR] and "unchanged" in _messages(push)[0]
    hass.states.async_set(SENSOR, "123.5", ATTRS)                         # echte Änderung
    await hass.async_block_till_done()
    assert not ctrl.stale


async def test_reported_mode_counts_reports_with_the_same_value(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    await _advance(hass, freezer, hours=20)
    hass.states.async_set(SENSOR, "123.4", ATTRS)
    await _advance(hass, freezer, hours=20)                               # 20 h seit der letzten Meldung
    assert not ctrl.stale and not _messages(push)


async def test_unavailable_counts_after_the_maximum_age(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, value="unavailable")
    await _advance(hass, freezer, hours=23)
    assert not ctrl.stale
    await _advance(hass, freezer, hours=2)
    assert list(ctrl.stale) == [SENSOR] and "unavailable for 1 d 1 h" in _messages(push)[0]


async def test_german_text_and_days_unit(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, max_age=3, max_age_unit="days")
    hass.config.language = "de"
    await _advance(hass, freezer, hours=71)
    assert not ctrl.stale
    await _advance(hass, freezer, hours=2)
    (message,) = _messages(push)
    assert message.startswith("„Zähler“: 1 Sensor(en) ohne Meldung:")
    assert "seit 3 T 1 Std. keine Meldung" in message


async def test_message_is_resent_only_when_the_list_changes(hass: HomeAssistant, freezer) -> None:
    hass.states.async_set(OTHER, "20", {"friendly_name": "Heizung"})
    entry, ctrl, push = await _setup(hass, freezer, freshness_sensors=[SENSOR, OTHER])
    await _advance(hass, freezer, hours=12)
    hass.states.async_set(OTHER, "21", {"friendly_name": "Heizung"})      # Heizung meldet noch einmal
    await _advance(hass, freezer, hours=13)
    assert list(ctrl.stale) == [SENSOR]                                   # nur der Wasserzähler schweigt
    assert len(_messages(push)) == 1 and "Heizung" not in _messages(push)[0]
    await _advance(hass, freezer, hours=12)
    assert sorted(ctrl.stale) == [OTHER, SENSOR]
    assert len(_messages(push)) == 2 and "Heizung" in _messages(push)[1] and "Wasserzähler" in _messages(push)[1]
    await _advance(hass, freezer, hours=3)
    assert len(_messages(push)) == 2                                      # nur das Alter wächst


async def test_missing_entity_is_not_reported(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, freshness_sensors=[SENSOR, "sensor.gibt_es_nicht"])
    await _advance(hass, freezer, hours=48)
    assert list(ctrl.stale) == [SENSOR]          # fehlende Entitäten meldet der Reparaturhinweis


async def test_switch_off_pauses_and_clears(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    await _advance(hass, freezer, hours=25)
    assert len(_messages(push)) == 1
    switch = _entity(hass, "switch", "freshness_active", entry)
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert not ctrl.stale and push[-1].data["message"] == "clear_notification"
    await _advance(hass, freezer, hours=30)
    assert not ctrl.stale and len(_messages(push)) == 1
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    assert list(ctrl.stale) == [SENSOR]          # beim Einschalten wird neu bewertet
    assert len(_messages(push)) == 2


async def test_a_silent_sensor_stays_reported_across_a_restart(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    await _advance(hass, freezer, hours=25)
    assert len(_messages(push)) == 1
    assert await hass.config_entries.async_unload(entry.hub_id)
    # Neustart: der Zustandsspeicher beginnt neu, der Sensor sieht „frisch“ aus
    hass.states.async_remove(SENSOR)
    hass.states.async_set(SENSOR, "123.4", ATTRS)
    assert await hass.config_entries.async_setup(entry.hub_id)
    await hass.async_block_till_done()
    ctrl2 = hass.data[DOMAIN][entry.entry_id]
    assert list(ctrl2.stale) == [SENSOR]                                   # bleibt stumm, bis er etwas meldet
    assert len(_messages(push)) == 1                                       # und wird nicht noch einmal gemeldet
    await _advance(hass, freezer, hours=1)
    assert list(ctrl2.stale) == [SENSOR]
    hass.states.async_set(SENSOR, "124.0", ATTRS)                          # meldet wieder
    await hass.async_block_till_done()
    assert not ctrl2.stale and push[-1].data["message"] == "clear_notification"


# --- Zählersprünge -----------------------------------------------------------------------------


def test_jump_kind_and_format() -> None:
    assert jump_kind(None, 5, 20) is None and jump_kind(5, 25, 20) is None
    assert jump_kind(5, 25.1, 20) == "rise" and jump_kind(5, 4.9, 20) == "drop"
    assert format_value(11057.5, True) == "11057,5" and format_value(0.0, True) == "0"
    assert format_value(1.2345, False) == "1.234" and format_value(100.0, False) == "100"


async def _value(hass, value) -> None:
    hass.states.async_set(SENSOR, value, ATTRS)
    await hass.async_block_till_done()


async def test_jumps_are_reported_once(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, value="11057.5", report_jumps=True, max_jump=20)
    hass.config.language = "de"
    await _value(hass, "11060")                                            # normaler Verbrauch
    assert not _messages(push)
    await _value(hass, "unavailable")
    await _value(hass, "0.0")
    assert _messages(push) == ["Wasserzähler ist von 11060 auf 0 m³ gefallen."]
    await _value(hass, "0.4")
    assert len(_messages(push)) == 1
    await _value(hass, "11132.24")
    assert _messages(push)[1] == "Wasserzähler ist auf einmal von 0,4 auf 11132,24 m³ gestiegen."


async def test_jumps_are_off_by_default_and_with_the_switch(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    await _value(hass, "0")
    assert not _messages(push) and not ctrl.values
    entry, ctrl, push = await _setup_second(hass, freezer)
    await ctrl.async_set_enabled(False)
    await _value(hass, "500")
    assert not _messages(push) and ctrl.values == {SENSOR: 500.0}          # der Stand läuft mit
    await ctrl.async_set_enabled(True)
    await _value(hass, "501")
    assert not _messages(push)


async def _setup_second(hass, freezer):
    for hub in hass.config_entries.async_entries(DOMAIN):
        await hass.config_entries.async_remove(hub.entry_id)
    return await _setup(hass, freezer, report_jumps=True, max_jump=20)


async def test_jump_across_a_restart_is_reported_after_the_start(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer, report_jumps=True, max_jump=20)
    await _value(hass, "124")
    assert await hass.config_entries.async_unload(entry.hub_id)
    hass.set_state(CoreState.starting)
    hass.states.async_set(SENSOR, "0", ATTRS)
    assert await hass.config_entries.async_setup(entry.hub_id)
    await hass.async_block_till_done()
    assert not _messages(push)                                             # erst nach dem Start
    hass.set_state(CoreState.running)
    hass.bus.async_fire("homeassistant_started")
    await hass.async_block_till_done()
    assert _messages(push) == ["Wasserzähler dropped from 124 to 0 m³."]


# --- Dialoge und Verweise ------------------------------------------------------------------


async def test_config_flow(hass: HomeAssistant) -> None:
    result = await new_instance(hass, "freshness_guard")
    assert result["step_id"] == "new_freshness_guard"
    flow = hass.config_entries.subentries
    data = {"freshness_sensors": [SENSOR], "max_age": 3, "max_age_unit": "days",
            "check_mode": "reported", "mobile_enabled": False, "tts_enabled": False,
            "persistent_enabled": True}
    bad = await flow.async_configure(result["flow_id"], sectioned({**data, "freshness_sensors": []}))
    assert bad["errors"] == {"base": "no_sensors"}
    bad = await flow.async_configure(result["flow_id"], sectioned({**data, "max_age": 400}))
    assert bad["errors"] == {"base": "age_too_long"}
    bad = await flow.async_configure(
        result["flow_id"], sectioned({**data, "persistent_enabled": False}))
    assert bad["errors"] == {"base": "no_method"}
    ok = await flow.async_configure(result["flow_id"], sectioned({**data, "name": "Wasserzähler"}))
    assert ok["type"] is FlowResultType.CREATE_ENTRY
    assert ok["data"]["freshness_sensors"] == [SENSOR] and ok["data"]["max_age"] == 3
    assert "name" not in ok["data"]


async def test_settings_page_saves(hass: HomeAssistant, freezer) -> None:
    entry, ctrl, push = await _setup(hass, freezer)
    flow = hass.config_entries.subentries
    result = await reconfigure(hass, entry)
    assert result["step_id"] == "fg_settings" and not is_menu(result)
    data = {"name": "Heizung", "freshness_sensors": [SENSOR, OTHER], "max_age": 2,
            "max_age_unit": "days", "check_mode": "changed", "mobile_enabled": True,
            "mobile_targets": ["mobile_app_phone"], "tts_enabled": False, "persistent_enabled": False,
            "report_jumps": True, "max_jump": 5.5}
    done = await flow.async_configure(result["flow_id"], sectioned(data))
    assert done["type"] is FlowResultType.ABORT and done["reason"] == "reconfigure_successful"
    assert entry.options["freshness_sensors"] == [SENSOR, OTHER]
    assert entry.options["max_age"] == 2 and entry.options["check_mode"] == "changed"
    assert entry.options["report_jumps"] is True and entry.options["max_jump"] == 5.5
    assert entry.title.endswith("Heizung")


def test_references() -> None:
    entry = make_entry(domain=DOMAIN, title="Zähler", data={**BASE, "freshness_sensors": [SENSOR, OTHER]})
    entities, _ = collect_references(entry.sub)
    assert SENSOR in entities and OTHER in entities
