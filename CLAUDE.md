# CLAUDE.md – Projektkontext für Claude Code

Home-Assistant Custom Integration `ha_housekeeper` (Anzeigename
„Home Assistant Hausmeister“; die Domain und der Repo-Name bleiben `ha_housekeeper`, sonst gehen bestehende
Einträge verloren): **ein einziger Hub** „Funktionen“ (Config-Entry, `data` = `{"hub": True}`, `unique_id` `hub`,
Manifest `single_config_entry`, `integration_type: service`), alle Instanzen sind **Untereinträge**
(Config-Subentries, Typ = Funktionstyp, eigenes Gerät). Aktuell: `mailbox` („Benachrichtigung Briefkasten“) und
`door_guard` („Türwächter“), `doorbell` („Türklingel“), `pool_pump` („Poolsteuerung“,
portiert aus `ludgerbeckmann/ha_pool_manager`) `updater` („Home Assistant Updater“) `alarm_clock` („Wecker“) `integration_monitor` („Integrationsmonitor“), `llm_usage` („LLM-Verbrauch“) `ir_remote` („IR-Fernbedienung“) `consumption_guard` („Verbrauchsmonitor“, früher Verbrauchswächter) `freshness_guard` („Sensormonitor“, früher Aktualitätswächter) `energy_monitor` („Energiemonitor“) und `energy_cost` („Stromkosten“).
Arbeitsweise angelehnt an `ludgerbeckmann/ha_smart_ventilation`.

## Feste Arbeitsanweisungen

- **Vor jeder inhaltlichen Umsetzung zuerst eine kurze Zusammenfassung im
  Chat (betroffene Dateien, neue Optionen/Entitäten, Verhaltensänderung,
  getroffene Annahmen) posten und auf Bestätigung warten.**
- Nach Bestätigung: Branch → Commit → Push → PR → CI (hassfest, HACS,
  pytest) abwarten → Squash-Merge → Feature-Branch auf `main` zurücksetzen,
  ohne erneut nachzufragen.
- `manifest.json` `version` bei **jeder** Änderung anheben (SemVer); der
  Workflow `auto-release.yml` erstellt daraus Tag + Release.

## Architektur

- **Hub und Untereinträge:** `async_setup_entry` (`__init__.py`) richtet für **jeden Untereintrag** einen
  Controller ein (`CONTROLLERS[subentry.subentry_type]`, `hass.data[DOMAIN][<subentry_id>]`, flach) und leitet **alle**
  Plattformen (`ALL_PLATFORMS`) weiter. Controller, `Store`, Entitäten und Reparaturhinweise arbeiten mit
  `SubentryEntry` (`subentry.py`), einem Adapter, der einen Untereintrag wie einen Config-Entry aussehen lässt
  (`entry_id` = Untereintrags-ID, `title` = **Name der Instanz** ohne Präfix, `data` = Daten des Untereintrags,
  `options` = `{}`; `hub_entry_id`). Plattformen: `async_setup_entry` ruft je Controller `_add_entities(...)` mit
  `config_subentry_id=` auf, aber nur für Controller, deren Typ die Plattform nutzt
  (`hub_controllers(hass, hub, Platform.X)`). Änderungen an einem Untereintrag laden den **Hub** neu (`_async_reload`,
  verschoben, solange **irgendein** Controller des Hubs `busy` ist; das Flag `reload_requested` steht dann an allen
  Controllern). **Titel** der Untereinträge: „Funktion: Name“ (`instance_title()`, `instance_name()` in `const.py`; ist
  der Name gleich dem Funktionsnamen, entfällt der Präfix); `_normalize_titles()` korrigiert beim Laden. Das Namensfeld beim Anlegen ist **leer und optional** (leer = Funktionsname); `clean_instance_name()` entfernt einen vorangestellten Funktionsnamen (nur mit Trenner danach) beim Anlegen und Umbenennen, `_normalize_titles()` bereinigt bestehende Titel bewusst nicht; umbenannte Funktionen stehen in `FORMER_TITLES` (`const.py`), `instance_name()` erkennt deren alten Präfix („Verbrauchswächter: Wasser“ wird zu „Verbrauchsmonitor: Wasser“, ein Titel nur aus dem alten Namen zu leer = Funktionsname). Ältere Einträge
  (ohne `hub`-Marker oder mit `function_type`) laden nicht, es gibt den Reparaturhinweis `legacy_entry`. `unload` stoppt
  alle Controller mit `entry.hub_entry_id`.
- **Einstellungsdialoge** liegen im Paket `flows/`: `common.py` (Hilfen wie `_notify_fields`,
  `_sections_schema`, `_mobile_selector`, Basisklasse `OptionsBase` mit `_menu`/`_save`) und
  je Funktion ein Modul (`mailbox.py`, `door_guard.py`, `doorbell.py`, `pool.py`,
  `updater.py`, `alarm.py`, `monitor.py`, `llm.py`, `ir.py`, `consumption.py`, `freshness.py`, `energy.py`, `cost.py`) mit Formularen, Prüfungen und einer Options-Klasse
  (`MailboxOptions` usw.) mit den Dialogschritten. `config_flow.py`: `HousekeeperConfigFlow` legt nur den Hub an
  (ohne Formular, `unique_id` `hub`); `HousekeeperSubentryFlow` gehört zu **allen** Funktionstypen
  (`async_get_supported_subentry_types`): Schritt `user` = Instanz hinzufügen (`NewInstanceSteps`, Anlege-Formulare
  `async_step_new_<typ>`, Titel „Funktion: Name“), `reconfigure` = das Menü des Typs (`_MENU_STEPS`), jedes Menü hat den
  Punkt `rename` (`async_step_rename`, nur der Name, der Präfix wird ergänzt); `_current`/`_save` lesen und schreiben
  die Daten des Untereintrags (`async_update_subentry`). Pumpen dürfen nur einmal vorkommen (`unique_id` des
  Untereintrags). Neue Funktion = neues Modul in `flows/` plus Einträge in `config_flow.py`.
  Übersetzungen der Einstellungsschritte stehen je Typ unter `config_subentries.<typ>` (`step`, `error`, `abort`,
  `initiate_flow.user`, `entry_type`). Die Beschriftung des Hub-Buttons („Dienst hinzufügen“) hängt am
  `integration_type` im Manifest und ist nicht frei wählbar.

- `const.py`: `FUNCTION_PLATFORMS` ist die Registry Funktionstyp → Plattformen.
  **Neue Funktion:** Typ-Konstante + Registry-Eintrag, Anlege-Schritt
  `async_step_new_<typ>`, Menü-Eintrag in `_MENU_STEPS`, Controller-Klasse, Plattformdateien, Übersetzungen
  (`config_subentries.<typ>`, `FUNCTION_TITLES`), Controller-Registry in `__init__.py`.
- `mailbox.py` / `door_guard.py`: je ein Controller pro Funktion (Logik, Zustand
  in `Store`). Registry Typ → Controller in `__init__.py` (`CONTROLLERS`).
  Entitäten (`binary_sensor.py`, `sensor.py`, `button.py`, `switch.py`, Basis
  `FunctionEntity` in `entity.py`) spiegeln nur den Controller über ein
  Dispatcher-Signal; `binary_sensor.py`/`sensor.py` wählen per `isinstance`.
- `notify.py`: gemeinsame Benachrichtigungswege (`Notifier`) und `entry_opt()`. Push an mehrere Geräte läuft **gleichzeitig** (`_gather()`, jeder Aufruf wartet auf den Push-Server; ohne Ziele wird nichts aufgerufen).
  Ein in den Optionen auf `None` gesetzter Wert überdeckt den Wert aus den
  Daten (so lassen sich optionale Felder leeren, siehe `_with_cleared`).
