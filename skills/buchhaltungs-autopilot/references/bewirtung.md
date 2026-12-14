# Bewirtungsbelege

Bei geschäftlichen Bewirtungen will das Finanzamt wissen, **wer dabei war und warum**. Fehlen diese Angaben, werden die Kosten oft nicht anerkannt. Der Autopilot ergänzt sie aus dem Kalender, wenn es dort eindeutig steht.

## Erkennen

Beleg von Restaurant, Café, Bar, Catering oder Lieferdienst, Betrag typischerweise über 15 €. Supermarkt und Bäckerei ohne Bewirtungsanlass: nicht als Bewirtung behandeln.

## Im Kalender suchen

1. Termine am Tag des Belegs, Uhrzeit vom Beleg ±2 Stunden, sonst der ganze Tag.
2. Passend ist ein Termin mit Ort oder Titel wie Essen, Lunch, Dinner, Mittag, Abendessen, Kaffee, oder mit dem Namen des Restaurants.
3. Teilnehmer: die Gäste des Termins (Namen, bei Firmen-Adressen auch die Firma). Den Menschen selbst als Gastgeber dazuschreiben.
4. Anlass: aus Titel und Beschreibung, sachlich, z. B. „Projektbesprechung Relaunch mit Weber Design“.

Eindeutig ist es nur, wenn genau ein Termin passt. Bei null oder mehreren Terminen: nichts eintragen, auf die Liste („Bewirtung Trattoria Roma 05.03., 86,40 €: Anlass und Teilnehmer bitte eintragen“). Private Termine (Familie, Freunde ohne Firmenbezug) nie als geschäftlichen Anlass eintragen, dann ebenfalls auf die Liste.

## Eintragen

Format, damit der Umsatzsteuer-Check es erkennt:

```
Anlass: Projektbesprechung Relaunch · Teilnehmer: Anna Weber (Weber Design), Christopher Thanisch · Ort: Trattoria Roma
```

- Lexware: in die Bemerkung des Belegs (`remark`). Bei Belegen, die noch ungeprüft sind, geht das erst, wenn Lexware sie ausgelesen hat. Klappt das Schreiben nicht, den Text auf die Liste setzen, damit der Mensch ihn beim Prüfen einfügt.
- sevDesk: in die Beschreibung (`description`) des Beleg-Entwurfs.
- `beleg_weg=mail`: Beim Weiterleiten kann kein Text mitgegeben werden, der ankommt. Deshalb immer auf die Liste: „Bewirtung … : Anlass und Teilnehmer: … (beim Prüfen übernehmen)“.

Was das Finanzamt sonst noch verlangt (z. B. Unterschrift, Angaben auf dem Bewirtungsbeleg selbst), klärt der Mensch mit seinem Steuerberater. Nicht behaupten, dass der Beleg damit vollständig ist.
