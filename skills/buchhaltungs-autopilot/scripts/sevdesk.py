#!/usr/bin/env python3
"""Kleiner Client für die sevDesk-API (ohne Zusatzpakete).

API-Schlüssel: Umgebungsvariable SEVDESK_API_KEY oder Datei
~/.config/sevdesk-skill/api-key. Den Schlüssel nie ausgeben.

Befehle:
  key-speichern              Schlüssel von stdin speichern (chmod 600)
  check                      Verbindung und Buchhaltungsversion prüfen
  kontakt NAME               Kontakte suchen (Name enthält NAME)
  offen                      offene Rechnungen (inkl. teilbezahlt) mit Tagen seit Fälligkeit
  zahlungsmoral [MONATE]     Ø Tage bis Zahlung pro Kunde (Standard: 12 Monate)
  konten                     Bankkonten mit ID
  umsaetze [TAGE]            ungebuchte Kontoumsätze der letzten TAGE (Standard 60)
  abgleich [TAGE]            Vorschläge: Umsatz ↔ offene Rechnung, Rest = Beleg fehlt
  beleg DATEI                Datei als Temp-Datei hochladen (gibt filename für saveVoucher zurück)
  pdf RECHNUNGS-ID ZIEL      Rechnungs-PDF speichern
  request METHODE PFAD [--data DATEI|-] [--query k=v ...]

Basis-URL: https://my.sevdesk.de/api/v1 . Header: Authorization: <Schlüssel> (ohne Bearer).
"""
import base64
import json
import mimetypes
import os
import re
import sys
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = os.environ.get("SEVDESK_BASE_URL", "https://my.sevdesk.de/api/v1")
KEY_FILE = Path.home() / ".config" / "sevdesk-skill" / "api-key"
STATUS = {"50": "Deaktiviert", "100": "Entwurf", "200": "Offen", "750": "Teilbezahlt", "1000": "Bezahlt"}


