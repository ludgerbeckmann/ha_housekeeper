"""Binary Sensoren: Post vorhanden (Briefkasten), Tür zu lange offen (Türwächter)."""

from __future__ import annotations

from functools import partial

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .alarm_clock import AlarmClockController
from .consumption_guard import ConsumptionGuardController
from .freshness_guard import FreshnessGuardController
from .door_guard import DoorGuardController
from .integration_monitor import IntegrationMonitorController
from .llm_usage import LlmUsageController
from .subentry import hub_controllers
from .entity import FunctionEntity, remove_unconfigured
from .pool_pump import PoolPumpController


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Entitäten je Untereintrag (eigenes Gerät) des Hubs."""
    for controller in hub_controllers(hass, entry, Platform.BINARY_SENSOR):
        _add_entities(
            hass,
            controller,
            partial(async_add_entities, config_subentry_id=controller.entry.entry_id),
        )


def _add_entities(hass: HomeAssistant, controller, async_add_entities) -> None:
    if isinstance(controller, DoorGuardController):
        async_add_entities([DoorOpenTooLongSensor(controller)])
        if controller._opt("battery_sensor"):       # noqa: SLF001
            async_add_entities([DoorBatteryLowSensor(controller)])
        else:
            remove_unconfigured(hass, "binary_sensor", controller, "battery_low")
    elif isinstance(controller, AlarmClockController):
        async_add_entities([AlarmRingingSensor(controller)])
    elif isinstance(controller, IntegrationMonitorController):
        async_add_entities([IntegrationProblemSensor(controller)])
    elif isinstance(controller, ConsumptionGuardController):
        async_add_entities([ConsumptionWarningSensor(controller)])
    elif isinstance(controller, FreshnessGuardController):
        async_add_entities([FreshnessProblemSensor(controller)])
    elif isinstance(controller, LlmUsageController):
        async_add_entities([LlmWarningSensor(controller)])
    elif isinstance(controller, PoolPumpController):
        entities: list[FunctionEntity] = [PumpShouldRunSensor(controller)]
        if controller.dry_run_configured:
            entities.append(DryRunSensor(controller))
        else:
            remove_unconfigured(hass, "binary_sensor", controller, "dry_run_detected")
        if controller.heater_configured:
            entities.append(HeaterShouldRunSensor(controller))
        else:
            remove_unconfigured(hass, "binary_sensor", controller, "heater_should_run")
        async_add_entities(entities)
    else:
        async_add_entities([MailboxHasMailSensor(controller)])


class MailboxHasMailSensor(FunctionEntity, BinarySensorEntity):
    """on = Post im Briefkasten."""

    def __init__(self, controller) -> None:
        super().__init__(controller, "has_mail")

    @property
    def is_on(self) -> bool:
        return self._controller.has_mail

    @property
    def icon(self) -> str:
        return "mdi:mailbox-up" if self.is_on else "mdi:mailbox-outline"


class DoorOpenTooLongSensor(FunctionEntity, BinarySensorEntity):
    """on = Tür steht länger offen als eingestellt."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "open_too_long")

    @property
    def is_on(self) -> bool:
        return self._controller.open_too_long

    @property
    def icon(self) -> str:
        return "mdi:door-open" if self.is_on else "mdi:door-closed"


class DoorBatteryLowSensor(FunctionEntity, BinarySensorEntity):
    """on = Batterie des Schlosses schwach (laut Warnschwelle)."""

    _attr_device_class = BinarySensorDeviceClass.BATTERY

    def __init__(self, controller) -> None:
        super().__init__(controller, "battery_low")

    @property
    def is_on(self) -> bool:
        return self._controller.battery_low


class PumpShouldRunSensor(FunctionEntity, BinarySensorEntity):
    """on = die Pumpe soll laut Zeitplan bzw. manuellem Lauf laufen."""

    def __init__(self, controller) -> None:
        super().__init__(controller, "pump_should_run")

    @property
    def is_on(self) -> bool:
        return self._controller.should_run

    @property
    def icon(self) -> str:
        return "mdi:pump" if self.is_on else "mdi:pump-off"

    @property
    def extra_state_attributes(self) -> dict:
        ctrl = self._controller
        return {
            "zeitplan_aktiv": ctrl.enabled,
            "im_zeitfenster": ctrl.schedule_active,
            "manueller_lauf_bis": ctrl.manual_until.isoformat()
            if ctrl.manual_active
            else None,
            "pumpe": ctrl.pump_entity,
        }