- Türwächter: Die Einstellungen sind **feste Felder auf einer Seite** (`async_step_door_settings`, kein Menü, Name als Feld,
  Speichern = `async_update_subentry` + Abbruch `reconfigure_successful`; Abschnitte `door`, `unlock`, `lock`, `checks`,
  `notifications`, nur `door` aufgeklappt, `legacy` nur mit älteren Regeln). Felder: `workday_sensor`, `unlock_time_workday`/
  `unlock_time_free`, `unlock_only_when_home`, `unlock_on_arrival`, `unlock_only_if_on`/`unlock_skip_if_on`, `lock_time`,
  `lock_when_away` + `lock_away_minutes`, `lock_closed_seconds`, `lock_only_if_on`/`lock_skip_if_on` (Konstanten `CONF_UNLOCK_*`/
  `CONF_LOCK_*`). `settings_rules()` bildet daraus beim Start die Regeln (Schlüssel `R_*`, IDs `basic:<name>`): Zeit an Arbeitstagen =
  `only_if_on` + Arbeitstag-Sensor, an freien Tagen = `skip_if_on` + Sensor (ohne Sensor gilt die Arbeitstag-Zeit täglich, die für freie
  Tage entfällt); Anwesenheit/Heimkommen = Auslöser `presence` (`all_away` mit Wartezeit, `any_home`), Tür geschlossen =
  `door_closed`. Der Controller wertet sie wie früher aus (`_rules()` = ältere aktive Regeln aus `options["rules"]` + `settings_rules()`):
  Auslöser state/time/door_closed/presence, `_async_run_rule()` prüft Bedingungen (`evaluate_conditions()`) und trägt Übersprungenes als
  `skipped` ein. Unklar: Anwesenheit = nichts schalten, sonst Aufschließen nicht, Abschließen schon. Prüfung beim Speichern
  (`_validate_dg`): `alert_needs_contact`, `no_contact`, `no_presence_entities`, `no_workday_sensor`. **Ältere Einträge:** Regeln in
  `options["rules"]` laufen weiter; der Schalter `clear_legacy_rules` setzt sie auf `None`. Einen Regeldialog gibt es nicht mehr; Tests
  mit Regeln geben sie direkt in den Daten vor, Seiteneingaben über `dg_page()` in `tests/test_door_guard.py`. Manuelle Bedienung =
  Schlosswechsel außerhalb des `OWN_ACTION_WINDOW` nach einem eigenen Befehl. **Protokoll** (`log` im `Store`, höchstens `LOG_MAX` = 200, Sensor `door_log` mit den letzten `LOG_ATTR_MAX` = 30 als Attribut `entries`, `_unrecorded_attributes`): `_append_log()` schreibt Zeit, Aktion, `source` (`rule`/`device`/`user`/`ha`), Grund, Ergebnis, Türkontakt, Anwesenheit (`_presence_summary()`); `_record()` (Regelergebnisse) und `_async_verify` (`failed`) protokollieren, `_on_lock_change` jeden **externen** Schlosswechsel (auch ohne Pause, Ergebnis `manual`/`manual_pause`; der Verursacher kommt aus dem Kontext des Zwischenzustands `locking`/`unlocking`, `_lock_context`), dazu `logbook.log` (`_async_logbook`, nur wenn der Dienst existiert). **Schaltvorgänge** (`operations` im `Store`, je lokalem Tag `guard`/`external`, `OPS_KEEP_DAYS` = 60, Sensor `door_operations`, `TOTAL_INCREASING`, Meldung um Mitternacht): `_on_lock_change` zählt jeden Wechsel gegenüber dem letzten eindeutigen Zustand (`_stable_lock`, beim Start aus dem Schloss), eigene Befehle als `guard`, alles andere (auch Drehen von Hand) als `external`; eine Meldung bei vielen Vorgängen gibt es bewusst nicht. **Auslöser vom Schloss** (`nuki_event_topic`, optional, Prüfung `invalid_topic`): `nuki_events.py` (reine Logik) zerlegt `Aktion,Auslöser,Auth-ID,Code-ID,Zusatz` (Auslöser 1 = gedreht, 2 = Knopf, 0 = Keypad bei Code-ID oder gelernter Keypad-Auth-ID `keypad_ids`, sonst App; 3/6 = Zeitsteuerung, 172 = Home Assistant sind ungeprüft). `_async_subscribe()` (MQTT, `after_dependencies`) setzt `events_active`; dann zählt nur `_on_lock_event` (nicht mehr der Zustandswechsel), eigene Befehle innerhalb `COMMAND_MATCH_SECONDS` als `guard`; die Kategorien sind eine Aufteilung von `guard`+`external` (`day_total()` nie alle Schlüssel summieren). `_attach_event`/`_pending_event` hängen `trigger`/`event` an den Protokolleintrag (Meldung und Zustandswechsel in beliebiger Reihenfolge). `events` (50) und `keypad_ids` im `Store`. Tests mit `mqtt_mock` brauchen die Fixture `expected_lingering_timers`. **Erneut abschließen** (`lock_relock_minutes`, 0 = aus, Prüfung `relock_needs_away`: braucht `lock_when_away`): `_on_lock_change` startet bei jedem externen Aufschließen (`_start_relock()`, nur wenn alle weg, Timer `relock`; eigene Aufschließen-Regeln sind ausgenommen, weil sie als eigene Aktion früh zurückkehren) nach X Minuten die Regel `basic:lock_away` mit Grund `relock` und `ignore_pause=True` (die Pause stoppt es nicht, der Schalter Automatik schon; Bedingungen und Türkontakt gelten); abgebrochen bei Abschließen und wenn die Anwesenheit nicht mehr „alle weg“ ist. **Batterie** (Abschnitt `battery`, eingeklappt): `battery_sensor` (%),
  optional `battery_charging_sensor`, `battery_low_threshold` (Standard 20, 0 = aus), `battery_full_notify` + `battery_full_threshold` (Standard 100);
  `_async_check_battery()` (bei Start und jeder Änderung der beiden Sensoren): „schwach“ bei Stand ≤ Schwelle und nicht ladend, endet bei Stand >
  Schwelle + `BATTERY_HYSTERESIS` oder beim Laden (`battery_low` im `Store`, Entität `battery_low` per `remove_unconfigured()`); „voll“ einmal je
  Ladevorgang (`full_sent` im `Store`, `None` = erste Auswertung: voller Akku ohne Ladesensor still), neu scharf, wenn das Laden endet bzw. ohne
  Ladesensor der Stand unter „voll“ fällt. Meldungen mit `kind` `battery_low`/`battery_full`; unklarer Sensor ändert nichts. Prüfung `battery_needs_sensor`,
  `battery_threshold_invalid`. `entity_on()`, `presence_met()`, `evaluate_conditions()` sind
  reine Funktionen.
- Türklingel-Profile liegen als Liste in `options["profiles"]` (Schlüssel `P_*`
  in `const.py`). `in_window()`/`assign_players()` in `doorbell.py` sind reine
  Funktionen (Fenster über Mitternacht gehören zum Starttag, ein Player wird
  nur vom ersten passenden Profil bedient). Ein Profil hat Zeitfenster, **Ton** (optional,
  `players`/`mode`/TTS/Medien/`volume`) und **Push** (`mobile_enabled`, `mobile_targets`, `message`,
  `clear_after_hours`); ein Profil braucht Ton oder Push. Der Push steht **nur im Profil**, nicht
  im Eintrag: `assign_push()` liefert alle passenden Profile gleichberechtigt, jedes Ziel nur einmal
  (erstes Profil); je Profil ein eigener `Notifier` (`_notifier_for(targets)`). Löschzeitpunkte stehen
  je Profil im `Store` (`clears`, älteres `clear_at` = Schlüssel `*`). Die Einstellungen sind **eine Seite** (`bell_settings`, kein Menü, Name als Feld,
  Speichern = `async_update_subentry` + Abbruch `reconfigure_successful`) mit `general` (offen, Auslöser/Sperrzeit) und **drei festen
  Profilplätzen** `profile_1…3` (`PROFILE_SLOTS`, eingeklappt, je Platz alle Profilfelder `P_*` in einem Abschnitt, Fehler mit Platzhalter
  `profile` = Name des Platzes: `profile_no_output` usw.); `legacy` nur mit mehr als drei Profilen. Die Plätze entsprechen der Reihenfolge in
  `options["profiles"]` (`slots_to_profiles()`: bis zum letzten benutzten Platz, Lücken als ausgeschaltetes Profil, ID bleibt; Profile ab dem
  vierten bleiben unverändert, der Schalter `clear_legacy_rules` löscht sie). Nur eingeschaltete Plätze werden geprüft (`_validate_slot()`).
  Tests: `bell_page()`/`slot()` in `tests/test_doorbell.py`. Audio über `async_safe_call`. **Zustellung:** `async_ring()` startet Ton, Push und das Speichern gleichzeitig (`asyncio.gather`); der Klingel-Push trägt `RING_PUSH_EXTRA` (`ttl: 0`, `priority: high`, iOS `push.interruption-level: time-sensitive`), damit er sofort ankommt und Fokus-Modi durchbricht. **Klingelton:** Player mit `MediaPlayerEntityFeature.MEDIA_ANNOUNCE` (`_can_announce()`, aus `supported_features`) bekommen je Player einen
  `play_media`-Aufruf mit `announce: true` und `extra.volume` (Profil-Lautstärke nur für die Ansage, kein `volume_set`), alle per `asyncio.gather` gleichzeitig; die übrigen Player
  wie bisher in einem Aufruf (erst `volume_set`). TTS bleibt `tts.speak`.
