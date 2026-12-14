# Monatsabschluss

Läuft am 2. des Monats für den **Vormonat** (JJJJ-MM). Vier Schritte, danach ein Paket für den Steuerberater. Nichts an der Buchhaltung wird geändert.

## 1. Kassensturz

- Mit Shell: `python3 scripts/autopilot.py kassensturz --system lexware --monat JJJJ-MM` (bzw. `sevdesk`).
- Nur Connector: Mit `search_vouchers` für den Monat und den Monat davor holen: Ausgangsrechnungen (`invoice`, `salesinvoice`, Status nicht `draft`/`voided`), Gutschriften (`creditnote`), Ausgaben (`purchaseinvoice`, `purchasecreditnote`). Summen als JSON `{"monat": {...}, "vormonat": {...}}` mit `einnahmen_brutto`, `ausgaben_brutto`, `lieferanten` und `autopilot.py kassensturz --werte DATEI`, oder dieselbe Rechnung mit Code.

Ergebnis in Klartext: Einnahmen, Ausgaben, Ergebnis, jeweils gegen den Vormonat, und die bis zu fünf Lieferanten mit der größten Veränderung („Meta: 1.200 € statt 400 €“). Dazu immer der Satz: „Das ist ein Kassensturz, nicht der steuerliche Gewinn.“

## 2. Steuer-Rücklage

Nötig sind für das laufende Jahr bis Monatsende:
- vereinnahmte Umsatzsteuer und gezahlte Vorsteuer **seit der letzten Voranmeldung** (je nach `ust_rhythmus` der Monat bzw. das Quartal bis jetzt). Aus den Rechnungen und Belegen summieren (Lexware: `totalTaxAmount` der Belege, Rechnungen über `GET /v1/invoices/{id}` bzw. `get_invoice`; sevDesk: `sumTax`). Sind es viele, reicht die Summe aus der Umsatzsteuer-Auswertung, falls der Mensch sie hinterlegt.
- Gewinn des Jahres bisher (Einnahmen netto minus Ausgaben netto, grob).
- schon zurückgelegt bzw. ans Finanzamt vorausgezahlt (aus dem letzten Protokoll `monatsabschluss`, sonst 0 und auf die Liste: „Wie viel hast du schon zurückgelegt?“).

Dann: `autopilot.py ruecklage --umsatzsteuer X --vorsteuer Y --gewinn-jahr Z --bereits W` (Satz aus `est_satz`, Kleinunternehmer aus der Einstellung). Ohne Shell dieselbe Rechnung mit Code.

Klartext: „Zurücklegen: 3.870 € (2.900 € Umsatzsteuer, 970 € Einkommensteuer). Frei verfügbar sind damit …“, wenn der Kontostand bekannt ist (sevDesk `getBalanceAtDate`, Lexware Browser). Immer mit dem Hinweis, dass es eine Schätzung ist.

## 3. Umsatzsteuer-Check

Belege des Monats holen: `autopilot.py belege-monat --system … --monat JJJJ-MM` (bzw. Connector `search_vouchers` plus `get_bookkeeping_voucher` je Beleg, dann in dasselbe Format bringen: `id`, `datum`, `nummer`, `lieferant`, `brutto`, `steuer`, `steuersaetze`, `notiz`, `status`).

Prüfen: `autopilot.py ust-check belege.json`. Regeln und Grenzen in `references/ust-regeln.md`. Sieh dir zu jedem Treffer mit `schwere: prüfen` den Beleg selbst an, bevor er in den Bericht kommt: Steht auf der Rechnung wirklich keine deutsche Umsatzsteuer? Ist die Bewirtung wirklich eine?

Ergebnis: Liste „Vor der Voranmeldung prüfen“ mit je einem Satz, was auffällt und was zu tun ist. **Nichts umbuchen.** Läuft die Voranmeldung diesen Monat (`ust_rhythmus`), als erste Zeile: „Voranmeldung für … ist bis zum 10. fällig. Erst diese Punkte prüfen.“ Fristverlängerung (Dauerfristverlängerung) nicht annehmen, nur nennen, wenn der Mensch sie erwähnt hat.

## 4. Paket für den Steuerberater

Ordner `ablage/steuerberater/JJJJ-MM/` (mit Shell) bzw. ein Text für die Mail (ohne Shell):

- `uebersicht.md`: Kassensturz, Rücklage, Anzahl Belege und Rechnungen
- `belegliste.csv`: Datum, Lieferant, Brutto, Steuer, Status
- `offene-fragen.md`: fehlende Belege, Treffer aus dem Umsatzsteuer-Check, unklare Umsätze (privat?)

Dann ein **Gmail-Entwurf** an `steuerberater_mail`: Betreff „Buchhaltung JJJJ-MM“, drei bis fünf Sätze, die Übersicht als kurze Tabelle im Text, offene Punkte als Liste. Hat die Kanzlei eigenen Zugang (`steuerberater_zugang`), keine Belegliste anhängen, nur „Alle Belege liegen in Lexware bzw. sevDesk“. Kann das Mail-Werkzeug Anhänge, die Dateien anhängen, sonst nicht.

Nie senden. Fehlt `steuerberater_mail`, nur den Ordner anlegen und auf die Liste.

## 5. Abschließen

Morgen-Nachricht, Titel „Monatsabschluss JJJJ-MM fertig“:

```
Monatsabschluss März fertig · Ergebnis 8.700 € · zurücklegen 3.870 € · 2 Punkte vor der Voranmeldung prüfen · Mail an die Kanzlei als Entwurf
```

Mit Shell `autopilot.py protokoll monatsabschluss` mit allen Zahlen (auch `bereits_zurueckgelegt` für den nächsten Monat).