class HeaterShouldRunSensor(FunctionEntity, BinarySensorEntity):
    """on = die Heizung soll laut Temperaturschwellen laufen."""

    def __init__(self, controller) -> None:
        super().__init__(controller, "heater_should_run")

    @property
    def is_on(self) -> bool:
        return self._controller.heater_should_run

    @property
    def icon(self) -> str:
        return "mdi:radiator" if self.is_on else "mdi:radiator-off"

    @property
    def extra_state_attributes(self) -> dict:
        ctrl = self._controller
        return {
            "automatik_aktiv": ctrl.heater_auto,
            "temperatur": ctrl.current_temperature(),
            "einschalten_ab": ctrl.heater_on_above,
            "ausschalten_bei": ctrl.heater_off_below,
            "heizung": ctrl.heater_entity,
        }


class DryRunSensor(FunctionEntity, BinarySensorEntity):
    """on = Trockenlauf erkannt (gehalten, bis quittiert oder Pumpe neu gestartet)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "dry_run_detected")

    @property
    def is_on(self) -> bool:
        return self._controller.dry_run_detected

    @property
    def icon(self) -> str:
        return "mdi:water-alert" if self.is_on else "mdi:water-check"

    @property
    def extra_state_attributes(self) -> dict:
        ctrl = self._controller
        since = ctrl.dry_run_since
        return {
            "leistung": ctrl.current_power(),
            "seit": since.isoformat() if since else None,
            "zeitplan_pausiert": ctrl.dry_run_paused_schedule,
            "automatisch_ausschalten": ctrl.dry_auto_off,
            "leistungssensor": ctrl.power_entity,
        }


class AlarmRingingSensor(FunctionEntity, BinarySensorEntity):
    """on = ein Wecker klingelt gerade (beim Schlummern off, Attribut snooze_until)."""

    _attr_icon = "mdi:alarm-light"

    def __init__(self, controller) -> None:
        super().__init__(controller, "alarm_ringing")

    @property
    def is_on(self) -> bool:
        return self._controller.ringing

    @property
    def extra_state_attributes(self) -> dict:
        ctrl = self._controller
        return {
            "alarm": (ctrl.current or {}).get("name"),
            "snoozed": ctrl.phase == "snoozed",
            "snooze_until": ctrl.snooze_until.isoformat() if ctrl.snooze_until else None,
        }


class IntegrationProblemSensor(FunctionEntity, BinarySensorEntity):
    """on = mindestens eine Integration hat eine bestätigte Störung."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "monitor_problem")

    @property
    def is_on(self) -> bool:
        return bool(self._controller.faulty_titles)

    @property
    def extra_state_attributes(self) -> dict:
        return {"integrations": self._controller.faulty_titles}


class LlmWarningSensor(FunctionEntity, BinarySensorEntity):
    """on = mindestens eine Warnung (Guthaben niedrig, Limit überschritten, Abfrage fehlgeschlagen)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "llm_warning")

    @property
    def is_on(self) -> bool:
        return bool(self._controller.active_alerts)

    @property
    def extra_state_attributes(self) -> dict:
        return {"alerts": self._controller.active_alerts, "error": self._controller.error}


class FreshnessProblemSensor(FunctionEntity, BinarySensorEntity):
    """on = mindestens ein überwachter Sensor meldet sich nicht mehr."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "freshness_problem")

    @property
    def is_on(self) -> bool:
        return bool(self._controller.stale)

    @property
    def extra_state_attributes(self) -> dict:
        return {"sensors": list(self._controller.stale)}


class ConsumptionWarningSensor(FunctionEntity, BinarySensorEntity):
    """on = der Verbrauch liegt zu lange über der Schwelle."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, controller) -> None:
        super().__init__(controller, "consumption_warning")

    @property
    def is_on(self) -> bool:
        return self._controller.warning

    @property
    def extra_state_attributes(self) -> dict:
        since = self._controller.since
        return {
            "sensor": self._controller.sensor,
            "threshold": self._controller.threshold,
            "since": since.isoformat() if since else None,
        }