- `pool_pump.py`: Controller (Port von `PoolManager`). `pool_schedule.py` und
  `pool_dry_run.py` sind reine Logik ohne HA-Imports und unverändert aus dem
  Ursprungsprojekt. Der Controller ist der einzige mit `async def async_stop`
  (speichert den Zustand); `__init__.async_unload_entry` wartet darauf, falls
  das Ergebnis awaitable ist. Die Aktion `run_pump` wird in `async_setup`
  registriert und wirkt auf alle `PoolPumpController`.
- Poolpumpe: Geschaltet wird nur beim Wechsel des Soll-Zustands
  (`_last_desired`), eine nicht erreichbare Pumpe bleibt in `_pending`,
  Trockenlauf-Alarm ist ein Latch, ohne Zeitfenster greift der Zeitplan nie ein.
  „Zeitplan aktiv“ liegt im `Store` (nicht RestoreEntity), wird in `async_start`
  geladen. Optionale Entitäten (Trockenlauf) werden per `remove_unconfigured()`
  aus der Registry entfernt, wenn kein Leistungssensor gesetzt ist; ein
  geleerter Sensor steht als `None` in den Optionen.
  **Poolheizung** (`heater_entity`, `temperature_entity`, `heater_on_above`, `heater_off_below`, Menü
  `heater`): ab/über der Einschaltschwelle an, bei/unter der Ausschaltschwelle aus, dazwischen
  Hysterese; wie die Pumpe nur beim Wechsel des Soll-Zustands (`_heater_desired`), nicht erreichbare
  Heizung in `_heater_pending`, ungültige Temperatur = nichts tun; unabhängig von Pumpe/Zeitplan.
  `heater_auto` (Store, Schalter `heater_auto`) ist die Automatik; beim Einschalten wird neu bewertet.
  Der Heizungsdialog darf nur die Heizungsfelder leeren (nicht `_with_cleared`, das würde Trockenlauf-
  und Push-Felder löschen). Entitäten `heater_auto`/`heater_should_run` per `remove_unconfigured()`.
- **Entfernte Funktionen** (`REMOVED_FUNCTIONS` in `const.py`, derzeit `knx_sonos` (ausgelagert in eine eigene Integration) und `task_planner` (Aufgabenplaner, durch Home-Assistant-Automatisierungen ersetzt)): Untereinträge dieses
  Typs löscht `__init__._async_remove_obsolete()` beim Hub-Start (`async_remove_subentry` samt Gerät und Entitäten, dazu der `Store`), damit ein
  fehlender Controller den Hub nicht blockiert.
- `updater.py`: Die Einstellungen sind **feste Felder auf einer Seite** (`upd_settings`, kein Menü, Name als Feld, Speichern =
  `async_update_subentry` + Abbruch `reconfigure_successful`; Abschnitte `general` (offen: `timeout_minutes`, `window_start`/`window_end`),
  je Gruppe `system`/`addons`/`esphome`/`other`/`single` ein Abschnitt (`<g>_mode` `off`/`notify`/`install`, `<g>_trigger`, `<g>_time`,
  `<g>_weekdays`, `<g>_backup`, `system_components`, `single_targets`) und `<g>_notify` (die sechs Schlüssel aus `NOTIFY_KEYS` mit
  Präfix, z. B. `system_mobile_enabled`; je Gruppe eigene Meldewege), `legacy` nur mit älteren Zeitplänen). `settings_schedules()` bildet
  daraus beim Start je Gruppe mit Aktion ≠ Aus einen internen Zeitplan (ID `basic:<g>`, Name je Sprache aus `GROUP_NAMES`); `all_schedules`
  = ältere Zeitpläne aus `options["schedules"]` + `settings_schedules()`. Prüfung beim Speichern (`_validate_settings`, Fehler mit
  Platzhalter `group`): `group_no_time`, `group_no_weekday`, `group_no_update_selected`, `group_no_targets`, `group_no_method`,
  `group_tts_incomplete`, `invalid_window`. Ältere Zeitpläne laufen weiter, der Schalter `clear_legacy_rules` setzt sie auf `None`; es
  gibt keinen Zeitplandialog mehr. Tests: `full()` in `tests/test_updater.py` (jeder Fehlerfall in einem frischen Dialog). Ein Zeitplan hat eigene
  Zielliste (`update`-Entitäten), Modus (melden/installieren) und Sicherung. Installiert
  wird über `update.install` **nacheinander**; Supervisor, Core und OS (Entity-IDs in
  `CRITICAL_ORDER`) immer zuletzt, nach einem Fehler ausgelassen, höchstens ein Neustart
  (`RESTARTING`) pro Lauf. Die Installation läuft als eigene Task hinter `asyncio.shield`
  und wird bei Zeitüberschreitung nie abgebrochen. Vor Core/OS wird `pending` im `Store`
  gesichert; `_async_finalize_pending` meldet nach dem Neustart das Ergebnis (wartet bis
  zu 10 Minuten auf die Entität). `backup` wird nur gesetzt, wenn die Entität
  `UpdateEntityFeature.BACKUP` (8) unterstützt. Ein Zeitplan wählt **Komponenten**
  (`U_COMPONENTS`: core, supervisor, os, addons, esphome, other) und/oder einzelne
  Entitäten (`U_TARGETS`); `resolve_targets()` bildet die Vereinigung bei **jedem Lauf**
  neu (Zuordnung über die Plattform in der Entity-Registry: `hassio` = Add-ons, `esphome`
  = Geräte, sonst „other“; Core/Supervisor/OS über ihre Entity-IDs; deaktivierte
  Entitäten zählen nicht). Der Listener hört auf alle `update.*`-Zustandsänderungen. Die **Benachrichtigung ist je
  Zeitplan** (die sechs Schlüssel aus `NOTIFY_KEYS` stehen flach im Zeitplan, Formular mit den
  Abschnitten `timing`, `actions`, `notifications`); `_notifier_for(schedule)` nimmt nur die
  Werte des Zeitplans, ältere Zeitpläne ohne `mobile_enabled` nutzen die des Eintrags als
  Rückfall (deshalb darf `upd_general` kein `_with_cleared` nutzen), „Jetzt prüfen“ die
  Vereinigung (`union_notify()`), der Neustartbericht den Zeitplan aus `pending["schedule_id"]`.
  Der Eintrag selbst hat nur Name und `timeout_minutes`. **Auslöser je Zeitplan** (`trigger`: `time` Standard, `on_available`): Bei `on_available`
  reagiert `_on_target_change` auf `became_available()` (Wechsel auf „on“ oder neue
  `latest_version`) einer Ziel-Entität des Zeitplans, bündelt `AVAILABLE_DELAY` Sekunden und startet
  den Lauf; optionales Zeitfenster `window_start`/`window_end` (`in_run_window()`, über Mitternacht),
  außerhalb wird zu Fensterbeginn (`_track_window_start`) nachgeholt; läuft schon ein Lauf, wird
  der Zeitplan in `_queued` vorgemerkt. Uhrzeit/Wochentage und „Nächster Lauf“ ignorieren solche
  Zeitpläne. Kein Nachholen beim Start.
