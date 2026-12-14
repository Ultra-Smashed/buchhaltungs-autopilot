# Rückfragen vom Steuerberater

Typische Fragen: „Wofür waren die 340 € am 14.03.?“, „Zu dieser Abbuchung fehlt der Beleg“, „Ist das privat oder geschäftlich?“. Ziel: eine fertige Antwort als Entwurf, mit Beleg im Anhang oder einem klaren „kläre ich“.

## Ablauf

1. **Frage zerlegen.** Je Frage: Betrag, Datum, Empfänger oder Verwendungszweck, gewünschte Info (Beleg, Zweck, privat/geschäftlich). Eine Mail kann mehrere Fragen haben, auch als Liste oder Tabelle im Anhang.
2. **Suchen**, der Reihe nach:
   - Buchhaltung: Belege mit dem Betrag rund um das Datum (Lexware `search_vouchers` mit `voucherDateFrom`/`voucherDateTo` ±10 Tage, dann Betrag vergleichen; sevDesk `GET /Voucher`).
   - Postfach: Betrag mit Komma und mit Punkt („340,00“, „340.00“), Name des Empfängers.
   - Kalender: Termine am Tag der Ausgabe oder davor, die den Zweck erklären (Workshop, Kundentermin, Reise).
   - Portale, falls der Empfänger eins davon ist.
3. **Antwort-Entwurf** als Antwort auf die Mail der Kanzlei (`reply` als Entwurf bzw. `create_draft` im selben Thread):
   - je Frage ein Satz: was es war, wofür, Fundstelle („Rechnung von Coworking Mitte über 340,00 € für den Workshop-Raum am 14.03., Beleg liegt in Lexware und hängt an“)
   - nicht gefunden: „Dazu suche ich noch den Beleg und melde mich bis {Datum in 3 Werktagen}.“ und auf die Liste
   - **privat oder geschäftlich nie selbst entscheiden.** Steht es nicht eindeutig in Kalender oder Mail, schreib es offen in den Entwurf („Das muss ich noch prüfen“) und auf die Liste.
4. **Beleg anhängen**, wenn das Mail-Werkzeug Anhänge kann (Original-Mail weiterleiten geht auch, aber nur als Entwurf). Sonst „Beleg liegt in Lexware/sevDesk unter …“.
5. **Nie senden.** In der Morgen-Nachricht: „Antwort an die Kanzlei liegt als Entwurf bereit (2 von 3 Fragen beantwortet)“.

Ton: sachlich, kurz, Anrede wie in den bisherigen Mails mit der Kanzlei.
