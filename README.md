# Buchhaltungs-Autopilot

Ein Skill für Claude. Der Buchhaltungs-Autopilot macht deine Buchhaltung in **Lexware Office** oder **sevDesk** als geplante Aufgabe, also während du schläfst. Morgens bekommst du eine Nachricht wie diese:

```
Buchhaltung erledigt · 12 Belege erfasst · 2 fehlen · 1 Rechnung überfällig

Für dich (3):
- Beleg fehlt: Coworking Mitte, 340,00 € am 14.03. (nicht im Postfach gefunden)
- Amazon ist ausgeloggt, Rechnungen dort nicht geholt
- Bewirtung Trattoria Roma 05.03.: im Kalender kein Termin, Anlass bitte eintragen
```

Gebucht wird dabei nichts endgültig. Alles bleibt ein Entwurf, bis du es freigibst. Kostenlos, MIT-Lizenz.

## Was er macht

| Schicht | Wann | Was passiert |
| --- | --- | --- |
| **Nachtschicht** | jede Nacht | Rechnungen aus dem Postfach als Belege in die Buchhaltung. Rechnungen, die nicht per Mail kommen, holt er aus Amazon, Google Ads, Meta und anderen Portalen. Bewirtungsbelege bekommen Anlass und Teilnehmer aus deinem Kalender. Dann die **Belegjagd**: Zu jeder Abbuchung ohne Beleg sucht er den Beleg raus. Was er nicht findet, steht morgens auf der Liste. |
| **Freitag** | jeden Freitag | Wer schuldet dir noch Geld? Zahlungserinnerungen liegen fertig als Entwurf in deinem Postfach, ab 30 Tagen ein Mahnungsentwurf in der Buchhaltung. Was offenbar schon bezahlt ist, bekommt keine Erinnerung. |
| **Monatsabschluss** | am 2. jedes Monats | Kassensturz gegen den Vormonat, **Steuer-Rücklage** (wie viel du für Umsatz- und Einkommensteuer zurücklegen solltest), **Umsatzsteuer-Check** vor der Voranmeldung (z. B. Reverse Charge bei Meta oder Google aus Irland) und ein Paket samt Mail-Entwurf für deinen Steuerberater. |
| **Rückfragen** | wenn die Kanzlei fragt | „Wofür waren die 340 € im März?“ Er sucht die Antwort in Mails, Kalender und Buchhaltung und legt die Antwort als Entwurf an. |

## Was du brauchst

- **Lexware Office** (Tarif XL für API und Belegempfang per Mail) oder **sevDesk** (mit API-Token)
- **Gmail** mit Claude verbunden (für Belege, Erinnerungen und Kanzlei-Mails). Google Kalender optional
- Für Portale und Lexware-Bankumsätze: ein Browser, den Claude bedienen kann (Claude in Chrome oder der Browser der Desktop-App), und ein laufender Rechner
- Eine Umgebung mit geplanten Aufgaben: die Claude-App bzw. Claude Desktop, oder Claude Code mit cron/launchd

Was ohne Rechner läuft: Belege aus dem Postfach (Weiterleitung an den Belegempfang von Lexware bzw. sevDesk), Zahlungserinnerungen und der Monatsabschluss über den offiziellen Lexware-Connector. Was den Rechner braucht: Portale, Bankumsätze aus Lexware, Datei-Uploads über die API.

## Installation

### Claude-App (Web, Desktop)

Am schnellsten: den Link in einen neuen Chat einfügen.

```
https://github.com/Ultra-Smashed/buchhaltungs-autopilot

Installier diesen Skill für mich.
```

Oder von Hand:

