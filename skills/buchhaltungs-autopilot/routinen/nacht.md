# Nachtschicht

Ziel: Am Morgen liegt jede neue Eingangsrechnung als Beleg in der Buchhaltung, Bewirtungsbelege haben Anlass und Teilnehmer, und der Mensch weiß, welche Belege noch fehlen. Reihenfolge einhalten. Fällt ein Teil aus, mit dem nächsten weitermachen.

Zähle mit: `belege` (eingereicht), `fehlen` (Abbuchungen ohne Beleg), `ueberfaellig` (offene Rechnungen über Fälligkeit, nur zählen), `rueckfragen`, `fuer_dich` (Liste), `nicht_gelaufen` (Liste).

## 1. Rechnungen im Postfach finden

Gmail-Suche (Zeitraum: seit dem letzten Lauf, sicherheitshalber 3 Tage):

```
has:attachment newer_than:3d -label:Autopilot/erfasst -in:sent (Rechnung OR Invoice OR Receipt OR Quittung OR Beleg OR Gutschrift OR "Ihre Bestellung")
```

Dazu eine zweite Suche ohne `has:attachment` nach Mails wie „Ihre Rechnung ist verfügbar“, „Rechnung herunterladen“ (Rechnung nur als Link).

Öffne jeden Treffer und entscheide: **Ist das eine Rechnung an mich, also eine Ausgabe?**
- Ja: Eingangsrechnungen, Quittungen, Gutschriften von Lieferanten, Abo-Rechnungen.
- Nein: eigene Ausgangsrechnungen an Kunden (Kopien aus Lexware bzw. sevDesk), Angebote, Mahnungen ohne neue Rechnung, Newsletter, Versandbestätigungen ohne Rechnung, Mails vom Steuerberater.
- Unklar (z. B. privat oder geschäftlich?): nicht einreichen, auf die Liste „Für dich“.

Mit Shell vorher doppelte aussortieren: `autopilot.py neu MAIL-ID …` gibt nur die neuen zurück.

## 2. Einreichen

**`beleg_weg=mail` (Standard):** Die Mail mit `forward` an `beleg_adresse` weiterleiten, ohne eigenen Text. Grenzen: höchstens 20 MB und 20 Anhänge pro Mail, keine ZIP-Dateien und keine passwortgeschützten Dateien (Lexware). Hat eine Mail mehrere Rechnungen, reicht eine Weiterleitung.

**`beleg_weg=upload`:** Anhang speichern (`download_gmail_attachment` oder Browser) nach `ablage/eingang/JJJJ-MM-TT_Lieferant_Betrag.pdf`, dann:
- Lexware: `lexware_upload_voucher` bzw. `python3 scripts/lexware.py beleg DATEI`. Lexware liest den Beleg selbst aus, er landet unter Belege → zu prüfen.
- sevDesk: `sevdesk_upload_voucher` bzw. `scripts/sevdesk.py beleg DATEI`, dann `POST /Voucher/Factory/saveVoucher` als Entwurf (`status: 50`) ohne Kategorie, falls die nicht eindeutig ist. Körper in `references/sevdesk.md`.

Danach **immer** die Mail mit dem Label `Autopilot/erfasst` markieren und mit Shell `autopilot.py merken MAIL-ID`. Hat das Einreichen nicht geklappt: kein Label, Mail auf die Liste.

**Rechnung nur als Link:** Gehört der Link zu einem Portal aus `portale`, im Schritt 3 mitnehmen. Sonst auf die Liste („Rechnung von X liegt nur im Kundenkonto“).

## 3. Portale (nur mit Browser, nur wenn `portale` gesetzt)

Für jedes Portal in `portale` die Rechnungen seit dem letzten Lauf holen. Wo sie liegen, steht in `references/portale.md`. Nicht jede Nacht nötig: Monatsrechnungen (Google Ads, Software-Abos) reicht es in den ersten 5 Tagen des Monats zu prüfen, Bestellportale (Amazon) jede Nacht mit Bestellungen der letzten 3 Tage.

PDF herunterladen, wie in Schritt 2 einreichen (bei `beleg_weg=mail`: an `beleg_adresse` als neue Mail mit dem PDF im Anhang, Betreff „Beleg Lieferant Datum“). Mit Shell den Dateinamen merken (`autopilot.py merken portal:amazon:BESTELLNUMMER --art portal`), damit nichts doppelt kommt.

Ausgeloggt, Captcha, Zwei-Faktor-Abfrage: nichts eingeben, Portal auf die Liste.

## 4. Bewirtungsbelege ergänzen (nur wenn `kalender` an)

