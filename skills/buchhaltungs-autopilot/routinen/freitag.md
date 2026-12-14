# Freitag

Ziel: Für jede überfällige Rechnung liegt die passende Erinnerung fertig als Entwurf im Postfach, und die Liste der fehlenden Belege ist neu und vollständig.

## 1. Offene Posten holen

- Lexware: `python3 scripts/lexware.py offen --ueberfaellig` bzw. `lexware_request GET /v1/voucherlist` mit `voucherType=invoice`, `voucherStatus=overdue`, bzw. Connector `search_vouchers` (gleiche Filter).
- sevDesk: `python3 scripts/sevdesk.py offen` (Spalte „Tage über“ > 0).

Vor jeder Erinnerung prüfen, ob schon bezahlt wurde und es nur noch nicht verbucht ist:
- Zahlungsstand: Lexware `get_payments` bzw. `GET /v1/payments/{id}`, sevDesk `paidAmount`.
- Geldeingang auf dem Konto mit gleichem Betrag oder der Rechnungsnummer im Verwendungszweck (sevDesk: `sevdesk.py abgleich`, Lexware: die Umsätze aus der Belegjagd).
- Zahlungsavis oder „ist überwiesen“-Mail des Kunden im Postfach.

Sieht es bezahlt aus: keine Erinnerung, sondern auf die Liste („RE-2027-031 von Weber ist offenbar bezahlt, bitte in der Buchhaltung zuordnen“).

## 2. Stufe je Rechnung

| Tage über Fälligkeit | Was | Wo |
|---|---|---|
| ab `erinnerung_ab_tagen` (Standard 3) | freundliche Zahlungserinnerung | Gmail-Entwurf an den Kunden |
| ab 14 | zweite, sachliche Erinnerung mit neuer Frist (7 Tage, konkretes Datum) | Gmail-Entwurf |
| ab `mahnung_ab_tagen` (Standard 30) | Mahnungsentwurf | in Lexware (`pursue_dunning` bzw. `POST /v1/dunnings?precedingSalesVoucherId=…`) oder sevDesk (`POST /Invoice/Factory/createInvoiceReminder`), dazu ein kurzer Gmail-Entwurf |

Wurde in den letzten 7 Tagen schon erinnert (gesendete Mails an den Kunden mit der Rechnungsnummer im Betreff suchen), diese Woche nichts Neues anlegen, nur zählen.

Mahngebühren oder Verzugszinsen nur, wenn der Mensch das in der Einrichtung so festgelegt hat. Sonst keine.

## 3. Texte

Empfänger-Adresse aus dem Kontakt der Buchhaltung, nicht raten. Fehlt sie: Entwurf ohne Empfänger und auf die Liste.

Betreff: `Zahlungserinnerung Rechnung {Nummer}`. Inhalt kurz, ohne Vorwurf: Rechnungsnummer, Datum, Betrag, Fälligkeit, neue Frist als Datum, „Falls du schon bezahlt hast, betrachte diese Nachricht als erledigt.“ Du oder Sie wie in bisherigen Mails mit diesem Kunden. Muster:

> Hallo {Name},
>
> beim Durchsehen meiner Buchhaltung ist mir aufgefallen, dass die Rechnung {Nummer} vom {Datum} über {Betrag} noch offen ist. Vielleicht ist sie im Postfach untergegangen?
>
> Ich wäre dir dankbar, wenn du den Betrag bis zum {Frist} überweist. Falls du schon bezahlt hast, betrachte diese Nachricht als erledigt.
>
> Viele Grüße
> {Absender}

Absender und Grußformel aus früheren Mails des Menschen übernehmen.

## 4. Belegliste neu aufbauen

Belegjagd wie in `routinen/nacht.md`, Schritt 5, aber mit allen Abbuchungen der letzten 45 Tage, auch denen, die schon auf einer Liste standen. So fällt auf, was inzwischen erledigt ist.

## 5. Abschließen

Morgen-Nachricht, Titel „Freitag erledigt“:

```
Freitag erledigt · 3 Zahlungserinnerungen als Entwurf · 1 Rechnung offenbar bezahlt · 2 Belege fehlen
```

In `fuer_dich`: je Entwurf eine Zeile („Erinnerung an Weber, RE-031, 1.904 €, im Postfach unter Entwürfe“), dann die fehlenden Belege. Mit Shell `autopilot.py protokoll freitag`.
