[![Validate](https://github.com/ludgerbeckmann/ha_housekeeper/actions/workflows/validate.yml/badge.svg)](https://github.com/ludgerbeckmann/ha_housekeeper/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/custom-components/hacs)

Eine Custom Integration mit **13 Smart-Home-Funktionen** in einer Installation: Briefkasten, Türwächter,
Türklingel, Pool, Wecker, Stromkosten und mehr. Es gibt **einen Hub „Funktionen“**; jede **Instanz** (eine
Klingel, ein Pool, ein Wecker …) ist ein **Untereintrag** dieses Hubs mit eigenem Gerät und eigenen Einstellungen.
Alle Einstellungen sind Formulare in Home Assistant, es ist kein YAML nötig.

## Funktionen

Jede Funktion ist ein eigener Abschnitt weiter unten (Link in der ersten Spalte).

### Zugang und Post

| Funktion | Beschreibung |
| --- | --- |
| [Benachrichtigung Briefkasten](#benachrichtigung-briefkasten) | Meldet einen Posteinwurf, erkannt über einen Vibrationssensor oder zwei Türkontakte (Einwurf und Entnahme) |
| [Türwächter](#türwächter) | Schließt eine Tür zu festen Zeiten, bei Anwesenheit und nach dem Schließen automatisch auf/ab und warnt, wenn sie zu lange offen steht |
| [Türklingel](#türklingel) | Spielt beim Klingeln je nach Uhrzeit eine Ansage oder einen Klingelton auf gewählten Media Playern und sendet Push |

### Wecker und Fernbedienung

| Funktion | Beschreibung |
| --- | --- |
| [Wecker](#wecker) | Spielt zur Weckzeit eine Audiodatei auf Media Playern ab, mit kritischer Push-Meldung (Stoppen/Schlummern) |
| [IR-Fernbedienung](#ir-fernbedienung) | Lernt Infrarot-/Funkbefehle an Sendern (z. B. Broadlink RM4 mini) an, übernimmt vorhandene Befehle und stellt sie als Tasten und optional als Schalter bereit |

### Haus und Pool

| Funktion | Beschreibung |
| --- | --- |
| [Poolsteuerung](#poolsteuerung) | Schaltet die Poolpumpe nach Zeitplan und erkennt Trockenlauf über einen Leistungssensor |

### Energie und Kosten

| Funktion | Beschreibung |
| --- | --- |
| [Energiemonitor](#energiemonitor) | Teilt Netzbezug und PV-Eigenverbrauch zeitgleich anteilig auf zwei Wohneinheiten auf und rechnet die Verrechnung aus |
| [Stromkosten](#stromkosten) | Zählt Energie und Kosten eines vorhandenen Geräts (Steckdose mit Leistungsmessung oder Energiezähler) mit, mit festem Preis oder dynamischem Tarif |
| [Verbrauchsmonitor](#verbrauchsmonitor) | Meldet, wenn ein Durchfluss oder eine Leistung (z. B. Wasser, Strom) länger als eine eingestellte Zeit am Stück über einer Schwelle liegt |
| [LLM-Verbrauch](#llm-verbrauch) | Überwacht Kosten und Restguthaben eines LLM-API-Kontos (Anthropic, OpenAI) mit Verlauf und Warnungen bei niedrigem Guthaben oder hohem Verbrauch |

### Wartung

| Funktion | Beschreibung |
| --- | --- |
| [Home Assistant Updater](#home-assistant-updater) | Meldet oder installiert Updates (Home Assistant, Add-ons, ESPHome und ESPHome-Geräte) nach Wochentag und Uhrzeit oder sobald ein Update verfügbar wird |
| [Integrationsmonitor](#integrationsmonitor) | Überwacht alle Integrationen auf Fehler oder lauter nicht verfügbare Entitäten, meldet Störungen und lädt ausgewählte Integrationen neu oder deaktiviert/aktiviert sie |
| [Sensormonitor](#sensormonitor) | Meldet, wenn ein Sensor (z. B. ein Wasserzähler) zu lange keine Werte mehr gesendet hat, auf Wunsch auch Zählersprünge |

Dazu kommen die [Reparaturhinweise](#reparaturhinweise), die fehlende Entitäten und Geräte in den Einstellungen melden.

## Installation

**Schnellstart:**

1. Per HACS oder manuell installieren (siehe unten) und Home Assistant neu starten.
2. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Home Assistant Hausmeister* legt den Hub „Funktionen“ an.
3. Am Hub über die Schaltfläche **„… hinzufügen“** eine Instanz einer Funktion anlegen, danach über ihr Zahnrad
   (*Neu konfigurieren*) jederzeit ändern.

**HACS:** Menü (⋮) → *Benutzerdefinierte Repositories* → diese Repository-URL,
Kategorie *Integration* → „Home Assistant Hausmeister“ installieren → Home Assistant neu starten.

**Manuell:** `custom_components/ha_housekeeper` nach `<config>/custom_components/`
kopieren und neu starten.

Der **Hub „Funktionen“** wird ohne weitere Abfrage angelegt (es gibt nur einen). **Instanzen** fügst du
über die Schaltflächen am Hub hinzu: **„Briefkasten hinzufügen“, „Türwächter hinzufügen“,
„Klingel hinzufügen“, „Pool hinzufügen“, „Updater hinzufügen“,
„Wecker hinzufügen“, „Integrationsmonitor hinzufügen“, „LLM-Verbrauch hinzufügen“, „IR-Fernbedienung hinzufügen“, „Verbrauchsmonitor hinzufügen“, „Sensormonitor hinzufügen“, „Energiemonitor hinzufügen“, „Stromkosten hinzufügen“**. Jede Instanz hat ihr Zahnrad
(*Neu konfigurieren*) und ihr eigenes Gerät. Voraussetzung ist Home Assistant 2025.3 oder neuer.

**Namen:** Beim Anlegen gibst du nur den Namen der Instanz ein (leer und optional; leer = Funktionsname,
z. B. „Türwächter“). Die Feldbeschriftung zeigt den Präfix („Name (erscheint als „Türwächter: Name“)“); ein
vorangestellter Funktionsname wird automatisch entfernt („Türwächter Garagentür“ wird zu „Türwächter:
Garagentür“).
In der Liste erscheint die Instanz als **„Funktion: Name“** (z. B. „Wecker: Zimmer Hannah“; so stehen
gleiche Funktionen beieinander), das **Gerät** heißt nur „Name“. Im Menü hinter dem Zahnrad gibt es
den Punkt **Umbenennen**; der Präfix bleibt dabei automatisch erhalten, auch eine Umbenennung über
Home Assistant selbst wird beim nächsten Neuladen korrigiert.

**Update von einer älteren Version:** Bisher war jede Instanz (oder später jede Funktion) ein
eigener Eintrag. Diese Einträge werden nicht mehr geladen; es erscheint ein Reparaturhinweis. Lösche
den alten Eintrag, lege den Hub „Funktionen“ an und füge die Instanzen neu hinzu.

## Bedienung der Einstellungen

Das **Zahnrad** einer Instanz (*Neu konfigurieren*) öffnet ein **Menü**: Die Einträge (Einstellungen, hinzufügen,
bearbeiten, löschen …) sind direkt anklickbar, es gibt keinen OK-Button. Nach einem Dialog
geht es zurück ins Menü, das **X** oben links schließt es. Änderungen werden bei jedem Schritt
sofort gespeichert, das Schließen verliert also nichts.

Nach dem Speichern wird der Eintrag neu geladen. Läuft gerade etwas, das ein Neuladen nicht
überstünde, **wartet das Neuladen** bis zum Ende und wird dann einmal ausgeführt (mehrere
Änderungen ergeben nur ein Neuladen): ein klingelnder oder schlummernder **Wecker**, ein
laufender **Update-Lauf** (auch ein noch offener Bericht nach einem Neustart) und ein
**manueller Poolpumpen-Lauf**. Die Einstellungen gelten dann nach dem Ende
dieses Vorgangs.

## Einzelne Elemente ein- und ausschalten

Wecker, Updater-Zeitpläne, Türklingel-Profile und Türwächter-Regeln haben im Dialog ein Feld **Aktiv**. Ein ausgeschaltetes Element
wird ignoriert (Standard: an, bestehende Elemente bleiben aktiv) und in den Listen mit „aus“
markiert. Bei einem ausgeschalteten Updater-Zeitplan zählen auch seine Updates und
Benachrichtigungswege nicht für „Verfügbare Updates“ und „Jetzt prüfen“.

## Benachrichtigung Briefkasten

Bei einer Vibration (Sensor wechselt auf `on`) oder beim Öffnen der Einwurfklappe gilt der Briefkasten als
gefüllt. Es wird benachrichtigt, danach bleibt der Zustand „Post vorhanden“,
bis er zurückgesetzt wird. Löst der Sensor erneut aus, obwohl noch Post
vorhanden ist, gibt es einen erneuten Hinweis (eigener Text, gleiche Meldung
wird ersetzt) mit der Möglichkeit, den Briefkasten als geleert zu bestätigen.
„Letzter Posteinwurf“ wird dabei aktualisiert.

### Einstellungen

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld). „Allgemein“ und „Benachrichtigungen“ sind
aufgeklappt, „Empfindlichkeit“ (nur in den Einstellungen) ist eingeklappt.

**Allgemein**

- **Name** (leer = „Benachrichtigung Briefkasten“)
- **Sensorart – entweder oder, nie beides:**
  - **Vibrationssensor** (`binary_sensor`): löst beim Wechsel auf `on` den Einwurf aus; geleert wird per Button, Push-Aktion
    oder Auto-Reset.
  - **Oder zwei Türkontakte** (`binary_sensor`, `on` = offen): **Einwurf-Kontakt** (Klappe) meldet den Einwurf, **Entnahme-Kontakt**
    (Tür) setzt den Briefkasten sofort auf „geleert“ (ohne Sperrzeit, auch bei ausgeschalteter Benachrichtigung) und entfernt die
    Push- und die persistente Meldung, auch wenn keine Post vermerkt war. Beide Kontakte sind nötig.
    Button, Push-Aktion und Auto-Reset funktionieren weiter.
  - Beides zusammen oder keins wird beim Speichern abgelehnt.
- **Entprellzeit** (Standard 60 s; weitere Einwürfe bzw. Vibrationen in dieser Zeit werden ignoriert, nicht die Entnahme)
- **Auto-Reset** nach X Stunden (0 = aus)

**Empfindlichkeit** (optional, nur in den Einstellungen)

- **Entität der Empfindlichkeit**: die `number`- oder `select`-Entität des Sensors, z. B. bei Zigbee2MQTT
  `number.vibrationssensor_sensitivity`. Die Entität wird nur **hinterlegt**.
- **Empfindlichkeit** (der Wert): erscheint erst, wenn eine Entität gespeichert ist, denn sein Typ hängt von ihr ab (Zahlenfeld
  mit den Grenzen der Entität bzw. die Stufen der `select`-Entität). Entität wählen, speichern, die Seite erneut öffnen und den
  Wert einstellen. Der Wert bleibt erhalten, solange die Entität dieselbe ist, und wird bei anderer oder leerer Entität verworfen.
  Er wird **nie automatisch** gesendet, weil Batteriesensoren ihn meist nur übernehmen, wenn sie am Gerät aufgeweckt wurden:
  Sensor aufwecken, dann den Button **Empfindlichkeit senden** drücken. Schlägt das Senden fehl, wird die Fehlermeldung
  angezeigt. Leeren der Entität entfernt Wert und Button.

**Benachrichtigungen**

- **App-Push**: ein oder mehrere **Companion-App-Geräte** (die native Geräteauswahl von
  Home Assistant mit Name und Bereich). Intern wird daraus der Dienst
  `notify.mobile_app_<gerät>`. Optional mit
  der **Aktion „Briefkasten geleert“** direkt in der Meldung (iOS und
  Android): Tippen/Halten auf die Meldung zeigt den Knopf, der den
  Briefkasten zurücksetzt und die Meldung wieder entfernt.
- **Sprachausgabe**: TTS-Dienst + Lautsprecher (`media_player`)
- **Persistente Benachrichtigung** in Home Assistant
- **Nachrichtentext** und **Text bei erneutem Auslösen**

Alle Einstellungen lassen sich später über *Konfigurieren* ändern.

Die Grunddialoge der anderen Funktionen (Türwächter, Türklingel, Home Assistant Updater
und die Trockenlauf-Erkennung der Poolsteuerung) haben dieselbe Gliederung
in **Allgemein** und **Benachrichtigungen**. Die Push-Ziele wählst du überall über die native
Geräteauswahl der **Companion-App-Geräte**; gesendet wird über deren Dienst
`notify.mobile_app_…`, nur darüber funktionieren die Aktionen (Briefkasten geleert, Stoppen,
Schlummern) und kritische Meldungen. Notify-Entitäten (`notify.send_message`) unterstützen das
nicht. Bereits gespeicherte Ziele (frühere Dienstnamen) laufen unverändert weiter und werden
im Dialog dem passenden Gerät zugeordnet.

### Entitäten

- `switch` **Briefkasten-Benachrichtigung aktiv** (aus = Vibrationen werden ignoriert; „Briefkasten
  geleert“ funktioniert weiter)
- `binary_sensor` **Post vorhanden**
- `sensor` **Letzter Posteinwurf** und **Zuletzt geleert** (Zeitstempel)
- `button` **Briefkasten geleert**

Der Zustand bleibt über Neustarts erhalten.

## Türwächter

Pro Tür ein Eintrag: ein **Schloss** (`lock`) und optional ein **Türkontakt**
(`binary_sensor`, `on` = offen). Alle Einstellungen stehen auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein
Feld), in Abschnitten; nur „Tür“ ist aufgeklappt. Leere Felder und nicht gesetzte Haken sind „aus“.

### Tür

Name, Schloss, Türkontakt, **Personen für die Anwesenheit** (Personen oder Gerätetracker, z. B. die Eltern; Kinder
nicht eintragen) und der **Arbeitstag-Sensor** (Binärsensor, an = Arbeits- oder Schultag, z. B. „Werktag Ferien“).

### Aufschließen

- **Uhrzeit an Arbeitstagen** (Arbeitstag-Sensor an; ohne Sensor gilt sie jeden Tag) und **Uhrzeit an freien Tagen**
  (Sensor aus, braucht den Sensor).
- **Zu den Uhrzeiten nur aufschließen, wenn jemand zu Hause ist** (braucht die Personen).
- **Aufschließen, wenn jemand nach Hause kommt** (Wechsel von „alle weg“ zu „jemand da“; beim Start wird nichts nachgeholt).
- **Nur wenn an** (alle gewählten Entitäten müssen an sein) und **Nicht wenn an** (ist eine an, wird übersprungen; z. B. Urlaub).
  Erlaubt sind Binärsensor, Hilfsschalter, Kalender, Zeitplan, Person, Gerätetracker und Zone (Personen/Tracker zählen zu
  Hause als an). Bei unklarem Zustand wird **nicht aufgeschlossen**.

### Abschließen

- **Uhrzeit** (täglich).
- **Abschließen, wenn alle weg sind**, mit Wartezeit (Standard 3 Minuten; kommt in der Zeit jemand zurück, wird abgebrochen).
- **Erneut abschließen nach manuellem Aufschließen** (Minuten, 0 = aus, braucht „Abschließen, wenn alle weg sind“): Wird das
  Schloss aufgeschlossen, während alle weg sind (am Schloss, über Home Assistant oder durch eine andere Automatisierung, nicht durch
  eine Aufschließen-Regel dieses Türwächters), wird nach dieser Zeit wieder abgeschlossen. Kommt vorher jemand zurück oder wird das
  Schloss wieder zugemacht, entfällt es. Es gelten die Türkontakt-Prüfung und „Nur wenn an“/„Nicht wenn an“ des Abschließens; die
  Pause nach manueller Bedienung stoppt es nicht, nur der Schalter **Automatik**. Im Protokoll steht der Grund `relock`.
- **Abschließen, wenn die Tür X Sekunden geschlossen ist** (0 = aus, braucht den Türkontakt).
- **Nur wenn an** / **Nicht wenn an** wie beim Aufschließen; bei unklarem Zustand wird **trotzdem abgeschlossen**.

Übersprungene Aktionen senden keine Meldung, stehen aber mit Grund in „Letzte Aktion“ (Ergebnis `skipped`). Ist ein Standort
unklar, wird bei Anwesenheit nichts geschaltet. **Empfehlung (Batterie schont):** morgens und abends je eine Uhrzeit, dazu
„Abschließen, wenn alle weg sind“; die Tür-geschlossen-Sekunden nur, wenn sie wirklich gebraucht werden.

### Ältere Einträge

Bestehende Einträge laufen unverändert weiter: ihre bisherigen einzelnen Regeln bleiben aktiv, auch neben den neuen
Feldern. Auf der Seite erscheint dann ein eingeklappter Abschnitt „Ältere Regeln“ mit dem Schalter „Alte Regeln löschen“
(nur, wenn es welche gibt).

### Türkontakt-Prüfungen

- **Abschließen nur bei geschlossener Tür:** Ist der Kontakt `on` (offen)
  oder nicht verfügbar, wird nicht abgeschlossen und benachrichtigt. Wählbar:
  *Nur melden* oder *Nach dem Schließen abschließen* (bis zum eingestellten
  Zeitlimit).
- **Tür zu lange offen:** Nach X Minuten Warnung, optional wiederholt.
  Setze den Wert auf 0, wenn du keinen Türkontakt hast.
- **Schloss prüfen:** Steht das Schloss nach der Aktion nicht im Zielzustand
  (z. B. klemmt), gibt es nach X Sekunden eine Meldung.

### Batterie (z. B. Nuki)

Eigener, eingeklappter Abschnitt **Batterie**; ohne Batteriesensor ist alles aus.

- **Batteriesensor** (`sensor`, in %), z. B. `sensor.<schloss>_battery`, und optional ein **Ladesensor** (`binary_sensor`, an =
  Ladekabel angeschlossen), z. B. `binary_sensor.<schloss>_battery_charging`.
- **Warnschwelle** (Standard 20 %, 0 = aus): Bei oder unter der Schwelle gibt es **eine** Meldung „Batterie schwach“, nicht während des
  Ladens. Die Warnung endet (Meldung wird entfernt), wenn der Stand 5 Prozentpunkte darüber liegt oder das Laden beginnt.
- **Melden, wenn die Batterie voll ist** (aus) und **Voll ab** (Standard 100 %): erinnert daran, das Ladekabel zu entfernen bzw. das
  Schloss wieder anzubringen. Mit Ladesensor kommt die Meldung nur beim Laden, **einmal je Ladevorgang** (neu scharf, wenn das Laden
  endet). Ohne Ladesensor kommt sie, wenn der Stand die Schwelle von unten erreicht; ein schon voller Akku beim Einrichten wird nicht gemeldet.
- Ein unklarer Sensor (nicht verfügbar, z. B. bei abgebautem Schloss) ändert nichts. Der Zustand bleibt über Neustarts erhalten.

### Manuelle Bedienung

Auswahl *Bei manueller Bedienung des Schlosses*:
**Automatik weiterlaufen lassen** oder **Automatik pausieren** (für X Minuten).
Als manuell gilt jede Änderung des Schlosszustands, die nicht vom Türwächter
selbst ausging (Schlüssel, Taster, App, andere Automationen).

### Benachrichtigung

App-Push, Sprachausgabe und persistente Meldung wie beim Briefkasten
(ohne die Aktion „geleert“). Die Meldungstexte sind deutsch bzw. englisch
je nach Systemsprache.

### Entitäten

- `binary_sensor` **Tür zu lange offen**
- `binary_sensor` **Batterie schwach** (nur mit Batteriesensor)
- `switch` **Automatik** (aus = alle Regeln pausieren; Attribut `paused_until`)
- `sensor` **Letzte Aktion** (Zeitstempel; Attribute `action`, `reason`, `result`)
- `sensor` **Protokoll** (Anzahl der Einträge; Attribut `entries` mit den letzten 30, neueste zuerst)
- `sensor` **Schaltvorgänge** (Wechsel „aufgeschlossen“/„abgeschlossen“ heute, beginnt um Mitternacht bei 0; Attribute
  `guard` = vom Türwächter ausgelöst, `external` = alles andere, `yesterday`, `last_7_days`, `days` = Summe je Tag der
  letzten 60 Tage)

Der Zähler zählt jeden Wechsel, den Home Assistant sieht, auch das Drehen von Hand (das kostet keinen Motorstrom, Home
Assistant kann es aber nicht unterscheiden). Er beginnt mit dem Update bei 0 und rechnet nichts nach. Für eine eigene
Warnung bei vielen Vorgängen reicht eine Automatisierung auf diesen Sensor.

#### Auslöser bei Nuki-Schlössern (MQTT)

Trägst du im Abschnitt *Tür* das **Nuki-Ereignisthema** ein (`nuki/<ID>/lockActionEvent`, die ID steht in den Themen deines
Schlosses), zählt der Sensor die Meldungen des Schlosses selbst und teilt sie auf: `turned` (von Hand gedreht), `button`
(Knopf am Schloss), `keypad`, `app` (App oder Auto Unlock), `home_assistant`, `timer` (Zeitsteuerung/Auto Lock), `other` und
`guard`; `motor` ist alles außer dem Drehen von Hand. Gezählt wird dann auch ein Abschließen, das das Schloss an einer schon
verschlossenen Tür ausführt (z. B. im Nachtmodus). Im Protokoll steht zum Eintrag der Auslöser (`trigger`) und die rohe
Nachricht (`event`), die letzten 50 Meldungen stehen in der Diagnose.

Die Zurück-Taste des Keypads erkennt der Türwächter erst, nachdem einmal ein Code oder Fingerabdruck benutzt wurde (davor
zählt sie als `app`). Die Zuordnung für Drehen, Knopf und Keypad ist an einem Smart Lock Pro nachgemessen; Home Assistant,
Zeitsteuerung und Auto Lock stammen aus Beschreibungen der Nuki-MQTT-API und sind noch nicht geprüft. Ohne MQTT oder ohne
Thema bleibt alles beim Zählen der Zustandswechsel.

Der Zustand (Automatik an/aus, Pause, letzte Aktion, Protokoll) bleibt über Neustarts erhalten.

### Protokoll

Jeder Schlosswechsel und jede Entscheidung des Türwächters wird festgehalten (die letzten 200 Einträge, im
Speicher der Funktion und in der Diagnose; der Sensor zeigt die letzten 30) und zusätzlich im **Logbuch** von
Home Assistant beim Schloss eingetragen. Ein Eintrag enthält:

- `time`, `action` (`lock`/`unlock`)
- `source`: `rule` (Regel des Türwächters), `device` (am Schloss bedient: Tastenfeld, Nuki-App, Fob, Hand),
  `user` (über Home Assistant, mit `user_id`) oder `ha` (andere Automatisierung oder Skript)
- `reason` (Regel/Auslöser, z. B. `presence:all_away`, oder `manual`)
- `result`: `ok`, `already` (Schloss war schon so), `skipped`, `blocked`, `error`, `failed`, `manual`, `manual_pause`
- `contact` (Zustand des Türkontakts) und `presence` (`home`, `away`, `unknown`) zum Zeitpunkt

Wer ein Schloss am Gerät bedient hat, kennt Home Assistant nicht; das zeigt nur das Aktivitätsprotokoll des
Schlossherstellers (z. B. der Nuki-App).

## Türklingel

Pro Klingel ein Eintrag. Als **Auslöser** dient ein `binary_sensor` (löst beim
Wechsel auf `on` aus) oder eine `event`-Entität (löst bei jedem Ereignis aus).
Eine **Sperrzeit** (Standard 10 s) ignoriert weiteres Klingeln.

### Zeitfenster-Profile (Ton und Push)

Die Einstellungen stehen auf **einer Seite** (der Name ist ein Feld). „Allgemein“ (Name, Auslöser, Sperrzeit) ist aufgeklappt,
darunter folgen **drei Profilplätze** (*Profil 1* bis *Profil 3*, eingeklappt). Ein Platz gilt nur, wenn er **aktiv** ist; ein
ausgeschalteter Platz wird nicht geprüft und nicht verwendet. Jeder Platz hat dieselben Felder:

**Zeitfenster**

- Name, aktiv, **Von/Bis** und Wochentage. Liegt *Bis* vor *Von*, gilt das Fenster
  über Mitternacht (z. B. 22:00 bis 06:00) und gehört zum Wochentag, an dem es
  beginnt. *Von = Bis* bedeutet ganztägig.

**Ton** (optional)

- ein oder mehrere **Media Player**; ohne Player gibt das Profil keinen Ton aus
- die Ausgabe: **Ansage (TTS)** mit TTS-Dienst und eigenem Text, oder **Klingelton**
  aus der Medienbibliothek
- optional eine Lautstärke (0 = unverändert)
- **Klingelton als Ansage:** Meldet ein Player den Ansage-Modus (z. B. Sonos), wird der Klingelton als Ansage über der laufenden
  Wiedergabe gespielt: die Musik wird kurz abgesenkt und danach fortgesetzt, statt beendet zu werden. Die eingestellte Lautstärke
  gilt dann nur für die Ansage, die Lautstärke des Lautsprechers bleibt unverändert. Jeder dieser Lautsprecher bekommt seinen
  eigenen Aufruf, alle gleichzeitig. Andere Player verhalten sich wie bisher (Lautstärke setzen, Ton abspielen). Bei Sonos muss
  Home Assistant die Lautsprecher im Netzwerk direkt erreichen; vollständig gleichzeitig wird es nur mit einer Lautsprecher-Gruppe.
  Der Ansagetext (TTS) läuft wie bisher über `tts.speak`.

**Benachrichtigung** (optional)

- **App-Push** an ein oder mehrere Companion-App-Geräte, Push-Text und **„Push nach X
  Stunden löschen“** (0 = nie). Gelöscht wird per `clear_notification` über denselben
  Tag, ein erneutes Klingeln ersetzt die Meldung und startet die Löschfrist neu.
  Der Push geht an alle Geräte **gleichzeitig** und wird möglichst sofort zugestellt (hohe Priorität,
  nicht zwischengespeichert, auf iOS „zeitkritisch“, also auch bei aktivem Fokus).

Bestehende Profile werden der Reihe nach in die Plätze übernommen. Profile ab dem vierten laufen unverändert weiter und werden
nur über den Schalter im Abschnitt „Ältere Profile“ (sichtbar, wenn es welche gibt) gelöscht. Ein Platz, der ausgeschaltet ist
und nichts enthält, wird nicht gespeichert; eine Lücke vor einem benutzten Platz bleibt als ausgeschaltetes Profil erhalten.

Ein Profil braucht mindestens Ton **oder** Push; ein Profil nur mit Push (z. B. nachts
„nur aufs Handy, kein Ton“) ist möglich. Beim Klingeln werden **alle** Profile
ausgeführt, deren Zeitfenster gerade passt – gleichberechtigt. Ein Player oder ein
Push-Ziel, das in mehreren passenden Profilen steht, wird nur einmal bedient, und zwar
vom ersten. Liegt kein Profil im Zeitfenster, bleibt es stumm.

Der Push steht **nur noch in den Profilen**. Ältere Einträge mit Push im Eintrag werden
beim Start automatisch übernommen: als ganztägiges Profil „Benachrichtigung“ ohne Ton
(gleiches Verhalten wie vorher).

### Entitäten

- `switch` **Klingel aktiv** (aus = komplett stumm, Audio und Push)
- `sensor` **Letztes Klingeln** (Zeitstempel)
- `button` **Test-Klingeln** (spielt aus und sendet, was jetzt im Zeitfenster passt;
  umgeht Schalter und Sperrzeit)

## Wecker

Spielt zur Weckzeit eine **Audiodatei** auf einem oder mehreren **Media Playern** ab und
sendet eine **kritische Push-Meldung** mit den Aktionen **Stoppen** und **Schlummern**. Ein
Eintrag enthält **mehrere Wecker**; die Push-Ziele gelten für den ganzen Eintrag.

### Wecker

Unter *Konfigurieren* pflegst du die Wecker (hinzufügen, bearbeiten, löschen). Ein Wecker hat:

- **Name**, Schalter *Wecker aktiv*, **Uhrzeit** und **Wochentage**
- einen oder mehrere **Media Player**
- die **Audiodatei** aus der Medienauswahl von Home Assistant (lokale Medien, Medienbrowser, Streams)
- die **Lautstärke** in Prozent (Standard 30)
- die **Schlummerzeit** (Standard 9 Minuten)
- **Automatisch stoppen nach** X Minuten (Standard 30, 0 = nie), jeweils pro Klingeln
- optional **Werktags-/Feiertagsbedingungen** mit Binärsensoren (siehe unten)

### Ablauf

1. Zur Weckzeit wird die **ursprüngliche Lautstärke** jedes Players gemerkt, die
   eingestellte Lautstärke gesetzt und die Datei abgespielt.
2. Die Push-Meldung kommt gleichzeitig. **Stoppen** beendet die Wiedergabe und entfernt die
   Meldung. **Schlummern** stoppt den Ton und startet ihn nach der Schlummerzeit erneut
   (mit neuer Meldung); das geht beliebig oft.
3. Bei jedem Ende des Tons (Stoppen, Schlummern, automatisches Stoppen, Wecker
   ausschalten) wird die **ursprüngliche Lautstärke** der Player **wiederhergestellt**. Das
   passiert auch nach einem Neustart von Home Assistant mitten im Wecken. Meldet ein Player
   keine Lautstärke, wird sie nicht zurückgesetzt.
4. Löst ein Wecker aus, während ein anderer klingelt, wird der laufende beendet.

### Werktags- und Feiertagssensoren

Zur Zeitplanung jedes Weckers (im Wecker-Dialog direkt bei Uhrzeit und Wochentagen) gehören zwei
optionale Bedingungen mit beliebigen **Binärsensoren**, z. B. dem Sensor der Werktags-Integration
von Home Assistant:

- **Nur klingeln, wenn an:** mindestens **einer** der gewählten Sensoren muss an sein (ODER),
  z. B. ein Werktagssensor.
- **Nicht klingeln, wenn an:** sobald **einer** der gewählten Sensoren an ist (ODER), klingelt der
  Wecker nicht, z. B. ein Feiertagssensor oder ein Sensor „arbeitsfrei“.

Beide Felder sind UND-verknüpft und gelten zusätzlich zu den Wochentagen. Die Bedingungen
werden **zur Weckzeit** geprüft. Ein **nicht verfügbarer oder unbekannter** Sensor zählt bei
„Nur klingeln, wenn an“ als erfüllt und blockiert bei „Nicht klingeln, wenn an“ nie; der Wecker
klingelt dann eher einmal zu viel als gar nicht. Ein übersprungener Wecker steht mit Grund und
Sensoren im Attribut `skipped` des Sensors **Letzter Wecker**. Der Sensor **Nächster Wecker** kennt
die Bedingungen nicht (er kann künftige Werktage nicht vorhersagen) und zeigt den nächsten Termin
nach Wochentag und Uhrzeit.

### Kritische Meldung

Standardmäßig wird die Push-Meldung als **kritische Meldung** gesendet:

- **iOS:** `interruption-level: critical` mit kritischem Ton, durchbricht „Nicht stören“ und
  die Stummschaltung.
- **Android:** Alarm-Kanal (`alarm_stream`) mit hoher Priorität.

In der Companion-App müssen **kritische Hinweise erlaubt** sein. Die Option *Als kritische
Meldung senden* lässt sich in den Einstellungen abschalten (dann normale Meldung mit den
beiden Aktionen).

### Entitäten

- `switch` **Wecker aktiv** (aus = alle Wecker pausiert; ein klingelnder Wecker wird gestoppt)
- `binary_sensor` **Wecker klingelt** (beim Schlummern aus, Attribute `snoozed`, `snooze_until`)
- `sensor` **Nächster Wecker** und **Letzter Wecker** (Zeitstempel, Attribut `alarm`; beim
  letzten Wecker außerdem `skipped` mit dem zuletzt übersprungenen Wecker)
- `button` **Wecker stoppen** und **Schlummern**

## IR-Fernbedienung

Sendet Infrarot- (oder Funk-)Befehle über einen oder mehrere **Sender** (`remote`-Entitäten, z. B. Broadlink
RM4 mini) und ersetzt damit Lern- und Sende-Skripte. Die Codes bleiben im Speicher des Senders (bei Broadlink
unter dem **Gerätenamen**, z. B. `candle`); die Funktion lernt sie an, übernimmt vorhandene und sendet sie.

### Einrichtung

Beim Anlegen: Name, **Sender** (mehrere möglich, gesendet wird an alle gleichzeitig), **Gerätename beim
Sender** (bei vorhandenen Skripten der Wert von `device`, lässt sich später nicht ändern), Wiederholungen und
Pause sowie die Benachrichtigung bei Sendefehlern.

### Einstellungen und Menü

Das Zahnrad öffnet ein kleines Menü mit drei Punkten: **Einstellungen** (eine Seite für fast alles), **Befehl anlernen** und
**Vorhandene Befehle übernehmen**. Die beiden letzten brauchen ein Gerät (Fortschrittsfenster) und können deshalb keine
Formularfelder sein.

**Seite „Einstellungen“** (nur *Allgemein* ist aufgeklappt)

- **Allgemein:** Name, Sender, Wiederholungen und Pause.
- **Befehle:** Befehle aktivieren/deaktivieren und löschen (auf Wunsch auch der Code beim Sender); ein vom Schalter genutzter
  Befehl lässt sich nicht löschen. Umbenennen gibt es nicht: Befehl neu anlernen. Ein Test-Dialog entfällt, jeder aktive Befehl hat
  eine Taste.
- **Schalter (An/Aus):** Optional zwei Befehle (z. B. Power On und Power Off) als Schalter, praktisch für Sprachassistenten
  (Alexa, Google, Siri, Assist). Der Zustand ist nur **angenommen**, die Geräte melden nichts zurück.
- **Sender 1 … Sender 4:** Je Sender ein eigener Abschnitt (die Beschreibung oben zeigt, welcher Sender dahinter steckt):
  - **Befehle dieses Senders** ankreuzen oder mit dem Haken **Alle Befehle zuordnen** die komplette Liste nehmen. Nicht
    angekreuzte Befehle werden dem Sender entzogen. Der Code wird vom Sender gelesen, an dem der Befehl angelernt wurde (nur
    Broadlink), und als `b64:`-Code an den neuen Sender gesendet; erneutes Anlernen ist nicht nötig. Ist der Code nicht lesbar,
    bleibt die Seite offen und nennt den Befehl: dann dort anlernen. So bildet die Befehlsliste eine Bibliothek, aus der du jedem
    Sender (z. B. beim Umzug der Kerzen in einen anderen Raum) beliebige Befehle zuweist.
  - **Automatik nach Licht und Sonnenuntergang:** Wähle die **Lichter im Raum** (`light`/`switch`). Geht nach Sonnenuntergang
    (plus einstellbarem **Versatz**, auch negativ) ein Licht an, sendet die Funktion **Power On** nur an diesen Sender; ist beim
    Sonnenuntergang schon ein Licht an, wird dann eingeschaltet. Sind **alle** Lichter für die **Wartezeit** (Standard 2 Minuten)
    aus, kommt **Power Off**. Optional **Spätestens ausschalten um** (täglich, auch wenn noch ein Licht an ist). Ohne Lichter ist
    die Automatik aus. Voraussetzung sind die Befehle „An“ und „Aus“ des Schalters. Je Sender gibt es einen Schalter
    **Automatik** zum Pausieren. Sonnenstand und Zeiten stammen aus dem Standort von Home Assistant; unklare Lichtzustände (nicht
    verfügbar) ändern nichts, bei Neustart wird nicht neu geschaltet. Von Hand geschaltete Kerzen überschreibt die Automatik
    erst beim nächsten Auslöser.
  - Es werden bis zu **vier Sender** pro Instanz unterstützt. Die Abschnitte eines neu hinzugefügten Senders erscheinen nach dem
    Speichern, beim erneuten Öffnen der Seite.
- **Benachrichtigungen:** Meldung bei Sendefehlern.

**Menü**

- **Befehl anlernen:** Einen vorhandenen Befehl wählen (neu anlernen, z. B. an einem weiteren Sender; ein eingetippter Name eines
  vorhandenen Befehls zählt ebenso) oder einen **neuen Namen** eintippen (z. B. „Timer 2h“, „Light +“; daraus wird `timer_2h`,
  `light_plus`), dazu die Art (Infrarot/Funk, nur bei neuen Befehlen) und die Sender. Je Sender erscheint ein Fortschrittsdialog:
  Taste der Original-Fernbedienung auf den Sender richten und drücken (Zeitlimit etwa 30 Sekunden). Schlägt es an einem Sender
  fehl, bleiben die erfolgreichen gespeichert und die Ursache wird angezeigt.
- **Vorhandene Befehle übernehmen:** Liest bei Broadlink-Sendern die dort schon gespeicherten Befehle des Geräts und bietet sie
  zum Ankreuzen an; weitere Namen kannst du eintippen (dann gilt der Befehl an allen Sendern als angelernt). Danach können die
  alten Lern- und Sende-Skripte gelöscht werden. Die Funktion liest dafür eine interne Datei der Broadlink-Integration; bei
  anderen Sendern oder geändertem Format entfällt die Liste, die Handeingabe bleibt.

### Entitäten und Aktion

- `button` je aktivem Befehl (Name = Befehlsname), gesendet an alle zugeordneten Sender. Bei **mehreren Sendern** zusätzlich je
  zugeordnetem Sender eine Taste „Befehl – Sender“, die nur an diesen Sender sendet (so bleiben die Räume getrennt).
- `switch` **Schalter** (nur mit gesetzten An-/Aus-Befehlen; bei mehreren Sendern zusätzlich ein Schalter je Sender mit eigenem angenommenem Zustand), je Sender mit Automatik ein `switch` **Automatik**, `sensor` **Zuletzt gesendet** (Attribute: Befehl, Ergebnis
  `ok`/`partial`/`failed`, Fehler je Sender).
- Aktion `ha_housekeeper.send_ir_command` mit einer Befehlstaste als Ziel und optional abweichenden Wiederholungen.
- Ein ausgeschalteter oder nicht verfügbarer Sender zählt als Fehler und wird gemeldet (die Meldung verschwindet,
  sobald wieder alles gesendet wird). Gelöschte `remote`-Entitäten erzeugen einen Reparaturhinweis.

## Poolsteuerung

Übernommen aus der Integration
[ha_pool_manager](https://github.com/ludgerbeckmann/ha_pool_manager). Pro Pumpe
ein Eintrag (Name und Pumpen-Schalter, `switch` oder `input_boolean`).

### Zeitfenster

Unter *Konfigurieren* pflegst du bis zu 8 **Zeitfenster** (Menü: Pumpe ändern,
Zeitfenster hinzufügen/bearbeiten/löschen, Trockenlauferkennung, Fertig). Ein
Fenster hat Beginn, Ende und Wochentage. Liegt das Ende vor dem Beginn, läuft es
über Mitternacht (die Wochentage beziehen sich dann auf den Tag des Beginns).

- Die Pumpe wird zu **Fensterbeginn eingeschaltet** und zu **Fensterende
  ausgeschaltet**; geprüft wird jede Minute.
- Geschaltet wird **nur bei einem Wechsel**: Schaltest du die Pumpe von Hand
  während eines Fensters aus (oder außerhalb an), bleibt das bis zum nächsten
  Fensterwechsel bestehen.
- Ohne Zeitfenster schaltet der Zeitplan die Pumpe nie.
- Nach einem **Neustart** bzw. beim Aktivieren der Automatik wird die Pumpe
  einmalig an den Soll-Zustand angeglichen.
- Ist die Pumpe `unavailable`/`unknown`, wird der Schaltvorgang **vorgemerkt**
  und nachgeholt, sobald sie wieder erreichbar ist.

### Trockenlauf-Erkennung

Unter *Trockenlauferkennung* hinterlegst du einen **Leistungssensor** (`sensor`,
Geräteklasse Leistung, W oder kW). Ohne Sensor ist die Funktion aus, die
zugehörigen Entitäten werden dann nicht angelegt bzw. entfernt.

| Einstellung | Beispiel |
|---|---|
| Untere Grenze | 75 W |
| Obere Grenze | 100 W |
| Dauer | 5 min |
| Bei Trockenlauf Pumpe ausschalten und Zeitplan pausieren (Standard: aus) | – |

Ein Trockenlauf wird erkannt, wenn die Pumpe **an** ist und die Leistung
**durchgehend** (Grenzen inklusive) für die Dauer im Bereich liegt. Verlässt die
Leistung den Bereich, geht die Pumpe aus oder ist der Sensor
`unavailable`/`unknown`, beginnt die Zeitmessung neu, ein Sensorausfall löst
also keinen Alarm aus.

Bei Erkennung geht der Binärsensor **Trockenlauf erkannt** auf `on` (gehalten,
bis über den Button **Trockenlauf quittieren** quittiert oder die Pumpe neu
gestartet wird) und es wird benachrichtigt. Mit der automatischen Abschaltung wird
zusätzlich die Pumpe ausgeschaltet und der Zeitplan pausiert; der Button
aktiviert ihn wieder. Nach einem Neustart bleibt *Zeitplan aktiv* aus, bis du es
wieder einschaltest.

**Benachrichtigung bei Trockenlauf:** persistente Meldung in Home Assistant
(Standard), optional zusätzlich App-Push und Sprachausgabe, einstellbar im
Schritt *Trockenlauferkennung*. Beim Quittieren werden die Meldungen wieder
entfernt.

### Poolheizung

Optional lässt sich eine **Heizung** (Schalter) nach der Temperatur steuern (Menü *Poolheizung*):

- **Heizung (Schalter)** und **Temperatursensor** (`sensor` oder `input_number`)
- **Einschalten ab** (°C): Erreicht oder überschreitet die Temperatur diese Schwelle, wird die
  Heizung eingeschaltet.
- **Ausschalten bei** (°C): Erreicht oder unterschreitet sie diese Schwelle, wird die Heizung
  ausgeschaltet. Sie muss **unter** der Einschaltschwelle liegen; dazwischen bleibt die Heizung,
  wie sie ist (Hysterese gegen ständiges Schalten).

Geschaltet wird nur beim **Wechsel** des Soll-Zustands; ein manueller Eingriff bleibt bis zum
nächsten Überschreiten einer Schwelle bestehen. Ist die Heizung nicht erreichbar, wird es nachgeholt;
bei ungültiger Temperatur (nicht verfügbar, keine Zahl) geschieht nichts. Die Heizung ist
unabhängig von Pumpe und Zeitplan. Wird das Feld Heizung geleert, ist die Funktion aus.

### Entitäten

| Entität | Beschreibung |
|---|---|
| `switch` **Heizung automatisch**, `binary_sensor` **Heizung soll laufen** | nur mit Heizung; die Automatik lässt sich ein-/ausschalten (aus = die Heizung wird nie geschaltet), der Sensor zeigt den Soll-Zustand samt Temperatur und Schwellen |
| `switch` **Zeitplan aktiv** | Automatik an/aus, bleibt nach einem Neustart erhalten. Beim Ausschalten wird die Pumpe nicht angefasst. |
| `binary_sensor` **Pumpe soll laufen** | `on`, solange die Pumpe laut Zeitplan (oder manuellem Lauf) laufen soll |
| `sensor` **Nächster Start** | Zeitstempel des nächsten Fensterbeginns |
| `sensor` **Laufzeit heute** | bisherige Laufzeit heute in Minuten (bleibt über Neustarts erhalten) |
| `binary_sensor` **Trockenlauf erkannt**, `button` **Trockenlauf quittieren** | nur mit Leistungssensor |

### Aktion `ha_housekeeper.run_pump`

Lässt die Pumpe unabhängig vom Zeitplan für eine bestimmte Zeit laufen (auch bei
ausgeschaltetem Zeitplan). Danach gilt wieder der Zeitplan.

```yaml
action: ha_housekeeper.run_pump
data:
  duration: 30        # Minuten (1–1440)
  # entry_id: ...     # optional; ohne Angabe sind alle Poolpumpen betroffen
```

### Umstieg von ha_pool_manager

Die Einträge der alten Integration werden nicht automatisch übernommen. Lege
die Poolpumpe hier neu an (Pumpe, Zeitfenster, Trockenlauf-Einstellungen), passe
Automationen und Dashboards an die neuen Entity-IDs und die Aktion
`ha_housekeeper.run_pump` an und entferne danach die alte Integration.

## Energiemonitor

Teilt **Netzbezug** und **PV-Eigenverbrauch** eines Hauses mit einem gemeinsamen Zweirichtungszähler und zwei
Wohneinheiten (jede mit eigenem Zwischenzähler) **zeitgleich anteilig** auf (Summenzähler-Prinzip) und rechnet die
Verrechnung aus. Einheit A zahlt die Energiekosten zentral, Einheit B betreibt die PV-Anlage und erstattet ihren
Anteil. Es ist eine **Rechenhilfe, keine Steuer- oder Rechtsberatung** (Umsatzsteuer, Eigenverbraucher beim Netzbetreiber
und Eigenverbrauchsvergütung klärst du selbst). Gezählt wird ab dem Einrichten, die Zeit davor wird nicht nachgerechnet.

### Konfigurationsseite

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld); nur „Zähler“ ist aufgeklappt:

- **Zähler:** Netzbezug, Einspeisung, PV-Erzeugung, Zwischenzähler Einheit A und B, jeweils ein Energiesensor in **kWh**, der
  immer weiter hochzählt. Die Zwischenzähler müssen den Verbrauch **inklusive PV-Strom** messen (der Wechselrichter speist
  vor ihnen ein).
- **Einheiten:** Namen der beiden Einheiten (Standard „Altbau“ und „Neubau“), Personenzahl und Wohnfläche (m²) je Einheit
  (Schlüssel für Wasser und Gas).
- **Preise:** Strompreis (ct/kWh, Gesamtpreis), **Preis je PV-kWh** von Einheit A (Dropdown mit Vorschlägen 0, 8,17, 16,26 und
  24,43 ct, auch eigener Wert, Komma erlaubt), Grundpreis (€/Monat) und der Anteil von Einheit B daran (Standard 50 %).
- **Wasser** und **Gas** (jeweils optional, eingeklappt): ein gemeinsamer Zähler in **m³** (steigender Sensor), Preis je m³
  und Grundpreis (€/Monat). Wasser wird **nach Personen** verteilt (Duschen, Waschen, Kochen), Gas wahlweise **nach
  Wohnfläche (Standard, das Heizen überwiegt)** oder nach Personen; der Grundpreis folgt demselben Schlüssel. Einheit A zahlt
  die Rechnungen, Einheit B erstattet ihren Anteil. Beim Gas den Preis je **m³** eintragen (nicht je kWh).
- **Allgemeinstrom** (optional, eingeklappt): Gastherme, Außenbeleuchtung, Router u. ä. laufen über den Zwischenzähler von Einheit A.
  Dieser Teil wird nach einem Schlüssel Einheit B zugerechnet, **bevor** Netzbezug und PV aufgeteilt werden. Entweder ein
  **Zähler Allgemeinstrom** (kWh, steigend, muss zum Verbrauch von A gehören, z. B. eine Messsteckdose) oder ersatzweise eine
  **feste Leistung** in W (je verstrichener Zeit gerechnet, höchstens der Verbrauch von A); mit Zähler wird die Leistung
  ignoriert. **Verteilung nach** Wohnfläche (Standard, passt zur Gastherme), Personen oder je zur Hälfte. Leer und 0 = keine Korrektur.

### Rechenweg

Alle paar Minuten wird der Zeitraum seit dem letzten Stand betrachtet: Eigenverbrauch `S = P − E` (Erzeugung minus
Einspeisung, nicht negativ), Anteil der Einheit `C_i / (C_A + C_B)` aus den Zwischenzählern. Netzbezug `I` und `S` werden nach
diesem Anteil auf die Einheiten verteilt. Ein konfigurierter Allgemeinstrom wird vorher von A nach B verschoben (`C_A − g·s_B`,
`C_B + g·s_B`), ohne Angabe wird er wie der übrige Verbrauch von A mitverteilt. Hat keine Einheit etwas verbraucht, wird
weiter gesammelt; ist ein Zähler nicht verfügbar, wächst der Zeitraum weiter; fällt ein Zähler zurück (Zählertausch), wird der
Zeitraum übersprungen. Die Monate der letzten drei Jahre werden gespeichert.

**Zählersprünge bei Wasser und Gas:** Steigt der Stand auf einmal um mehr als **20 m³** (liegt der letzte neue Stand länger
zurück: 10 m³ je Stunde, falls das mehr ist), gilt das nicht als Verbrauch, zum Beispiel nach einem korrigierten Zählerstand.
Der neue Stand wird übernommen und ab dort weitergezählt; ein Reparaturhinweis nennt die nicht gezählte Menge.

### Aktion `ha_housekeeper.correct_consumption`

Setzt den Gas- oder Wasserverbrauch eines Monats auf den richtigen Wert. Jahr, Kosten und Verrechnung passen sich an, der
gespeicherte Zählerstand bleibt unverändert. Ohne `month` gilt der laufende Monat, `entry_id` ist nur bei mehreren
Energiemonitoren nötig.

```yaml
action: ha_housekeeper.correct_consumption
data:
  kind: gas          # oder water
  value: 243.35      # Verbrauch des ganzen Monats in m³
  month: "2026-12"
```

**Verrechnung:** Einheit B schuldet A = Netzstrom von B + Grundpreis-Anteil von B + Wasser- und Gasanteil von B − PV-kWh von A × Preis je PV-kWh
(negativ: A schuldet B). Die Eigenverbrauchsvergütung bleibt beim Anlagenbetreiber und fließt nur über den Preis je PV-kWh
ein (16,26 ct = Einspeisevergütung 24,43 ct abzüglich der durchschnittlichen Eigenverbrauchsvergütung 8,17 ct).

### Entitäten

- je Einheit zwei `sensor` **Netzbezug** und **PV-Anteil** (kWh seit dem Einrichten, steigend, für die Energie-Statistik geeignet)
- `sensor` **Verbrauchsanteil** von Einheit A im Monat (%)
- `sensor` **Verrechnung Monat** und **Verrechnung Jahr** (Währung der Instanz, Attribute: Richtung, kWh je Einheit, Netzkosten,
  PV-Gutschrift, Grundpreis, Wasser- und Gasanteil, Allgemeinstrom, Monate)
- mit Wasser-/Gaszähler: je `sensor` **Verbrauch** (m³) und **Anteil Einheit B** (Währung) für Monat und Jahr

## Stromkosten

Zählt **Energie und Kosten eines vorhandenen Geräts** mit, zum Beispiel einer Zigbee-Steckdose mit Leistungsmessung. Pro Gerät
eine Instanz. Das Gerät braucht entweder einen eigenen Leistungs- oder Energiesensor, oder (wie bei PowerCalc „fest“) eine Entität mit einer festen Leistung.
Gezählt wird ab dem Einrichten.

### Einstellungen

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld):

- **Gerät:** ein Sensor in **W/kW** (Leistung) oder in **Wh/kWh/MWh** (Energiezähler); die Art wird an der Einheit erkannt, eine andere
  Einheit wird beim Speichern abgelehnt.
- **Gerät ohne Messung** (statt des Sensors, nicht beides): eine **Entität** (Leuchte, Schalter, Binärsensor, Mediaplayer, Klima …) und
  eine **feste Leistung** in W. Solange die Entität an ist (alles außer `off`, `idle`, `standby`, `paused`), zählt diese Leistung, sonst die
  optionale **Standby-Leistung**; bei Leuchten lässt sich die Leistung **nach der Helligkeit skalieren** (0 bis 255). Nicht verfügbar zählt nicht.
- **Preis:** ein **fester Preis** in ct/kWh und/oder eine **Preis-Entität** (Sensor, `input_number` oder `number`, z. B. ein dynamischer
  Tarif) mit Einheit €/kWh oder ct/kWh. Die Preis-Entität ersetzt den festen Preis; fällt sie aus, gilt zuerst der letzte gültige
  Preis, sonst der feste. Mindestens eines von beiden ist nötig. Gerechnet wird nur der Verbrauchspreis, ohne Grundgebühr.

- **Vorhandene Werte** (optional, eingeklappt), damit die Summen nicht bei null beginnen:
  - **Rückwirkend ab (Datum):** rechnet Energie und Kosten ab diesem Tag aus den **stündlichen Langzeitstatistiken** des Messsensors bis
    zum Beginn der Zählung nach (Leistung: mittlere Leistung × 1 Stunde, Energiezähler: Differenz). Das geht nur mit einem Messsensor
    mit Zustandsklasse, den der Recorder nicht ausschließt. Der Preis kommt stündlich aus der Statistik der Preis-Entität, sonst gilt der
    feste bzw. heutige Preis (ein früherer Preis ist nur so genau, wie du ihn aufgezeichnet hast). Die Rückrechnung läuft einmal je Datum
    und ersetzt eine frühere; sie fließt in **Tag, Monat, Jahr und gesamt** ein. Nicht für Geräte mit fester Leistung.
  - **Startwert Energie** und **Startwert Kosten:** werden nur zu den **Summen** (Energie, Kosten gesamt) addiert.

### Rechenweg

- **Leistungssensor:** Die Leistung wird bei jeder Änderung und jede Minute über die Zeit aufsummiert (Trapez). Lücken über 15 Minuten
  (z. B. ein Neustart) und nicht verfügbare Werte werden nicht aufgerechnet.
- **Feste Leistung:** Leistung × Zeit mit dem Zustand des vorigen Zeitpunkts, bei jeder Änderung der Entität und jede Minute; Lücken über 15 Minuten zählen nicht.
- **Energiezähler:** Gezählt wird die Differenz; fällt der Zähler zurück (Zählertausch), wird der Zeitraum übersprungen.
- Kosten = Energie im Zeitraum × Preis zu diesem Zeitpunkt. Summen und Tage (400) liegen im Speicher und überstehen Neustarts.

### Entitäten

- `sensor` **Energie** (kWh, steigend, im Energie-Dashboard als einzelnes Gerät nutzbar)
- `sensor` **Kosten heute**, **Kosten Monat**, **Kosten Jahr** und **Kosten gesamt** (Währung von Home Assistant, Attribut `kwh`)

## Verbrauchsmonitor

_Früher „Verbrauchswächter“; bestehende Einträge bleiben erhalten und werden beim Start umbenannt._

Meldet, wenn ein **Durchfluss** oder eine **Leistung** zu lange am Stück anliegt, zum Beispiel Wasser, das länger
als 15 Minuten läuft (hängende Toilettenspülung, offener Hahn). Eine Instanz überwacht einen Sensor; eine zweite
Regel (z. B. nachts schon nach 2 Minuten) legst du als weitere Instanz an. Es wird nichts geschaltet, nur gemeldet.

### Konfigurationsseite

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld):

- **Sensor** mit Zahlenwert (Durchfluss in l/min, Leistung in W). Zählerstände (Summen) sind nicht geeignet.
- **Schwelle** in der Einheit des Sensors; „läuft“ heißt Wert **größer** als die Schwelle.
- **Dauer** in Minuten (Standard 15): so lange muss der Wert am Stück über der Schwelle liegen.
- **Meldung wiederholen alle … Minuten** (0 = nie).
- **Zeitfenster** (optional, von/bis, auch über Mitternacht): nur dann wird überwacht.
- **Benachrichtigungen:** App-Push, Sprachausgabe, persistente Meldung (mindestens ein Weg).

### Verhalten

- Fällt der Wert vor Ablauf der Dauer auf die Schwelle oder darunter, beginnt die Dauer neu.
- Nach der Dauer gibt es **eine** Meldung (mit Sensor, Schwelle und aktuellem Wert). Fällt der Wert danach wieder
  unter die Schwelle, endet die Warnung von selbst und die Push-Meldung wird entfernt.
- Ist der Sensor nicht verfügbar oder unbekannt, wird die Dauer zurückgesetzt (keine Fehlalarme); eine
  bestehende Warnung bleibt bestehen.
- Außerhalb des Zeitfensters zählt nichts; läuft der Verbrauch beim Fensterbeginn noch, beginnt die Dauer neu,
  am Fensterende endet eine Warnung. Beim Neustart von Home Assistant beginnt die Dauer von vorn.
- Die Prüfung läuft bei jeder Wertänderung und einmal pro Minute; gemeldet wird also bis zu eine Minute nach Ablauf.

### Entitäten

- `binary_sensor` **Verbrauchswarnung** (an = Warnung aktiv; Attribute: Sensor, Schwelle, seit)
- `sensor` **Läuft seit** (Zeitstempel, leer wenn nichts über der Schwelle liegt)
- `button` **Warnung quittieren** (schaltet die Warnung ab und unterdrückt die Wiederholung, bis der Verbrauch einmal
  unter die Schwelle gefallen ist)
- `switch` **Wächter aktiv** (aus = keine Überwachung; beim Einschalten beginnt die Dauer neu)

## Sensormonitor

_Früher „Aktualitätswächter“; bestehende Einträge bleiben erhalten und werden beim Start umbenannt._

Meldet, wenn ein **Sensor zu lange nichts mehr gesendet** hat, zum Beispiel ein Wasserzähler, dessen Funkverbindung
ausgefallen ist. Der Zähler behält dann seinen letzten Wert und gilt für den Integrationsmonitor als gesund. Eine
Instanz überwacht mehrere Sensoren mit einem gemeinsamen Höchstalter; für andere Fristen (z. B. Batteriesensoren nach 24
Stunden, ein Zähler nach 3 Tagen) legst du weitere Instanzen an. Es wird nichts geschaltet, nur gemeldet.

### Konfigurationsseite

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld):

- **Sensoren** (Mehrfachauswahl, `sensor` und `binary_sensor`).
- **Höchstalter** als Zahl mit **Einheit** (Stunden oder Tage, Standard 24 Stunden, höchstens 365 Tage).
- **Was als Lebenszeichen zählt:** *Hat gemeldet* (Standard; zählt auch eine Meldung mit **unverändertem** Wert, richtig für
  Zähler, die bei Nullverbrauch lange denselben Stand haben) oder *Wert hat sich geändert* (für Sensoren, die sich ständig ändern
  sollten, z. B. eine Temperatur).
- **Zählersprünge melden** (Standard aus) mit **Größter erlaubter Sprung** (Standard 20, in der Einheit des Sensors): nur für Zähler,
  die immer weiter hochzählen. Gemeldet wird, wenn der Wert **fällt** oder auf einmal um **mehr als den erlaubten Sprung steigt**.
- **Benachrichtigungen:** App-Push, Sprachausgabe, persistente Meldung (mindestens ein Weg).

### Verhalten

- Ein Zählersprung wird sofort und **einmal** gemeldet. Der letzte Stand bleibt gespeichert, deshalb fällt auch ein Sprung während
  eines Neustarts auf (geprüft, sobald Home Assistant gestartet ist). Auch ein selbst korrigierter Stand wird gemeldet.
- Geprüft wird alle zehn Minuten und sofort, wenn ein stummer Sensor wieder etwas meldet.
- Eine **Sammelmeldung** nennt je Sensor, seit wann er schweigt und wann er zuletzt gemeldet hat. Sie wird gesendet, wenn
  sich die Liste der stummen Sensoren ändert (nicht bei jedem Prüfen), und verschwindet, sobald alle wieder melden. Die
  Sprachausgabe nennt nur die Anzahl.
- Ein Sensor, der länger als das Höchstalter **nicht verfügbar** oder **unbekannt** ist, zählt ebenfalls als stumm.
- Eine Entität, die es nicht (mehr) gibt, wird nicht gemeldet; dafür gibt es den Reparaturhinweis „Entität fehlt“.
- Nach einem **Neustart** von Home Assistant beginnt die Zählung neu (der Zustandsspeicher beginnt neu), ein schon gemeldeter
  stummer Sensor bleibt aber stumm, bis er wieder etwas meldet. Er wird nicht noch einmal gemeldet.
- Grenze: Eine Quelle, die nur bei Wertänderung schreibt, wird mit *Hat gemeldet* erst nach dem Höchstalter ohne Änderung
  erkannt.

### Entitäten

- `binary_sensor` **Stummer Sensor erkannt** (an = mindestens ein Sensor schweigt; Attribut: Sensoren)
- `sensor` **Stumme Sensoren** (Anzahl; Attribute: Namen und letzte Meldung)
- `button` **Jetzt prüfen**
- `switch` **Wächter aktiv** (aus = keine Überwachung, die Meldung wird entfernt; beim Einschalten wird neu bewertet)

## LLM-Verbrauch

Überwacht die **Kosten** eines LLM-API-Kontos (**Anthropic**, **OpenAI**), berechnet daraus ein
**Restguthaben** bzw. **Restbudget** und warnt bei niedrigem Guthaben oder hohem Verbrauch. Je Konto
eine Instanz. Google Gemini ist nicht dabei: Für einen normalen API-Key gibt es keine Kostenabfrage.

**Voraussetzung:** ein **Admin-Key** der Organisation (Anthropic: `sk-ant-admin01-…`, OpenAI: Admin-Key).
Ein normaler API-Key funktioniert nicht. So kommst du an den Key:

- **Anthropic:** Claude Console (`platform.claude.com`) → *Settings → Admin keys* → *Create key*. Das dürfen
  nur Organisations-**Admins**. Ein privater Zugang ohne Organisation hat den Menüpunkt nicht; richte dann
  zuerst unter *Settings → Organization* eine Organisation ein. Ein Abo bei claude.ai (Pro/Max/Team) ist
  etwas anderes. Laut Anthropic-Dokumentation akzeptiert die Kosten-Abfrage auch einen persönlichen oder
  Service-Account-Key, der nicht an einen Workspace gebunden ist; das ist hier nicht getestet (beim Anlegen
  wird der Key mit einer Abfrage geprüft).
- **OpenAI:** `platform.openai.com` → Organisations-Einstellungen → *Admin keys* → *Create new admin key*. Das
  dürfen nur Organisations-**Owner**. Beim Anlegen das Recht für **Nutzung und Kosten** auswählen
  (Admin-Keys gelten nur für die Verwaltungs-Schnittstellen).

Der Admin-Key kann auch Mitglieder und Schlüssel verwalten; bewahre ihn sorgfältig auf. Er liegt wie alle Zugangsdaten **unverschlüsselt** im
Speicher von Home Assistant (die Diagnose schwärzt ihn). Beim Anlegen und beim Ändern wird der Key mit
einer Abfrage geprüft. Schlägt sie fehl, nennt die Meldung die Ursache (HTTP-Status und Meldung des Anbieters oder den
Verbindungsfehler), sie steht auch im Protokoll. Leerzeichen und Zeilenumbrüche am Anfang und Ende des Keys
werden entfernt.

**Wie das Guthaben entsteht:** Die Anbieter liefern nur die **Kosten je Tag** (UTC, mit einigen Stunden
Verzögerung), kein Guthaben. Zwei Modi:

- **Guthaben (mit Abgleich):** Du trägst das aktuelle Guthaben aus der Konsole des Anbieters ein, in den Einstellungen im Feld
  *Guthaben abgleichen* auch nach jedem Aufladen. Restguthaben = Betrag − Kosten seit dem Abgleich.
- **Monatsbudget:** Restbudget = Betrag − Kosten im laufenden Monat (UTC), am Monatsersten beginnt es neu.

Das Restguthaben ist ein Schätzwert (Steuern, Gratis-Guthaben und Rundungen können abweichen); mit dem
Abgleich holst du es auf den echten Stand zurück. **Bei automatischem Aufladen** stimmt der Modus
„Guthaben“ nicht (die Aufladungen sind in den Kosten nicht sichtbar): dann *Monatsbudget* wählen und mit
Tages-/Monatslimit arbeiten.

### Einstellungen

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld) mit drei Abschnitten; nur „Konto“ ist aufgeklappt:

- **Konto:** Name, **Anbieter**, **Admin-Key** und **Modus** mit **Betrag** (Anbieter und Modus nur beim Anlegen wählbar; in den
  Einstellungen steht der Key als „neuer Key“, leer = unverändert). Dazu **Abfrageintervall** (Standard 60 Minuten) und **Tokens und
  Anfragen abfragen** (Standard aus; eine weitere Abfrage je Intervall). Im **Guthaben-Modus** gibt es das Feld **Guthaben abgleichen
  (aktueller Betrag)**, leer vorbelegt: Ein eingetragener Betrag gilt ab jetzt als Ausgangswert (auch nach jedem Aufladen), leer ändert nichts.
  Im **Budget-Modus** steht dort das Monatsbudget.
- **Grenzen** (jeweils leer = aus): **Guthaben unter** einem Betrag, **Tageslimit** und **Monatslimit** für die Kosten; dazu **Warnen, wenn
  die Prognose das Limit übersteigt** (Standard an)
- **Benachrichtigung:** die Wege (App-Push, Sprachausgabe, persistente Meldung)

Jede Warnung kommt **einmal je Überschreitung** (Tageslimit einmal pro Tag, Monatslimit einmal pro
Monat); die Guthabenwarnung meldet eine Entwarnung, sobald das Guthaben wieder über der Grenze liegt.
Die **Prognose** warnt einmal pro Monat, wenn die erwarteten Monatskosten das Monatslimit (im Modus
Monatsbudget das Budget) übersteigen, bevor es tatsächlich überschritten ist.
Schlägt die Abfrage dreimal in Folge fehl, kommt eine Meldung. Wird der Key abgelehnt, kommt sie sofort und
zusätzlich erscheint ein **Reparaturhinweis** (verschwindet, sobald die Abfrage wieder funktioniert).

### Entitäten

- `sensor` **Restguthaben**, **Kosten heute**, **Kosten im Monat**, **Prognose Monatsende** (in der Währung
  des Anbieters, derzeit USD) und **Reichweite** (Tage). Prognose und Reichweite rechnen mit den
  Durchschnittskosten der letzten 7 abgeschlossenen Tage. Den **Verlauf** liefern die Langzeitstatistiken
  des Recorders (Verlaufs- und Statistikdiagramm).
- `sensor` **Tokens heute/im Monat** (Eingabe + Ausgabe; Eingabe, Ausgabe und Cache als Attribute) und, nur bei
  OpenAI, **Anfragen heute/im Monat** – nur mit der Einstellung *Tokens und Anfragen abfragen*
- `binary_sensor` **LLM-Warnung** (an = Warnung aktiv; Attribute: Warnungen, Fehler)
- `switch` **LLM-Abfrage aktiv** und `button` **Jetzt abfragen**

## Home Assistant Updater

Meldet oder installiert Updates **zeitgesteuert**. Er arbeitet mit den
`update`-Entitäten von Home Assistant (Home Assistant OS: Core, Supervisor,
Betriebssystem, Add-ons wie ESPHome, außerdem die Firmware-Entitäten der
ESPHome-Geräte). Die Update-Entitäten der ESPHome-Geräte sind in Home Assistant
standardmäßig **deaktiviert** und müssen aktiviert sein.

Die Einstellungen stehen auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld). „Allgemein“ ist aufgeklappt, die
übrigen Abschnitte sind eingeklappt. Statt beliebig vieler Zeitpläne gibt es feste **Gruppen**, je Gruppe zwei Abschnitte
(Aktion und Meldewege):

- **Allgemein:** Name, **Zeitlimit pro Update** und ein optionales **Zeitfenster** (von/bis, auch über Mitternacht) für
  „sobald verfügbar“, das für alle Gruppen gilt. Außerhalb des Fensters wird gewartet und zu dessen Beginn nachgeholt.
- **System:** Home Assistant Core, Supervisor und OS (Auswahl, Standard alle drei)
- **Add-ons** (inklusive ESPHome-Add-on)
- **ESPHome-Geräte** (Firmware)
- **Weitere Updates** (Integrationen, HACS, Sonstiges)
- **Einzelne Updates:** gewählte `update`-Entitäten, zusätzlich zu den Gruppen oben
- **Ältere Zeitpläne** (nur sichtbar, wenn es welche gibt): Zeitpläne aus früheren Versionen laufen weiter, mit ihren eigenen
  Meldewegen, und werden nur mit dem Schalter gelöscht.

**Je Gruppe**

- **Aktion:** *Aus* (Standard, die Gruppe wird nicht beachtet), *Nur melden* oder *Automatisch installieren*
- **Auslöser** und – je nach Auslöser – die Zeitangaben:
  - *Zu einer Uhrzeit* (Standard): **Uhrzeit** und **Wochentage**
  - *Sobald ein Update verfügbar wird*: Die Gruppe läuft etwa eine Minute nach einer neuen Update-Meldung eines ihrer Ziele
    (mehrere gleichzeitige Meldungen ergeben einen Lauf); Uhrzeit und Wochentage entfallen. Beim Start oder Neuladen werden bereits
    vorhandene Updates nicht ausgelöst („Jetzt prüfen“ meldet sie).
- **Sicherung vor dem Installieren** (Standard: aus; nur bei Updates, die das unterstützen)
- **Meldewege** (eigener Abschnitt je Gruppe): **App-Push** (ein oder mehrere Ziele), **Sprachausgabe** (TTS-Dienst und
  Lautsprecher) und **persistente Meldung**; mindestens ein Weg muss gewählt sein. Fehler beim Speichern nennen die Gruppe.

Je Gruppe entsteht beim Start ein interner Zeitplan, der Ablauf ist unverändert. Die Komponenten werden **bei jedem Lauf neu
ermittelt**, ein später installiertes Add-on ist also automatisch dabei. Deaktivierte Entitäten zählen nicht. Der Bericht nach
einem Neustart (Core/OS-Update) geht über die Meldewege der Gruppe, die den Lauf gestartet hat. Der Button **Jetzt prüfen**
meldet über die **Vereinigung aller Gruppen und Zeitpläne** (alle Push-Ziele, Sprachausgabe vom ersten, der sie nutzt,
persistente Meldung, wenn einer sie nutzt).

Zur eingestellten Zeit werden nur Updates berücksichtigt, die gerade bereitstehen
(ein bewusst übersprungenes Update bleibt übersprungen). Zugeordnet wird über die
Plattform der Entität: Core, Supervisor und OS über ihre Standard-Entity-IDs, Add-ons über
`hassio`, ESPHome-Geräte über `esphome`, alles andere zählt zu *Integrationen und
Sonstiges*. Bestehende Zeitpläne mit einzelnen Updates laufen unverändert weiter.

### Ablauf beim Installieren

- Die Updates werden **nacheinander** installiert (wichtig bei ESPHome-Geräten, die je
  einige Minuten brauchen), in der gewählten Reihenfolge. **Supervisor, Core und OS**
  stehen immer am Ende.
- Schlägt ein Update fehl, laufen die übrigen Add-ons und Geräte weiter; **Supervisor,
  Core und OS werden dann ausgelassen**.
- Pro Lauf wird **höchstens ein Neustart** (Core oder OS) ausgeführt, ein weiterer
  bleibt für den nächsten Lauf übrig.
- Ein Update gilt nach dem **Zeitlimit** als fehlgeschlagen (Standard 30 Minuten); eine
  laufende Installation wird dabei nicht abgebrochen. Ein Update gilt außerdem als
  fehlgeschlagen, wenn die neue Version danach nicht übernommen wurde.
- Startet ein Core-/OS-Update Home Assistant neu, wird der **Bericht nach dem Start**
  nachgeholt (erfolgreich oder nicht).

### Benachrichtigung

- *Nur benachrichtigen*: Liste der verfügbaren Updates mit Versionen (nur wenn welche
  bereitstehen).
- *Installieren*: eine Meldung beim Start des Laufs und eine Zusammenfassung mit Ergebnis
  je Update (installiert, fehlgeschlagen, übersprungen, verschoben).

### Entitäten

- `switch` **Updater aktiv** (aus = keine Zeitpläne laufen)
- `button` **Jetzt prüfen**: meldet sofort den Stand aller gewählten Updates und
  installiert nie
- `sensor` **Letzter Update-Lauf** (Zeitstempel; Attribute: Zeitplan, Aktion, Anzahl
  installiert/fehlgeschlagen/übersprungen, Zusammenfassung)
- `sensor` **Nächster Update-Lauf**
- `sensor` **Verfügbare Updates** (Anzahl, Attribut `updates` mit den Namen)

Die Erkennung von Supervisor, Core und OS beruht auf den Standard-Entity-IDs
`update.home_assistant_supervisor_update`, `update.home_assistant_core_update` und
`update.home_assistant_operating_system_update`.

## Integrationsmonitor

Überwacht **alle** Integrationen (außer dieser) und kann für **ausgewählte** Integrationen handeln.
Eine Integration gilt als **gestört**, wenn

- ihr Eintrag einen **Fehlerstatus** hat (Setup-Fehler, Wiederholungsversuch, Migrationsfehler,
  Fehler beim Entladen) oder
- **alle** ihre aktiven Entitäten **nicht verfügbar** sind (erst ab einer einstellbaren
  Mindestanzahl Entitäten, damit Integrationen mit nur einer Entität keinen Fehlalarm auslösen).

Eine Störung zählt erst, wenn sie die **Wartezeit** (Standard 5 Minuten) ununterbrochen besteht; kurze
Aussetzer lösen nichts aus. Geprüft wird beim Start (nach zwei Minuten) und dann im **Prüfintervall**
(Standard 1 Minute). Von dir selbst deaktivierte Integrationen werden nie beurteilt oder angefasst.

### Einstellungen

Alles steht auf **einer Seite** (Anlegen und Zahnrad, der Name ist ein Feld); nur „Allgemein“ ist aufgeklappt:

- **Allgemein:** Name, **Wartezeit**, **Mindestanzahl Entitäten**, **Prüfintervall**
- **Nur melden:** Integrationen als Liste, dazu die Wahl **Whitelist** (nur diese) oder **Blacklist** (alle außer diesen,
  Standard mit leerer Liste = alle). Das ersetzt die frühere Ausnahmenliste.
- **Neu laden:** Liste mit Whitelist/Blacklist (Standard: leere Whitelist = nichts), dazu „bei Fehlerstatus“ und „bei
  alle Entitäten nicht verfügbar“. Eine Blacklist trifft jede gestörte Integration außer den genannten, mit Vorsicht verwenden.
- **Deaktivieren:** wie „Neu laden“ (hat Vorrang), dazu die **Anwesenheitsentität** und *Bei Anwesenheit wieder aktivieren*
- **Benachrichtigung:** **Fehlerstatus melden** (Standard an), **„Alle Entitäten nicht verfügbar“ melden** (Standard aus für neue
  Instanzen), **Meldungen bündeln** (Standard 10 Minuten, 0 = sofort) und die Benachrichtigungswege (App-Push, Sprachausgabe,
  persistente Meldung)
- **Ältere Regeln** (nur sichtbar, wenn es welche gibt): Regeln aus früheren Versionen laufen weiter und werden nur mit dem
  Schalter gelöscht. Eine frühere Ausnahmenliste wird beim ersten Speichern zur Blacklist von „Nur melden“.

**Sammelmeldung:** Alle Störungen stehen in **einer** Meldung, je Zeile die **Integration**, der Eintrag, die
Art der Störung (bei „nicht verfügbar“ mit Anzahl der Entitäten), seit wann und eine ausgeführte Aktion, z. B.
„• Shelly: shellypmminig3-… – alle 8 Entitäten nicht verfügbar (seit 12:30)“. Sie wird nach der Bündelungszeit
gesendet bzw. aktualisiert (der Push ersetzt den vorigen, es stapeln sich keine) und verschwindet, wenn keine
Störung mehr besteht. Die Sprachausgabe nennt nur die Anzahl. Einzelne „läuft wieder“-Meldungen gibt es nicht.

**Empfehlung:** „Alle Entitäten nicht verfügbar“ ist bei **Einzelgeräten** (Lampen, Steckdosen, Shelly, IKEA,
Batteriegeräte, Drucker, Klimaanlage) oft normal, z. B. bei ausgeschaltetem Wandschalter. Lass die globale
Meldung dafür aus und nimm stattdessen Brücken und Dienste, bei denen ein Ausfall zählt (MQTT, Zigbee2MQTT, ZHA, KNX,
Hue-Bridge, Router und Netzwerkgeräte, Sonos, Wetter u. ä.), in die **Whitelist von „Nur melden“** auf.

### Störungen einschätzen (Assistent)

Sobald es gemeldete Störungen gibt, die du noch nicht eingeschätzt hast, legt der Monitor unter
*Einstellungen → Reparaturen* den Hinweis **„Integrationsmonitor: n Störungen prüfen“** an. Er öffnet ein Formular mit
**einer Zeile je Störung** („Störung 1“, „Störung 2“ …, die Beschreibung listet sie nummeriert mit allen Angaben) und einem Dropdown mit genau einer Antwort; die gewählte Antwort nennt auch die Integration, z. B. „Powercalc: Lampe → Weiter melden“:

- **Weiter melden** (vorausgewählt): Die Störung bleibt in der Sammelmeldung und wird nicht noch einmal gefragt.
- **Normal, nicht mehr melden:** Dieser Eintrag wird nicht mehr gemeldet, bis er gelöscht wird, egal welche Art von Störung (Fehlerstatus oder „alle Entitäten nicht verfügbar“).
- **Normal, bis sie wieder funktioniert:** Wie oben, aber sobald die Integration zwischendurch funktioniert hat und erneut
  ausfällt, wird sie wieder gemeldet und gefragt (gut für saisonale Geräte, z. B. die Poolheizung im Winter).
- **Normal für alle Einträge von …** (z. B. „WLED“, „Powercalc“): Gilt dauerhaft für die ganze Integration, auch für
  Einträge, die später dazukommen (gut für Geräte, die oft ausgeschaltet sind, z. B. WLED-Controller). Beim Zurücksetzen
  verschwindet auch das.

In der Sammelmeldung stehen danach nur die nicht als normal markierten Störungen, am Ende „+ n als normal markiert“; solange
noch etwas auf deine Einschätzung wartet, steht dort auch ein Hinweis (ein Tipp auf den Push öffnet die Reparaturen). Die
Einschätzungen bleiben über Neustarts erhalten und lassen sich mit dem Button **Bewertungen zurücksetzen** löschen. „Normal“
betrifft nur die Meldung: Regeln für **Neu laden** und **Deaktivieren** wirken unverändert.

### Aktionen

„Neu laden“ und „Deaktivieren“ wirken **einmal je Störung** auf die Integrationen ihrer Liste. Eine vom Monitor deaktivierte
Integration wird wieder aktiviert, sobald die Anwesenheitsentität „an“ oder „home“ meldet. Das passt zu Geräten, die
zeitweise fehlen (Klimaanlage, Drucker): Die Entität sollte unabhängig von der Integration zeigen, ob das Gerät da ist
(z. B. ein Ping-Sensor, ein Router-Tracker oder eine Steckdose).

Der Monitor aktiviert **nur Integrationen wieder, die er selbst deaktiviert hat**. Schaltest du eine
solche Integration von Hand wieder ein, vergisst er sie.

### Entitäten

- `switch` **Monitor aktiv** (aus = keine Prüfung, keine Meldungen, keine Aktionen)
- `binary_sensor` **Integrationsstörung** (an = mindestens eine Störung; Attribut: Integrationen)
- `sensor` **Integrationen mit Störung** und **Vom Monitor deaktiviert** (Anzahl, Namen als Attribut)
- `button` **Jetzt prüfen**, **Deaktivierte aktivieren** (aktiviert alle vom Monitor
  deaktivierten Integrationen wieder) und **Bewertungen zurücksetzen**
- Der Sensor **Integrationen mit Störung** hat zusätzlich die Attribute `known` (als normal markierte Einträge) und
  `known_integrations` (ganze Integrationen, die als normal gelten)
- Der Sensor **Protokoll** (Anzahl; Attribut `entries` mit den letzten 30, neueste zuerst; im Speicher und in der Diagnose die
  letzten 200): `fault` (neue bestätigte Störung mit Art und Zustand), `kind_changed`, `recovered`, `marked` (deine Antwort im
  Formular), `mark_expired` (Markierung verfallen: Integration gelöscht oder „bis sie wieder funktioniert“) und `reset`

## Reparaturhinweise

Der Hausmeister prüft, ob die in den Einstellungen gewählten Entitäten und Companion-App-Geräte noch existieren. Fehlt eine, erscheint unter **Einstellungen → System → Reparaturen** ein Hinweis (je fehlender Referenz einer, mit Name des Eintrags und der Entität).

- Geprüft werden Sensoren, Schlösser, Player, Schalter, Updates, Sprachausgabe und Push-Geräte aller Funktionen.
- Zeitpunkt: 5 Minuten nach dem Start, danach stündlich sowie kurz nach dem Löschen oder Umbenennen einer Entität bzw. dem Entfernen eines Geräts.
- Nicht verfügbare oder deaktivierte Entitäten gelten als vorhanden.
- Die Hinweise sind nicht automatisch behebbar; sie verschwinden von selbst, sobald die Referenz wieder stimmt (Einstellungen angepasst) oder der Eintrag gelöscht wird.

## Entwicklung

Tests: `pip install pytest-homeassistant-custom-component && pytest`
(Python 3.14). CI: hassfest, HACS-Validierung und pytest.

## Entfernte Funktionen

Der **KNX/Sonos-Connector** (bis Version 0.52) wurde in eine eigene Integration ausgelagert. Ein vorhandener
Eintrag dieser Funktion wird beim ersten Start mit Version 0.53 samt Gerät und Entitäten automatisch gelöscht.