- Formular-Abschnitte (`section` aus `homeassistant.data_entry_flow`, standardmäßig
  `collapsed: False`): Die Grunddialoge von Briefkasten, Türwächter, Türklingel,
  Home Assistant Updater und der Trockenlauf-Dialog der Poolsteuerung haben die
  Abschnitte `general` und `notifications` (Helfer `_sections_schema()`; ein Abschnitt ohne
  Felder entfällt, z. B. Abschnitte ohne Felder in den Einstellungen). Das Formular
  liefert **verschachtelte** Daten, gespeichert wird aber flach (`_flatten_sections()` am
  Anfang jedes Handlers), damit bestehende Einträge und die Controller unverändert bleiben.
  Übersetzungen stehen je Abschnitt unter `...step.<schritt>.sections.<abschnitt>` (`name`,
  `description`, `data`, `data_description`); das Top-Level-`data` entfällt dann. In Tests die
  Eingaben verschachtelt übergeben (`tests/helpers.py: sectioned()`). Die Übersetzungen
  werden aus den Feldschlüsseln verteilt: Benachrichtigungsfelder gehören zu `notifications`.
- Menüs im Options-Flow sind **native Menüs** (`async_show_menu`): `_menu()` zeigt die Einträge direkt
  anklickbar (kein OK/„Weiter“, das X schließt, **kein** Eintrag „Speichern & schließen“); die Auswahl ist
  der Schritt (`async_step_<aktion>`). Gespeichert wird bei jedem Schritt sofort über `_save()`, deshalb
  braucht es keinen Abschluss. Die Beschriftungen stehen je Menüschritt unter `menu_options`. Neuer
  Menüeintrag = Schritt + Beschriftung dort. Tests: `tests/helpers.py` (`is_menu()`, `menu_options()`),
  Auswahl über `{"next_step_id": ...}`.
- Push-Ziele: native **Geräteauswahl** (`DeviceSelector`, `integration: mobile_app`,
  `_mobile_selector()`), gespeichert werden **Geräte-IDs** der Geräteverwaltung.
  `notify.resolve_mobile_services()` macht beim Senden daraus `mobile_app_<slug(device_name)>`
  (Dienst der Companion-App, ohne Doppelte; ältere Einträge mit direktem Dienstnamen werden
  unverändert unterstützt). `targets_for_form()` ordnet ältere Dienstnamen für die Vorbelegung
  dem Gerät zu (nicht zuordenbare bleiben stehen). Notify-**Entitäten** kommen nicht infrage,
  weil sie keine Aktionen und keine kritische Meldung können. Alle Sende-Wege laufen über
  `Notifier._targets()`.
- `alarm_clock.py`: Wecker in `options["alarms"]` (Schlüssel `A_*`), Push-Einstellungen im
  Eintrag (`mobile_*`, `critical`, `message`). Beim Wecken werden die **ursprünglichen
  Lautstärken** der Player gemerkt (`_restore`, auch im `Store`), Lautstärke gesetzt,
  `play_media`; bei **jedem** Ende des Tons (Stoppen, Schlummern, Auto-Stopp, Pause) wird
  `media_stop` aufgerufen und die Lautstärke zurückgesetzt; nach einem Neustart mitten im
  Wecken geschieht das in `async_start`. Schlummern = Ton stoppen und neu starten (nicht
  pausieren), Phase `snoozed` mit Timer. Die Push-Meldung hat die Aktionen `HOUSEKEEPER_ALARM_
  STOP_/SNOOZE_<entry_id>` (Event `mobile_app_notification_action`) und `critical_data()`
  (iOS `push.interruption-level: critical`, Android `channel: alarm_stream`); der
  `Notifier` nimmt dafür `extra`. Der Controller hat wie die Poolsteuerung ein
  `async def async_stop`. **Werktags-/Feiertagssensoren** gehören zur Zeitplanung des einzelnen Weckers (Felder
  `only_if_on`/`skip_if_on` im Wecker-Dialog neben Uhrzeit und Wochentagen, beliebige Binärsensoren, keine globale
  Liste mehr): `only_if_on` = mindestens einer an (ODER), `skip_if_on` = einer an blockiert (ODER), UND zwischen den
  Feldern; `check_conditions(alarm, get_state)` ist rein, ein unbekannter oder nicht verfügbarer Sensor zählt bei
  `only_if_on` als erfüllt (fail-open) und blockiert bei `skip_if_on` nie. Eine Umkehr-Option gibt es nicht: ein
  Sensor „arbeitsfrei“ gehört in `skip_if_on`. Übersprungen wird in `last_skipped` (im `Store`) festgehalten.
  „Nächster Wecker“ ignoriert die Bedingungen.
- Briefkasten-Auslöser sind **entweder** `vibration_sensor` **oder** die beiden Türkontakte `delivery_contact` (Einwurf → `async_trigger`) und
  `empty_contact` (Entnahme → `_async_contact_emptied` → `async_reset(always_clear=True)`: immer, ohne Entprellzeit, auch bei ausgeschalteter Benachrichtigung, Meldungen werden in jedem Fall entfernt), nie beides
  (`validate_mailbox()` in `flows/mailbox.py`: `sensor_either_or`, `no_sensor`, `contacts_incomplete`; beim Speichern werden die drei Schlüssel auf
  `None` gesetzt, wenn leer). `last_emptied` (Store, Sensor `last_emptied`) wird in `async_reset()` gesetzt, wenn Post vermerkt war.
- Briefkasten-Empfindlichkeit (`sensitivity_entity`, `sensitivity_value`): Die Einstellungen sind **eine Seite** (`mailbox_settings`,
  kein Menü, Name als Feld, Speichern = `async_update_subentry` + Abbruch `reconfigure_successful`; Abschnitte `general` (offen),
  `sensitivity` (eingeklappt, nur in den Einstellungen) und `notifications` (offen)). Die Entität wird dort **nur hinterlegt**; das Feld
  für den Wert erscheint erst, wenn eine Entität **gespeichert** ist (`_value_selector()`: `number` → Zahl mit Grenzen der Entität,
  `select` → deren Stufen), also einmal speichern und die Seite erneut öffnen. Beim Speichern bleibt der Wert bei gleicher Entität
  erhalten, bei anderer/leerer Entität wird er verworfen. Gesendet wird **ausschließlich** über den Button `send_sensitivity`
  (`async_send_sensitivity()`, Fehler nicht verschlucken); **nie automatisch** (Batteriesensoren müssen am Gerät aufgeweckt
  werden). Der Button wird per `remove_unconfigured()` entfernt, wenn nichts eingestellt ist.
