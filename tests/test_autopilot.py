"""Tests für autopilot.py (ohne Netz). Ausführen: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "buchhaltungs-autopilot" / "scripts"
sys.path.insert(0, str(SCRIPTS))
os.environ["AUTOPILOT_HOME"] = tempfile.mkdtemp()
import autopilot as ap  # noqa: E402

SPARKASSE = '''"Auftragskonto";"Buchungstag";"Valutadatum";"Buchungstext";"Verwendungszweck";"Beguenstigter/Zahlungspflichtiger";"Kontonummer/IBAN";"BIC (SWIFT-Code)";"Betrag";"Waehrung";"Info"
"DE00";"03.03.27";"03.03.27";"FOLGELASTSCHRIFT";"Meta Ads 1234";"Meta Platforms Ireland Ltd";"IE00";"X";"-412,50";"EUR";"Umsatz gebucht"
"DE00";"05.03.27";"05.03.27";"KARTENZAHLUNG";"Restaurant";"Trattoria Roma";"DE01";"X";"-86,40";"EUR";"Umsatz gebucht"
"DE00";"14.03.27";"14.03.27";"LASTSCHRIFT";"Raummiete Workshop";"Coworking Mitte GmbH";"DE02";"X";"-340,00";"EUR";"Umsatz gebucht"
"DE00";"15.03.27";"15.03.27";"GUTSCHRIFT";"RE-2027-031";"Weber Design";"DE03";"X";"1.904,00";"EUR";"Umsatz gebucht"
'''

DKB = '''"Kontonummer:";"DE00 1234";
"Von:";"01.03.2027";

"Buchungsdatum";"Wertstellung";"Status";"Zahlungspflichtige*r";"Zahlungsempfänger*in";"Verwendungszweck";"Umsatztyp";"IBAN";"Betrag (€)"
"14.03.27";"14.03.27";"Gebucht";"Chris";"Coworking Mitte GmbH";"Raummiete";"Ausgang";"DE02";"-340,00"
"20.03.27";"20.03.27";"Gebucht";"Chris";"Adobe Systems Software Ireland";"Creative Cloud";"Ausgang";"IE01";"-71,39"
'''

N26 = '''"Date","Payee","Account number","Transaction type","Payment reference","Amount (EUR)","Amount (Foreign Currency)","Type Foreign Currency","Exchange Rate"
"2027-03-02","Google Ireland Ltd","","MasterCard Payment","Google Ads","-250.00","","",""
"2027-03-09","Amazon EU S.a.r.l.","","MasterCard Payment","Bestellung 302-1","-1,249.90","","",""
'''

SOLLHABEN = '''Buchungstag;Valuta;Auftraggeber/Zahlungsempfänger;Verwendungszweck;Soll;Haben
10.03.2027;10.03.2027;Telekom Deutschland GmbH;Rechnung März;49,95;
11.03.2027;11.03.2027;Kunde AG;RE-1;;1.190,00
'''


def schreib(text, enc="utf-8"):
    f = tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False)
    f.write(text.encode(enc))
    f.close()
    return f.name


class Zahlen(unittest.TestCase):
    def test_zahl(self):
        self.assertEqual(ap.zahl("1.234,56"), 1234.56)
        self.assertEqual(ap.zahl("-12,90"), -12.90)
        self.assertEqual(ap.zahl("1,249.90"), 1249.90)
        self.assertEqual(ap.zahl("−5,00 €"), -5.0)
        self.assertEqual(ap.zahl("340"), 340.0)
        self.assertEqual(ap.zahl(""), 0.0)

    def test_datum(self):
        self.assertEqual(ap.datum("03.03.27"), date(2027, 3, 3))
        self.assertEqual(ap.datum("03.03.2027"), date(2027, 3, 3))
        self.assertEqual(ap.datum("2027-03-03T00:00:00+01:00"), date(2027, 3, 3))
        self.assertIsNone(ap.datum("Gebucht"))


class BankCsv(unittest.TestCase):
    def test_sparkasse_cp1252(self):
        rows = ap.bank_csv(schreib(SPARKASSE, "cp1252"))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["betrag"], -412.50)
        self.assertEqual(rows[0]["name"], "Meta Platforms Ireland Ltd")
        self.assertEqual(rows[3]["betrag"], 1904.00)

    def test_dkb_mit_vorspann(self):
        rows = ap.bank_csv(schreib(DKB))
        self.assertEqual([r["betrag"] for r in rows], [-340.0, -71.39])
        self.assertEqual(rows[0]["datum"], "2027-03-14")

    def test_n26_englisch(self):
        rows = ap.bank_csv(schreib(N26))
        self.assertEqual(rows[1]["betrag"], -1249.90)
        self.assertEqual(rows[0]["name"], "Google Ireland Ltd")

    def test_soll_haben(self):
        rows = ap.bank_csv(schreib(SOLLHABEN))
        self.assertEqual(rows[0]["betrag"], -49.95)
        self.assertEqual(rows[1]["betrag"], 1190.00)


class Belegjagd(unittest.TestCase):
    def test_abgleich(self):
        umsaetze = ap.bank_csv(schreib(SPARKASSE))
        belege = [
            {"id": "b1", "datum": "2027-03-01", "brutto": 412.50, "lieferant": "Meta Platforms Ireland"},
            {"id": "b2", "datum": "2027-03-05", "brutto": 86.40, "lieferant": "Trattoria Roma"},
            {"id": "b3", "datum": "2026-11-01", "brutto": 340.00, "lieferant": "Coworking Mitte"},  # zu alt
        ]
        res = ap.abgleich(umsaetze, belege, tage=45, heute=date(2027, 3, 20))
        self.assertEqual(res["abbuchungen"], 3)
        self.assertEqual(res["mit_beleg"], 2)
        self.assertEqual(res["ohne_beleg"], 1)
        fehlt = res["fehlt"][0]
        self.assertEqual(fehlt["betrag"], -340.0)
        self.assertEqual(fehlt["suchbegriffe"]["betrag_de"], "340,00")

    def test_beleg_nur_einmal(self):
        umsaetze = [{"datum": "2027-03-01", "betrag": -10, "name": "A"}, {"datum": "2027-03-02", "betrag": -10, "name": "A"}]
        belege = [{"id": "x", "datum": "2027-03-01", "brutto": 10, "lieferant": "A"}]
        res = ap.abgleich(umsaetze, belege, tage=45, heute=date(2027, 3, 5))
        self.assertEqual(res["mit_beleg"], 1)
        self.assertEqual(res["ohne_beleg"], 1)

    def test_name_gewinnt(self):
        umsaetze = [{"datum": "2027-03-10", "betrag": -50, "name": "Telekom Deutschland"}]
        belege = [{"id": "falsch", "datum": "2027-03-10", "brutto": 50, "lieferant": "Bäckerei"},
                  {"id": "richtig", "datum": "2027-03-03", "brutto": 50, "lieferant": "Telekom"}]
        res = ap.abgleich(umsaetze, belege, tage=45, heute=date(2027, 3, 12))
        self.assertEqual(res["gefunden"][0]["beleg"]["id"], "richtig")

    def test_abo_beleg_vom_vormonat_schliesst_luecke_nicht(self):
        dez = {"id": "dez", "datum": "2026-12-10", "brutto": 66.45, "lieferant": "Adobe", "nummer": "INV-1210"}
        jan = {"datum": "2027-01-10", "betrag": -66.45, "name": "Adobe", "zweck": "Abo"}
        res = ap.abgleich([jan], [dez], heute=date(2027, 1, 20))
        self.assertEqual((res["mit_beleg"], res["ohne_beleg"]), (0, 1))
        self.assertEqual(res["fehlt"][0]["moeglicher_beleg"]["id"], "dez")
        # ist die Dezember-Abbuchung auch da, gehört der Beleg zu ihr
        res = ap.abgleich([dict(jan, datum="2026-12-10"), jan], [dez], heute=date(2027, 1, 20))
        self.assertEqual(res["gefunden"][0]["umsatz"]["datum"], "2026-12-10")
        self.assertNotIn("moeglicher_beleg", res["fehlt"][0])
        # spät bezahlt, aber mit Rechnungsnummer: passt
        res = ap.abgleich([dict(jan, zweck="Rechnung INV-1210")], [dez], heute=date(2027, 1, 20))
        self.assertEqual(res["mit_beleg"], 1)


class Ruecklage(unittest.TestCase):
    def test_rechnung(self):
        r = ap.ruecklage(umsatzsteuer=3800, vorsteuer=900, gewinn_jahr=20000, satz=30, bereits=4000)
        self.assertEqual(r["umsatzsteuer_zahllast"], 2900)
        self.assertEqual(r["einkommensteuer_ruecklage_jahr"], 6000)
        self.assertEqual(r["einkommensteuer_noch_zuruecklegen"], 2000)
        self.assertEqual(r["jetzt_zuruecklegen"], 4900)

    def test_kleinunternehmer_und_erstattung(self):
        self.assertEqual(ap.ruecklage(500, 100, 1000, kleinunternehmer=True)["umsatzsteuer_zahllast"], 0)
        r = ap.ruecklage(100, 500, 0)
        self.assertTrue(r["umsatzsteuer_erstattung"])
        self.assertEqual(r["jetzt_zuruecklegen"], 0)


class UstCheck(unittest.TestCase):
    def test_regeln(self):
        belege = [
            {"id": 1, "datum": "2027-03-03", "lieferant": "Meta Platforms Ireland Ltd", "brutto": 412.50, "steuer": 65.86, "steuersaetze": [19]},
            {"id": 2, "datum": "2027-03-05", "lieferant": "Trattoria Roma", "brutto": 86.40, "steuer": 13.79, "steuersaetze": [19]},
            {"id": 3, "datum": "2027-03-06", "lieferant": "Druckerei", "brutto": 116.00, "steuer": 16.00, "steuersaetze": [16]},
            {"id": 4, "datum": "2027-03-07", "lieferant": "Telekom", "brutto": 49.95, "steuer": 7.98, "nummer": "R1"},
            {"id": 5, "datum": "2027-03-07", "lieferant": "Telekom", "brutto": 49.95, "steuer": 7.98, "nummer": "R1"},
            {"id": 6, "datum": "2027-03-08", "lieferant": "Google Ireland Ltd", "brutto": 250, "steuer": 0, "steuersaetze": [0]},
        ]
        res = ap.ust_check(belege)
        arten = {(h["id"], h["art"]) for h in res["hinweise"]}
        self.assertIn((1, "reverse_charge"), arten)
        self.assertIn((2, "bewirtung"), arten)
        self.assertIn((3, "steuersatz"), arten)
        self.assertIn((5, "doppelt"), arten)
        self.assertIn((6, "reverse_charge_info"), arten)
        self.assertNotIn((4, "doppelt"), arten)
        self.assertNotIn((4, "steuersatz"), arten)  # 7,98 auf 41,97 netto = 19 %

    def test_kleinunternehmer(self):
        res = ap.ust_check([{"id": 1, "lieferant": "Telekom", "brutto": 49.95, "steuer": 7.98}], kleinunternehmer=True)
        self.assertEqual(res["hinweise"][0]["art"], "kleinunternehmer_vorsteuer")

    def test_bewirtung_mit_anlass_ok(self):
        res = ap.ust_check([{"id": 1, "lieferant": "Trattoria Roma", "brutto": 86.4, "steuer": 13.79,
                             "notiz": "Anlass: Projekt Relaunch; Teilnehmer: Anna Weber"}])
        self.assertEqual(res["hinweise"], [])


class Kassensturz(unittest.TestCase):
    def test_vergleich(self):
        akt = {"einnahmen_brutto": 11900, "ausgaben_brutto": 3200, "lieferanten": {"Meta": 1200, "Telekom": 50}}
        vor = {"einnahmen_brutto": 9520, "ausgaben_brutto": 2300, "lieferanten": {"Meta": 400, "Telekom": 50}}
        r = ap.kassensturz(akt, vor)
        self.assertEqual(r["ergebnis"], 8700)
        self.assertEqual(r["einnahmen_veraenderung_prozent"], 25.0)
        self.assertEqual(r["auffaellige_ausgaben"][0]["lieferant"], "Meta")
        self.assertEqual(len(r["auffaellige_ausgaben"]), 1)

    def test_vormonat(self):
        self.assertEqual(ap.vormonat("2027-01"), "2026-12")
        self.assertEqual(ap._monat_grenzen("2027-02")[1], date(2027, 2, 28))


class ZustandUndNachricht(unittest.TestCase):
    def run_cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(SCRIPTS / "autopilot.py"), *args], input=stdin,
                              capture_output=True, text=True, env=os.environ).stdout

    def test_merken_und_neu(self):
        self.run_cli("merken", "m1", "m2")
        self.assertEqual(self.run_cli("neu", "m1", "m3").split(), ["m3"])

    def test_config(self):
        out = json.loads(self.run_cli("config", "setzen", "system=lexware", "portale=amazon, meta", "kleinunternehmer=nein", "est_satz=35"))
        self.assertEqual(out["system"], "lexware")
        self.assertEqual(out["portale"], ["amazon", "meta"])
        self.assertIs(out["kleinunternehmer"], False)
        self.assertEqual(out["est_satz"], 35)

    def test_nachricht(self):
        txt = ap.nachricht({"belege": 12, "fehlen": 2, "ueberfaellig": 1, "fuer_dich": ["Beleg Coworking 340,00 € holen"]})
        self.assertTrue(txt.startswith("Buchhaltung erledigt · 12 Belege erfasst · 2 fehlen · 1 Rechnung überfällig"))
        self.assertIn("Für dich (1):", txt)
        self.assertIn("1 Beleg erfasst", ap.nachricht({"belege": 1}))


if __name__ == "__main__":
    unittest.main()
