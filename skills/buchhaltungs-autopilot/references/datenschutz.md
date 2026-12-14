# Datenschutz: was Claude sieht

Nur erklären, wenn der Mensch danach fragt (Datenschutz, DSGVO, AVV, Kundendaten, Verschwiegenheit). Ehrlich und kurz.

## Was der Autopilot liest

- **Mails:** Rechnungs-Mails und Mails der Kanzlei, inklusive Anhänge. Dabei sieht Claude Namen, Adressen und Beträge von Lieferanten und Kunden.
- **Kalender:** Termine am Tag einer Bewirtung, mit Teilnehmern.
- **Buchhaltung:** Belege, Rechnungen, offene Posten, bei sevDesk auch Bankumsätze.
- **Portale:** die Rechnungsübersichten in den freigegebenen Konten.

Diese Daten gehen zur Verarbeitung an Anthropic. Was das für den eigenen Tarif bedeutet (Auftragsverarbeitung, Speicherung), steht in den Datenschutz-Bestimmungen von Anthropic. Einen AVV gibt es laut Anthropic für die Tarife Team, Enterprise und die API.

## Datenschutz-Modus des Lexware-Skills

Der Lexware-Skill hat einen optionalen Datenschutz-Modus (Kundennamen werden zu Kürzeln wie `K-10023`). Ist er an (`lexware.py profil` bzw. `lexware_status` melden es), gelten zusätzlich die Regeln in `references/lexware-datenschutz.md`. Der Modus gilt auch für die Lexware-Aufrufe des Autopiloten über Skript bzw. Plugin, weil beide dieselbe lokale Zuordnung nutzen. **Aber:** Mails, Kalender und Portale filtert er nicht. Wer Kundendaten strikt aus Claude heraushalten will, sollte

- Ausgangsrechnungen und Kundenmails nicht in die Suche laufen lassen (die Gmail-Suche des Autopiloten sucht nur nach Eingangsrechnungen, sieht aber Treffer),
- den Kalender abschalten (`kalender=nein`) und Bewirtungsbelege selbst ergänzen,
- auf den offiziellen Lexware-Connector verzichten (er sieht immer Klarnamen).

Nicht behaupten, der Autopilot sei „DSGVO-konform“ oder „anonym“. Für eine verbindliche Einschätzung: Datenschutzbeauftragter oder Anwalt.
