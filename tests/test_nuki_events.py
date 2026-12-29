"""Auslöser des Nuki-Schlosses (MQTT) in Zähler und Protokoll des Türwächters."""

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import (
    async_fire_mqtt_message,
    async_mock_service,
)

from custom_components.ha_housekeeper.const import DOMAIN
from custom_components.ha_housekeeper.flows.door_guard import _validate_dg
from custom_components.ha_housekeeper.nuki_events import category, parse_event

from .test_door_guard import LOCK, _entries, _set_lock, _setup

TOPIC = "nuki/4A3C7527/lockActionEvent"
OPS = "sensor.door_lock_operations"

# echte Nachrichten eines Smart Lock Pro: Drehen, Falle, Knopf zu/auf, Keypad Zurück-Taste/Code
REAL = ["2,1,0,0,0", "3,1,0,0,0", "2,2,0,0,1", "1,2,0,0,1", "2,0,84310,0,0", "1,0,84310,8192,1"]


@pytest.fixture
def expected_lingering_timers() -> bool:
    """Der MQTT-Testclient lässt seinen eigenen Zeitgeber stehen."""
    return True


def test_parse_and_category() -> None:
    events = [parse_event(raw) for raw in REAL]
    assert [category(e, [84310]) for e in events] == [
        "turned", "turned", "button", "button", "keypad", "keypad"]
    assert category(events[4], []) == "app"          # Keypad noch unbekannt
    assert category(parse_event("2,3,0,0,0"), []) == "timer"
    assert category(parse_event("2,172,0,0,0"), []) == "home_assistant"
    assert category(parse_event("2,99,0,0,0"), []) == "other"
    assert parse_event("kaputt") is None and parse_event("1,2,3") is None
    assert not parse_event("90,2,0,0,1").counted


def test_topic_validation() -> None:
    base = {"mobile_enabled": False}
    assert _validate_dg({**base, "nuki_event_topic": "nuki/+/x"}) == {"base": "invalid_topic"}
    assert _validate_dg({**base, "nuki_event_topic": TOPIC}) == {}


async def _fire(hass: HomeAssistant, payload: str) -> None:
    async_fire_mqtt_message(hass, TOPIC, payload)
    await hass.async_block_till_done()


async def test_counts_by_trigger_from_the_lock(hass: HomeAssistant, mqtt_mock) -> None:
    await _setup(hass, lock_state="locked", nuki_event_topic=TOPIC)
    for payload in ["1,0,84310,8192,1", "2,0,84310,0,0", "1,2,0,0,1", "2,1,0,0,0", "90,2,0,0,1", "x"]:
        await _fire(hass, payload)
    await _set_lock(hass, "unlocked", "locked")      # Zustandswechsel zählen nicht doppelt
    state = hass.states.get(OPS)
    assert state.state == "4"
    attrs = state.attributes
    assert attrs["keypad"] == 2 and attrs["button"] == 1 and attrs["turned"] == 1
    assert attrs["external"] == 4 and attrs["guard"] == 0 and attrs["motor"] == 3
    assert attrs["last_7_days"] == 4 and list(attrs["days"].values()) == [4]


async def test_log_gets_the_trigger_in_either_order(hass: HomeAssistant, mqtt_mock) -> None:
    await _setup(hass, lock_state="locked", nuki_event_topic=TOPIC)
    await _fire(hass, "1,2,0,0,1")                   # erst Meldung, dann Zustand
    await _set_lock(hass, "unlocked")
    assert _entries(hass)[0]["trigger"] == "button" and _entries(hass)[0]["event"] == "1,2,0,0,1"
    await _set_lock(hass, "locked")                  # erst Zustand, dann Meldung
    await _fire(hass, "2,1,0,0,0")
    assert _entries(hass)[0]["trigger"] == "turned" and _entries(hass)[1]["trigger"] == "button"


async def test_own_command_counts_as_guard(hass: HomeAssistant, mqtt_mock) -> None:
    async_mock_service(hass, "lock", "lock")
    entry = await _setup(hass, lock_state="unlocked", nuki_event_topic=TOPIC)
    await hass.data[DOMAIN][entry.entry_id].async_run_action("lock", "test")
    await _fire(hass, "2,172,0,0,0")
    await _set_lock(hass, "locked")
    attrs = hass.states.get(OPS).attributes
    assert attrs["guard"] == 1 and attrs["external"] == 0 and attrs["home_assistant"] == 0
    assert _entries(hass)[0]["source"] == "rule"
    await _fire(hass, "1,172,0,0,0")                 # danach ein fremder Befehl aus Home Assistant
    assert hass.states.get(OPS).attributes["home_assistant"] == 1


async def test_keypad_and_events_survive_reload(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, lock_state="locked", nuki_event_topic=TOPIC)
    await _fire(hass, "1,0,84310,8192,1")
    assert await hass.config_entries.async_reload(entry.hub_id)
    await hass.async_block_till_done()
    await _fire(hass, "2,0,84310,0,0")
    ctrl = hass.data[DOMAIN][entry.entry_id]
    assert ctrl.keypad_ids == [84310] and [e["trigger"] for e in ctrl.events] == ["keypad", "keypad"]


async def test_without_mqtt_state_changes_still_count(hass: HomeAssistant) -> None:
    await _setup(hass, lock_state="locked", nuki_event_topic=TOPIC)
    await _set_lock(hass, "unlocked")
    state = hass.states.get(OPS)
    assert state.state == "1" and "motor" not in state.attributes
    assert hass.states.get(LOCK).state == "unlocked"