- `integration_monitor.py`: Der Monitor prüft **alle** Config-Entries außer der eigenen Domain (`entry_status()`:
  Fehlerstatus `ERROR_STATES` oder alle aktiven Entitäten der Registry `unavailable`, erst ab `min_entities`;
  deaktivierte/ladende Einträge sind „nicht beurteilbar“ = `None`). Eine Störung gilt erst nach der Wartezeit
  (`grace_minutes`, `_since` im Speicher) und wird als `faults` im `Store` bestätigt (`acted`/`notified` je
  Störung: `acted` = Aktion einmal ausgeführt, `reported` = steht in der Sammelmeldung, `result` = Ergebnis der Aktion).
  **Sammelmeldung** (`_async_flush_summary()`): eine Meldung mit fester Kennung `summary` für alle gemeldeten Störungen
  (Zeile = Integrationsname aus dem Manifest + Eintragstitel, Art, Entitätenzahl, seit, Aktion); gesendet nach
  `summary_minutes` (`summary.pending`), geändert nur bei geänderter Liste (`summary.sent`), bei leerer Liste sofort
  entfernt; TTS spricht nur die Anzahl (`Notifier.async_send(spoken=…)`). Gemeldet wird je Art nach `notify_errors`/
  `notify_unavailable` (fehlen beide: der ältere `notify_all`, Standard an) im Bereich von „Nur melden“, oder eine ältere Regel mit
  `notify`. Beim Update von den Einzelmeldungen werden die alten Meldungen je Integration einmal entfernt.
  Die Einstellungen sind **feste Felder auf einer Seite** (`mon_settings`, kein Menü, Name als Feld, Speichern =
  `async_update_subentry` + Abbruch `reconfigure_successful`; Abschnitte `general` (offen), `report`, `reload`, `disable`,
  `notifications`, `legacy` nur mit älteren Regeln). Je Aktion eine Liste (`report_entries`, `reload_entries`, `disable_entries`)
  mit `*_mode` `whitelist` (nur diese) oder `blacklist` (alle außer diesen, `in_scope()`); „Nur melden“ ersetzt die frühere
  Ausnahmenliste `excluded` (beim Anzeigen als Vorbelegung, beim Speichern auf `None`), „Neu laden“/„Deaktivieren“ haben
  `*_on_error`/`*_on_unavailable`, „Deaktivieren“ dazu `disable_presence`/`disable_reenable`. `settings_rules()` bildet daraus
  beim Start interne Regeln (IDs `basic:reload`/`basic:disable`, Schlüssel `M_*` mit `M_MODE`; eine leere Whitelist ergibt keine
  Regel); `rules` = ältere Regeln aus `options["monitor_rules"]` + `settings_rules()`, `rule_matches()` kennt den Modus. Aktion
  `none`/`reload`/`disable` (Vorrang: disable). Ältere Regeln laufen weiter, der Schalter `clear_legacy_rules` setzt sie auf `None`
  (einen Regeldialog gibt es nicht mehr). Deaktiviert wird per `async_set_disabled_by(USER)`, der
  Monitor merkt sich seine Deaktivierungen in `disabled` (Store) und aktiviert **nur diese** wieder: über die
  Anwesenheitsentität (`on`/`home`, Listener auf deren Zustand) oder den Button. Von Hand aktivierte
  oder gelöschte Einträge werden vergessen. Kein `busy`/`ReloadWhenIdle` (der Zustand liegt im `Store`).
  **Assistent „Störungen prüfen“:** `known` im `Store` = Integration -> `{kind, until_recovery}` („als normal markiert“); `is_known()` gilt für den Eintrag **unabhängig von der Art** (`kind`, bis 0.64 galt nur dieselbe Art; Wechsel zwischen Fehler und „nicht verfügbar“ hat die Markierung gelöscht und neu gefragt), ein gelöschter Eintrag oder (bei `until_recovery`) die Rückkehr zu `STATUS_OK` verwirft sie (in `_async_check`); dazu `known_domains` (Liste, Auswahl `domain` = „Normal für alle Einträge von …“: dauerhaft für die ganze Integration, auch neue Einträge, entfernt die Einzelmarken der Domain; Sensor-Attribut `known_integrations`, der Reset-Button löscht beides). **Protokoll** (`log` im `Store`, `LOG_MAX` 200, Sensor `monitor_log` mit den letzten `LOG_ATTR_MAX` 30 als `entries`): `_append_log()` für `fault`, `kind_changed`, `recovered`, `marked`, `mark_expired` (Grund), `reset`.
  `pending_review()` = gemeldete, nicht markierte Störungen ohne `reviewed` (Flag in der Störung, ersetzt sich, wenn sie neu entsteht); `_sync_issue()` legt den
  **behebbaren** Hinweis `<id>_monitor_review` an (`data` = `{entry_id}`) bzw. löscht ihn. Das Formular ist `repairs.py` (`MonitorReviewFlow`, `async_create_fix_flow`
  sucht den Controller in `hass.data[DOMAIN]`; **Achtung:** der Reparaturablauf startet `async_step_init` mit Daten (`{"issue_id": …}`), das ist kein abgesendetes Formular – `init` leitet deshalb nur zum Schritt `review` weiter, der das Formular zeigt; Übersetzungen unter `issues.monitor_review.fix_flow.step.review`, ein behebbarer Hinweis hat kein `description`): **je ausstehender Störung ein Dropdown** (`report` Standard / `known` / `until_recovery`); die Felder heißen **`fault_1 … fault_40`** (`MAX_ROWS`, Übersetzung „Störung n“; das Frontend zeigt **keinen Feldnamen** als Beschriftung an, Beschriftungen wechselnder Zeilen sind nicht übersetzbar), die Beschreibung listet sie nummeriert (`{faults}`), und die **Auswahltexte nennen die Integration** („Powercalc: Lampe → Weiter melden“, ohne Selector-Übersetzung aus `choice_texts()` und `fault_name()` des Controllers); sortiert nach dem Text der Störung (`self._fields`: Feld -> Eintrags-ID); `async_review()` markiert, unmarkierte angezeigte Störungen bekommen `reviewed`. Die Sammelmeldung (`_async_flush_summary`) enthält nur nicht markierte Störungen, Fußzeilen „+ n als normal markiert“
  und (solange etwas aussteht) der Hinweis mit `extra={"url": "/config/repairs"}`; beide Fußzeilen stehen als `~known|n`/`~review` im Vergleichsschlüssel. Button
  `monitor_reset_known` (`async_reset_known()`), Sensor `monitor_faulty` hat das Attribut `known`. Ältere gespeicherte Störungen ohne `state`/`entities`/`since` werden bei
  jeder Prüfung aufgefrischt; die Zeitangabe zeigt bei älteren Störungen das Datum (`_fault_line()`). Manifest `after_dependencies` enthält `repairs` (Import in `repairs.py`).
  Der Store trägt `review_fixed`; fehlt es, werden einmalig alle `reviewed`-Markierungen gelöscht (0.60.0 hat sie durch den Startdaten-Fehler fälschlich gesetzt). Tests: `two_faults()`/`open_review()`/`pick()` in `tests/test_integration_monitor.py` bedienen das Formular über den echten `RepairsFlowManager` (`hass.data["repairs"]["flow_manager"]`, vorher `async_setup_component(hass, "repairs", {})`), nicht über die Schritte direkt.
- `llm_usage.py` / `llm_providers.py`: Je Instanz ein Anbieterkonto (`anthropic`, `openai`). `llm_providers.py`
  fragt per aiohttp die **Kosten je Tag (UTC)** ab (`async_fetch_costs()`, Anthropic `/v1/organizations/cost_report`
  mit `x-api-key` (Admin-Key), `amount` in **Cent** als Dezimalstring; OpenAI `/v1/organization/costs`, `amount.value`),
  mit Seitenwechsel (`next_page`, höchstens `MAX_PAGES`); 401/403 = `ProviderAuthError`. Anthropic: ohne `ending_at` endet der Zeitraum mit dem Beginn des heutigen Tages, deshalb beginnen die Abfragen (Kosten, Tokens, Key-Prüfung) höchstens **gestern** (`_request()`), sonst HTTP 400 „ending date must be after starting date“. Beide liefern **kein
  Guthaben**: `remaining_balance()` rechnet im Modus `balance` Betrag minus Kosten seit `baseline_time` (der
  Abgleichstag zählt nur über den beim ersten Abruf gemerkten `snapshot`), im Modus `budget` Betrag minus Kosten
  des Monats. Die Tageskosten liegen im `Store` (`days`, `days_from`); später werden nur die letzten
  `RECHECK_DAYS` Tage neu geladen. `average_daily()` = Durchschnitt der letzten 7 **abgeschlossenen** Tage
  (Reichweite und `forecast_month()`: Kosten bisher + Rest von heute + übrige Monatstage). Optional
  (`track_usage`) werden Tokens/Anfragen über `usage_report/messages` (Anthropic, keine Anfragenzahl) bzw.
  `usage/completions` (OpenAI) geholt (`async_fetch_usage`, nur der laufende Monat, Fehler stören die Kosten
  nicht); die Sensoren entstehen nur dann (sonst `remove_unconfigured()`), Anfragen-Sensoren nur bei OpenAI. Warnungen (`alerts` im `Store`): `low` (mit Entwarnung), `daily`/`monthly`/`forecast`
  (Datum bzw. Monat der letzten Meldung = einmal je Zeitraum; `forecast` gegen das Monatslimit bzw. das Budget, nur
  solange es noch nicht überschritten ist), `error` (nach `FAILURES_BEFORE_ALERT`, Key-Fehler
  sofort, dann zusätzlich der Reparaturhinweis `<id>_llm_auth`, den der Controller selbst anlegt und löscht). Die Sensoren sind `state_class: measurement` ohne Geräteklasse (Verlauf über die Recorder-Statistiken).
  Der Modus lässt sich nach dem Anlegen nicht ändern. Die Einstellungen sind **eine Seite** (`llm_settings`, kein Menü, Name als Feld, Speichern =
  `async_update_subentry` + Abbruch `reconfigure_successful`; Abschnitte `general` (offen: Name, Key (leer = unverändert), Budget bzw. `calibrate_amount`, Intervall,
  `track_usage`), `limits`, `notifications`; das Anlegen nutzt dieselben Abschnitte). Im Guthaben-Modus setzt ein eingetragenes `calibrate_amount` Betrag und
  `baseline_time` neu (nur im Formular, wird nicht gespeichert), leer ändert nichts.
  Der Key wird beim Anlegen/Ändern mit einer Abfrage geprüft (`async_check_key` liefert Fehlerschlüssel und Ursache; die Ursache steht als `{detail}` in den Fehlertexten und im Log; `_get()` meldet HTTP-Status plus `error.message` des Anbieters), Leerraum um den Key wird entfernt, `api_key` steht in
  `TO_REDACT` der Diagnose. In Tests `llm_providers.async_fetch_costs` ersetzen (`fake_costs`).
