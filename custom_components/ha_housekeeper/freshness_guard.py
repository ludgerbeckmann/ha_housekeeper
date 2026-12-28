"""Logik der Funktion "Sensormonitor": meldet Sensoren, die zu lange nichts mehr gesendet haben, und Zählersprünge."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import math
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_state_report_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util, slugify

from .const import (
    CONF_FG_AGE,
    CONF_FG_JUMPS,
    CONF_FG_MAX_JUMP,
    CONF_FG_MODE,
    CONF_FG_SENSORS,
    CONF_FG_UNIT,
    DEFAULT_FG_AGE,
    DEFAULT_FG_MAX_JUMP,
    DOMAIN,
    FG_MODE_CHANGED,
    FG_MODE_REPORTED,
    FG_UNIT_DAYS,
    signal_update,
)
from .notify import Notifier, entry_opt

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
CHECK_INTERVAL = timedelta(minutes=10)
_UNKNOWN = (STATE_UNAVAILABLE, STATE_UNKNOWN)
STALE_KIND = "stale"
JUMP_KIND = "jump"
SAVE_DELAY = 60       # Sekunden: Zählerstände ändern sich oft, nicht jede Änderung einzeln schreiben

_TEXT = {
    "de": {
        "header": "„{title}“: {count} Sensor(en) ohne Meldung:",
        "reported": "• {name} – seit {age} keine Meldung (zuletzt {last})",
        "changed": "• {name} – seit {age} unverändert (zuletzt {last})",
        "unavailable": "• {name} – seit {age} nicht verfügbar (seit {last})",
        "spoken": "{count} Sensoren ohne Meldung.",
        "drop": "{name} ist von {old} auf {new}{unit} gefallen.",
        "rise": "{name} ist auf einmal von {old} auf {new}{unit} gestiegen.",
        "day": "T",
        "hour": "Std.",
        "minute": "Min.",
    },
    "en": {
        "header": "\"{title}\": {count} sensor(s) not reporting:",
        "reported": "• {name} – no report for {age} (last {last})",
        "changed": "• {name} – unchanged for {age} (last change {last})",
        "unavailable": "• {name} – unavailable for {age} (since {last})",
        "spoken": "{count} sensors not reporting.",
        "drop": "{name} dropped from {old} to {new}{unit}.",
        "rise": "{name} jumped from {old} to {new}{unit}.",
        "day": "d",
        "hour": "h",
        "minute": "min",
    },
}


# --- reine Funktionen ------------------------------------------------------------------------


def format_age(age: timedelta, text: dict[str, str]) -> str:
    """Alter kurz als „3 T 4 Std.“, „5 Std.“ oder „20 Min.“."""
    minutes = int(age.total_seconds() // 60)
    days, rest = divmod(minutes, 1440)
    hours, mins = divmod(rest, 60)
    if days:
        return f"{days} {text['day']} {hours} {text['hour']}"
    if hours:
        return f"{hours} {text['hour']}"
    return f"{mins} {text['minute']}"


def number(state: Any) -> float | None:
    """Zahlenwert eines Zustands (`None` = fehlt, nicht verfügbar oder keine Zahl)."""
    if state is None or state.state in _UNKNOWN:
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def jump_kind(old: float | None, new: float, max_jump: float) -> str | None:
    """Zählersprung zwischen zwei Ständen: `drop` (gefallen), `rise` (zu viel gestiegen) oder `None`."""
    if old is None:
        return None
    if new < old:
        return "drop"
    return "rise" if new - old > max_jump else None


def format_value(value: float, german: bool) -> str:
    """Zählerstand mit höchstens drei Nachkommastellen („11057,5“)."""
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return text.replace(".", ",") if german else text


def last_seen(state: Any, mode: str) -> datetime | None:
    """Zeitpunkt der letzten Meldung eines Zustands (je nach Art der Prüfung).

    Ein nicht verfügbarer oder unbekannter Sensor zählt ab dem Zeitpunkt, seit dem er so ist,
    unabhängig von der Art der Prüfung. `None` = Zustand fehlt (Entität gibt es nicht).
    """
    if state is None:
        return None
    if state.state in _UNKNOWN or mode == FG_MODE_CHANGED:
        return state.last_changed
    return state.last_reported


# --- Controller --------------------------------------------------------------------------------


class FreshnessGuardController:
    """Überwacht, ob Sensoren noch Werte senden."""

    model = "Sensormonitor"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.enabled = True
        # stumme Sensoren: Entität -> Zeitpunkt der letzten Meldung (ISO)
        self.stale: dict[str, str] = {}
        self.values: dict[str, float] = {}   # letzter Zählerstand je Sensor (nur mit Sprungmeldung)
        self._started = False                # Sprünge erst prüfen, wenn Home Assistant läuft
        self._sent: list[str] = []           # Entitäten der zuletzt gesendeten Meldung
        self._live: set[str] = set()         # seit dem Start hat der Sensor etwas gemeldet
        self._get = entry_opt(entry)
        self._store = Store(hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._notifier = Notifier(
            hass, self._get, f"{DOMAIN}_{entry.entry_id}", lambda: entry.title
        )
        self._unsubs: list[CALLBACK_TYPE] = []

    # --- Einstellungen ---------------------------------------------------------

    @property
    def sensors(self) -> list[str]:
        return [str(s) for s in self._get(CONF_FG_SENSORS, []) or []]

    @property
    def mode(self) -> str:
        return self._get(CONF_FG_MODE, FG_MODE_REPORTED)

    @property
    def max_age(self) -> timedelta:
        value = float(self._get(CONF_FG_AGE, DEFAULT_FG_AGE))
        unit = self._get(CONF_FG_UNIT)
        return timedelta(days=value) if unit == FG_UNIT_DAYS else timedelta(hours=value)

    @property
    def report_jumps(self) -> bool:
        return bool(self._get(CONF_FG_JUMPS, False))

    @property
    def max_jump(self) -> float:
        return float(self._get(CONF_FG_MAX_JUMP, DEFAULT_FG_MAX_JUMP))

    def _text(self) -> dict[str, str]:
        return _TEXT["de" if (self.hass.config.language or "").startswith("de") else "en"]

    @property
    def stale_titles(self) -> list[str]:
        return [self._name(eid) for eid in self.stale]

    def _name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        return state.name if state else entity_id

    def _notify(self) -> None:
        async_dispatcher_send(self.hass, signal_update(self.entry.entry_id))

    def _stored(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "stale": self.stale, "values": self.values}

    async def _async_save(self) -> None:
        await self._store.async_save(self._stored())

    # --- Lebenszyklus ------------------------------------------------------------

    async def async_start(self) -> None:
        stored = await self._store.async_load() or {}
        self.enabled = bool(stored.get("enabled", True))
        self.stale = {k: v for k, v in (stored.get("stale") or {}).items() if k in self.sensors}
        if self.report_jumps:
            self.values = {k: v for k, v in (stored.get("values") or {}).items() if k in self.sensors}
        if self.stale:
            self._sent = sorted(self.stale)   # die Meldung dazu wurde schon gesendet
        if self.sensors:
            self._unsubs.append(
                async_track_state_change_event(self.hass, self.sensors, self._on_event)
            )
            self._unsubs.append(
                async_track_state_report_event(self.hass, self.sensors, self._on_event)
            )
        self._unsubs.append(async_track_time_interval(self.hass, self._on_tick, CHECK_INTERVAL))
        await self.async_check()
        if self.report_jumps:
            # während des Starts melden Sensoren Zwischenstände, und die Push-Dienste fehlen noch
            self._unsubs.append(async_at_started(self.hass, self._on_started))

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self.report_jumps:
            await self._async_save()       # ausstehende Zählerstände sichern

    async def async_set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        await self.async_check()
        await self._async_save()

    # --- Auswertung ----------------------------------------------------------------

    async def _on_started(self, _hass: HomeAssistant) -> None:
        self._started = True
        for entity_id in self.sensors:
            await self._async_check_jump(entity_id)

    async def _async_check_jump(self, entity_id: str) -> None:
        """Neuen Stand mit dem letzten vergleichen und einen Sprung einmal melden."""
        state = self.hass.states.get(entity_id)
        new = number(state)
        old = self.values.get(entity_id)
        if new is None or new == old:
            return
        self.values[entity_id] = new
        self._store.async_delay_save(self._stored, SAVE_DELAY)
        kind = jump_kind(old, new, self.max_jump)
        if kind is None or not self.enabled:
            return
        german = (self.hass.config.language or "").startswith("de")
        unit = state.attributes.get("unit_of_measurement")
        message = self._text()[kind].format(
            name=state.name,
            old=format_value(old, german),
            new=format_value(new, german),
            unit=f" {unit}" if unit else "",
        )
        await self._notifier.async_send(message, kind=f"{JUMP_KIND}_{slugify(entity_id)}", spoken=message)

    @callback
    def _on_event(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        self._live.add(entity_id)
        if entity_id in self.stale:        # meldet wieder: Entwarnung sofort
            self.hass.async_create_task(self.async_check())
        if self.report_jumps and self._started:
            self.hass.async_create_task(self._async_check_jump(entity_id))

    async def _on_tick(self, _now: datetime) -> None:
        await self.async_check()

    def _seen(self, entity_id: str, state: Any) -> datetime | None:
        """Zeitpunkt der letzten Meldung. Nach einem Neustart gilt für schon stumme Sensoren der
        gespeicherte Zeitpunkt, bis sie wieder etwas melden (der Zustandsspeicher beginnt beim
        Start neu)."""
        if entity_id not in self._live and entity_id in self.stale:
            return dt_util.parse_datetime(self.stale[entity_id])
        return last_seen(state, self.mode)

    async def async_check(self) -> None:
        """Alle Sensoren prüfen; die Meldung bei geänderter Liste senden oder entfernen."""
        now = dt_util.utcnow()
        stale: dict[str, str] = {}
        if self.enabled:
            for entity_id in self.sensors:
                seen = self._seen(entity_id, self.hass.states.get(entity_id))
                if seen is not None and now - seen >= self.max_age:
                    stale[entity_id] = seen.isoformat()
        changed = stale != self.stale
        self.stale = stale
        await self._async_report()
        if changed:
            await self._async_save()
        self._notify()

    async def _async_report(self) -> None:
        """Sammelmeldung: gesendet, wenn sich die Liste der stummen Sensoren ändert."""
        key = sorted(self.stale)
        if key == self._sent:
            return
        self._sent = key
        if not key:
            await self._notifier.async_clear(STALE_KIND)
            return
        text = self._text()
        now = dt_util.utcnow()
        lines = []
        for entity_id in sorted(self.stale, key=lambda e: self._name(e).casefold()):
            seen = dt_util.parse_datetime(self.stale[entity_id]) or now
            state = self.hass.states.get(entity_id)
            kind = "unavailable" if state is not None and state.state in _UNKNOWN else self.mode
            lines.append(
                text[kind].format(
                    name=self._name(entity_id),
                    age=format_age(now - seen, text),
                    last=dt_util.as_local(seen).strftime("%d.%m. %H:%M"),
                )
            )
        message = "\n".join(
            [text["header"].format(title=self.entry.title, count=len(lines)), *lines]
        )
        await self._notifier.async_send(
            message, kind=STALE_KIND, spoken=text["spoken"].format(count=len(lines))
        )
