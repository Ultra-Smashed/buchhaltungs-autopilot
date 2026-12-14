# sevDesk-API · Spickzettel

Doku: https://api.sevdesk.de/ (Stand November 2026). Bei Fehlern dort nachsehen.

- Basis-URL: `https://my.sevdesk.de/api/v1`
- Header: `Authorization: <Token>` (ohne „Bearer“), `Accept: application/json`, bei Body `Content-Type: application/json`
- Listen kommen als `{"objects": [...]}`. Paging mit `limit` und `offset`. `embed=contact` bettet verknüpfte Objekte ein.
- Verweise auf andere Objekte immer als `{"id": 123, "objectName": "Contact"}`.
- Die Factory-Endpunkte (`saveInvoice`, `saveVoucher`) brauchen vollständige Objekte mit `objectName` und `mapAll: true`.

## Nachschlagen

| Zweck | Aufruf |
|---|---|
| Version | `GET /Tools/bookkeepingSystemVersion` |
| Kontakte | `GET /Contact?depth=1` (Firmen und Personen), `GET /Contact/{id}` |
| Kontakt anlegen | `POST /Contact` mit `name` (Firma), `category: {"id": 3, "objectName": "Category"}` (3 = Kunde) |
| Eigene Benutzer | `GET /SevUser` (für `contactPerson` der Rechnung) |
| Länder | `GET /StaticCountry` (Deutschland meist id 1) |
| Einheiten | `GET /Unity` (Stück, Stunde, Pauschal …). Nimm die passende ID aus der Antwort |
| Steuerregeln | Rechnung: 1 = umsatzsteuerpflichtig, 11 = Kleinunternehmer (§ 19 UStG); Beleg (2.0): 9 = vorsteuerabziehbare Aufwendungen, 10 = nicht vorsteuerabziehbar. Bei Zweifel `GET /TaxRule` bzw. Doku |
| Rechnungen | `GET /Invoice?status=…&embed=contact` |
| Bankkonten | `GET /CheckAccount` |
| Kontostand | `GET /CheckAccount/{id}/getBalanceAtDate?date=JJJJ-MM-TT` |
| Kontoumsätze | `GET /CheckAccountTransaction?embed=checkAccount` (Filter u. a. `checkAccount[id]`, `checkAccount[objectName]=CheckAccount`, `startDate`, `endDate`) |
| Belege | `GET /Voucher`, `POST /Voucher/Factory/saveVoucher` |
| Kontierungshilfe (2.0) | `GET /ReceiptGuidance/forExpense` bzw. `/forRevenue` (welches `accountDatev` mit welcher Steuerregel) |

Rechnungsstatus: `100` Entwurf, `200` offen/versendet, `750` teilbezahlt, `1000` bezahlt, `50` deaktiviert.
Umsatzstatus: `100` neu/ungebucht, `200` verknüpft, `300` privat, `400` gebucht.
Wichtige Felder Rechnung: `invoiceNumber`, `invoiceDate`, `timeToPay` (Tage), `sumNet`, `sumGross`, `paidAmount`, `payDate`, `contact`.
Wichtige Felder Umsatz: `valueDate`, `entryDate`, `amount` (negativ = Ausgang), `payeePayerName`, `paymtPurpose`, `status`, `checkAccount`.

## Rechnung anlegen

`POST /Invoice/Factory/saveInvoice` (alle IDs im Beispiel sind Platzhalter, echte IDs vorher abfragen)

```json
{
  "invoice": {
    "objectName": "Invoice",
    "mapAll": true,
    "contact": { "id": 987, "objectName": "Contact" },
    "contactPerson": { "id": 12, "objectName": "SevUser" },
    "invoiceDate": "17.11.2026",
    "deliveryDate": "12.11.2026",
    "header": "Rechnung",
    "headText": "Vielen Dank für Ihren Auftrag. Wir berechnen folgende Leistungen:",
    "footText": "Zahlbar innerhalb von 14 Tagen ohne Abzug.",
    "timeToPay": 14,
    "discount": 0,
    "addressCountry": { "id": 1, "objectName": "StaticCountry" },
    "status": "100",
    "taxRate": 19,
    "taxRule": { "id": "1", "objectName": "TaxRule" },
    "taxText": "Umsatzsteuer 19%",
    "taxType": "default",
    "invoiceType": "RE",
    "currency": "EUR"
  },
  "invoicePosSave": [
    {
      "objectName": "InvoicePos",
      "mapAll": true,
      "quantity": 8,
      "price": 95,
      "name": "Beratung",
      "text": "Strategieworkshop am 12.11.2026",
      "unity": { "id": 9, "objectName": "Unity" },
      "taxRate": 19
    }
  ],
  "invoicePosDelete": null,
  "discountSave": [],
  "discountDelete": null,
  "takeDefaultAddress": true
}
```