- `ir_remote.py` (Einstellungen: Menü `ir_menu` mit nur drei Punkten `ir_settings`, `add_ir_command`, `import_ir_commands`; `ir_settings` = **eine Seite**:
  Abschnitte `general` (offen: Name, Sender, Wiederholungen), `commands` (`active_commands`/`delete_commands`/`delete_codes`, nur im Formular), `switch`,
  **je Sender ein Abschnitt `sender_1…4`** (`SENDER_SLOTS` = 4, nur für gespeicherte Sender; Felder `commands`, `all_commands`, Automatik `lights`/`sunset_offset`/
  `off_delay`/`latest_off`; die Sender-Abschnitte werden vor `_flatten_sections()` abgetrennt, weil ihre Feldnamen sich wiederholen; Beschreibung mit Platzhalter
  `senders` = „Sender n = Name“, Fehler `too_many_remotes`, `code_unavailable` mit Platzhalter `commands`) und `notifications`; Speichern =
  `async_update_subentry` + Abbruch `reconfigure_successful`; `_apply_senders()` ordnet zu und liest die Codes. `add_ir_command` = vorhandenen Befehl (Auswahl, auch
  eingetippter Name eines vorhandenen) neu anlernen oder neuen Namen anlegen, danach `ir_learn`; Umbenennen, Test-Dialog und eigene Zuordnungs-/Automatikschritte gibt es nicht mehr): Je Instanz `remotes` (mehrere `remote`-Entitäten), `ir_device` (Gerätename beim Sender, später nicht
  änderbar) und Befehle in `ir_commands` (Schlüssel `IC_*`: `id`, `name` = Anzeige, `code` = Name beim Sender aus
  `command_code()`, `type` ir/rf, `enabled`, `remotes` = Sender, an denen angelernt). Die Codes liegen im Speicher
  des Senders (Broadlink: `.storage/broadlink_remote_<unique_id>_codes`, `{gerät: {befehl: code}}`); Anlernen/Senden/
  Löschen über die Aktionen `remote.learn_command`/`send_command`/`delete_command` (Modulfunktionen `async_learn`,
  `async_send`, `async_delete`, auch vom Dialog genutzt). Codes sind **je Sender** getrennt (nicht kopierbar): Anlernen
  läuft je Sender als eigener Fortschrittsdialog (`ir_learn`, `async_show_progress` mit `progress_task`, Ergebnis in
  `self._learn`, Teilerfolge werden gespeichert), Senden geht gleichzeitig an alle Sender, die den Befehl kennen;
  ausgeschaltet/nicht verfügbar = Fehler je Sender (`outcome()` ok/partial/failed, Meldung `error`, bei Erfolg
  geräumt). „Vorhandene Befehle übernehmen“ liest die interne Broadlink-Datei (`async_stored_codes`), Handeingabe
  (`custom_value`) bleibt als Rückfall. Je aktivem Befehl ein Button (`<id>_ir_<befehl-id>`, veraltete werden anhand des Präfixes
  entfernt), optional Schalter `ir_power` (Befehle `ir_on_command`/`ir_off_command`, `assumed_state`,
  Zustand im `Store`, per `remove_unconfigured()` entfernt), Sensor `ir_last_sent`; Entity-Aktion `send_ir_command`
  (Button-Plattform, optional `num_repeats`). Löschen eines vom Schalter genutzten Befehls ist blockiert.
  **Zuordnung statt Kopieren:** `IC_REMOTES` = zugeordnete Sender, `IC_LEARNED` = Sender, bei denen der Code unter seinem Namen liegt
  (fehlt bei älteren Befehlen = `IC_REMOTES`, `native_remotes()`), `IC_B64` = Code als Base64 (aus dem Broadlink-Speicher gelesen,
  `async_stored_code()`; beim Anlernen/Übernehmen/Zuordnen gesetzt). `async_send(..., b64, native)` sendet an Sender außerhalb von
  `native` als `b64:<Code>`. Die Zuordnung steht auf der Einstellungsseite (Abschnitt je Sender; Befehle ankreuzen oder `all_commands` = alle; `code_unavailable`). Frühere Befehlsgruppen (`ir_groups`) gibt es nicht mehr, sie werden beim Speichern auf `None` gesetzt. Bei mehr als einem Sender gibt es
  zusätzlich Tasten (`<id>_ir_<befehl>_<sender-slug>`) und Schalter (`<id>_ir_power_<sender-slug>`, `assumed_remote` im `Store`) je
  Sender; veraltete werden anhand der Präfixe entfernt. `async_send(command_id, repeats, remote)` sendet nur an einen Sender.
  **Automatik** (`ir_auto` = `{sender: {lights, sunset_offset, off_delay, latest_off}}` (Abschnitt je Sender der Einstellungsseite), Prüfung `auto_needs_switch`: braucht
  `ir_on_command`/`ir_off_command`): `auto_rules()` nur mit Lichtern und gesetztem Schalter; Listener auf die Lichter (`_on_light_change`), `async_track_sunset`
  mit Versatz und optional `async_track_time_change` für `latest_off`. `_lights_on[sender]` = die Automatik hat eingeschaltet (nicht der Lichtzustand): Power On beim
  ersten Licht an, wenn `_is_dark()` (nach Sonnenuntergang + Versatz oder vor Sonnenaufgang, `get_astral_event_date`); Power Off nach `off_delay`, wenn alle Lichter
  eindeutig aus sind (neues Licht an bricht den Timer ab); unklare Lichter ändern nichts; kein Schalten beim Start. Pausieren je Sender über den Schalter
  `<id>_ir_auto_<sender-slug>` (`auto_off` im `Store`). Gesendet wird über `async_set_power(on, remote)`. Callbacks für `async_track_sunset` brauchen `@callback`.
  Tests mit `freezer` (US/Pacific: 05:00 UTC = dunkel, 20:00 UTC = hell).
