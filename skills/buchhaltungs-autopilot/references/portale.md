# Rechnungen aus Portalen holen

Manche Anbieter schicken keine Rechnung per Mail, sie liegt nur im Kundenkonto. Der Autopilot holt sie mit dem Browser. Menüs ändern sich, deshalb sind die Wege unten Startpunkte, keine festen Klickpfade. Findest du den Weg nicht in drei Versuchen, Portal auf die Liste.

## Regeln

- Nur in Konten, die der Mensch in `portale` freigegeben hat, und nur, wenn der Browser dort schon angemeldet ist.
- Nie ein Passwort, einen Code oder Zahlungsdaten eingeben. Nichts kaufen, kündigen oder ändern.
- Nur Rechnungen der letzten 3 Tage (Bestellportale) bzw. des Vormonats (Monatsrechnungen). Bereits geholte über `autopilot.py neu portal:…` überspringen.
- Datei speichern als `JJJJ-MM-TT_Anbieter_Betrag.pdf` in `ablage/eingang/`.

## Startpunkte

| Portal (`portale`) | Wo die Rechnung meist liegt | Wann prüfen |
|---|---|---|
| `amazon` | Konto → Meine Bestellungen → bei der Bestellung „Rechnung“. Bei Marktplatz-Händlern stellt manchmal der Händler die Rechnung erst später bereit. Amazon Business: Bestellungen bzw. Rechnungen im Business-Konto | jede Nacht, Bestellungen der letzten 3 Tage |
| `google-ads` | Google Ads → Abrechnung → Dokumente | in den ersten 5 Tagen des Monats |
| `meta` | Meta Business Suite bzw. Werbeanzeigenmanager → Abrechnung → Zahlungsaktivität, je Zahlung „Beleg“ bzw. Quittung herunterladen | jede Nacht, Zahlungen der letzten 3 Tage |
| `linkedin` | Kampagnen-Manager → Abrechnung | in den ersten 5 Tagen des Monats |
| andere | Name des Portals plus „Rechnungen“ oder „Billing“ im Kundenkonto suchen | wie der Mensch es in der Einrichtung sagt |

Werbeplattformen mit Sitz in Irland rechnen meist ohne deutsche Umsatzsteuer ab (Reverse Charge). Das prüft der Monatsabschluss, nicht die Nachtschicht.

## Wenn es nicht klappt

Auf die Liste, je Portal eine Zeile: „Meta: Browser nicht angemeldet, 2 Zahlungen ohne Beleg“. Beim nächsten Lauf erneut versuchen.
