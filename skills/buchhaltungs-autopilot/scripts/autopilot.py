#!/usr/bin/env python3
"""Buchhaltungs-Autopilot: Hilfsbefehle für die geplanten Schichten (ohne Zusatzpakete).

Rechnen, Abgleichen und Merken passiert hier im Code, nicht im Kopf. Die API-Aufrufe
laufen über lexware.py bzw. sevdesk.py im selben Ordner (gleiche Schlüssel-Dateien wie
beim Lexware- und sevDesk-Skill).

Zustand: ~/.config/buchhaltungs-autopilot/ (config.json, erledigt.json, protokoll/)
Anderer Ort: Umgebungsvariable AUTOPILOT_HOME.

Befehle:
  config [zeigen]                      Einstellungen anzeigen
  config setzen KEY=WERT [...]          Einstellungen speichern (Listen mit Komma)
  neu ID [ID ...]                       gibt nur die IDs aus, die noch nicht erledigt sind
  merken ID [ID ...] [--art mail]       IDs als erledigt merken (z. B. Mail-IDs)
  belegjagd --system lexware --csv DATEI [--tage 45]
  belegjagd --system sevdesk [--tage 45]
  belegjagd --umsaetze DATEI --belege DATEI [--tage 45]
                                        Abbuchungen ohne Beleg finden (JSON-Ausgabe)
  belege-monat --system lexware|sevdesk --monat JJJJ-MM
                                        Eingangsbelege des Monats, einheitlich als JSON
  kassensturz --system lexware|sevdesk --monat JJJJ-MM
  kassensturz --werte DATEI             (JSON mit monat/vormonat, z. B. aus dem Connector)
  ruecklage --umsatzsteuer X --vorsteuer Y --gewinn-jahr Z [--satz 30] [--bereits W]
            [--kleinunternehmer]        Steuer-Rücklage (Schätzung, keine Steuerberatung)
  ust-check DATEI|- [--kleinunternehmer]
                                        Prüfhinweise zu Eingangsbelegen (JSON-Liste)
  csv DATEI                             Bank-CSV einlesen und normalisiert ausgeben (Test)
  protokoll SCHICHT                     JSON von stdin als Protokoll speichern
  nachricht                             Morgen-Nachricht aus JSON (stdin) bauen
"""
import csv
import io
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

HOME = Path(os.environ.get("AUTOPILOT_HOME", Path.home() / ".config" / "buchhaltungs-autopilot"))
HERE = Path(__file__).resolve().parent

STANDARD = {
    "system": "",                 # lexware | sevdesk
    "beleg_adresse": "",          # Belegempfang-Adresse von Lexware bzw. sevDesk
    "beleg_weg": "mail",          # mail (weiterleiten) | upload (API)
    "portale": [],                # z. B. amazon, google-ads, meta
    "kalender": True,
    "steuerberater_mail": "",
    "steuerberater_zugang": False,  # hat der Steuerberater eigenen Zugang zur Buchhaltung?
    "kleinunternehmer": False,
    "ust_rhythmus": "quartal",    # monat | quartal | jahr
    "est_satz": 30,               # Prozent vom Gewinn als Rücklage für Einkommensteuer (Schätzung)
    "bank_weg": "",               # api (sevDesk) | browser | csv
    "bank_csv_ordner": "",
    "ablage": str(Path.home() / "Buchhaltung"),
    "erinnerung_ab_tagen": 3,
    "mahnung_ab_tagen": 30,
}


# ---------------------------------------------------------------- Zustand

def _load(name, default):
    p = HOME / name
    if p.exists():
        try:
            return json.loads(p.read_text())
        except json.JSONDecodeError:
            return default
    return default


def _save(name, data):
    HOME.mkdir(parents=True, exist_ok=True)
    p = HOME / name
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    os.chmod(p, 0o600)


def config():
    cfg = dict(STANDARD)
    cfg.update(_load("config.json", {}))
    return cfg


def _wert(key, text):
    if isinstance(STANDARD.get(key), bool):
        return text.strip().lower() in ("1", "ja", "true", "an", "yes")
    if isinstance(STANDARD.get(key), int):
        return int(float(text.replace(",", ".")))
    if isinstance(STANDARD.get(key), list):
        return [t.strip() for t in text.split(",") if t.strip()]
    return text.strip()


def cmd_config(args):
    if not args or args[0] == "zeigen":
        print(json.dumps(config(), ensure_ascii=False, indent=2))
        return
    if args[0] != "setzen" or len(args) < 2:
        sys.exit("Aufruf: config [zeigen] | config setzen KEY=WERT [...]")
    cfg = _load("config.json", {})
    for paar in args[1:]:
        key, sep, val = paar.partition("=")
        if not sep or key not in STANDARD:
            sys.exit(f"Unbekannte Einstellung: {key}. Erlaubt: {', '.join(STANDARD)}")
        cfg[key] = _wert(key, val)
    _save("config.json", cfg)
    print(json.dumps(config(), ensure_ascii=False, indent=2))


