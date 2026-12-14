---
name: buchhaltungs-autopilot
description: "Macht die Buchhaltung als geplante Aufgabe von selbst, mit Lexware Office oder sevDesk. Nachtschicht: Rechnungen aus dem Postfach und aus Portalen wie Amazon, Google Ads und Meta als Belege einreichen, Bewirtungsbelege mit Anlass und Teilnehmern aus dem Kalender ergänzen, Belegjagd zu Abbuchungen ohne Beleg, Morgen-Nachricht. Freitag: offene Posten und Zahlungserinnerungen als Entwurf. Monatsabschluss: Kassensturz, Steuer-Rücklage, Umsatzsteuer-Check vor der Voranmeldung, Paket und Mail für den Steuerberater, Antworten auf seine Rückfragen. Alles bleibt Entwurf. Benutze diesen Skill immer, wenn jemand Buchhaltungs-Autopilot, Buchhaltung automatisieren, Belege automatisch einsammeln, fehlende Belege, Belegjagd, Bewirtungsbeleg, Monatsabschluss, Steuer-Rücklage, Umsatzsteuer-Check, Rückfrage vom Steuerberater oder eine geplante Aufgabe für die Buchhaltung erwähnt, und wenn eine geplante Aufgabe „Buchhaltungs-Autopilot: …“ läuft."
---

# Buchhaltungs-Autopilot

Erledigt die wiederkehrende Buchhaltung in festen Schichten, meist als geplante Aufgabe ohne Mensch daneben. Er arbeitet mit **Lexware Office** oder **sevDesk**, liest Mails und Kalender und nutzt bei Bedarf den Browser.

## Schichten

| Schicht | Wann | Anleitung |
|---|---|---|
| **Einrichtung** | einmal, auf Zuruf („Richte den Autopiloten ein“) | `routinen/einrichtung.md` |
| **Nachtschicht** | jede Nacht | `routinen/nacht.md` |
| **Freitag** | jeden Freitag früh | `routinen/freitag.md` |
| **Monatsabschluss** | am 2. jedes Monats | `routinen/monatsabschluss.md` |
| **Rückfragen** | in der Nachtschicht oder wenn der Mensch eine Frage vom Steuerberater weitergibt | `routinen/rueckfragen.md` |

Lies nur die Anleitung der Schicht, die gerade dran ist. Steht in der Aufgabe keine Schicht und es ist keine Einrichtung, frag, welche gemeint ist. Läuft die Aufgabe unbeaufsichtigt, nimm die aus dem Titel der Aufgabe.

## Die Regeln, die immer gelten

1. **Nur Entwürfe.** Nichts festschreiben, nichts als bezahlt markieren, keine Zahlung zuordnen, nichts löschen. Rechnungen, Mahnungen und Mails an Kunden oder den Steuerberater bleiben Entwürfe.
2. **Eine Ausnahme beim Senden:** Rechnungs-Mails darf der Autopilot an die **eigene Belegempfang-Adresse** von Lexware bzw. sevDesk weiterleiten, wenn sie in der Einrichtung hinterlegt wurde (`beleg_adresse`). An niemanden sonst.
3. **Unbeaufsichtigt heißt: keine Rückfragen.** Alles Unklare kommt auf die Liste „Für dich“ in der Morgen-Nachricht. Raten ist verboten (Preise, Kategorien, ob etwas privat ist, wer beim Essen dabei war).
4. **Rechnen und Abgleichen mit Code.** Summen, Rücklage, Abgleich und Prüfregeln laufen über `scripts/autopilot.py` oder über Code in der Analyse, nie im Kopf.
5. **Browser nur lesen und herunterladen.** Keine Passwörter eingeben, nichts kaufen, keine Einstellungen ändern, keine Formulare abschicken. Ist ein Portal ausgeloggt, kommt es auf die Liste.
6. **Keine Steuerberatung.** Der Umsatzsteuer-Check und die Rücklage sind Prüfhinweise und Schätzungen. Abschicken der Voranmeldung und steuerliche Entscheidungen bleiben beim Menschen und seinem Steuerberater.
7. **Doppelt vermeiden.** Was erledigt ist, wird gemerkt: Mails bekommen das Gmail-Label `Autopilot/erfasst`, und mit Shell zusätzlich `autopilot.py merken`.

## Schritt 1: Zugang klären (zu Beginn jeder Schicht, still)

Lies die Einstellungen: mit Shell `python3 scripts/autopilot.py config`, sonst aus der Notiz der Einrichtung (siehe `routinen/einrichtung.md`, Abschnitt „Ohne Shell“). Fehlt `system`, starte die Einrichtung (beaufsichtigt) bzw. schreib in die Morgen-Nachricht „Autopilot ist noch nicht eingerichtet“ (unbeaufsichtigt).

Dann prüf still, welche Werkzeuge da sind. Details und die Zuordnung je Aufgabe stehen in `references/zugang.md`.

| Bereich | Wege, in dieser Reihenfolge |
|---|---|
| **Buchhaltung** | A Plugin-Werkzeuge (`lexware_*` bzw. `sevdesk_*`) · B Skripte `scripts/lexware.py` bzw. `scripts/sevdesk.py` · D offizieller Lexware-Connector (`search_vouchers`, `pursue_dunning` …, nur Lexware) |
| **Mail** | Gmail-Connector (`search_threads`, `forward`, `create_draft`, Labels). Anderes Postfach: dessen Connector |
| **Kalender** | Google-Kalender-Connector |
| **Portale, Lexware-Bankumsätze** | Browser (Claude in Chrome oder der eingebaute Browser) |

Fehlt etwas, lass genau diesen Teil aus und schreib in die Morgen-Nachricht unter „Nicht gelaufen“, was fehlte. Brich die Schicht nicht ab.

## Schritt 2: Schicht ausführen

Folge der Anleitung der Schicht. Bei Lexware-API-Fragen `references/lexware.md`, bei sevDesk `references/sevdesk.md`. Für Bewirtungsbelege `references/bewirtung.md`, für Portale `references/portale.md`, für den Umsatzsteuer-Check `references/ust-regeln.md`. Fragt jemand nach Datenschutz: `references/datenschutz.md`.

## Schritt 3: Morgen-Nachricht

Jede Schicht endet mit einer kurzen Nachricht. Bau sie mit `autopilot.py nachricht` (JSON auf stdin) oder im selben Format von Hand:

```
Buchhaltung erledigt · 12 Belege erfasst · 2 fehlen · 1 Rechnung überfällig

Für dich (3):
- Beleg fehlt: Coworking Mitte, 340,00 € am 14.03. (nicht im Postfach gefunden)
- Amazon ist ausgeloggt, Rechnungen dort nicht geholt
- Bewirtung Trattoria Roma 05.03.: im Kalender kein Termin, Anlass bitte eintragen

Nicht gelaufen: Kalender (kein Connector)
```

Die erste Zeile passt in eine Push-Benachrichtigung. Keine Technik, keine Werkzeugnamen. Mit Shell zusätzlich `autopilot.py protokoll SCHICHT` (gleiches JSON plus Details), damit der Monatsabschluss darauf zurückgreifen kann.