- `consumption_guard.py`: Je Instanz ein Sensor (`consumption_sensor`) mit Durchfluss/Leistung. Eine **Konfigurationsseite**
  (`cg_settings`, kein Menü, Name als Feld; Abschnitte `general`, `notifications`; Speichern = `async_update_subentry` +
  Abbruch `reconfigure_successful`) mit `threshold`, `duration_minutes` (Standard 15), `repeat_minutes` (0 = nie), optionalem
  Zeitfenster `window_from`/`window_to` (`in_window()`, über Mitternacht). „Läuft“ = Wert **größer** als die Schwelle
  (`is_running()`, `None` bei fehlend/unavailable/unknown/keine Zahl). `_async_evaluate()` läuft bei jeder Zustandsänderung und
  minütlich (`CHECK_INTERVAL`): außerhalb des Fensters oder bei Wert ≤ Schwelle wird alles zurückgesetzt (Warnung weg, Push
  entfernt, `since` leer); unklarer Sensor setzt nur `since` zurück, eine bestehende Warnung bleibt; sonst startet `since`
  und nach `duration` kommt **eine** Meldung (`kind="warning"`), mit Wiederholung nach `repeat`. `async_acknowledge()` (Button)
  löscht die Warnung und unterdrückt weitere Meldungen (`_acknowledged`), bis der Verbrauch einmal ≤ Schwelle war. Der Zustand
  (`since`, Warnung) liegt nur im Speicher; im `Store` steht nur `enabled` (Schalter `consumption_active`). Entitäten:
  `binary_sensor` `consumption_warning`, `sensor` `consumption_since`, `button` `consumption_acknowledge`. In Tests mit
  `freezer` arbeiten und `hass.config.async_set_time_zone(...)` setzen, wenn das Zeitfenster geprüft wird.
- `freshness_guard.py`: Je Instanz mehrere Sensoren (`freshness_sensors`, `sensor`/`binary_sensor`) mit gemeinsamem Höchstalter (`max_age` + `max_age_unit` `hours`/`days`, Standard 24 h) und Prüfart `check_mode`: `reported` (Standard, `State.last_reported`, zählt auch gleichen Wert) oder `changed` (`last_changed`); ein `unavailable`/`unknown` Sensor zählt immer ab `last_changed` (`last_seen()`). Eine **Konfigurationsseite** (`fg_settings`, kein Menü, Name als Feld; Abschnitte `general`, `notifications`; Speichern = `async_update_subentry` + Abbruch `reconfigure_successful`; Prüfung `no_sensors`, `age_too_long` (> 365 Tage), `no_method`). `async_check()` läuft alle 10 Minuten (`CHECK_INTERVAL`) und sofort, wenn ein stummer Sensor ein Zustands-/Berichtsereignis hat (`async_track_state_change_event` + `async_track_state_report_event`, `_live`): `stale` = Entität -> Zeitpunkt der letzten Meldung. **Eine** Sammelmeldung (`kind="stale"`) wird nur gesendet/entfernt, wenn sich die Menge der stummen Sensoren ändert (`_sent`); fehlende Entitäten (`state is None`) zählen nicht (Reparaturhinweis aus `collect_references()`). `stale` und `enabled` liegen im `Store`: Nach einem Neustart beginnen die Zustandszeitstempel neu, deshalb gilt für einen schon stummen Sensor der gespeicherte Zeitpunkt, bis er seit dem Start etwas gemeldet hat (`_seen()`). Entitäten `binary_sensor` `freshness_problem`, `sensor` `freshness_stale`, `button` `freshness_check_now`, `switch` `freshness_active`. Tests mit `freezer`; der Zeitgeber-Task wird von `async_block_till_done` nicht verfolgt (`_advance()` lässt die Schleife kurz weiterlaufen). **Zählersprünge** (`report_jumps`, Standard aus, `max_jump`, Standard 20): `_async_check_jump()` vergleicht bei jedem Ereignis den Stand mit `values` (`Store`, verzögert gespeichert, `async_stop` ist deshalb `async`), `jump_kind()` liefert `drop`/`rise`, je Sprung eine Meldung (`kind="jump_<sensor>"`); erst ab `async_at_started`, ausgeschaltet wird nur der Stand mitgeführt.
- `energy_monitor.py`, Zählersprünge und Korrektur: Bei Wasser/Gas gilt ein Anstieg über `max_increase()` (20 m³ bzw. 10 m³/h seit dem letzten neuen Stand, `util_time` im `Store`) nicht als Verbrauch: nur die Baseline wird übernommen, dazu der behebbare Reparaturhinweis `meter_jump` (`ConfirmRepairFlow`). Die Stromzähler prüfen das nicht. Aktion `correct_consumption` (`async_setup`, `async_correct_consumption()`) setzt den Monatswert und passt `totals` um die Differenz an.
- `energy_monitor.py`: Je Instanz fünf Energiesensoren in kWh (`grid_energy`, `feed_in_energy`, `pv_energy`, `meter_a_energy`,
  `meter_b_energy`; Einheit A zahlt zentral, B betreibt die PV-Anlage). Eine **Konfigurationsseite** (`em_settings`, kein Menü, Name als
  Feld; Abschnitte `meters` (offen), `units`, `prices`) mit Strompreis `grid_price` (ct/kWh), `pv_price` (Preis je PV-kWh von A, Dropdown
  `EM_PV_PRICES` mit `custom_value`, gespeichert als Zahl, `pv_price_value()` akzeptiert Komma), `base_fee_monthly`, `base_fee_share_b`.
  Jede Minute (`async_update()`): Zähler lesen (ein Zähler unklar = Zeitraum wächst weiter), `baseline` im `Store`; fällt ein Zähler
  zurück, wird die Baseline neu gesetzt (Zeitraum übersprungen); `split_interval()` verteilt Netzbezug und Eigenverbrauch
  `max(P−E, 0)` nach dem Verbrauchsverhältnis der Zwischenzähler (kein Verbrauch = weiter sammeln, Baseline bleibt). Summen je Monat
  (`months`, `YYYY-MM`, höchstens 36) und gesamt (`totals`, Schlüssel `KEYS`). `settle()`: B schuldet A = Netzkosten B + Grundpreis-Anteil B
  (je Monat) − PV-kWh A × Preis je PV-kWh. Sensoren mit Namens-Platzhalter `{unit}` (`_attr_translation_placeholders`):
  `energy_grid`/`energy_pv` je Einheit (`total_increasing`), `energy_share`, `energy_settlement_month`/`_year` (monetär, Attribute).
  **Allgemeinstrom** (`common_meter` optional, `common_power` in W, `common_key` `area` (Standard)/`persons`/`half`; Abschnitt `common`): läuft über
  Zähler A; `common_part()` bestimmt je Zeitraum den Allgemeinstrom (Zähler-Differenz, sonst Leistung × Zeit seit `baseline_time` im `Store`,
  höchstens `d_a`) und den Anteil von B (`share_b("common")`); `split_interval(..., shift)` verschiebt ihn von A nach B, bevor Netzbezug und PV
  verteilt werden (`cons_a/cons_b` sind dann die bereinigten Werte, `common`/`common_b` in `KEYS`). Der Zähler gehört wie die anderen zu `_read()`
  (unklar = Zeitraum wächst weiter).
  **Wasser/Gas** (`water_meter`, `gas_meter`, jeweils mit `*_price` €/m³ und `*_base_fee`; ein gemeinsamer Zähler in m³): der Verbrauch seit
  dem letzten Stand (`util_baseline` im `Store`, getrennt vom Strom, Zählerrückgang = überspringen) wird ohne Verteilen im Monat/gesamt
  (`water`, `gas` in `KEYS`) gesammelt; `utility_cost_b()` verteilt Kosten + Grundpreis nach `share_b(kind)`: Wasser nach Personen
  (`persons_a/b`), Gas nach `gas_key` `area` (Standard, `area_a/b`) oder `persons`. Der Anteil von B fließt in `settle`-Ergebnis `owed`
  (`water_cost_b`, `gas_cost_b`). Sensoren `energy_<water|gas>_<month|year>` und `energy_<…>_cost_<…>` nur mit Zähler (sonst
  `remove_unconfigured()`); leere Felder stehen als `None` in den Daten. Keine Eigenverbrauchsvergütung im Modell (bleibt beim Anlagenbetreiber, nur über den PV-Preis). Tests mit `freezer`.
