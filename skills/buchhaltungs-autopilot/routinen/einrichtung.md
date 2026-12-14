# Einrichtung

Einmal mit dem Menschen zusammen, etwa 10 Minuten. Ziel: Einstellungen gespeichert, Zugänge geprüft, drei geplante Aufgaben angelegt, ein Probelauf gemacht.

Frag in **einer** Nachricht nach allem, was du nicht selbst herausfinden kannst, und schlag sinnvolle Standards vor. Dann arbeite die Schritte ab.

## 1. Buchhaltungsprogramm und Zugang

- **Lexware Office oder sevDesk?** → `system`
- Zugang prüfen wie in `SKILL.md`, Schritt 1. Fehlt der API-Schlüssel:
  - Lexware: Lexware Office → Erweiterungen → Public API → Schlüssel erstellen (nur Tarif XL, nur Admins). Speichern mit `printf '%s' 'SCHLÜSSEL' | python3 scripts/lexware.py key-speichern` bzw. `lexware_set_api_key`. Alternative ohne Schlüssel: der offizielle Lexware-Connector in Claude (Belege laufen dann über den Belegempfang per Mail, siehe 2).
  - sevDesk: Einstellungen → Benutzer → eigenen Benutzer öffnen → API-Token. Speichern mit `printf '%s' 'TOKEN' | python3 scripts/sevdesk.py key-speichern` bzw. `sevdesk_set_api_key`.
  - Den Schlüssel nie wiederholen und in keine andere Datei schreiben.
- Ist schon der Lexware- oder sevDesk-Skill eingerichtet, ist der Schlüssel schon da (gleiche Datei).

## 2. Wie Belege reinkommen (`beleg_weg`, `beleg_adresse`)

Bevorzugt **per Mail an den Belegempfang**, weil das überall klappt, auch in geplanten Aufgaben in der Cloud:

- **Lexware Office:** Zahnrad → **Belegempfang** → einrichten (nur Tarif XL). Lexware zeigt eine persönliche Empfangsadresse. Unter den freigegebenen Belegsendern **die eigene Mail-Adresse** eintragen, von der der Autopilot weiterleitet. Ohne Freigabe nimmt Lexware die Mails nicht an. Grenzen laut Lexware: höchstens 20 MB und 20 Anhänge pro Mail, keine ZIP-Dateien, keine passwortgeschützten Dateien.
- **sevDesk:** Belege per Mail erfassen (je nach Tarif). Die Empfangsadresse steht in sevDesk bei den Belegen bzw. in den Einstellungen.
- Adresse speichern: `config setzen beleg_weg=mail beleg_adresse=…`

Geht das nicht (Tarif, keine Freigabe möglich): `beleg_weg=upload`. Dann lädt der Autopilot Anhänge über die API hoch. Dafür braucht er Shell oder Plugin auf dem Rechner, und die Datei muss dort liegen (`ablage`, Standard `~/Buchhaltung`).

## 3. Weitere Einstellungen

| Einstellung | Frage | Standard |
|---|---|---|
| `portale` | Wo holst du Rechnungen selbst ab? (Amazon, Google Ads, Meta, andere) | leer |
| `kalender` | Darf der Autopilot für Bewirtungsbelege in den Kalender schauen? | ja |
| `steuerberater_mail` | Mail-Adresse der Kanzlei (für Paket und Rückfragen) | leer |
| `steuerberater_zugang` | Hat die Kanzlei eigenen Zugang zu Lexware bzw. sevDesk? | nein |
| `kleinunternehmer` | Kleinunternehmer nach § 19 UStG? (Lexware: steht im Profil) | aus dem Profil |
| `ust_rhythmus` | Voranmeldung monatlich, vierteljährlich oder gar nicht? | quartal |
| `est_satz` | Wie viel Prozent vom Gewinn für die Einkommensteuer zurücklegen? Schätzung, am besten mit dem Steuerberater abstimmen. | 30 |
| `bank_weg` | sevDesk: `api`. Lexware: `browser` (Umsätze in Lexware lesen) oder `csv` (Export der Bank in einen Ordner) | sevDesk `api`, Lexware `browser` |
| `bank_csv_ordner` | nur bei `csv`: Ordner, in den die Bank-Exporte kommen | leer |
| `erinnerung_ab_tagen` / `mahnung_ab_tagen` | Ab wie vielen Tagen über Fälligkeit Erinnerung bzw. Mahnungsentwurf? | 3 / 30 |

Speichern mit Shell: `python3 scripts/autopilot.py config setzen system=lexware portale=amazon,google-ads,meta …`

### Ohne Shell

Läuft der Autopilot nur mit Connectoren (z. B. geplante Aufgabe in der Claude-App ohne Rechner), gibt es keine Datei für Einstellungen. Dann schreib die Einstellungen als kurzen Block **in den Text jeder geplanten Aufgabe** (siehe 4). Das ist die Notiz, die `SKILL.md` meint.

## 4. Geplante Aufgaben anlegen

Leg drei Aufgaben an. Gibt es in dieser Umgebung ein Werkzeug für geplante Aufgaben, nutze es, sonst gib dem Menschen die Texte zum Kopieren. Zeiten als Vorschlag:

| Aufgabe | Wann |
|---|---|
| Buchhaltungs-Autopilot: Nachtschicht | täglich 3:00 |
| Buchhaltungs-Autopilot: Freitag | freitags 7:30 |
| Buchhaltungs-Autopilot: Monatsabschluss | am 2. jedes Monats 8:00 (nach dem Monatswechsel sind die Bankumsätze da) |

Text der Aufgabe (SCHICHT ersetzen, Einstellungsblock nur ohne Shell):

```
Buchhaltungs-Autopilot: SCHICHT.
Nutze den Skill buchhaltungs-autopilot und führe die Schicht SCHICHT aus.
Du läufst ohne mich: keine Rückfragen, alles Unklare kommt auf die Liste „Für dich“.
Nur Entwürfe. Schick am Ende die Morgen-Nachricht.

Einstellungen: system=lexware; beleg_adresse=…; portale=amazon,meta; steuerberater_mail=…; kleinunternehmer=nein; ust_rhythmus=quartal; est_satz=30
```

Wichtig für den Menschen, einmal kurz sagen:
- Für Browser-Schritte (Portale, Lexware-Bankumsätze) muss der Rechner laufen und in den Portalen angemeldet sein. Sonst lässt der Autopilot diese Teile aus und sagt es.
- Ohne Rechner laufen trotzdem: Belege aus dem Postfach (per Mail an den Belegempfang), Zahlungserinnerungen als Entwurf, Monatsabschluss über den Connector.

**Claude Code** ohne Werkzeug für geplante Aufgaben: per cron bzw. launchd `claude -p "Buchhaltungs-Autopilot: Nachtschicht. …"` im Ordner mit dem Skill starten. Die Morgen-Nachricht landet dann zusätzlich als Datei in `~/Buchhaltung/autopilot/`.

## 5. Probelauf

Starte die Nachtschicht einmal beaufsichtigt, mit nur den Mails der letzten 7 Tage. Zeig vor dem ersten Weiterleiten bzw. Hochladen die Liste der gefundenen Rechnungs-Mails und lass sie bestätigen. Danach läuft alles ohne Nachfrage.

Gmail-Label `Autopilot/erfasst` anlegen, falls es fehlt (`create_label`).
