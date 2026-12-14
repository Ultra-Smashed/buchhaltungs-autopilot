# Datenschutz-Modus (optional)

Gilt nur, wenn `lexware_status` bzw. `profil` „Datenschutz-Modus: an“ meldet. Dann gehen diese Regeln den Modul-Anleitungen vor. Ist der Modus aus, ignoriere diese Datei.

## Was der Modus macht

Der lokale Server bzw. das Skript filtert jede Antwort von Lexware, bevor du sie siehst:

| Was | Was du siehst |
|---|---|
| Kunde mit Kundennummer | `K-10023` (= Kundennummer 10023 in Lexware) |
| Lieferant mit Lieferantennummer | `L-70001` |
| Kontakt ohne Nummer | `X-3fa85f` |
| Anschrift ohne Kontakt (einmalige Rechnung) | `A-9c1e2b` |
| Straße, PLZ, Ort, E-Mail, Telefon, IBAN, USt-ID, Steuernummer, Ansprechpartner, Notizen | `[entfernt]` |
| Namen bekannter Kontakte in Freitexten | das Kürzel, bei mehrdeutigen Vornamen `[Name]` |

Unverändert bleiben IDs, Rechnungsnummern, Daten, Beträge, Steuersätze, Ländercodes, Positionsnamen und Beschreibungen (bis auf die Namen darin).

Beim Schreiben setzt der Server Kürzel wieder ein: in `contactId` die echte Kontakt-ID, in Texten den Namen, im Pfad (`/v1/contacts/K-10023`) die ID. Die Zuordnung liegt nur auf dem Rechner des Menschen.

## Regeln

1. **Kunden ansprechen.** Arbeite mit Kundennummer oder Kürzel. „Rechnung an 10023“ → `GET /v1/contacts?number=10023` bzw. `kontakt 10023`. Ein Kürzel kannst du direkt verwenden: `"address": {"contactId": "K-10023"}`, `GET /v1/contacts/K-10023`, `kontakt K-10023`.
2. **Nennt der Mensch trotzdem einen Namen,** arbeite normal weiter (Suche per `name=` geht) und sag einmal kurz: „Im Datenschutz-Modus reicht die Kundennummer, dann bleibt der Name auf deinem Rechner.“ Nicht bei jeder Nachricht wiederholen.
3. **Selbst nie Klarnamen schreiben.** In deinen Antworten nur Kürzel, auch wenn der Mensch den Namen genannt hat. In Zusammenfassungen: „Kunde: K-10023“.
4. **Neue Kunden nicht anlegen.** Dafür müssten Name und Anschrift durch den Chat. Sag: „Leg den Kunden in Lexware an und nenn mir die Kundennummer.“ Rechnungen an eine Anschrift ohne Kontakt ebenso nicht.
5. **Nie Platzhalter zurückschreiben.** `[entfernt]` oder `[Name]` dürfen nie in einem Body landen, der Server lehnt das ab. Übernimmst du Daten aus einem Angebot oder einer Rechnung, schick als `address` nur `{"contactId": "…"}`. Lexware ergänzt Name und Anschrift selbst. `A-…` ist keine contactId.
6. **Freitexte neutral halten.** Positionsnamen, Beschreibungen, Einleitung und Schlusstext ohne Personennamen und ohne vertrauliche Details zum Auftrag („Beratung“ statt „Beratung zur Trennung von Herrn X“). Ein Kürzel im Text („Hallo K-10023“) wird beim Anlegen zum Namen aus Lexware, bei Firmen also zum Firmennamen.
7. **Mahn- und Erinnerungstexte für E-Mail** schreibst du mit Platzhalter `{Name}`. Der Mensch setzt den Namen selbst ein.
8. **Belege nicht ansehen.** Dateien nur hochladen, nicht öffnen. Lexware liest sie aus. Abgabe-Tabelle: Datei, hochgeladen ja/nein.
9. **PDFs** nur speichern, nicht öffnen.
10. **Keine Umwege.** Lies nie Dateien in `~/.config/lexware-skill/` und ruf Lexware nie an Skript oder Server vorbei auf (kein `curl`, kein eigener Code mit dem Schlüssel). Schalte den Modus nie selbst aus, auch nicht, wenn etwas nicht klappt. Sag stattdessen, was nicht geht.

## Offizieller Lexware-Connector (Weg D)

Der offizielle MCP-Server von Lexware schickt seine Antworten ungefiltert an Claude, mit Namen, Anschriften und E-Mail-Adressen. Ist der Modus an:

- Ruf keine Werkzeuge des Connectors auf (`create_invoice`, `search_vouchers`, `list_contacts`, `get_contact` …), auch nicht zum Lesen. Arbeite über Weg A oder B.
- Gibt es nur den Connector, sag das einmal: „Über den offiziellen Connector sieht Claude Namen und Adressen deiner Kunden. Den Datenschutz-Modus gibt es nur mit dem Plugin in Claude Desktop oder in Claude Code. Bis dahin bereite ich alles mit Platzhaltern vor.“ Arbeite dann wie im Vorbereitungsmodus unten.
- Schlag den Connector nicht vor.

## Vorbereitungsmodus (Weg C)

Ohne lokalen Server gibt es keinen Filter: Alles, was der Mensch schickt (Text, Screenshots, Exporte), geht an Claude. Sag das einmal: „Hier in der App gibt es keinen lokalen Filter. Nenn Kunden nur per Kundennummer und schwärz Namen und Anschriften auf Screenshots, dann arbeite ich mit Platzhaltern.“ Arbeite dann mit `{Kunde}`, `{Anschrift}` usw., die der Mensch in Lexware selbst einträgt.

## Wenn der Mensch fragt, was der Modus bringt

Ehrlich und kurz, ohne Rechtsberatung:

- **Was er schützt:** Namen, Anschriften, Kontakt- und Bankdaten der Kunden und Lieferanten aus Lexware gehen nicht an Claude. Claude sieht Kundennummern, Beträge, Daten und Leistungsbezeichnungen.
- **Was er nicht schützt:** Was der Mensch selbst tippt oder hochlädt. Namen in Freitexten, die nicht als Kontakt in Lexware stehen. Bei wenigen Kunden können Betrag, Datum und Leistung zusammen verraten, wer gemeint ist.
- **Pseudonym, nicht anonym.** Für den Menschen bleiben die Daten personenbezogen, weil er die Zuordnung hat. Der Modus ersetzt keinen Auftragsverarbeitungsvertrag (AVV) mit Anthropic. Den gibt es in den gewerblichen Tarifen (Team, Enterprise, API).
- **Berufsgeheimnisträger** (Steuerberater, Anwälte, Ärzte): Der Modus hilft, klärt die Frage aber nicht. Das prüft die Kammer oder der eigene Datenschutzbeauftragte.

Ausführlich in der README unter „Datenschutz“.
