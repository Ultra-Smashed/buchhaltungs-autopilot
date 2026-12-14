# Umsatzsteuer-Check: Regeln und Grenzen

`autopilot.py ust-check` prüft die Eingangsbelege eines Monats auf typische Fehler, bevor die Voranmeldung rausgeht. Es sind **Prüfhinweise**, keine Steuerberatung. Der Autopilot bucht nichts um.

## Was geprüft wird

| Regel (`art`) | Wann sie anschlägt | Was der Mensch tun sollte |
|---|---|---|
| `reverse_charge` | Anbieter, der Leistungen meist aus dem Ausland ohne deutsche Umsatzsteuer abrechnet (z. B. Meta Platforms Ireland, Google Ireland, LinkedIn Ireland, AWS, OpenAI, Canva), aber auf dem Beleg ist Vorsteuer gebucht | Rechnung ansehen. Steht keine deutsche USt drauf, den Beleg als Leistung nach § 13b UStG buchen (Steuerschuldnerschaft des Leistungsempfängers) |
| `reverse_charge_info` | Derselbe Anbietertyp, ohne Vorsteuer gebucht | Prüfen, ob die Kategorie eine §-13b-Kategorie ist. Sonst fehlt die Umsatzsteuer in der Voranmeldung |
| `kleinunternehmer_vorsteuer` | Kleinunternehmer, aber Vorsteuer gebucht | Brutto ohne Vorsteuer buchen |
| `steuersatz` | Steuersatz nicht 0, 7 oder 19 %, oder Steuerbetrag passt zu keinem Satz | Beleg ansehen. Mehrere Sätze auf einem Beleg (Restaurant, Supermarkt) sind normal |
| `bewirtung` | Restaurant, Café o. ä., aber keine Notiz mit „Anlass“ | Anlass und Teilnehmer eintragen (siehe `bewirtung.md`) |
| `doppelt` | Gleicher Lieferant, gleicher Betrag und gleiche Rechnungsnummer bzw. gleiches Datum | Einen der beiden Belege prüfen und ggf. löschen (macht der Mensch) |
| `ungeprueft` | Beleg ist noch ungeprüft | In der Buchhaltung prüfen, sonst fehlt er in der Voranmeldung |
| `lieferant` | Beleg ohne Lieferant | ergänzen |

Die Liste der Auslandsanbieter steht in `scripts/autopilot.py` (`AUSLAND`) und ist bewusst kurz. Erkennt der Autopilot beim Ansehen einer Rechnung einen weiteren Anbieter ohne deutsche USt (Hinweis „Reverse Charge“, „Steuerschuldnerschaft des Leistungsempfängers“, ausländische USt-ID), behandle ihn genauso, auch wenn er nicht in der Liste steht.

## Was nicht geprüft wird

- Ob eine Ausgabe überhaupt betrieblich ist
- Kleinbetragsrechnungen, Pflichtangaben einer Rechnung, E-Rechnungs-Pflicht
- Ausgangsrechnungen, innergemeinschaftliche Lieferungen, Fernverkäufe
- Ob die Voranmeldung rechnerisch stimmt. Das macht Lexware bzw. sevDesk selbst.

Bei allem, was über einen Prüfhinweis hinausgeht: Steuerberater.