def api_key():
    key = os.environ.get("SEVDESK_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text().strip()
    if not key:
        sys.exit("FEHLER: Kein API-Schlüssel. Setze SEVDESK_API_KEY oder führe "
                 "'sevdesk.py key-speichern' aus (Schlüssel über stdin).")
    return key


def call(method, path, body=None, query=None, raw=None, content_type=None, accept="application/json"):
    url = BASE + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    headers = {"Authorization": api_key(), "Accept": accept}
    data = None
    if raw is not None:
        data, headers["Content-Type"] = raw, content_type
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    for attempt in range(4):
        time.sleep(0.25)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
                if accept != "application/json":
                    return payload
                return json.loads(payload) if payload else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(2 * (attempt + 1))
                continue
            sys.exit(f"FEHLER {e.code} bei {method} {path}: {e.read().decode(errors='replace')[:2000]}")
        except urllib.error.URLError as e:
            sys.exit(f"FEHLER: sevDesk nicht erreichbar ({e.reason}). Ist Netzwerkzugriff erlaubt?")


def objects(path, query=None, limit=1000):
    q = dict(query or {})
    q.setdefault("limit", limit)
    res = call("GET", path, query=q)
    return res.get("objects", []) if isinstance(res, dict) else []


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def eur(x):
    return f"{num(x):,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def dt(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s)[:19]).date()
    except ValueError:
        return None


def contact_name(c):
    if not c:
        return ""
    return c.get("name") or " ".join(x for x in (c.get("surename"), c.get("familyname")) if x) or str(c.get("id", ""))


def cmd_key_speichern(_):
    key = sys.stdin.read().strip()
    if not key:
        sys.exit("FEHLER: Kein Schlüssel auf stdin.")
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_text(key + "\n")
    os.chmod(KEY_FILE, 0o600)
    print(f"Gespeichert in {KEY_FILE}")


def cmd_check(_):
    print(json.dumps(call("GET", "/Tools/bookkeepingSystemVersion"), ensure_ascii=False))


def cmd_kontakt(args):
    name = " ".join(args).lower()
    if not name:
        sys.exit("Aufruf: kontakt NAME")
    treffer = [c for c in objects("/Contact", {"depth": 1}) if name in contact_name(c).lower()]
    for c in treffer[:25]:
        print(f"{c['id']}\t{contact_name(c)}\tKundennr. {c.get('customerNumber') or '-'}")
    if not treffer:
        print("Kein Kontakt gefunden.")


def offene_rechnungen():
    rows = objects("/Invoice", {"status": 200, "embed": "contact"}) + objects("/Invoice", {"status": 750, "embed": "contact"})
    out = []
    for r in rows:
        inv = dt(r.get("invoiceDate"))
        faellig = inv + timedelta(days=int(num(r.get("timeToPay")) or 14)) if inv else None
        offen = num(r.get("sumGross")) - num(r.get("paidAmount"))
        out.append({
            "id": r["id"], "nummer": r.get("invoiceNumber"), "kunde": contact_name(r.get("contact")),
            "datum": str(inv or ""), "faellig": str(faellig or ""),
            "tage_ueber": max(0, (date.today() - faellig).days) if faellig else 0,
            "offen": round(offen, 2), "status": STATUS.get(str(r.get("status")), r.get("status")),
        })
    return sorted(out, key=lambda x: -x["tage_ueber"])


def cmd_offen(_):
    rows = offene_rechnungen()
    if not rows:
        print("Keine offenen Rechnungen.")
        return
    print("Nummer\tKunde\tDatum\tFällig\tTage über\tOffen\tStatus\tID")
    for r in rows:
        print(f"{r['nummer']}\t{r['kunde']}\t{r['datum']}\t{r['faellig']}\t{r['tage_ueber']}\t{eur(r['offen'])}\t{r['status']}\t{r['id']}")
    print(f"\nSumme offen: {eur(sum(r['offen'] for r in rows))} ({len(rows)} Rechnungen), "
          f"davon überfällig: {eur(sum(r['offen'] for r in rows if r['tage_ueber'] > 0))}")


def cmd_zahlungsmoral(args):
    monate = int(args[0]) if args else 12
    grenze = date.today() - timedelta(days=30 * monate)
    proKunde = {}
    for r in objects("/Invoice", {"status": 1000, "embed": "contact"}):
        inv, pay = dt(r.get("invoiceDate")), dt(r.get("payDate"))
        if not inv or not pay or inv < grenze:
            continue
        ziel = int(num(r.get("timeToPay")) or 14)
        k = contact_name(r.get("contact"))
        proKunde.setdefault(k, []).append(((pay - inv).days, (pay - inv).days - ziel))
    if not proKunde:
        print("Keine bezahlten Rechnungen im Zeitraum.")
        return
    print("Kunde\tRechnungen\tØ Tage bis Zahlung\tØ Tage über Ziel\tSchlechteste")
    for k, v in sorted(proKunde.items(), key=lambda kv: -sum(x[0] for x in kv[1]) / len(kv[1])):
        print(f"{k}\t{len(v)}\t{sum(x[0] for x in v) / len(v):.0f}\t{sum(x[1] for x in v) / len(v):.0f}\t{max(x[0] for x in v)}")


def cmd_konten(_):
    for a in objects("/CheckAccount"):
        print(f"{a['id']}\t{a.get('name')}\t{a.get('type')}\tStatus {a.get('status')}")


def ungebuchte_umsaetze(tage):
    grenze = date.today() - timedelta(days=tage)
    out = []
    for t in objects("/CheckAccountTransaction", {"embed": "checkAccount"}, limit=1000):
        d = dt(t.get("valueDate") or t.get("entryDate"))
        if str(t.get("status")) != "100" or (d and d < grenze):
            continue
        out.append({"id": t["id"], "datum": str(d or ""), "betrag": round(num(t.get("amount")), 2),
                    "name": t.get("payeePayerName") or "", "zweck": (t.get("paymtPurpose") or "")[:140],
                    "konto": (t.get("checkAccount") or {}).get("id")})
    return out


def cmd_umsaetze(args):
    rows = ungebuchte_umsaetze(int(args[0]) if args else 60)
    print(json.dumps(rows, ensure_ascii=False, indent=2))


def cmd_abgleich(args):
    umsaetze = ungebuchte_umsaetze(int(args[0]) if args else 60)
    rechnungen = offene_rechnungen()
    vorschlaege, rest_ein, rest_aus, benutzt = [], [], [], set()
    for u in umsaetze:
        if u["betrag"] <= 0:
            rest_aus.append(u)
            continue
        best = None
        for r in rechnungen:
            if r["id"] in benutzt:
                continue
            gleich = abs(r["offen"] - u["betrag"]) < 0.01
            nr = r["nummer"] and re.search(re.escape(str(r["nummer"])), u["zweck"] + " " + u["name"], re.I)
            name = r["kunde"] and r["kunde"].split()[0].lower() in (u["name"] + " " + u["zweck"]).lower()
            score = (3 if gleich else 0) + (3 if nr else 0) + (1 if name else 0)
            if score >= 3 and (not best or score > best[0]):
                best = (score, r)
        if best:
            benutzt.add(best[1]["id"])
            vorschlaege.append({"sicherheit": "hoch" if best[0] >= 6 else "mittel", "umsatz": u, "rechnung": best[1]})
        else:
            rest_ein.append(u)
    print(json.dumps({"zuordnungen": vorschlaege, "eingang_ohne_rechnung": rest_ein,
                      "ausgang_beleg_fehlt": rest_aus}, ensure_ascii=False, indent=2))


def cmd_beleg(args):
    if not args:
        sys.exit("Aufruf: beleg DATEI")
    p = Path(args[0])
    boundary = uuid.uuid4().hex
    ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{p.name}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n").encode() + p.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    res = call("POST", "/Voucher/Factory/uploadTempFile", raw=body, content_type=f"multipart/form-data; boundary={boundary}")
    obj = res.get("objects", res)
    print(json.dumps({"filename": obj.get("filename") if isinstance(obj, dict) else obj}, ensure_ascii=False))


def cmd_pdf(args):
    if len(args) != 2:
        sys.exit("Aufruf: pdf RECHNUNGS-ID ZIEL")
    res = call("GET", f"/Invoice/{args[0]}/getPdf", query={"download": "true", "preventSendBy": "true"})
    obj = res.get("objects", res)
    content = obj.get("content") if isinstance(obj, dict) else None
    if not content:
        sys.exit("FEHLER: Kein PDF-Inhalt in der Antwort.")
    Path(args[1]).write_bytes(base64.b64decode(content) if obj.get("base64encoded", True) else content.encode())
    print(f"Gespeichert: {args[1]}")


def cmd_request(args):
    if len(args) < 2:
        sys.exit("Aufruf: request METHODE PFAD [--data DATEI|-] [--query k=v ...]")
    method, path, rest = args[0].upper(), args[1], args[2:]
    body, query, i = None, {}, 0
    while i < len(rest):
        if rest[i] == "--data":
            body = json.load(sys.stdin) if rest[i + 1] == "-" else json.loads(Path(rest[i + 1]).read_text())
        elif rest[i] == "--query":
            k, _, v = rest[i + 1].partition("=")
            query[k] = v
        else:
            sys.exit(f"Unbekannt: {rest[i]}")
        i += 2
    print(json.dumps(call(method, path, body=body, query=query or None), ensure_ascii=False, indent=2))


BEFEHLE = {"key-speichern": cmd_key_speichern, "check": cmd_check, "kontakt": cmd_kontakt, "offen": cmd_offen,
           "zahlungsmoral": cmd_zahlungsmoral, "konten": cmd_konten, "umsaetze": cmd_umsaetze,
           "abgleich": cmd_abgleich, "beleg": cmd_beleg, "pdf": cmd_pdf, "request": cmd_request}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in BEFEHLE:
        print(__doc__)
        sys.exit(1)
    BEFEHLE[sys.argv[1]](sys.argv[2:])
