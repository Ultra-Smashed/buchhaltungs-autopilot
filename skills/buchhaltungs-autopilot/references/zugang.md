# Zugang: welches Werkzeug wofür

Nimm je Aufgabe den ersten Weg, der da ist. Sag dem Menschen nicht, welche Wege du ausprobiert hast.

## Buchhaltung

| Aufgabe | A Plugin (`lexware_*`, `sevdesk_*`) | B Skript (Shell) | D Offizieller Lexware-Connector |
|---|---|---|---|
| Verbindung prüfen | `lexware_status` / `sevdesk_status` | `lexware.py profil` / `sevdesk.py check` | `get_profile` |
| Beleg hochladen | `lexware_upload_voucher` / `sevdesk_upload_voucher` (+ `saveVoucher`) | `lexware.py beleg DATEI` / `sevdesk.py beleg DATEI` | geht nicht, deshalb Belegempfang per Mail |
| Belege eines Zeitraums | `lexware_request GET /v1/voucherlist` | `autopilot.py belege-monat` | `search_vouchers` + `get_bookkeeping_voucher` |
| Offene/überfällige Rechnungen | `lexware_request GET /v1/voucherlist` (invoice, overdue) | `lexware.py offen --ueberfaellig` / `sevdesk.py offen` | `search_vouchers` (invoice, overdue) |
| Zahlungsstand | `GET /v1/payments/{id}` | `lexware.py request GET /v1/payments/{id}` | `get_payments` |
| Mahnungsentwurf | `POST /v1/dunnings?precedingSalesVoucherId=…` | `lexware.py request POST …` | `pursue_dunning` |
| Bankumsätze | sevDesk: `GET /CheckAccountTransaction`. Lexware: nicht über die API | `autopilot.py belegjagd` | nicht verfügbar, Browser |
| Kassensturz | über `voucherlist` selbst summieren | `autopilot.py kassensturz` | `search_vouchers`, dann `kassensturz --werte` oder Code |

Die Plugin-Werkzeuge bringt das Plugin dieses Repos mit (oder der Lexware- bzw. sevDesk-Skill). Die Skripte liegen in `scripts/` und nutzen dieselben Schlüssel-Dateien (`~/.config/lexware-skill/api-key`, `~/.config/sevdesk-skill/api-key`).

Der offizielle Lexware-Connector braucht keinen Schlüssel, nur den Lexware-Login. Er kann keine Dateien hochladen und sieht immer Klarnamen (kein Datenschutz-Modus). Ist der Datenschutz-Modus des Lexware-Skills an, nimm ihn nicht.

## Mail (Gmail-Connector)

| Aufgabe | Werkzeug |
|---|---|
| Rechnungs-Mails finden | `search_threads`, dann `get_thread` |
| An den Belegempfang weiterleiten | `forward` (nur an `beleg_adresse`) |
| Anhang speichern | `download_gmail_attachment` |
| Erledigt markieren | `create_label` (einmal `Autopilot/erfasst`), `label_thread` |
| Erinnerungen, Antworten an die Kanzlei | `create_draft` bzw. Antwort als Entwurf. Nie `send_message` |

Anderes Postfach (Outlook, IMAP): dessen Connector mit den entsprechenden Werkzeugen. Gibt es keinen, fällt Schritt 1 und 2 der Nachtschicht aus.

## Kalender

Google-Kalender-Connector: `list_events` bzw. `search_events` für den Tag des Belegs. Nur lesen.

## Browser

Claude in Chrome oder der eingebaute Browser der Desktop-App, je nachdem, was da ist. Nur für Portale und die Bankumsätze in Lexware. Regeln in `SKILL.md` (nur lesen und herunterladen).

## Shell

Gibt es eine Shell mit Internetzugang (Claude Code, Desktop mit Rechnerzugang), laufen Rechnen und Abgleich über `scripts/autopilot.py`. Ohne Shell dieselben Regeln mit Code in der Analyse. Die Formeln stehen im Skript, lies sie dort nach, wenn du ohne Shell rechnest.
