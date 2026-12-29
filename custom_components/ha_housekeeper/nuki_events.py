"""Auslöser eines Nuki-Schlosses aus `nuki/<id>/lockActionEvent` (reine Logik ohne HA-Imports).

Nachricht: `Aktion,Auslöser,Benutzer-ID,Code-ID,Zusatz`, z. B. `1,0,84310,8192,1`.
Gemessen: Auslöser 1 = von Hand gedreht, 2 = Knopf, 0 = Bluetooth/System (Keypad, App, Auto Unlock).
Die übrigen Werte (3, 6, 172) stammen aus Beschreibungen der Nuki-MQTT-API und sind nicht nachgemessen.
"""

from __future__ import annotations

from dataclasses import dataclass

ACTIONS_LOCK = (2, 6)  # abschließen, Vollverriegelung
ACTIONS_UNLOCK = (1, 3, 4, 5)  # aufschließen, Falle ziehen, Lock'n'Go (mit/ohne Falle)

CAT_GUARD = "guard"
CAT_TURNED = "turned"
CAT_BUTTON = "button"
CAT_KEYPAD = "keypad"
CAT_HA = "home_assistant"
CAT_TIMER = "timer"
CAT_APP = "app"
CAT_OTHER = "other"
CATEGORIES = (
    CAT_TURNED, CAT_BUTTON, CAT_KEYPAD, CAT_APP, CAT_HA, CAT_TIMER, CAT_OTHER,
)

_BY_TRIGGER = {1: CAT_TURNED, 2: CAT_BUTTON, 3: CAT_TIMER, 6: CAT_TIMER, 172: CAT_HA}


@dataclass(frozen=True)
class LockEvent:
    action: int
    trigger: int
    auth_id: int
    code_id: int
    extra: int

    @property
    def counted(self) -> bool:
        """Bewegt das Schloss (Knopf/Fob ohne Aktion zählen nicht)."""
        return self.action in ACTIONS_LOCK or self.action in ACTIONS_UNLOCK


def parse_event(payload: str) -> LockEvent | None:
    try:
        parts = [int(part) for part in str(payload).strip().split(",")]
    except ValueError:
        return None
    return LockEvent(*parts) if len(parts) == 5 else None


def category(event: LockEvent, keypad_ids: list[int]) -> str:
    """Kategorie ohne Berücksichtigung eigener Befehle."""
    if event.trigger == 0:
        # das Keypad meldet bei der Zurück-Taste keinen Code, nur seine eigene Benutzer-ID
        return CAT_KEYPAD if event.code_id or event.auth_id in keypad_ids else CAT_APP
    return _BY_TRIGGER.get(event.trigger, CAT_OTHER)