- `energy_cost.py`: Je Instanz ein Gerät (`source_entity`: Leistungssensor W/kW/MW **oder** Energiesensor Wh/kWh/MWh, die Art kommt aus der Einheit,
  `source_kind()`) und ein Preis (`price_ct` fest in ct/kWh und/oder `price_entity` mit `price_unit` `eur`/`ct`; die Entität gewinnt, bei Ausfall gilt
  der letzte gültige Preis `price`, sonst der feste, ohne Preis wird nur die Energie gezählt). **Statt des Messsensors** (genau eines von beiden, `source_or_fixed`) `fixed_entity` mit `fixed_power` (W, Pflicht, `no_power`), `standby_power` und
  `scale_brightness` (Leuchten, `brightness` 0–255): `fixed_power_kw()` liefert die Leistung aus dem Zustand (aus = `OFF_STATES`, nicht verfügbar = `None`),
  gezählt wird mit dem Zustand des vorigen Zeitpunkts (`_last_power`, wie beim Messsensor mit `MAX_GAP`). Eine **Konfigurationsseite** (`ec_settings`, kein Menü,
  Name als Feld; Abschnitte `source`, `fixed`, `price`; Speichern = `async_update_subentry` + Abbruch `reconfigure_successful`; Prüfung `no_price`,
  `unsupported_unit`). `async_update()` läuft bei jeder Änderung von Quelle/Preis und minütlich: Leistung wird als Trapez über die Zeit aufsummiert
  (`power_energy()`, Lücken über `MAX_GAP` = 15 min und ungültige Werte zählen nicht), ein Energiezähler als Differenz zu `energy_baseline`
  (Rückgang = Baseline neu, Zeitraum übersprungen). Summen `total_kwh`/`total_cost` und Tage (`days`, `YYYY-MM-DD`, höchstens `KEEP_DAYS`) liegen im `Store`
  (verzögert gespeichert); heute/Monat/Jahr = `sum_days()` mit Präfix. Sensoren `cost_energy` (`total_increasing`, Energie-Dashboard) und
  `cost_today/month/year/total` (monetär, Attribut `kwh`). Tests mit `freezer`, Leistung Minute für Minute vorrücken (`_advance()`).
  **Vorhandene Werte:** `start_kwh`/`start_cost` (Offset, nur in den Summen `total_kwh`/`total_cost`, die jetzt Properties aus `live_*` + `history` + Startwert
  sind; im `Store` bleiben `total_kwh`/`total_cost` die gezählten Werte) und `history_from` (Datum, `DateSelector`, Prüfung `history_in_future`, `history_needs_source`):
  `async_backfill()` (Hintergrundtask in `async_start`) holt über `async_fetch_statistics()` (Recorder `statistics_during_period`, `hour`, Einheiten kWh/kW)
  die Statistik des Quellsensors (Leistung `mean`, Energie `change`) und optional der Preis-Entität (`mean`) von `history_from` bis `since` (Beginn der Zählung, im
  `Store`, volle Stunde) und legt `build_history()` (lokaler Tag, Preis wird weitergetragen) in `history` ab; `history_done` verhindert Wiederholung je Datum, ein
  neues Datum ersetzt `history`. `period()` summiert `days` und `history`. Tests ersetzen `async_fetch_statistics` und setzen die Zeitzone auf UTC; `manifest` hat `after_dependencies` `recorder`.
- `issues.py`: Reparaturhinweise (Issue-Registry; abgeglichen werden nur `<id>_entity_…`/`<id>_device_…`, andere gehören dem jeweiligen Controller). `collect_references(entry)` sammelt je Funktion alle
  Entitäten/Geräte aus den Einstellungen, `async_check_entry` legt je fehlender Referenz ein Issue
  `<entry_id>_<…>` an (nicht behebbar, Warnung) und löscht veraltete; nur bei geladenem Eintrag.
  Prüfung 300 s nach dem Start, stündlich und entprellt (`EVENT_DELAY_SECONDS`) nach Entity-/Geräte-
  Registry-Ereignissen. Deaktivierte/nicht verfügbare Entitäten zählen als vorhanden. Neue Funktion
  mit Entitätsfeldern = Eintrag in `collect_references()`. Platzhalter `{entry}`, `{function}`,
  `{entity}` sind echte ASCII-Platzhalter.
- **Einzelschalter „aktiv“** (`enabled`, Standard an) bei Updater-Zeitplänen (`U_ENABLED`),
  Türklingel-Profilen (`P_ENABLED`) und Türwächter-Regeln (`R_ENABLED`), wie bei Weckern: Der Controller ignoriert ausgeschaltete
  Elemente (`UpdaterController.schedules` = nur aktive, `all_schedules` = alle; `DoorGuardController._rules()` nur aktive; `assign_players()`
  überspringt ausgeschaltete Profile). Die
  Dialoge (`flows/`) arbeiten dagegen mit **allen** Elementen. Beim Briefkasten gibt es den
  Schalter `mailbox_active` (im `Store`, aus = Vibrationen werden ignoriert).
- Entity-IDs folgen den englischen Namen, z. B. `switch.<name>_doorbell_active`.
- Einstellungen stehen in den Daten des Untereintrags (`SubentryEntry.options` ist leer, ein auf `None` gesetzter
  Wert gilt als geleert); Änderungen laden den Hub neu, **aber nicht mitten in einem Lauf**: `__init__._async_reload` merkt das
  Neuladen vor (`reload_requested`), wenn ein Controller des Hubs `busy` ist; das Mixin `ReloadWhenIdle`
  (`reload.py`) führt es in `async_idle()` aus, sobald etwas endet. `busy` gilt für Wecker
  (klingelnd/schlummernd), Updater (Lauf oder offener `pending`-Bericht)
  und Poolsteuerung (manueller Lauf). Ein neuer Controller mit Zuständen,
  die ein Neuladen nicht überstehen, erbt das Mixin, überschreibt `busy` und ruft `async_idle()`.
- iOS/Android-Aktion „Briefkasten geleert“: `data.actions` in der
  notify-Nachricht, Auswertung über das Event `mobile_app_notification_action`
  (Action-ID enthält die `entry_id`).

## Lektionen aus dem Referenz-Repo (gelten weiter)

- Kein ASCII-`{platzhalter}` in Texten von `strings.json`/`translations`
  (formatjs/hassfest) – Fullwidth-Klammern `｛x｝` verwenden.
- `manifest.json`-Schlüssel nach `domain`/`name` alphabetisch; `hacs.json`
  nur erlaubte Schlüssel.
- Nach Änderungen `pyflakes` + `pytest` (Python 3.14,
  `pytest-homeassistant-custom-component`) laufen lassen; `py_compile`
  erkennt fehlende Imports nicht.
- Entity-IDs entstehen aus den englischen Namen (`strings.json`).
- Beim Umbenennen/Ersetzen von Config-Feldern Migration in
  `async_setup_entry` ergänzen (bestehende Einträge werden nicht neu gespeichert).
- **GitHub-Absicherung:** Jeder Workflow legt `permissions:` ausdrücklich fest (Prüf-Workflows `contents: read`, nur `auto-release.yml` `contents: write`). Fremde Actions mit Schreibrechten (`softprops/action-gh-release`) stehen auf einem festen Commit mit dem Versionstag als Kommentar (Commit mit `git ls-remote --tags https://github.com/<owner>/<action> 'refs/tags/vX.Y.Z' 'refs/tags/vX.Y.Z^{}'`, bei annotierten Tags gilt die Zeile mit `^{}`); die offiziellen Prüf-Actions (`hacs/action@main`, `home-assistant/actions/hassfest@master`) bleiben, wie deren Dokumentation es empfiehlt. Werte aus Schritt-Ausgaben nicht direkt in `run:` einsetzen, sondern über `env:`. `.github/dependabot.yml` hält die Actions aktuell (Dependabot-Pull-Requests vor dem Merge prüfen: Versionssprung, Release Notes, Eingaben der Action, Validate grün; nach Änderungen am Release-Workflow den nächsten Release kontrollieren). `SECURITY.md` beschreibt den privaten Meldeweg und den Umfang. `.github/rulesets/*.json` sind Import-Vorlagen für die Rulesets (nur Löschen und Force-Push von `main` sowie Löschen/Verschieben von `v*`-Tags sind verboten, Feature-Branches und neue Tags bleiben frei; Ausnahmefall: Ruleset kurz auf „Disabled“ stellen).