def cmd_neu(args):
    erledigt = set(_load("erledigt.json", {}).get("ids", []))
    for i in args:
        if i not in erledigt:
            print(i)


def cmd_merken(args):
    art = "mail"
    if "--art" in args:
        k = args.index("--art")
        art = args[k + 1]
        args = args[:k] + args[k + 2:]
    data = _load("erledigt.json", {"ids": [], "arten": {}})
    ids = data.setdefault("ids", [])
    arten = data.setdefault("arten", {})
    neu = 0
    for i in args:
        if i not in ids:
            ids.append(i)
            arten[i] = [art, date.today().isoformat()]
            neu += 1
    # nicht unendlich wachsen lassen
    if len(ids) > 20000:
        for alt in ids[:-20000]:
            arten.pop(alt, None)
        data["ids"] = ids[-20000:]
    _save("erledigt.json", data)
    print(f"{neu} neu gemerkt, {len(data['ids'])} insgesamt.")


# ---------------------------------------------------------------- Zahlen und Datumswerte

def zahl(text):
    """'1.234,56' / '-12,90' / '1,234.56' / '12.90 EUR' / '−5,00' -> float."""
    if isinstance(text, (int, float)):
        return float(text)
    s = str(text or "").strip().replace("−", "-").replace("€", "").replace("EUR", "").replace(" ", "")
    s = s.replace(" ", "")
    if not s:
        return 0.0
    neg = s.startswith("-") or s.endswith("-") or (s.startswith("(") and s.endswith(")"))
    s = s.strip("-+()")
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return 0.0
    return -v if neg else v


def datum(text):
    s = str(text or "").strip()
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    s = s.split()[0]
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def eur(x):
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- Bank-CSV

SP_DATUM = ("buchungstag", "buchungsdatum", "buchung", "datum", "date", "valuta", "wertstellung", "booking date", "value date")
SP_BETRAG = ("betrag", "amount", "umsatz", "betrag (eur)", "betrag (€)", "amount (eur)", "betrag in eur")
SP_SOLL = ("soll", "belastung", "ausgang", "debit")
SP_HABEN = ("haben", "gutschrift", "eingang", "credit")
SP_NAME = ("beguenstigter/zahlungspflichtiger", "begünstigter/zahlungspflichtiger", "zahlungsempfänger", "zahlungsempfaenger",
           "empfänger", "empfaenger", "begünstigter", "beguenstigter", "auftraggeber", "name", "payee", "partner name",
           "gegenkonto name", "zahlungspflichtiger", "auftraggeber / begünstigter", "name zahlungsbeteiligter")
SP_ZWECK = ("verwendungszweck", "buchungstext", "payment reference", "zweck", "beschreibung", "description", "vorgang")


def _spalte(kopf, namen):
    low = [k.strip().lower().strip('"') for k in kopf]
    for n in namen:
        if n in low:
            return low.index(n)
    for i, k in enumerate(low):
        if any(k.startswith(n) for n in namen):
            return i
    return None


def bank_csv(pfad):
    raw = Path(pfad).read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    zeilen = text.splitlines()
    trenner = max((";", ",", "\t"), key=lambda t: sum(z.count(t) for z in zeilen[:30]))
    rows = list(csv.reader(io.StringIO(text), delimiter=trenner))
    kopf_i = None
    for i, r in enumerate(rows[:40]):
        if _spalte(r, SP_DATUM) is not None and (_spalte(r, SP_BETRAG) is not None or _spalte(r, SP_SOLL) is not None):
            kopf_i = i
            break
    if kopf_i is None:
        raise ValueError("Keine Kopfzeile mit Datum und Betrag gefunden.")
    kopf = rows[kopf_i]
    i_d, i_b = _spalte(kopf, SP_DATUM), _spalte(kopf, SP_BETRAG)
    i_s, i_h = _spalte(kopf, SP_SOLL), _spalte(kopf, SP_HABEN)
    i_n, i_z = _spalte(kopf, SP_NAME), _spalte(kopf, SP_ZWECK)
    out = []
    for r in rows[kopf_i + 1:]:
        if not r or len(r) <= i_d:
            continue
        d = datum(r[i_d])
        if not d:
            continue
        if i_b is not None and i_b < len(r) and str(r[i_b]).strip():
            betrag = zahl(r[i_b])
        else:
            soll = zahl(r[i_s]) if i_s is not None and i_s < len(r) else 0.0
            haben = zahl(r[i_h]) if i_h is not None and i_h < len(r) else 0.0
            betrag = haben - abs(soll)
        name = r[i_n].strip() if i_n is not None and i_n < len(r) else ""
        zweck = r[i_z].strip() if i_z is not None and i_z < len(r) else ""
        out.append({"datum": d.isoformat(), "betrag": round(betrag, 2), "name": name, "zweck": zweck[:160]})
    return out