1. [`buchhaltungs-autopilot.zip`](https://github.com/Ultra-Smashed/buchhaltungs-autopilot/raw/main/buchhaltungs-autopilot.zip) herunterladen (nicht entpacken).
2. In Claude unter **Settings → Capabilities** **Code execution and file creation** einschalten (neuere Ansicht: **Create and edit files**).
3. **Customize → Skills** → **+** → **Create skill → Upload a skill** und die ZIP-Datei wählen.

Als Plugin mit den lokalen Servern für Lexware und sevDesk: **Customize → Plugins** → bei den persönlichen Plugins **+** → **Add from a repository** → `Ultra-Smashed/buchhaltungs-autopilot`. Die Server brauchen Node.js 18+. Die Menünamen stehen hier so, wie Anthropic sie in der Hilfe nennt, in der deutschen Oberfläche können sie übersetzt sein.

### Claude Code

```
/plugin marketplace add Ultra-Smashed/buchhaltungs-autopilot
/plugin install buchhaltungs-autopilot@buchhaltungs-autopilot
```

Oder nur den Skill:

```bash
git clone https://github.com/Ultra-Smashed/buchhaltungs-autopilot.git
cp -r buchhaltungs-autopilot/skills/buchhaltungs-autopilot ~/.claude/skills/
```

## Einrichten

Schreib Claude: **„Richte den Buchhaltungs-Autopiloten ein.“** Claude fragt nach Programm, Belegempfang-Adresse, Portalen, Steuerberater und Rücklage-Satz, prüft die Zugänge, legt die drei geplanten Aufgaben an und macht einen Probelauf. Den Ablauf siehst du in [`routinen/einrichtung.md`](skills/buchhaltungs-autopilot/routinen/einrichtung.md).

**Belege per Mail (empfohlen):** In Lexware Office unter Zahnrad → **Belegempfang** die Empfangsadresse einrichten und deine eigene Mail-Adresse als Belegsender freigeben ([Lexware-Hilfe](https://help.lexware.de/de-form/articles/617012-automatischen-belegempfang-per-e-mail-einrichten)). In sevDesk die Adresse für Belege per Mail nehmen. Der Autopilot leitet Rechnungen dann einfach weiter, das klappt auch ohne laufenden Rechner.

Die geplanten Aufgaben, falls du sie selbst anlegen willst:

| Aufgabe | Wann | Text |
| --- | --- | --- |
| Nachtschicht | täglich 3:00 | `Buchhaltungs-Autopilot: Nachtschicht. Nutze den Skill buchhaltungs-autopilot. Du läufst ohne mich: keine Rückfragen, alles Unklare auf die Liste. Nur Entwürfe. Schick am Ende die Morgen-Nachricht.` |
| Freitag | freitags 7:30 | dasselbe mit `Freitag` |
| Monatsabschluss | am 2. um 8:00 | dasselbe mit `Monatsabschluss` |

## Was er nie macht

- Nichts festschreiben, als bezahlt markieren, zuordnen oder löschen
- Keine Mails an Kunden oder die Kanzlei senden, nur Entwürfe. Einzige Ausnahme: Rechnungen an deine eigene Belegempfang-Adresse weiterleiten
- Im Browser keine Passwörter eingeben, nichts kaufen, nichts ändern
- Raten, ob etwas privat ist oder wer beim Essen dabei war
- Steuerberatung. Rücklage und Umsatzsteuer-Check sind Schätzungen und Prüfhinweise, die Voranmeldung schickst du selbst ab

## Datenschutz

Der Autopilot liest Rechnungs-Mails, Kalendertermine, Belege und bei sevDesk Bankumsätze. Dabei sieht Claude Namen und Beträge von Lieferanten und Kunden, die Daten gehen zur Verarbeitung an Anthropic. Ist der optionale Datenschutz-Modus des [Lexware-Skills](https://github.com/Ultra-Smashed/lexware-skill) an, gilt er auch für die Lexware-Aufrufe des Autopiloten, aber nicht für Mails, Kalender und Portale. Details in [`references/datenschutz.md`](skills/buchhaltungs-autopilot/references/datenschutz.md).

## Aufbau

```
skills/buchhaltungs-autopilot/
  SKILL.md                 Einstieg, Regeln, Zugang
  routinen/                einrichtung, nacht, freitag, monatsabschluss, rueckfragen
  references/              zugang, lexware, sevdesk, portale, bewirtung, ust-regeln, datenschutz
  scripts/autopilot.py     Belegjagd, Bank-CSV, Kassensturz, Rücklage, Umsatzsteuer-Check, Zustand
  scripts/lexware.py       Lexware-API (aus dem Lexware-Skill)
  scripts/sevdesk.py       sevDesk-API (aus dem sevDesk-Skill)
mcp/                       lokale Server für Lexware und sevDesk (Plugin)
tests/                     python3 -m unittest discover -s tests
```

Die Schlüssel liegen in denselben Dateien wie beim Lexware- und sevDesk-Skill (`~/.config/lexware-skill/api-key`, `~/.config/sevdesk-skill/api-key`). Wer die schon eingerichtet hat, muss nichts neu eingeben.

## Anleitung

Die ausführliche Anleitung mit allen Prompts: [thanisch.co/wissen/guides/buchhaltungs-autopilot](https://thanisch.co/wissen/guides/buchhaltungs-autopilot)

## Lizenz

MIT. Keine Steuer- oder Rechtsberatung. Prüfe die Entwürfe, bevor du sie freigibst.
