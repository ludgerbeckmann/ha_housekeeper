"""Logik der Funktion "Türwächter"."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    BATTERY_HYSTERESIS,
    BLOCK_RETRY,
    CONF_BATTERY_CHARGING,
    CONF_BATTERY_FULL,
    CONF_BATTERY_FULL_NOTIFY,
    CONF_BATTERY_LOW,
    CONF_BATTERY_SENSOR,
    DEFAULT_BATTERY_FULL,
    DEFAULT_BATTERY_LOW,
    CONF_BLOCK_ACTION,
    CONF_CONTACT,
    CONF_LOCK,
    CONF_MANUAL_OVERRIDE,
    CONF_MANUAL_PAUSE_MINUTES,
    CONF_OPEN_ALERT_MINUTES,
    CONF_OPEN_ALERT_REPEAT,
    CONF_PRESENCE,
    CONF_RETRY_MINUTES,
    CONF_LOCK_AWAY,
    CONF_LOCK_AWAY_MINUTES,
    CONF_EVENT_TOPIC,
    CONF_LOCK_CLOSED,
    CONF_LOCK_RELOCK,
    CONF_LOCK_ONLY_IF,
    CONF_LOCK_SKIP_IF,
    CONF_LOCK_TIME,
    CONF_RULES,
    CONF_UNLOCK_ARRIVAL,
    CONF_UNLOCK_FREE,
    CONF_UNLOCK_HOME,
    CONF_UNLOCK_ONLY_IF,
    CONF_UNLOCK_SKIP_IF,
    CONF_UNLOCK_WORKDAY,
    CONF_WORKDAY,
    CONF_VERIFY_SECONDS,
    DEFAULT_MANUAL_PAUSE_MINUTES,
    DEFAULT_OPEN_ALERT_MINUTES,
    DEFAULT_OPEN_ALERT_REPEAT,
    DEFAULT_RETRY_MINUTES,
    DEFAULT_VERIFY_SECONDS,
    DOMAIN,
    MANUAL_PAUSE,
    PC_ALL_AWAY,
    PC_IGNORE,
    PC_SOMEONE_HOME,
    PM_ANY_HOME,
    DEFAULT_PRESENCE_MINUTES,
    PM_ALL_AWAY,
    R_ACTION,
    R_ENABLED,
    R_DELAY,
    R_ENTITY,
    R_FOR_MINUTES,
    R_ID,
    R_ONLY_IF_ON,
    R_PRESENCE,
    R_PRESENCE_MODE,
    R_SKIP_IF_ON,
    R_TIME,
    R_TO_STATE,
    R_TRIGGER,
    R_WEEKDAYS,
    RULE_LOCK,
    RULE_UNLOCK,
    TRIGGER_DOOR_CLOSED,
    TRIGGER_PRESENCE,
    TRIGGER_STATE,
    TRIGGER_TIME,
    WEEKDAYS,
    signal_update,
)
from .nuki_events import (
    ACTIONS_LOCK,
    CATEGORIES,
    CAT_APP,
    CAT_BUTTON,
    CAT_GUARD,
    CAT_HA,
    CAT_KEYPAD,
    CAT_OTHER,
    CAT_TIMER,
    CAT_TURNED,
    category,
    parse_event,
)
from .notify import Notifier, async_safe_call, entry_opt

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
LOCKED = "locked"
UNLOCKED = "unlocked"
OWN_ACTION_WINDOW = 120  # Sekunden, in denen eine Zustandsänderung als eigene gilt
LOG_MAX = 200  # Einträge im Protokoll (ältere fallen weg)
LOG_ATTR_MAX = 30  # Einträge, die der Sensor als Attribut zeigt
OPS_KEEP_DAYS = 60  # Tage, für die Schaltvorgänge gezählt bleiben
OPS_GUARD = "guard"  # vom Türwächter ausgelöst
OPS_EXTERNAL = "external"  # alles andere (Hand, Knopf, App, andere Automatisierungen)
SRC_RULE = "rule"
SRC_DEVICE = "device"  # am Schloss bedient (Tastenfeld, App, Fob, Hand)
SRC_USER = "user"  # über Home Assistant von einem Benutzer
SRC_HA = "ha"  # über Home Assistant von einer Automatisierung/einem Skript
_TRANSIENT = ("locking", "unlocking")
EVENTS_MAX = 50  # letzte Meldungen des Schlosses (Diagnose)
EVENT_MATCH_SECONDS = 15  # so nah müssen Meldung und Zustandswechsel zusammenliegen
COMMAND_MATCH_SECONDS = 60  # so lange gehört eine Meldung zu einem eigenen Befehl
_IGNORED_STATES = (STATE_UNAVAILABLE, STATE_UNKNOWN)

MESSAGES: dict[str, dict[str, str]] = {
    "de": {
        "blocked": "{name} ist offen und wurde nicht abgeschlossen.",
        "blocked_retry": "{name} ist offen und wird nach dem Schließen abgeschlossen.",
        "contact_unavailable": "Der Türkontakt von {name} ist nicht verfügbar, es wurde nicht abgeschlossen.",
        "open_too_long": "{name} steht seit {minutes} Minuten offen.",
        "failed": "Das Schloss von {name} ist nicht {target} (Zustand: {state}).",
        "error": "Das Schloss von {name} konnte nicht bedient werden.",
        "battery_low": "Die Batterie von {name} ist schwach ({level} %).",
        "battery_full": "Die Batterie von {name} ist voll ({level} %), das Ladekabel kann entfernt werden.",
        LOCKED: "abgeschlossen",
        UNLOCKED: "aufgeschlossen",
        RULE_LOCK: "Abschließen",
        RULE_UNLOCK: "Aufschließen",
        "log_rule": "Regel",
        CAT_TURNED: "von Hand gedreht",
        CAT_BUTTON: "Knopf am Schloss",
        CAT_KEYPAD: "Keypad",
        CAT_APP: "App oder Auto Unlock",
        CAT_HA: "Home Assistant",
        CAT_TIMER: "Zeitsteuerung/Auto Lock",
        CAT_OTHER: "sonstiger Auslöser",
        SRC_DEVICE: "am Schloss bedient",
        SRC_USER: "über Home Assistant (Benutzer)",
        SRC_HA: "über Home Assistant (Automatisierung)",
        "for": "für",
        "off": "aus",
        "min": "min",
        "door_closed": "Tür geschlossen seit",
        PM_ALL_AWAY: "Anwesenheit: alle weg",
        "any_home": "Anwesenheit: jemand kommt",
    },
    "en": {
        "blocked": "{name} is open and was not locked.",
        "blocked_retry": "{name} is open and will be locked once it is closed.",
        "contact_unavailable": "The door contact of {name} is unavailable, the door was not locked.",
        "open_too_long": "{name} has been open for {minutes} minutes.",
        "failed": "The lock of {name} is not {target} (state: {state}).",
        "error": "The lock of {name} could not be operated.",
        "battery_low": "The battery of {name} is low ({level} %).",
        "battery_full": "The battery of {name} is full ({level} %), the charging cable can be removed.",
        LOCKED: "locked",
        UNLOCKED: "unlocked",
        RULE_LOCK: "Lock",
        RULE_UNLOCK: "Unlock",
        "log_rule": "Rule",
        CAT_TURNED: "turned by hand",
        CAT_BUTTON: "button on the lock",
        CAT_KEYPAD: "keypad",
        CAT_APP: "app or auto unlock",
        CAT_HA: "Home Assistant",
        CAT_TIMER: "time control/auto lock",
        CAT_OTHER: "other trigger",
        SRC_DEVICE: "operated at the lock",
        SRC_USER: "via Home Assistant (user)",
        SRC_HA: "via Home Assistant (automation)",
        "for": "for",
        "off": "off",
        "min": "min",
        "door_closed": "Door closed for",
        PM_ALL_AWAY: "Presence: everyone away",
        "any_home": "Presence: someone arrives",
    },
}


def battery_level(state: Any) -> float | None:
    """Batteriestand in % aus dem Sensorzustand; `None` bei fehlend, nicht verfügbar oder keiner Zahl."""
    if state is None or state.state in _IGNORED_STATES:
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


def _lang(hass: HomeAssistant) -> dict[str, str]:
    return MESSAGES["de" if (hass.config.language or "").startswith("de") else "en"]


def _fmt(text: str, **values: Any) -> str:
    return text.format(**values)


def settings_rules(get: Any) -> list[dict[str, Any]]:
    """Regeln aus den Grundeinstellungen zum Auf- und Abschließen (feste Felder der Konfigurationsseite).

    Daraus entstehen dieselben Regeln wie früher, der Controller wertet sie unverändert aus:
    Aufschließen zu einer Uhrzeit an Arbeitstagen (Arbeitstag-Sensor an) bzw. an freien Tagen
    (Sensor aus), beim Heimkommen; Abschließen zu einer Uhrzeit, wenn alle weg sind und wenn die
    Tür geschlossen ist."""
    rules: list[dict[str, Any]] = []
    workday = get(CONF_WORKDAY)

    def _lists(only: list[str], skip: list[str], key_only: str, key_skip: str) -> dict[str, Any]:
        return {
            R_ONLY_IF_ON: [*only, *(get(key_only) or [])],
            R_SKIP_IF_ON: [*skip, *(get(key_skip) or [])],
        }

    def _unlock(rule_id: str, trigger: str, only: list[str], skip: list[str], **extra: Any) -> None:
        rules.append(
            {
                R_ID: f"basic:{rule_id}",
                R_ACTION: RULE_UNLOCK,
                R_TRIGGER: trigger,
                R_ENABLED: True,
                **extra,
                **_lists(only, skip, CONF_UNLOCK_ONLY_IF, CONF_UNLOCK_SKIP_IF),
            }
        )

    home = PC_SOMEONE_HOME if get(CONF_UNLOCK_HOME) else PC_IGNORE
    if get(CONF_UNLOCK_WORKDAY):
        _unlock(
            "unlock_workday", TRIGGER_TIME, [workday] if workday else [], [],
            **{R_TIME: get(CONF_UNLOCK_WORKDAY), R_WEEKDAYS: list(WEEKDAYS), R_PRESENCE: home},
        )
    if get(CONF_UNLOCK_FREE) and workday:
        _unlock(
            "unlock_free", TRIGGER_TIME, [], [workday],
            **{R_TIME: get(CONF_UNLOCK_FREE), R_WEEKDAYS: list(WEEKDAYS), R_PRESENCE: home},
        )
    if get(CONF_UNLOCK_ARRIVAL):
        _unlock(
            "unlock_arrival", TRIGGER_PRESENCE, [], [],
            **{R_PRESENCE_MODE: PM_ANY_HOME, R_FOR_MINUTES: 0, R_PRESENCE: PC_IGNORE},
        )

    def _lock(rule_id: str, trigger: str, **extra: Any) -> None:
        rules.append(
            {
                R_ID: f"basic:{rule_id}",
                R_ACTION: RULE_LOCK,
                R_TRIGGER: trigger,
                R_ENABLED: True,
                R_PRESENCE: PC_IGNORE,
                **extra,
                **_lists([], [], CONF_LOCK_ONLY_IF, CONF_LOCK_SKIP_IF),
            }
        )

    if get(CONF_LOCK_TIME):
        _lock("lock_time", TRIGGER_TIME, **{R_TIME: get(CONF_LOCK_TIME), R_WEEKDAYS: list(WEEKDAYS)})
    if get(CONF_LOCK_AWAY):
        _lock(
            "lock_away", TRIGGER_PRESENCE,
            **{R_PRESENCE_MODE: PM_ALL_AWAY,
               R_FOR_MINUTES: float(get(CONF_LOCK_AWAY_MINUTES, DEFAULT_PRESENCE_MINUTES))},
        )
    if float(get(CONF_LOCK_CLOSED) or 0) > 0:
        _lock("lock_closed", TRIGGER_DOOR_CLOSED, **{R_DELAY: float(get(CONF_LOCK_CLOSED))})
    return rules


def rule_summary(hass: HomeAssistant, rule: dict[str, Any]) -> str:
    """Kurzbeschreibung einer Regel für Listen im Options-Flow."""
    lang = _lang(hass)
    head = lang.get(rule[R_ACTION], rule[R_ACTION])
    trigger = rule[R_TRIGGER]
    if trigger == TRIGGER_STATE:
        text = f"{rule.get(R_ENTITY)} → {rule.get(R_TO_STATE)}"
        if (minutes := int(rule.get(R_FOR_MINUTES) or 0)) > 0:
            text += f" {lang['for']} {minutes} {lang['min']}"
    elif trigger == TRIGGER_PRESENCE:
        text = lang[rule.get(R_PRESENCE_MODE) or PM_ALL_AWAY]
        if (minutes := float(rule.get(R_FOR_MINUTES) or 0)) > 0:
            text += f" {lang['for']} {minutes:g} {lang['min']}"
    elif trigger == TRIGGER_TIME:
        text = str(rule.get(R_TIME, ""))[:5]
        days = rule.get(R_WEEKDAYS) or WEEKDAYS
        if len(days) < 7:
            text += " (" + ", ".join(days) + ")"
    else:
        text = f"{lang['door_closed']} {int(rule.get(R_DELAY) or 0)} s"
    off = "" if rule.get(R_ENABLED, True) else f" ({lang['off']})"
    return f"{head}: {text}{off}"


def entity_on(state: Any) -> bool | None:
    """Ist die Entität „an“? `None` = unklar (fehlt, nicht verfügbar oder unbekannt).

    Person und Gerätetracker sind an, wenn sie zu Hause sind; eine Zone, wenn mindestens eine
    Person darin ist; alle anderen (Binärsensor, Hilfsschalter, Kalender, Zeitplan) bei `on`."""
    if state is None or state.state in _IGNORED_STATES:
        return None
    domain = state.entity_id.split(".", 1)[0]
    if domain in ("person", "device_tracker"):
        return state.state == "home"
    if domain == "zone":
        try:
            return float(state.state) > 0
        except ValueError:
            return None
    return state.state == STATE_ON


def presence_met(mode: str, home: list[bool | None]) -> bool:
    """Trifft der Anwesenheitsauslöser zu? `home` je Person: zu Hause, weg oder unklar (`None`).

    „Alle weg“ verlangt, dass jede Person eindeutig weg ist; „jemand kommt“, dass mindestens
    eine eindeutig zu Hause ist. Unklare Personen lösen nie aus."""
    if not home:
        return False
    if mode == PM_ALL_AWAY:
        return all(h is False for h in home)
    return any(h is True for h in home)


def evaluate_conditions(
    rule: dict[str, Any],
    action: str,
    home: list[bool | None],
    on: dict[str, bool | None],
) -> str | None:
    """Bedingungen einer Regel prüfen: `None` = erfüllt, sonst der Grund für das Überspringen.

    Anwesenheit (`home` je Person der Tür): „jemand zu Hause“ braucht eine eindeutig anwesende
    Person, „alle weg“ nur eindeutig abwesende; bei unklarem Standort wird nichts geschaltet.
    „Nur wenn an“: alle müssen an sein; „nicht wenn an“: ist eine an, wird übersprungen. Bei einer
    unklaren Entität gilt die sichere Seite: Aufschließen wird nicht ausgeführt, Abschließen
    schon (sie zählt dort als erfüllt bzw. blockiert nicht)."""
    presence = rule.get(R_PRESENCE) or PC_IGNORE
    if presence != PC_IGNORE:
        if not home:
            return "presence:none"
        if presence == PC_SOMEONE_HOME:
            if not any(h is True for h in home):
                return "presence:unclear" if any(h is None for h in home) else "presence:away"
        elif presence == PC_ALL_AWAY:
            if any(h is True for h in home):
                return "presence:home"
            if any(h is None for h in home):
                return "presence:unclear"
    safe_to_run = action == RULE_LOCK  # Abschließen im Zweifel ja, Aufschließen nein
    for entity_id in rule.get(R_ONLY_IF_ON) or []:
        value = on.get(entity_id)
        if value is False or (value is None and not safe_to_run):
            return f"only_if:{entity_id}"
    for entity_id in rule.get(R_SKIP_IF_ON) or []:
        value = on.get(entity_id)
        if value is True or (value is None and not safe_to_run):
            return f"skip_if:{entity_id}"
    return None


class DoorGuardController:
    """Führt Regeln aus und überwacht Schloss und Türkontakt."""

    model = "Türwächter"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.automation_enabled = True
        self.paused_until: datetime | None = None
        self.last_action: dict[str, Any] | None = None
        self.log: list[dict[str, Any]] = []
        self._lock_context: tuple[Any, float] | None = None
        # Schaltvorgänge je lokalem Tag: {"2026-12-27": {"guard": 1, "external": 5}}
        self.operations: dict[str, dict[str, int]] = {}
        self._stable_lock: str | None = None  # letzter eindeutiger Zustand (auf/zu)
        # Meldungen des Schlosses (Nuki über MQTT)
        self.events_active = False
        self.events: list[dict[str, Any]] = []
        self.keypad_ids: list[int] = []
        self._pending_event: tuple[str, str, str, float] | None = None
        self._command: tuple[str, float] | None = None  # letzter eigener Befehl
        self.open_too_long = False
        self.battery_low = False
        self._full_sent: bool | None = None     # None = noch nicht ausgewertet
        self._get = entry_opt(entry)
        self._store = Store(hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._notifier = Notifier(
            hass, self._get, f"{DOMAIN}_{entry.entry_id}", lambda: entry.title
        )
        self._unsubs: list = []
        self._timers: dict[str, Any] = {}
        self._pending_lock: datetime | None = None
        self._blocked_active = False
        self._own_target: str | None = None
        self._own_until = 0.0
        self._presence_was: dict[str, bool] = {}

    # --- Hilfen ------------------------------------------------------------

    def _opt(self, key: str, default: Any = None) -> Any:
        return self._get(key, default)

    @property
    def _name(self) -> str:
        return self.entry.title

    def _rules(self) -> list[dict[str, Any]]:
        """Aktive Regeln (ausgeschaltete werden ignoriert)."""
        legacy = [r for r in self._opt(CONF_RULES, []) or [] if r.get(R_ENABLED, True)]
        return [*legacy, *settings_rules(self._get)]

    def _contact_state(self) -> str | None:
        contact = self._opt(CONF_CONTACT)
        if not contact:
            return None
        state = self.hass.states.get(contact)
        return state.state if state else STATE_UNAVAILABLE

    def _presence_ids(self) -> list[str]:
        return list(self._opt(CONF_PRESENCE) or [])

    def _home_states(self) -> list[bool | None]:
        """Anwesenheit je Person der Tür: zu Hause, weg oder unklar."""
        return [entity_on(self.hass.states.get(e)) for e in self._presence_ids()]

    def _paused(self) -> bool:
        return bool(self.paused_until and dt_util.utcnow() < self.paused_until)

    async def _async_run_rule(
        self, rule: dict[str, Any], reason: str, *, ignore_pause: bool = False
    ) -> None:
        """Regelaktion ausführen, wenn die Bedingungen der Regel erfüllt sind."""
        if self.automation_enabled and (ignore_pause or not self._paused()):
            ids = [*(rule.get(R_ONLY_IF_ON) or []), *(rule.get(R_SKIP_IF_ON) or [])]
            on = {e: entity_on(self.hass.states.get(e)) for e in ids}
            why = evaluate_conditions(rule, rule[R_ACTION], self._home_states(), on)
            if why is not None:
                _LOGGER.debug("%s: Regel %s übersprungen (%s)", self._name, rule.get(R_ID), why)
                await self._record(rule[R_ACTION], f"{reason} ({why})", "skipped")
                return
        await self.async_run_action(rule[R_ACTION], reason, ignore_pause=ignore_pause)

    def _notify_dispatch(self) -> None:
        async_dispatcher_send(self.hass, signal_update(self.entry.entry_id))

    def _set_timer(self, key: str, delay: float, action) -> None:
        self._cancel_timer(key)

        async def _fire(_now: datetime) -> None:
            self._timers.pop(key, None)
            await action()

        self._timers[key] = async_call_later(self.hass, max(delay, 0), _fire)

    def _cancel_timer(self, key: str) -> None:
        if unsub := self._timers.pop(key, None):
            unsub()

    async def _async_save(self) -> None:
        await self._store.async_save(
            {
                "enabled": self.automation_enabled,
                "paused_until": self.paused_until.isoformat()
                if self.paused_until
                else None,
                "last_action": self.last_action,
                "log": self.log,
                "operations": self.operations,
                "events": self.events,
                "keypad_ids": self.keypad_ids,
                "battery_low": self.battery_low,
                "full_sent": self._full_sent,
            }
        )
        self._notify_dispatch()

    def _presence_summary(self) -> str:
        """Anwesenheit kompakt: home, away, unknown (leer ohne Personen)."""
        states = self._home_states()
        if not states:
            return ""
        if any(state is True for state in states):
            return "home"
        return "away" if all(state is False for state in states) else "unknown"

    async def _record(
        self, action: str, reason: str, result: str, *, log: bool = True
    ) -> None:
        self.last_action = {
            "time": dt_util.utcnow().isoformat(),
            "action": action,
            "reason": reason,
            "result": result,
        }
        if log:
            self._append_log(action, SRC_RULE, reason, result)
        await self._async_save()
        if log:
            await self._async_logbook(action, SRC_RULE, reason, result)

    def _append_log(
        self,
        action: str,
        source: str,
        reason: str,
        result: str,
        user_id: str | None = None,
    ) -> None:
        """Protokolleintrag anhängen (gespeichert wird vom Aufrufer)."""
        entry: dict[str, Any] = {
            "time": dt_util.utcnow().isoformat(),
            "action": action,
            "source": source,
            "reason": reason,
            "result": result,
            "contact": self._contact_state(),
            "presence": self._presence_summary(),
        }
        if user_id:
            entry["user_id"] = user_id
        if source != SRC_RULE and self._pending_event:
            pending_action, trigger, raw, at = self._pending_event
            if pending_action == action and time.monotonic() - at < EVENT_MATCH_SECONDS:
                entry.update(trigger=trigger, event=raw)
                self._pending_event = None
        self.log = [*self.log, entry][-LOG_MAX:]

    async def _async_logbook(
        self, action: str, source: str, reason: str, result: str
    ) -> None:
        """Eintrag auch im Home-Assistant-Logbuch festhalten."""
        if not self.hass.services.has_service("logbook", "log"):
            return
        lang = _lang(self.hass)
        source_text = lang["log_rule"] if source == SRC_RULE else lang[source]
        last = self.log[-1] if self.log else {}
        if source != SRC_RULE and last.get("trigger") in lang:
            source_text = lang[last["trigger"]]
        message = f"{lang.get(action, action)}: {source_text}"
        if reason and reason != "manual":
            message += f" ({reason})"
        message += f" – {result}"
        await async_safe_call(
            self.hass,
            "logbook",
            "log",
            {
                "name": self._name,
                "message": message,
                "entity_id": self._opt(CONF_LOCK),
                "domain": DOMAIN,
            },
        )

    # --- Lebenszyklus --------------------------------------------------------

    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        self.automation_enabled = bool(stored.get("enabled", True))
        if raw := stored.get("paused_until"):
            self.paused_until = dt_util.parse_datetime(raw)
        self.last_action = stored.get("last_action")
        self.log = list(stored.get("log") or [])
        self.operations = dict(stored.get("operations") or {})
        self.events = list(stored.get("events") or [])
        self.keypad_ids = list(stored.get("keypad_ids") or [])
        if topic := str(self._opt(CONF_EVENT_TOPIC) or "").strip():
            await self._async_subscribe(topic)
        lock = self.hass.states.get(self._opt(CONF_LOCK))
        if lock is not None and lock.state in (LOCKED, UNLOCKED):
            self._stable_lock = lock.state

        @callback
        def _new_day(_now: datetime) -> None:
            self._notify_dispatch()

        self._unsubs.append(
            async_track_time_change(self.hass, _new_day, hour=0, minute=0, second=0)
        )
        self.battery_low = bool(stored.get("battery_low", False))
        self._full_sent = stored.get("full_sent")
        self._schedule_pause_end()

        self._unsubs.append(
            async_track_state_change_event(
                self.hass, [self._opt(CONF_LOCK)], self._on_lock_change
            )
        )
        if contact := self._opt(CONF_CONTACT):
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, [contact], self._on_contact_change
                )
            )
            self._start_open_timer_from_current_state()
        battery = [e for e in (self._opt(CONF_BATTERY_SENSOR), self._opt(CONF_BATTERY_CHARGING)) if e]
        if battery:
            self._unsubs.append(
                async_track_state_change_event(self.hass, battery, self._on_battery_change)
            )
        await self._async_check_battery()
        for rule in self._rules():
            self._setup_rule(rule)

    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for key in list(self._timers):
            self._cancel_timer(key)

    async def async_remove_data(self) -> None:
        await self._store.async_remove()

    async def async_set_enabled(self, enabled: bool) -> None:
        self.automation_enabled = enabled
        if not enabled:
            self._pending_lock = None
        await self._async_save()

    # --- Regeln --------------------------------------------------------------

    def _setup_rule(self, rule: dict[str, Any]) -> None:
        trigger = rule.get(R_TRIGGER)
        rule_id = rule.get(R_ID, "")
        if trigger == TRIGGER_STATE and rule.get(R_ENTITY):

            async def _on_state(event: Event, rule=rule, rule_id=rule_id) -> None:
                await self._on_rule_state(rule, rule_id, event)

            self._unsubs.append(
                async_track_state_change_event(self.hass, [rule[R_ENTITY]], _on_state)
            )
        elif trigger == TRIGGER_PRESENCE and self._presence_ids():
            mode = rule.get(R_PRESENCE_MODE) or PM_ALL_AWAY
            self._presence_was[rule_id] = presence_met(mode, self._home_states())

            async def _on_presence(event: Event, rule=rule, rule_id=rule_id) -> None:
                await self._on_rule_presence(rule, rule_id)

            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, self._presence_ids(), _on_presence
                )
            )
        elif trigger == TRIGGER_TIME:
            at = dt_util.parse_time(str(rule.get(R_TIME, "")))
            if at is None:
                _LOGGER.warning("Regel %s: ungültige Uhrzeit", rule_id)
                return

            async def _on_time(now: datetime, rule=rule) -> None:
                days = rule.get(R_WEEKDAYS) or WEEKDAYS
                if WEEKDAYS[dt_util.as_local(now).weekday()] in days:
                    await self._async_run_rule(rule, f"time:{rule[R_TIME]}")

            self._unsubs.append(
                async_track_time_change(
                    self.hass, _on_time, hour=at.hour, minute=at.minute, second=at.second
                )
            )

    async def _on_rule_state(
        self, rule: dict[str, Any], rule_id: str, event: Event
    ) -> None:
        new = event.data.get("new_state")
        old = event.data.get("old_state")
        key = f"state_{rule_id}"
        if new is None:
            return
        if new.state != rule.get(R_TO_STATE):
            self._cancel_timer(key)
            return
        if old is None or old.state == new.state or old.state in _IGNORED_STATES:
            return
        reason = f"state:{rule[R_ENTITY]}={new.state}"
        minutes = float(rule.get(R_FOR_MINUTES) or 0)
        if minutes > 0:

            async def _later() -> None:
                await self._async_run_rule(rule, reason)

            self._set_timer(key, minutes * 60, _later)
        else:
            await self._async_run_rule(rule, reason)

    async def _on_rule_presence(self, rule: dict[str, Any], rule_id: str) -> None:
        """Anwesenheit hat sich geändert: beim Zutreffen (nach der Wartezeit) auslösen."""
        mode = rule.get(R_PRESENCE_MODE) or PM_ALL_AWAY
        key = f"presence_{rule_id}"
        met = presence_met(mode, self._home_states())
        was = self._presence_was.get(rule_id, False)
        self._presence_was[rule_id] = met
        if not met:
            self._cancel_timer(key)
            self._cancel_timer("relock")
            return
        if was:
            return
        reason = f"presence:{mode}"
        minutes = float(rule.get(R_FOR_MINUTES) or 0)
        if minutes > 0:

            async def _later() -> None:
                if presence_met(mode, self._home_states()):
                    await self._async_run_rule(rule, reason)

            self._set_timer(key, minutes * 60, _later)
        else:
            await self._async_run_rule(rule, reason)

    # --- Ausführung ------------------------------------------------------------

    async def async_run_action(
        self, action: str, reason: str, *, ignore_pause: bool = False
    ) -> None:
        """Regelaktion ausführen, sofern Automatik aktiv und nicht pausiert."""
        if not self.automation_enabled:
            _LOGGER.debug("%s: Automatik aus, Aktion %s übersprungen", self._name, action)
            return
        now = dt_util.utcnow()
        if self.paused_until:
            if now < self.paused_until and not ignore_pause:
                _LOGGER.debug("%s: pausiert, Aktion %s übersprungen", self._name, action)
                return
            if now >= self.paused_until:
                self.paused_until = None

        if action == RULE_LOCK:
            contact_state = self._contact_state()
            if contact_state is not None and contact_state != STATE_OFF:
                await self._async_blocked(
                    reason,
                    "open" if contact_state == STATE_ON else "contact_unavailable",
                )
                return
            target, service = LOCKED, "lock"
        else:
            self._pending_lock = None
            target, service = UNLOCKED, "unlock"

        lock_state = self.hass.states.get(self._opt(CONF_LOCK))
        if lock_state is not None and lock_state.state == target:
            await self._record(action, reason, "already")
            return

        self._own_target = target
        self._own_until = time.monotonic() + OWN_ACTION_WINDOW
        self._command = (action, time.monotonic())
        try:
            await self.hass.services.async_call(
                "lock", service, {"entity_id": self._opt(CONF_LOCK)}, blocking=True
            )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("%s: Schloss konnte nicht bedient werden", self._name)
            self._own_target = None
            await self._record(action, reason, "error")
            await self._notifier.async_send(
                _fmt(_lang(self.hass)["error"], name=self._name), kind="failed"
            )
            return

        if action == RULE_LOCK:
            self._pending_lock = None
            if self._blocked_active:
                self._blocked_active = False
                await self._notifier.async_clear("blocked")
        await self._record(action, reason, "ok")

        if (seconds := float(self._opt(CONF_VERIFY_SECONDS, DEFAULT_VERIFY_SECONDS))) > 0:

            async def _verify() -> None:
                await self._async_verify(action, target)

            self._set_timer("verify", seconds, _verify)

    async def _async_blocked(self, reason: str, why: str) -> None:
        lang = _lang(self.hass)
        retry = self._opt(CONF_BLOCK_ACTION) == BLOCK_RETRY and why == "open"
        if retry:
            minutes = float(self._opt(CONF_RETRY_MINUTES, DEFAULT_RETRY_MINUTES))
            self._pending_lock = dt_util.utcnow() + timedelta(minutes=minutes)
        key = "contact_unavailable" if why != "open" else (
            "blocked_retry" if retry else "blocked"
        )
        self._blocked_active = True
        await self._record(RULE_LOCK, reason, "blocked")
        await self._notifier.async_send(
            _fmt(lang[key], name=self._name), kind="blocked"
        )

    async def _async_verify(self, action: str, target: str) -> None:
        state = self.hass.states.get(self._opt(CONF_LOCK))
        current = state.state if state else STATE_UNAVAILABLE
        if current == target:
            return
        lang = _lang(self.hass)
        if self.last_action:
            self.last_action = {**self.last_action, "result": "failed"}
        self._append_log(
            action, SRC_RULE, f"{lang[target]}: {current}", "failed"
        )
        await self._async_save()
        await self._async_logbook(action, SRC_RULE, f"{lang[target]}: {current}", "failed")
        await self._notifier.async_send(
            _fmt(lang["failed"], name=self._name, target=lang[target], state=current),
            kind="failed",
        )

    # --- Schloss: manuelle Bedienung -----------------------------------------

    async def _on_lock_change(self, event: Event) -> None:
        new = event.data.get("new_state")
        old = event.data.get("old_state")
        if new is None or old is None or new.state == old.state:
            return
        if new.state in _TRANSIENT:
            # der Verursacher steht oft nur am Zwischenzustand (locking/unlocking)
            self._lock_context = (new.context, time.monotonic())
            return
        if new.state not in (LOCKED, UNLOCKED):
            return
        own = self._own_target == new.state and time.monotonic() < self._own_until
        # Zählen nach dem letzten eindeutigen Zustand: auch nach „open“ oder einem Ausfall nur echte Wechsel
        counted = self._stable_lock is not None and new.state != self._stable_lock
        self._stable_lock = new.state
        if counted and not self.events_active:  # mit Meldungen zählt `_on_lock_event`
            self._count_operation(OPS_GUARD if own else OPS_EXTERNAL)
        if old.state in _IGNORED_STATES:
            if counted:
                await self._async_save()
            return
        if self._own_target == new.state and time.monotonic() < self._own_until:
            self._own_target = None
            self._lock_context = None
            if new.state == LOCKED:
                self._cancel_timer("relock")
            if counted:
                await self._async_save()
            return
        if new.state == LOCKED:
            self._pending_lock = None
            self._cancel_timer("relock")
        action = RULE_LOCK if new.state == LOCKED else RULE_UNLOCK
        context = new.context
        if self._lock_context and time.monotonic() - self._lock_context[1] < OWN_ACTION_WINDOW:
            if not (context.user_id or context.parent_id):
                context = self._lock_context[0]
        self._lock_context = None
        if context.user_id:
            source = SRC_USER
        elif context.parent_id:
            source = SRC_HA
        else:
            source = SRC_DEVICE
        pause = self._opt(CONF_MANUAL_OVERRIDE) == MANUAL_PAUSE
        result = "manual_pause" if pause else "manual"
        self._append_log(action, source, "manual", result, context.user_id)
        if pause:
            minutes = float(
                self._opt(CONF_MANUAL_PAUSE_MINUTES, DEFAULT_MANUAL_PAUSE_MINUTES)
            )
            self.paused_until = dt_util.utcnow() + timedelta(minutes=minutes)
            self._schedule_pause_end()
            await self._record(action, "manual", "manual_pause", log=False)
        else:
            await self._async_save()
        await self._async_logbook(action, source, "manual", result)
        if new.state == UNLOCKED:
            self._start_relock()

    # --- Erneut abschließen nach manuellem Aufschließen -----------------------

    def _relock_rule(self) -> dict[str, Any] | None:
        return next((r for r in self._rules() if r.get(R_ID) == "basic:lock_away"), None)

    def _start_relock(self) -> None:
        """Nach manuellem Aufschließen bei Abwesenheit nach der eingestellten Zeit wieder abschließen."""
        minutes = float(self._opt(CONF_LOCK_RELOCK, 0) or 0)
        rule = self._relock_rule()
        if minutes <= 0 or rule is None:
            return
        if not presence_met(PM_ALL_AWAY, self._home_states()):
            return

        async def _later() -> None:
            lock = self.hass.states.get(self._opt(CONF_LOCK))
            if lock is None or lock.state != UNLOCKED:
                return
            if presence_met(PM_ALL_AWAY, self._home_states()):
                await self._async_run_rule(rule, "relock", ignore_pause=True)

        self._set_timer("relock", minutes * 60, _later)

    # --- Zähler der Schaltvorgänge -------------------------------------------

    def _count_operation(self, source: str, trigger: str | None = None) -> None:
        """Abgeschlossenen Wechsel (auf oder zu) zählen (gespeichert wird vom Aufrufer)."""
        today = dt_util.now().date()
        day = {OPS_GUARD: 0, OPS_EXTERNAL: 0, **self.operations.get(today.isoformat(), {})}
        day[source] += 1
        if trigger and trigger != source:
            day[trigger] = day.get(trigger, 0) + 1
        oldest = (today - timedelta(days=OPS_KEEP_DAYS - 1)).isoformat()
        self.operations = {
            key: value
            for key, value in {**self.operations, today.isoformat(): day}.items()
            if key >= oldest
        }

    def operations_on(self, days_ago: int = 0) -> dict[str, int]:
        key = (dt_util.now().date() - timedelta(days=days_ago)).isoformat()
        zeros = dict.fromkeys(CATEGORIES, 0) if self.events_active else {}
        return {OPS_GUARD: 0, OPS_EXTERNAL: 0, **zeros, **self.operations.get(key, {})}

    @staticmethod
    def day_total(values: dict[str, int]) -> int:
        """Vorgänge eines Tages (die Auslöser-Kategorien sind eine Aufteilung davon)."""
        return values.get(OPS_GUARD, 0) + values.get(OPS_EXTERNAL, 0)

    def operations_total(self, days: int) -> int:
        """Summe der letzten `days` Tage einschließlich heute."""
        return sum(self.day_total(self.operations_on(i)) for i in range(days))

    # --- Meldungen des Schlosses (Nuki über MQTT) ------------------------------

    async def _async_subscribe(self, topic: str) -> None:
        try:
            from homeassistant.components import mqtt

            if not await mqtt.async_wait_for_mqtt_client(self.hass):
                _LOGGER.warning("%s: MQTT ist nicht eingerichtet, Thema %s entfällt", self._name, topic)
                return
            unsub = await mqtt.async_subscribe(self.hass, topic, self._on_lock_event)
        except (ImportError, HomeAssistantError):
            _LOGGER.warning("%s: Thema %s konnte nicht abonniert werden", self._name, topic, exc_info=True)
            return
        self._unsubs.append(unsub)
        self.events_active = True

    async def _on_lock_event(self, message: Any) -> None:
        """Meldung des Schlosses zählen und dem Protokolleintrag den Auslöser mitgeben."""
        event = None if message.retain else parse_event(message.payload)
        if event is None or not event.counted:
            return
        if event.code_id and event.auth_id not in self.keypad_ids:
            self.keypad_ids = [*self.keypad_ids, event.auth_id]
        action = RULE_LOCK if event.action in ACTIONS_LOCK else RULE_UNLOCK
        trigger = category(event, self.keypad_ids)
        now = time.monotonic()
        own = (
            self._command is not None
            and self._command[0] == action
            and now - self._command[1] < COMMAND_MATCH_SECONDS
            and trigger not in (CAT_TURNED, CAT_BUTTON, CAT_KEYPAD)
        )
        if own:
            trigger = CAT_GUARD
            self._command = None
        self._count_operation(OPS_GUARD if own else OPS_EXTERNAL, trigger)
        self.events = [
            *self.events,
            {"time": dt_util.utcnow().isoformat(), "trigger": trigger, "event": str(message.payload)},
        ][-EVENTS_MAX:]
        if not own:
            self._attach_event(action, trigger, str(message.payload), now)
        await self._async_save()

    def _attach_event(self, action: str, trigger: str, raw: str, now: float) -> None:
        """Auslöser an den Eintrag des Zustandswechsels hängen (der kann vorher oder nachher kommen)."""
        for index in range(len(self.log) - 1, -1, -1):
            entry = self.log[index]
            at = dt_util.parse_datetime(entry["time"])
            if at is None or (dt_util.utcnow() - at).total_seconds() > EVENT_MATCH_SECONDS:
                break
            if entry["source"] != SRC_RULE and entry["action"] == action and "trigger" not in entry:
                self.log = [
                    *self.log[:index], {**entry, "trigger": trigger, "event": raw}, *self.log[index + 1:]
                ]
                return
        self._pending_event = (action, trigger, raw, now)

    def _schedule_pause_end(self) -> None:
        self._cancel_timer("pause_end")
        if not self.paused_until:
            return
        remaining = (self.paused_until - dt_util.utcnow()).total_seconds()

        async def _end() -> None:
            self.paused_until = None
            await self._async_save()

        self._set_timer("pause_end", remaining, _end)

    # --- Türkontakt ----------------------------------------------------------------

    def _start_open_timer_from_current_state(self) -> None:
        contact = self.hass.states.get(self._opt(CONF_CONTACT))
        if contact is None or contact.state != STATE_ON:
            return
        alert = float(self._opt(CONF_OPEN_ALERT_MINUTES, DEFAULT_OPEN_ALERT_MINUTES))
        if alert <= 0:
            return
        elapsed = (dt_util.utcnow() - contact.last_changed).total_seconds()
        self._set_timer("open", alert * 60 - elapsed, self._async_open_alert)

    async def _async_open_alert(self) -> None:
        if self._contact_state() != STATE_ON:
            return
        contact = self.hass.states.get(self._opt(CONF_CONTACT))
        alert = int(float(self._opt(CONF_OPEN_ALERT_MINUTES, DEFAULT_OPEN_ALERT_MINUTES)))
        minutes = alert
        if contact is not None:
            minutes = max(
                alert,
                int((dt_util.utcnow() - contact.last_changed).total_seconds() // 60),
            )
        self.open_too_long = True
        self._notify_dispatch()
        await self._notifier.async_send(
            _fmt(_lang(self.hass)["open_too_long"], name=self._name, minutes=minutes),
            kind="open",
        )
        repeat = float(self._opt(CONF_OPEN_ALERT_REPEAT, DEFAULT_OPEN_ALERT_REPEAT))
        if repeat > 0:
            self._set_timer("open", repeat * 60, self._async_open_alert)

    async def _on_contact_change(self, event: Event) -> None:
        new = event.data.get("new_state")
        if new is None:
            return
        if new.state == STATE_ON:
            for rule in self._rules():
                if rule.get(R_TRIGGER) == TRIGGER_DOOR_CLOSED:
                    self._cancel_timer(f"closed_{rule.get(R_ID)}")
            alert = float(self._opt(CONF_OPEN_ALERT_MINUTES, DEFAULT_OPEN_ALERT_MINUTES))
            if alert > 0:
                self._set_timer("open", alert * 60, self._async_open_alert)
        elif new.state == STATE_OFF:
            self._cancel_timer("open")
            if self.open_too_long:
                self.open_too_long = False
                self._notify_dispatch()
                await self._notifier.async_clear("open")
            for rule in self._rules():
                if rule.get(R_TRIGGER) == TRIGGER_DOOR_CLOSED:
                    self._schedule_door_closed(rule)
            if self._pending_lock and dt_util.utcnow() < self._pending_lock:
                self._pending_lock = None
                await self.async_run_action(RULE_LOCK, "retry")

    # --- Batterie ---------------------------------------------------------------

    async def _on_battery_change(self, event: Event) -> None:
        await self._async_check_battery()

    async def _async_check_battery(self) -> None:
        """Meldung „Batterie schwach“ (nicht beim Laden) und „Batterie voll“ (Ladekabel entfernen)."""
        sensor = self._opt(CONF_BATTERY_SENSOR)
        if not sensor:
            if self.battery_low:
                self.battery_low = False
                await self._async_save()
                await self._notifier.async_clear("battery_low")
            return
        level = battery_level(self.hass.states.get(sensor))
        if level is None:
            return                                  # unklar: nichts ändern, bestehende Meldung bleibt
        charging_sensor = self._opt(CONF_BATTERY_CHARGING)
        charging = entity_on(self.hass.states.get(charging_sensor)) if charging_sensor else None
        lang = _lang(self.hass)
        shown = f"{level:g}"
        changed = False

        low = float(self._opt(CONF_BATTERY_LOW, DEFAULT_BATTERY_LOW) or 0)
        if self.battery_low:
            if low <= 0 or charging is True or level > low + BATTERY_HYSTERESIS:
                self.battery_low = False
                changed = True
                await self._notifier.async_clear("battery_low")
        elif low > 0 and level <= low and charging is not True:
            self.battery_low = True
            changed = True
            await self._notifier.async_send(
                _fmt(lang["battery_low"], name=self._name, level=shown), kind="battery_low"
            )

        if self._opt(CONF_BATTERY_FULL_NOTIFY, False):
            full = float(self._opt(CONF_BATTERY_FULL, DEFAULT_BATTERY_FULL))
            if self._full_sent is None:
                # erste Auswertung: ein schon voller Akku ohne Ladesensor wird nicht gemeldet
                self._full_sent = level >= full and not charging_sensor
                changed = True
            elif self._full_sent:
                if (charging is False) if charging_sensor else level < full:
                    self._full_sent = False
                    changed = True
                    await self._notifier.async_clear("battery_full")
            elif level >= full and (charging is True if charging_sensor else True):
                self._full_sent = True
                changed = True
                await self._notifier.async_send(
                    _fmt(lang["battery_full"], name=self._name, level=shown), kind="battery_full"
                )
        if changed:
            await self._async_save()

    def _schedule_door_closed(self, rule: dict[str, Any]) -> None:
        async def _later() -> None:
            await self._async_run_rule(rule, "door_closed")

        self._set_timer(
            f"closed_{rule.get(R_ID)}", float(rule.get(R_DELAY) or 0), _later
        )