- `status: "100"` = Entwurf. Nicht ändern.
- `deliveryDate` = Leistungsdatum. Liegt es nach `invoiceDate`, verlangt sevDesk `invoiceType: "AR"`.
- Kleinunternehmer: `taxRule` id `11`, `taxRate: 0`, `taxText: "Kein Ausweis der Umsatzsteuer gem. §19 UStG"`, Positionen `taxRate: 0`.
- `price` ist netto. Die Einheiten-ID (`unity`) aus `GET /Unity` nehmen, nicht raten.
- Antwort enthält `objects.invoice.id` und `invoiceNumber`.

Rechnung aus Auftrag/Angebot: `POST /Invoice/Factory/createInvoiceFromOrder` mit `{"order": {"id": …, "objectName": "Order"}}`.
Mahnung: `POST /Invoice/Factory/createInvoiceReminder` (Query `invoice[id]`, `invoice[objectName]=Invoice`) erzeugt einen Mahnungsentwurf.

## Zahlung verbuchen

`PUT /Invoice/{id}/bookAmount`

```json
{
  "amount": 904.40,
  "date": "17.11.2026",
  "type": "N",
  "checkAccount": { "id": 4, "objectName": "CheckAccount" },
  "checkAccountTransaction": { "id": 5512, "objectName": "CheckAccountTransaction" },
  "createFeed": true
}
```

`type`: `N` normal, `CB` Skonto, `CF` Währungsdifferenz, `O` sonstige Verrechnung, `OF` sonstiger Abzug, `MTC` Teilzahlung mit Mahnkosten. Beleg (Ausgabe) verbuchen: `PUT /Voucher/{id}/bookAmount` mit gleicher Struktur.

## Beleg anlegen

1. Datei hochladen: `POST /Voucher/Factory/uploadTempFile` (multipart, Feld `file`) → `objects.filename`
2. `POST /Voucher/Factory/saveVoucher`:

```json
{
  "voucher": {
    "objectName": "Voucher",
    "mapAll": true,
    "voucherDate": "03.11.2026",
    "supplierName": "Amazon",
    "description": "Druckerpatronen",
    "status": 50,
    "creditDebit": "C",
    "voucherType": "VOU",
    "taxRule": { "id": "9", "objectName": "TaxRule" }
  },
  "voucherPosSave": [
    {
      "objectName": "VoucherPos",
      "mapAll": true,
      "accountDatev": { "id": 0, "objectName": "AccountDatev" },
      "taxRate": 19,
      "net": false,
      "sumGross": 49.90,
      "comment": "Druckerpatronen"
    }
  ],
  "voucherPosDelete": null,
  "filename": "AUS-SCHRITT-1"
}
```

- `status: 50` = Entwurf, `creditDebit: "C"` = Ausgabe, `"D"` = Einnahme.
- **Version 2.0:** `taxRule` wie oben, `accountDatev`-ID über `GET /ReceiptGuidance/forExpense` passend zur Kategorie wählen.
- **Version 1.0:** statt `taxRule` → `"taxType": "default"` und je Position `"accountingType": {"id": …, "objectName": "AccountingType"}` (IDs über `GET /AccountingType`).
- Ist die Kategorie unklar: Beleg trotzdem als Entwurf mit Datei anlegen und dem Menschen sagen, dass er die Kategorie in sevDesk wählt. Klappt `saveVoucher` gar nicht: Datei per Drag-and-drop in sevDesk unter Belege hochladen lassen.
