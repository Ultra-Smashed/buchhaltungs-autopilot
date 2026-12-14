"""Lexware- und sevDesk-Pfade gegen einen lokalen Fake-Server (kein echtes Konto nötig)."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "buchhaltungs-autopilot" / "scripts"

LEX_LIST = {
    "purchaseinvoice": [
        {"id": "p1", "voucherDate": "2027-03-03T00:00:00.000+01:00", "totalAmount": 412.5, "contactName": "Meta Platforms Ireland", "voucherStatus": "open"},
        {"id": "p2", "voucherDate": "2027-02-10T00:00:00.000+01:00", "totalAmount": 99.0, "contactName": "Telekom", "voucherStatus": "paid"},
    ],
    "invoice": [{"id": "i1", "voucherDate": "2027-03-15T00:00:00.000+01:00", "totalAmount": 1904.0, "contactName": "Weber", "voucherStatus": "paid"}],
}
LEX_DET = {"p1": {"voucherNumber": "FBADS-1", "totalGrossAmount": 412.5, "totalTaxAmount": 65.86, "remark": "",
                  "voucherItems": [{"taxRatePercent": 19, "categoryId": "c1"}]}}
SEV_TX = [{"id": "t1", "valueDate": "2027-03-14T00:00:00+01:00", "amount": "-340.00", "payeePayerName": "Coworking Mitte", "paymtPurpose": "Raummiete", "status": "100", "checkAccount": {"id": 1}},
          {"id": "t2", "valueDate": "2027-03-15T00:00:00+01:00", "amount": "1904.00", "payeePayerName": "Weber", "paymtPurpose": "RE-1", "status": "100", "checkAccount": {"id": 1}}]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/v1/voucherlist":
            body = {"content": [] if q.get("voucherStatus") == "unchecked" else LEX_LIST.get(q["voucherType"], []), "last": True}
        elif u.path.startswith("/v1/vouchers/"):
            body = LEX_DET[u.path.rsplit("/", 1)[1]]
        elif u.path == "/api/v1/CheckAccountTransaction":
            body = {"objects": SEV_TX}
        else:
            self.send_response(404); self.end_headers(); return
        data = json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(data)


class Fake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        port = cls.srv.server_address[1]
        cls.env = dict(os.environ, AUTOPILOT_HOME=tempfile.mkdtemp(), HOME=tempfile.mkdtemp(),
                       LEXWARE_BASE_URL=f"http://127.0.0.1:{port}", LEXWARE_API_KEY="x",
                       SEVDESK_BASE_URL=f"http://127.0.0.1:{port}/api/v1", SEVDESK_API_KEY="x")

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def cli(self, *args):
        p = subprocess.run([sys.executable, str(SCRIPTS / "autopilot.py"), *args], capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_belege_monat_lexware(self):
        res = self.cli("belege-monat", "--system", "lexware", "--monat", "2027-03")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["steuer"], 65.86)
        self.assertEqual(res[0]["steuersaetze"], [19])

    def test_kassensturz_lexware(self):
        res = self.cli("kassensturz", "--system", "lexware", "--monat", "2027-03")
        self.assertEqual(res["einnahmen"], 1904.0)
        self.assertEqual(res["ausgaben"], 412.5)
        self.assertEqual(res["ausgaben_vormonat"], 99.0)

    def test_belegjagd_lexware_csv(self):
        csv = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        csv.write("Buchungstag;Betrag;Empfänger;Verwendungszweck\n03.03.2027;-412,50;Meta Platforms Ireland;Ads\n14.03.2027;-340,00;Coworking Mitte;Raummiete\n")
        csv.close()
        res = self.cli("belegjagd", "--system", "lexware", "--csv", csv.name, "--tage", "10000")
        self.assertEqual(res["mit_beleg"], 1)
        self.assertEqual(res["fehlt"][0]["name"], "Coworking Mitte")

    def test_belegjagd_sevdesk(self):
        res = self.cli("belegjagd", "--system", "sevdesk", "--tage", "10000")
        self.assertEqual(res["ohne_beleg"], 1)
        self.assertEqual(res["fehlt"][0]["betrag"], -340.0)


if __name__ == "__main__":
    unittest.main()
