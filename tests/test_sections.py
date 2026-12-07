"""Einstellungsdialoge mit den Abschnitten Allgemein und Benachrichtigungen."""

from homeassistant.core import HomeAssistant

from custom_components.ha_housekeeper.const import DOMAIN

from .helpers import make_entry, reconfigure, new_instance

NOTIFY_FIELDS = {"mobile_enabled", "mobile_targets", "tts_enabled", "tts_entity",
                 "tts_player", "persistent_enabled"}


def _fields(section_obj) -> set[str]:
    return {str(k) for k in section_obj.schema.schema}


def _assert_sections(schema, general: set[str], notifications: set[str]) -> None:
    assert [str(k) for k in schema] == ["general", "notifications"]
    by_name = {str(k): v for k, v in schema.items()}
    for sect in by_name.values():
        assert sect.options["collapsed"] is False
    assert _fields(by_name["general"]) == general
    assert _fields(by_name["notifications"]) == notifications


async def test_doorbell_config_form_has_only_general_section(hass: HomeAssistant) -> None:
    result = await new_instance(hass, "doorbell")
    schema = result["data_schema"].schema
    assert [str(k) for k in schema] == ["general"]
    assert _fields(next(iter(schema.values()))) == {"name", "trigger_entity", "debounce_seconds"}


async def test_options_forms_have_sections(hass: HomeAssistant) -> None:
    hass.states.async_set("switch.pump", "off")
    cases = [
        ({"function_type": "pool_pump", "name": "Pool", "pump_entity": "switch.pump"},
         "dry_run", "dry_run"),
    ]
    for data, menu_item, step in cases:
        entry = make_entry(domain=DOMAIN, title=data["name"], data=data)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.hub_id)
        await hass.async_block_till_done()
        flow = hass.config_entries.subentries
        result = await reconfigure(hass, entry)
        result = await flow.async_configure(result["flow_id"], {"next_step_id": menu_item})
        assert result["step_id"] == step
        schema = result["data_schema"].schema
        assert [str(k) for k in schema] == ["general", "notifications"]
        assert "name" not in _fields(next(v for k, v in schema.items() if str(k) == "general"))