Für jeden heute eingereichten Beleg, der nach Restaurant, Café oder Catering aussieht, die Anleitung in `references/bewirtung.md` befolgen: Termin im Kalender suchen, Anlass und Teilnehmer übernehmen, sonst auf die Liste.

## 5. Belegjagd (Abbuchungen ohne Beleg)

Zeitraum: letzte 45 Tage.

- **sevDesk:** `autopilot.py belegjagd --system sevdesk` (bzw. `GET /CheckAccountTransaction` mit Status 100 über das Plugin).
- **Lexware, `bank_weg=csv`:** neueste Datei aus `bank_csv_ordner` nehmen, `autopilot.py belegjagd --system lexware --csv DATEI`.
- **Lexware, `bank_weg=browser`:** In Lexware die Bankumsätze öffnen (Banking bzw. Kontoumsätze) und die Abbuchungen der letzten 45 Tage abschreiben, die noch keinen Beleg zugeordnet haben. Ist das in der Ansicht nicht erkennbar, nimm alle Abbuchungen, der Abgleich findet die passenden Belege selbst. Als JSON (`datum`, `betrag` negativ, `name`, `zweck`) speichern und mit den Belegen abgleichen: `autopilot.py belegjagd --umsaetze U.json --belege B.json` (Belege über `search_vouchers` bzw. `voucherlist` mit `purchaseinvoice`). Ohne Shell mit Code in der Analyse, gleiche Regel: Betrag auf den Cent gleich, Datum höchstens 20 Tage auseinander (bis 40 Tage nur, wenn die Rechnungsnummer im Verwendungszweck steht).

**`moeglicher_beleg`:** Der Betrag passt, der Beleg liegt aber mehr als 20 Tage daneben. Bei Abos ist das meist die Rechnung vom Vormonat. Trotzdem nach der richtigen suchen. Bleibt sie aus, beides auf die Liste: „Adobe, 66,45 € am 10.01.: Rechnung fehlt, nur die vom 10.12. ist da. Gehört sie dazu?“

Für jede Abbuchung ohne Beleg der Reihe nach suchen, bis etwas gefunden ist:
1. Gmail mit den `suchbegriffe` aus der Ausgabe (Betrag mit Komma und mit Punkt, Name des Empfängers), auch ohne Zeitfilter auf 60 Tage begrenzt.
2. Google Drive bzw. `ablage`, falls verbunden.
3. Das passende Portal, falls es in `portale` steht.

Gefunden: wie in Schritt 2 einreichen. Die Zuordnung von Umsatz und Beleg bestätigt der Mensch in der Buchhaltung, der Autopilot ordnet nicht selbst zu.
Nicht gefunden: auf die Liste, mit Datum, Betrag, Empfänger und einem Tipp, wo der Beleg herkommt („Kundenkonto bei X“, „Kassenbon? Foto in den Belegordner legen“). Nicht raten, ob etwas privat ist.

Lauf die Suche nicht jede Nacht für dieselbe Abbuchung neu: Was schon auf einer Liste stand und noch fehlt, nur zählen, nicht erneut suchen (mit Shell: `autopilot.py merken jagd:DATUM:BETRAG --art jagd`, vorher `neu` fragen). Einmal pro Woche (Freitag) wird die Liste komplett neu aufgebaut.

## 6. Rückfragen vom Steuerberater (nur wenn `steuerberater_mail` gesetzt)

Ungelesene Mails von dieser Adresse der letzten 2 Tage, in denen nach Buchungen, Beträgen oder Belegen gefragt wird: `routinen/rueckfragen.md`. Ergebnis sind Antwort-Entwürfe, nie gesendete Mails.

## 7. Überfällige Rechnungen zählen

Nur lesen: `offen --ueberfaellig` bzw. `search_vouchers` mit `voucherType=invoice`, `voucherStatus=overdue`. Anzahl in `ueberfaellig`. Erinnerungen schreibt erst die Freitagsschicht.

## 8. Abschließen

Morgen-Nachricht wie in `SKILL.md`. Mit Shell:

```bash
echo '{"belege": 12, "fehlen": 2, "ueberfaellig": 1, "fuer_dich": ["…"], "nicht_gelaufen": []}' | python3 scripts/autopilot.py nachricht
```

und dasselbe JSON mit Details (Liste der eingereichten Belege, Fundstellen) an `autopilot.py protokoll nacht`.

Gab es nichts zu tun: „Buchhaltung erledigt · nichts Neues“. Auch das schicken, damit der Mensch weiß, dass der Lauf stattgefunden hat.