def cmd_csv(args):
    if not args:
        sys.exit("Aufruf: csv DATEI")
    print(json.dumps(bank_csv(args[0]), ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- Belegjagd

def _woerter(text):
    return {w for w in re.findall(r"[a-zäöüß0-9]{3,}", (text or "").lower())
            if w not in ("gmbh", "co.", "und", "the", "inc", "ltd", "llc", "sarl", "s.a.r.l", "kg", "ag", "ug", "lastschrift",
                         "sepa", "kartenzahlung", "karte", "debit", "visa", "mastercard", "zahlung", "payment", "einzug", "ref")}


def _nummer_im_text(nummer, u):
    nr = re.sub(r"\W", "", str(nummer or "")).lower()
    return len(nr) >= 5 and nr in re.sub(r"\W", "", f"{u.get('name', '')} {u.get('zweck', '')}").lower()


def abgleich(umsaetze, belege, tage=45, heute=None):
    """Abbuchungen ohne passenden Beleg finden.
    umsaetze: [{datum, betrag (negativ = Abbuchung), name, zweck}]
    belege:   [{id, datum, brutto, lieferant, nummer (optional)}]
    Ein Beleg passt, wenn der Betrag auf den Cent stimmt und das Datum höchstens 40 Tage
    auseinanderliegt. Die besten Paare (Rechnungsnummer im Verwendungszweck, Name, kleinster
    Abstand) werden zuerst vergeben, jeder Beleg nur einmal.
    Liegt der Beleg mehr als 20 Tage daneben und steht seine Nummer nicht im Verwendungszweck,
    bleibt die Abbuchung in "fehlt" und der Beleg steht als "moeglicher_beleg" dabei: Bei Abos
    ist das sonst die Rechnung vom Vormonat, und die fehlende fällt nicht auf."""
    heute = heute or date.today()
    grenze = heute - timedelta(days=tage)
    frei = [dict(b, _d=datum(b.get("datum")), _w=_woerter(b.get("lieferant"))) for b in belege]
    abbuchungen = sorted((u for u in umsaetze if zahl(u.get("betrag")) < 0 and (datum(u.get("datum")) or heute) >= grenze),
                         key=lambda x: x["datum"])
    paare = []
    for ui, u in enumerate(abbuchungen):
        betrag, ud = abs(zahl(u["betrag"])), datum(u["datum"])
        uw = _woerter(f"{u.get('name', '')} {u.get('zweck', '')}")
        for bi, b in enumerate(frei):
            if abs(abs(zahl(b.get("brutto"))) - betrag) >= 0.01:
                continue
            abstand = abs((ud - b["_d"]).days) if ud and b["_d"] else 999
            if abstand > 40:
                continue
            nummer = _nummer_im_text(b.get("nummer"), u)
            score = (4 if nummer else 0) + (2 if uw & b["_w"] else 0) - abstand / 100
            paare.append((-score, ui, bi, nummer or abstand <= 20))
    paare.sort()
    treffer, benutzt, moeglich = {}, set(), {}
    for _, ui, bi, sicher in paare:
        if sicher and ui not in treffer and bi not in benutzt:
            treffer[ui] = bi
            benutzt.add(bi)
    for _, ui, bi, sicher in paare:
        if not sicher and ui not in treffer and bi not in benutzt:
            moeglich.setdefault(ui, bi)
    offen = lambda bi: {k: v for k, v in frei[bi].items() if not k.startswith("_")}
    gefunden = [{"umsatz": abbuchungen[ui], "beleg": offen(bi)} for ui, bi in sorted(treffer.items())]
    fehlt = []
    for ui, u in enumerate(abbuchungen):
        if ui not in treffer:
            x = dict(u, suchbegriffe=_suchbegriffe(u))
            if ui in moeglich:
                x["moeglicher_beleg"] = offen(moeglich[ui])
            fehlt.append(x)
    return {"zeitraum_tage": tage, "abbuchungen": len(abbuchungen), "mit_beleg": len(gefunden),
            "ohne_beleg": len(fehlt), "fehlt": fehlt, "gefunden": gefunden}


def _suchbegriffe(u):
    b = abs(zahl(u["betrag"]))
    kom = f"{b:.2f}".replace(".", ",")
    name = re.sub(r"\s+", " ", (u.get("name") or "").split("/")[0]).strip()
    return {"name": name, "betrag_de": kom, "betrag_en": f"{b:.2f}",
            "gmail": f'"{kom}" OR "{b:.2f}"' + (f' "{name.split()[0]}"' if name else "")}


def _lexware_belege(tage):
    sys.path.insert(0, str(HERE))
    import lexware
    seit = (date.today() - timedelta(days=tage + 45)).isoformat()
    rows = []
    for typ in ("purchaseinvoice", "purchasecreditnote"):
        for r in lexware.voucherlist(typ, "any"):
            if (r.get("voucherDate") or "")[:10] < seit or r.get("voucherStatus") == "voided":
                continue
            brutto = r.get("totalAmount") or 0
            rows.append({"id": r.get("id"), "datum": (r.get("voucherDate") or "")[:10],
                         "brutto": -brutto if typ == "purchasecreditnote" else brutto,
                         "lieferant": r.get("contactName") or "", "nummer": r.get("voucherNumber") or "",
                         "status": r.get("voucherStatus")})
    # hochgeladene, noch ungeprüfte Belege haben oft noch keinen Betrag: separat zählen
    ungeprueft = len(lexware.voucherlist("any", "unchecked"))
    return rows, ungeprueft


def cmd_belegjagd(args):
    opts = _opts(args, {"--system": None, "--csv": None, "--tage": "45", "--umsaetze": None, "--belege": None})
    tage = int(opts["--tage"])
    hinweis = None
    if opts["--umsaetze"] and opts["--belege"]:
        umsaetze = json.loads(Path(opts["--umsaetze"]).read_text())
        belege = json.loads(Path(opts["--belege"]).read_text())
    elif opts["--system"] == "lexware":
        if not opts["--csv"]:
            sys.exit("Lexware gibt Bankumsätze nicht über die API heraus. Entweder --csv DATEI (Export deiner Bank) "
                     "oder die Umsätze im Browser in Lexware lesen und mit --umsaetze/--belege abgleichen.")
        umsaetze = bank_csv(opts["--csv"])
        belege, ungeprueft = _lexware_belege(tage)
        if ungeprueft:
            hinweis = (f"{ungeprueft} hochgeladene Belege sind in Lexware noch ungeprüft und haben evtl. noch keinen Betrag. "
                       "Fehlt ein Beleg scheinbar, kann er dort schon liegen.")
    elif opts["--system"] == "sevdesk":
        sys.path.insert(0, str(HERE))
        import sevdesk
        roh = sevdesk.ungebuchte_umsaetze(tage)
        fehlt = [dict(u, suchbegriffe=_suchbegriffe(u)) for u in roh if u["betrag"] < 0]
        res = {"zeitraum_tage": tage, "abbuchungen": len(fehlt), "mit_beleg": 0, "ohne_beleg": len(fehlt),
               "fehlt": fehlt, "gefunden": [],
               "hinweis": "sevDesk führt Umsätze ohne Verknüpfung als ungebucht (Status 100). Jeder davon braucht noch einen Beleg oder ist privat."}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    else:
        sys.exit("Aufruf: belegjagd --system lexware --csv DATEI | --system sevdesk | --umsaetze DATEI --belege DATEI")
    res = abgleich(umsaetze, belege, tage)
    if hinweis:
        res["hinweis"] = hinweis
    print(json.dumps(res, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- Monatszahlen

def _monat_grenzen(monat):
    j, m = (int(x) for x in monat.split("-"))
    start = date(j, m, 1)
    ende = date(j + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    return start, ende


def vormonat(monat):
    start, _ = _monat_grenzen(monat)
    v = start - timedelta(days=1)
    return f"{v.year}-{v.month:02d}"


def belege_monat(system, monat):
    start, ende = _monat_grenzen(monat)
    sys.path.insert(0, str(HERE))
    out = []
    if system == "lexware":
        import lexware
        for typ in ("purchaseinvoice", "purchasecreditnote"):
            for r in lexware.voucherlist(typ, "any"):
                d = (r.get("voucherDate") or "")[:10]
                if not (start.isoformat() <= d <= ende.isoformat()) or r.get("voucherStatus") == "voided":
                    continue
                det = lexware.call("GET", f"/v1/vouchers/{r['id']}")
                items = det.get("voucherItems") or []
                vz = -1 if typ == "purchasecreditnote" else 1
                out.append({
                    "id": r["id"], "datum": d, "nummer": det.get("voucherNumber") or r.get("voucherNumber"),
                    "lieferant": r.get("contactName") or det.get("contactName") or "",
                    "brutto": vz * (det.get("totalGrossAmount") or r.get("totalAmount") or 0),
                    "steuer": vz * (det.get("totalTaxAmount") or 0),
                    "steuersaetze": sorted({i.get("taxRatePercent") for i in items if i.get("taxRatePercent") is not None}),
                    "kategorien": sorted({i.get("categoryId") for i in items if i.get("categoryId")}),
                    "notiz": det.get("remark") or "", "status": r.get("voucherStatus"),
                })
    elif system == "sevdesk":
        import sevdesk
        for v in sevdesk.objects("/Voucher", {"embed": "supplier"}):
            d = sevdesk.dt(v.get("voucherDate"))
            if not d or not (start <= d <= ende) or str(v.get("creditDebit")) != "C":
                continue
            sup = v.get("supplier") or {}
            out.append({
                "id": v["id"], "datum": d.isoformat(), "nummer": v.get("description"),
                "lieferant": v.get("supplierName") or sevdesk.contact_name(sup),
                "brutto": sevdesk.num(v.get("sumGross")), "steuer": sevdesk.num(v.get("sumTax")),
                "steuersaetze": [], "kategorien": [], "notiz": "", "status": str(v.get("status")),
            })
    else:
        sys.exit("--system lexware oder sevdesk")
    return out


def cmd_belege_monat(args):
    opts = _opts(args, {"--system": None, "--monat": None})
    if not opts["--monat"]:
        sys.exit("Aufruf: belege-monat --system lexware|sevdesk --monat JJJJ-MM")
    print(json.dumps(belege_monat(opts["--system"], opts["--monat"]), ensure_ascii=False, indent=2))


def _zahlen_lexware(monat):
    sys.path.insert(0, str(HERE))
    import lexware
    start, ende = _monat_grenzen(monat)

    def im(r):
        return start.isoformat() <= (r.get("voucherDate") or "")[:10] <= ende.isoformat()

    ein = [r for r in lexware.voucherlist("invoice", "any") if im(r) and r.get("voucherStatus") not in ("draft", "voided")]
    gut = [r for r in lexware.voucherlist("creditnote", "any") if im(r) and r.get("voucherStatus") not in ("draft", "voided")]
    ein += [r for r in lexware.voucherlist("salesinvoice", "any") if im(r) and r.get("voucherStatus") != "voided"]
    aus = [r for r in lexware.voucherlist("purchaseinvoice", "any") if im(r) and r.get("voucherStatus") != "voided"]
    aus_gut = [r for r in lexware.voucherlist("purchasecreditnote", "any") if im(r) and r.get("voucherStatus") != "voided"]
    lief = {}
    for r in aus:
        lief[r.get("contactName") or "ohne Kontakt"] = lief.get(r.get("contactName") or "ohne Kontakt", 0) + (r.get("totalAmount") or 0)
    return {
        "einnahmen_brutto": sum(r.get("totalAmount") or 0 for r in ein) - sum(r.get("totalAmount") or 0 for r in gut),
        "ausgaben_brutto": sum(r.get("totalAmount") or 0 for r in aus) - sum(r.get("totalAmount") or 0 for r in aus_gut),
        "anzahl_rechnungen": len(ein), "anzahl_belege": len(aus), "lieferanten": lief,
    }


def _zahlen_sevdesk(monat):
    sys.path.insert(0, str(HERE))
    import sevdesk
    start, ende = _monat_grenzen(monat)
    ein = 0.0
    n = 0
    for st in (200, 750, 1000):
        for r in sevdesk.objects("/Invoice", {"status": st}):
            d = sevdesk.dt(r.get("invoiceDate"))
            if d and start <= d <= ende:
                ein += sevdesk.num(r.get("sumGross"))
                n += 1
    belege = belege_monat("sevdesk", monat)
    lief = {}
    for b in belege:
        lief[b["lieferant"] or "ohne Kontakt"] = lief.get(b["lieferant"] or "ohne Kontakt", 0) + b["brutto"]
    return {"einnahmen_brutto": ein, "ausgaben_brutto": sum(b["brutto"] for b in belege),
            "anzahl_rechnungen": n, "anzahl_belege": len(belege), "lieferanten": lief}


def kassensturz(akt, vor):
    def r2(x):
        return round(x, 2)

    def diff(a, b):
        if not b:
            return None
        return round((a - b) / abs(b) * 100, 1)

    erg_a = akt["einnahmen_brutto"] - akt["ausgaben_brutto"]
    erg_v = vor["einnahmen_brutto"] - vor["ausgaben_brutto"]
    auffaellig = []
    alle = set(akt.get("lieferanten", {})) | set(vor.get("lieferanten", {}))
    for name in alle:
        a, v = akt.get("lieferanten", {}).get(name, 0), vor.get("lieferanten", {}).get(name, 0)
        if abs(a - v) >= 100 and (v == 0 or abs(a - v) / max(abs(v), 1) >= 0.25):
            auffaellig.append({"lieferant": name, "monat": r2(a), "vormonat": r2(v), "differenz": r2(a - v)})
    auffaellig.sort(key=lambda x: -abs(x["differenz"]))
    return {
        "einnahmen": r2(akt["einnahmen_brutto"]), "einnahmen_vormonat": r2(vor["einnahmen_brutto"]),
        "einnahmen_veraenderung_prozent": diff(akt["einnahmen_brutto"], vor["einnahmen_brutto"]),
        "ausgaben": r2(akt["ausgaben_brutto"]), "ausgaben_vormonat": r2(vor["ausgaben_brutto"]),
        "ausgaben_veraenderung_prozent": diff(akt["ausgaben_brutto"], vor["ausgaben_brutto"]),
        "ergebnis": r2(erg_a), "ergebnis_vormonat": r2(erg_v),
        "anzahl_rechnungen": akt.get("anzahl_rechnungen"), "anzahl_belege": akt.get("anzahl_belege"),
        "auffaellige_ausgaben": auffaellig[:5],
        "hinweis": "Brutto-Einnahmen minus Brutto-Ausgaben nach Rechnungs- bzw. Belegdatum. Das ist ein Kassensturz, "
                   "nicht der steuerliche Gewinn.",
    }


def cmd_kassensturz(args):
    opts = _opts(args, {"--system": None, "--monat": None, "--werte": None})
    if opts["--werte"]:
        w = json.loads(Path(opts["--werte"]).read_text())
        res = kassensturz(w["monat"], w["vormonat"])
    else:
        if not opts["--monat"]:
            sys.exit("Aufruf: kassensturz --system lexware|sevdesk --monat JJJJ-MM | --werte DATEI")
        f = {"lexware": _zahlen_lexware, "sevdesk": _zahlen_sevdesk}.get(opts["--system"])
        if not f:
            sys.exit("--system lexware oder sevdesk")
        res = kassensturz(f(opts["--monat"]), f(vormonat(opts["--monat"])))
        res["monat"] = opts["--monat"]
    print(json.dumps(res, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- Steuer-Rücklage

def ruecklage(umsatzsteuer, vorsteuer, gewinn_jahr, satz=30, bereits=0.0, kleinunternehmer=False):
    ust = 0.0 if kleinunternehmer else round(umsatzsteuer - vorsteuer, 2)
    est_gesamt = round(max(gewinn_jahr, 0) * satz / 100, 2)
    est_offen = round(max(est_gesamt - bereits, 0), 2)
    gesamt = round(max(ust, 0) + est_offen, 2)
    return {
        "umsatzsteuer_zahllast": ust,
        "umsatzsteuer_erstattung": ust < 0,
        "einkommensteuer_ruecklage_jahr": est_gesamt,
        "einkommensteuer_bereits_zurueckgelegt": round(bereits, 2),
        "einkommensteuer_noch_zuruecklegen": est_offen,
        "jetzt_zuruecklegen": gesamt,
        "annahmen": [
            "Umsatzsteuer: vereinnahmte Umsatzsteuer minus Vorsteuer des Zeitraums" + (" (Kleinunternehmer: keine)" if kleinunternehmer else ""),
            f"Einkommensteuer: {satz} % vom bisherigen Gewinn des Jahres als Schätzung inkl. Soli/Kirchensteuer",
            "Vorauszahlungen, die du ans Finanzamt schon gezahlt hast, gehören zu 'bereits'",
            "Schätzung, keine Steuerberatung. Den passenden Satz für dich kennt dein Steuerberater.",
        ],
    }


def cmd_ruecklage(args):
    klein = "--kleinunternehmer" in args
    args = [a for a in args if a != "--kleinunternehmer"]
    o = _opts(args, {"--umsatzsteuer": "0", "--vorsteuer": "0", "--gewinn-jahr": None, "--satz": None, "--bereits": "0"})
    if o["--gewinn-jahr"] is None:
        sys.exit("Aufruf: ruecklage --umsatzsteuer X --vorsteuer Y --gewinn-jahr Z [--satz 30] [--bereits W] [--kleinunternehmer]")
    satz = zahl(o["--satz"]) if o["--satz"] else config()["est_satz"]
    print(json.dumps(ruecklage(zahl(o["--umsatzsteuer"]), zahl(o["--vorsteuer"]), zahl(o["--gewinn-jahr"]), satz,
                               zahl(o["--bereits"]), klein or config()["kleinunternehmer"]), ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- Umsatzsteuer-Check

# Anbieter, die Leistungen meist ohne deutsche Umsatzsteuer abrechnen (Reverse Charge, § 13b UStG).
# Stichwort -> (Land, Hinweis). Bewusst eine kleine, gut bekannte Liste; alles andere kommt aus dem Beleg selbst.
AUSLAND = {
    "meta platforms ireland": ("IE", "Werbung bei Meta"),
    "facebook ireland": ("IE", "Werbung bei Meta"),
    "google ireland": ("IE", "Google Ads / Workspace"),
    "google cloud emea": ("IE", "Google Cloud"),
    "linkedin ireland": ("IE", "LinkedIn"),
    "microsoft ireland": ("IE", "Microsoft"),
    "apple distribution international": ("IE", "Apple"),
    "adobe systems software ireland": ("IE", "Adobe"),
    "openai ireland": ("IE", "OpenAI"),
    "stripe payments europe": ("IE", "Stripe-Gebühren"),
    "amazon web services emea": ("LU", "AWS"),
    "spotify ab": ("SE", "Spotify"),
    "anthropic": ("US/IE", "Anthropic"),
    "openai, llc": ("US", "OpenAI"),
    "openai llc": ("US", "OpenAI"),
    "canva pty": ("AU", "Canva"),
    "notion labs": ("US", "Notion"),
    "zoom video communications": ("US", "Zoom"),
    "midjourney": ("US", "Midjourney"),
    "github": ("US", "GitHub"),
    "figma": ("US", "Figma"),
    "elevenlabs": ("US", "ElevenLabs"),
    "higgsfield": ("US", "Higgsfield"),
}
BEWIRTUNG = ("restaurant", "ristorante", "trattoria", "pizzeria", "café", "cafe", "bistro", "gasthaus", "gaststätte",
             "brauhaus", "steakhouse", "sushi", "osteria", "bar ", "wirtshaus", "kantine")


def ust_check(belege, kleinunternehmer=False):
    hinweise = []

    def add(b, art, text, schwere="prüfen"):
        hinweise.append({"id": b.get("id"), "datum": b.get("datum"), "lieferant": b.get("lieferant"),
                         "brutto": round(zahl(b.get("brutto")), 2), "art": art, "schwere": schwere, "hinweis": text})

    gesehen = {}
    for b in belege:
        name = (b.get("lieferant") or "").lower()
        steuer = zahl(b.get("steuer"))
        saetze = [zahl(s) for s in (b.get("steuersaetze") or [])]
        land = None
        for key, (l, was) in AUSLAND.items():
            if key in name:
                land = (l, was)
                break
        if land and steuer > 0.005:
            add(b, "reverse_charge", f"{land[1]} ({land[0]}): Rechnet in der Regel ohne deutsche Umsatzsteuer ab "
                                     f"(Reverse Charge, § 13b UStG). Gebucht ist Vorsteuer von {eur(steuer)}. "
                                     "Rechnung ansehen: Steht dort keine deutsche USt, muss der Beleg als §-13b-Leistung "
                                     "gebucht werden.")
        elif land and not kleinunternehmer:
            add(b, "reverse_charge_info", f"{land[1]} ({land[0]}): Ohne Vorsteuer gebucht. Prüfen, ob die Kategorie eine "
                                          "§-13b-Leistung ist, damit die Umsatzsteuer in der Voranmeldung auftaucht.",
                "info")
        if kleinunternehmer and steuer > 0.005:
            add(b, "kleinunternehmer_vorsteuer", f"Als Kleinunternehmer darfst du keine Vorsteuer ziehen, gebucht sind "
                                                 f"{eur(steuer)}. Beleg brutto ohne Vorsteuer buchen.")
        for s in saetze:
            if s not in (0, 7, 19):
                add(b, "steuersatz", f"Ungewöhnlicher Steuersatz {s:g} %. In Deutschland üblich: 19, 7 oder 0 %.")
        brutto = zahl(b.get("brutto"))
        if steuer and brutto and not saetze:
            quote = steuer / (brutto - steuer) * 100 if brutto - steuer else 0
            if not any(abs(quote - s) < 0.6 for s in (7, 19)) and abs(quote) > 0.6:
                add(b, "steuersatz", f"Steuer {eur(steuer)} passt zu keinem üblichen Satz (rechnerisch {quote:.1f} %). "
                                     "Mehrere Sätze auf einem Beleg sind möglich, dann ist alles gut.", "info")
        if any(w in f"{name} " for w in BEWIRTUNG) and "anlass" not in (b.get("notiz") or "").lower():
            add(b, "bewirtung", "Sieht nach Bewirtung aus, aber Anlass und Teilnehmer fehlen. Ohne diese Angaben "
                                "erkennt das Finanzamt die Kosten oft nicht an.")
        if brutto and not b.get("lieferant"):
            add(b, "lieferant", "Beleg ohne Lieferant. In der Buchhaltung ergänzen.", "info")
        schluessel = (name.strip(), round(abs(brutto), 2), str(b.get("nummer") or b.get("datum")))
        if brutto and schluessel in gesehen:
            add(b, "doppelt", f"Möglicher Doppel-Beleg: gleicher Lieferant, gleicher Betrag und gleiche Nummer bzw. "
                              f"gleiches Datum wie {gesehen[schluessel]}.")
        else:
            gesehen[schluessel] = b.get("id")
        if str(b.get("status")) in ("unchecked",):
            add(b, "ungeprueft", "Beleg ist noch ungeprüft und geht so nicht in die Voranmeldung ein.", "prüfen")
    reihenfolge = {"prüfen": 0, "info": 1}
    hinweise.sort(key=lambda h: (reihenfolge.get(h["schwere"], 2), h["datum"] or ""))
    return {"geprueft": len(belege), "hinweise": hinweise,
            "zu_pruefen": sum(1 for h in hinweise if h["schwere"] == "prüfen"),
            "hinweis": "Automatische Prüfhinweise, keine Steuerberatung. Nichts wurde geändert."}


def cmd_ust_check(args):
    klein = "--kleinunternehmer" in args or config()["kleinunternehmer"]
    args = [a for a in args if a != "--kleinunternehmer"]
    if not args:
        sys.exit("Aufruf: ust-check DATEI|- [--kleinunternehmer]")
    data = json.load(sys.stdin) if args[0] == "-" else json.loads(Path(args[0]).read_text())
    print(json.dumps(ust_check(data, klein), ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- Protokoll und Nachricht

def cmd_protokoll(args):
    if not args:
        sys.exit("Aufruf: protokoll SCHICHT  (JSON auf stdin)")
    data = json.load(sys.stdin)
    ordner = HOME / "protokoll"
    ordner.mkdir(parents=True, exist_ok=True)
    p = ordner / f"{date.today().isoformat()}-{args[0]}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(f"Gespeichert: {p}")


def nachricht(d):
    teile = []
    if "belege" in d:
        teile.append(f"{d['belege']} Beleg{'e' if d['belege'] != 1 else ''} erfasst")
    if "fehlen" in d:
        teile.append(f"{d['fehlen']} fehl{'en' if d['fehlen'] != 1 else 't'}")
    if "ueberfaellig" in d:
        teile.append(f"{d['ueberfaellig']} Rechnung{'en' if d['ueberfaellig'] != 1 else ''} überfällig")
    if "erinnerungen" in d:
        teile.append(f"{d['erinnerungen']} Zahlungserinnerung{'en' if d['erinnerungen'] != 1 else ''} als Entwurf")
    if "rueckfragen" in d:
        teile.append(f"{d['rueckfragen']} Antwort{'en' if d['rueckfragen'] != 1 else ''} an den Steuerberater als Entwurf")
    kopf = d.get("titel", "Buchhaltung erledigt")
    zeilen = [kopf + (" · " + " · ".join(teile) if teile else "")]
    liste = d.get("fuer_dich") or []
    if liste:
        zeilen.append("")
        zeilen.append(f"Für dich ({len(liste)}):")
        zeilen += [f"- {x}" for x in liste[:12]]
        if len(liste) > 12:
            zeilen.append(f"- … und {len(liste) - 12} weitere im Protokoll")
    nicht = d.get("nicht_gelaufen") or []
    if nicht:
        zeilen.append("")
        zeilen.append("Nicht gelaufen: " + "; ".join(nicht))
    return "\n".join(zeilen)


def cmd_nachricht(_):
    print(nachricht(json.load(sys.stdin)))


# ---------------------------------------------------------------- Hilfen

def _opts(args, defaults):
    o = dict(defaults)
    i = 0
    while i < len(args):
        if args[i] in o and i + 1 < len(args):
            o[args[i]] = args[i + 1]
            i += 2
        else:
            sys.exit(f"Unbekannt oder ohne Wert: {args[i]}")
    return o


BEFEHLE = {
    "config": cmd_config, "neu": cmd_neu, "merken": cmd_merken, "belegjagd": cmd_belegjagd,
    "belege-monat": cmd_belege_monat, "kassensturz": cmd_kassensturz, "ruecklage": cmd_ruecklage,
    "ust-check": cmd_ust_check, "csv": cmd_csv, "protokoll": cmd_protokoll, "nachricht": cmd_nachricht,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in BEFEHLE:
        print(__doc__)
        sys.exit(1)
    BEFEHLE[sys.argv[1]](sys.argv[2:])
