"""Optionaler Datenschutz-Modus (standardmäßig aus).

Ist er an, verlassen Namen, Anschriften, E-Mail-Adressen, Telefonnummern,
Bankdaten und Steuernummern von Kunden und Lieferanten diesen Rechner nicht:
  Lexware -> Claude: Kontakte werden zu Kürzeln (K-10023 = Kundennummer 10023,
                     L-70001 = Lieferantennummer, X-... = Kontakt ohne Nummer,
                     A-... = Anschrift ohne Kontakt), Kontaktdaten zu "[entfernt]".
  Claude -> Lexware: Kürzel werden vor dem Senden wieder zu Kontakt-ID bzw. Namen.
Die Zuordnung liegt nur hier: ~/.config/lexware-skill/kontakte-lokal.json (chmod 600).
Gleiche Logik wie mcp/datenschutz.mjs, beide nutzen dieselbe Datei.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from pathlib import Path

REDACTED = "[entfernt]"
AMBIGUOUS = "[Name]"
MAX_AGE_MS = 15 * 60 * 1000

PERSONAL = {
    "street", "supplement", "zip", "city", "emailaddress", "emailaddresses", "email",
    "phonenumber", "phonenumbers", "firstname", "lastname", "salutation", "taxnumber",
    "vatregistrationid", "iban", "bic", "accountholder", "birthday", "note", "contactperson",
    "buyerreference", "vendornumberatcustomer", "username", "useremail",
}
KEEP_KEYS = {"id", "voucherNumber", "resourceUri", "version", "kuerzel"}
ON = {"1", "an", "ja", "true", "on"}
OFF = {"0", "aus", "nein", "false", "off"}

EMAIL = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b", re.ASCII)
PHONE = re.compile(r"(?<![\w.,:-])(?:\+\d{1,3}|0)[\d /()-]{6,}\d(?!\w)")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}(T[\d:.]+([+-]\d{2}:\d{2}|Z)?)?$")
TOKEN = re.compile(r"(?<![\w-])[KLXA]-[0-9A-Za-z]{1,16}(?![\w-])")
SUFFIX = re.compile(r"[\s,]+(gmbh\s*&\s*co\.?\s*kg|ug\s*\(haftungsbeschränkt\)|gmbh|mbh|ug|ag|kg|ohg|gbr|"
                    r"e\.\s?k\.|e\.\s?v\.|partgmbb|partg|ltd\.?|inc\.?|llc|se)$", re.I)


def _dir():
    return Path.home() / ".config" / "lexware-skill"


def _switch():
    return _dir() / "datenschutz"


def _cache_file():
    return _dir() / "kontakte-lokal.json"


# ---------- Schalter ----------

def env_setting():
    v = os.environ.get("LEXWARE_DATENSCHUTZ", "").strip().lower()
    if not v or v.startswith("${"):
        return None
    if v in ON:
        return True
    if v in OFF:
        return False
    return None


def enabled():
    e = env_setting()
    if e is not None:
        return e
    return _switch().exists() and _switch().read_text().strip() == "an"


def set_enabled(on):
    global _cache, _index
    if env_setting() is not None:
        raise RuntimeError("Der Datenschutz-Modus ist über die Umgebungsvariable LEXWARE_DATENSCHUTZ "
                           "festgelegt und lässt sich hier nicht umschalten.")
    _dir().mkdir(parents=True, exist_ok=True)
    if on:
        _switch().write_text("an\n")
        os.chmod(_switch(), 0o600)
    else:
        for f in (_switch(), _cache_file()):
            if f.exists():
                f.unlink()
        _cache = None
        _index = None


# ---------- Lokale Zuordnung ----------

_cache = None
_index = None
_dirty = [False]


def _load():
    global _cache
    if _cache is not None:
        return _cache
    if _cache_file().exists():
        try:
            _cache = json.loads(_cache_file().read_text())
        except ValueError:
            _cache = None
    if not _cache or not _cache.get("salt"):
        _cache = {"salt": secrets.token_hex(16), "updated": 0, "kontakte": {}, "adressen": {}, "fehlend": {}}
    for k in ("kontakte", "adressen", "fehlend"):
        _cache.setdefault(k, {})
    return _cache


def _save():
    _dir().mkdir(parents=True, exist_ok=True)
    f = _cache_file()
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(json.dumps(_cache, ensure_ascii=False, separators=(",", ":")))
    os.chmod(f, 0o600)
    _dirty[0] = False


def _short(s):
    return hmac.new(_load()["salt"].encode(), s.encode(), hashlib.sha256).hexdigest()[:6]


def _kuerzel_fuer(c):
    r = c.get("roles") or {}
    if (r.get("customer") or {}).get("number") is not None:
        return f"K-{r['customer']['number']}"
    if (r.get("vendor") or {}).get("number") is not None:
        return f"L-{r['vendor']['number']}"
    return "X-" + _short("id:" + c["id"])


def _anzeige_von(c):
    if (c.get("company") or {}).get("name"):
        return c["company"]["name"]
    p = c.get("person") or {}
    return " ".join(x for x in (p.get("firstName"), p.get("lastName")) if x) or "Kontakt"


def _namen_von(c):
    out = []

    def add(s):
        s = re.sub(r"\s+", " ", str(s or "")).strip()
        if len(s) >= 3 and s not in out:
            out.append(s)

    comp = c.get("company") or {}
    if comp.get("name"):
        add(comp["name"])
        add(SUFFIX.sub("", comp["name"]))
    for p in comp.get("contactPersons") or []:
        add(" ".join(x for x in (p.get("firstName"), p.get("lastName")) if x))
        add(p.get("lastName"))
        add(p.get("firstName"))
    pe = c.get("person") or {}
    add(" ".join(x for x in (pe.get("firstName"), pe.get("lastName")) if x))
    add(pe.get("lastName"))
    add(pe.get("firstName"))
    return out


def _eintrag(c):
    return {"kuerzel": _kuerzel_fuer(c), "anzeige": _anzeige_von(c), "namen": _namen_von(c)}


def _is_contact(o):
    return (isinstance(o, dict) and isinstance(o.get("id"), str) and isinstance(o.get("roles"), dict)
            and ("company" in o or "person" in o))


def _idx():
    global _index
    if _index is not None:
        return _index
    c = _load()
    tokens, name_tok = {}, {}
    for cid, k in c["kontakte"].items():
        tokens[k["kuerzel"]] = {"id": cid, "name": k["anzeige"]}
        for n in k["namen"]:
            key = n.lower()
            if key in name_tok and name_tok[key] != k["kuerzel"]:
                name_tok[key] = AMBIGUOUS
            else:
                name_tok[key] = k["kuerzel"]
    for t, n in c["adressen"].items():
        tokens[t] = {"name": n}
        name_tok.setdefault(n.lower(), t)
    names = sorted(name_tok, key=lambda x: (-len(x), x))
    rx = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in names) + r")(?!\w)", re.I) if names else None
    _index = {"tokens": tokens, "name_tok": name_tok, "re": rx}
    return _index


def sync(fetch_raw):
    global _index
    c = _load()
    neu = {}
    for page in range(400):
        res = fetch_raw("/v1/contacts", {"page": page, "size": 250})
        for k in res.get("content") or []:
            neu[k["id"]] = _eintrag(k)
        if res.get("last", True) is not False:
            break
    c["kontakte"] = neu
    c["updated"] = int(time.time() * 1000)
    c["fehlend"] = {}
    _index = None
    _save()
    return len(neu)


def info():
    c = _load()
    return {"an": enabled(), "quelle": "Umgebungsvariable" if env_setting() is not None else "Schalter",
            "kontakte": len(c["kontakte"])}


def _token_for_contact_id(cid):
    k = _load()["kontakte"].get(cid)
    return k["kuerzel"] if k else "X-" + _short("id:" + cid)


def _address_token(name):
    global _index
    clean = re.sub(r"\s+", " ", str(name)).strip()
    known = _idx()["name_tok"].get(clean.lower())
    if known and known != AMBIGUOUS:
        return known
    t = "A-" + _short("name:" + clean.lower())
    c = _load()
    if c["adressen"].get(t) != clean:
        c["adressen"][t] = clean
        _dirty[0] = True
        _index = None
    return t


# ---------- Lexware -> Claude ----------

def scrub_text(s):
    if not isinstance(s, str) or UUID.match(s) or ISO.match(s):
        return s
    out = EMAIL.sub(REDACTED, s)
    out = IBAN.sub(REDACTED, out)
    out = PHONE.sub(lambda m: REDACTED if len(re.sub(r"\D", "", m.group(0))) >= 8 else m.group(0), out)
    ix = _idx()
    if ix["re"] is not None:
        out = ix["re"].sub(lambda m: ix["name_tok"].get(m.group(0).lower(), AMBIGUOUS), out)
    return out


def scrub_error(s):
    """Fehlertexte von Lexware sind oft JSON mit \\u00fc-Schreibweise. Erst lesbar machen, dann filtern."""
    plain = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), str(s))
    return scrub_text(plain)


def _collect(n, ids, contacts):
    if isinstance(n, list):
        for x in n:
            _collect(x, ids, contacts)
    elif isinstance(n, dict):
        if _is_contact(n):
            contacts.append(n)
        if isinstance(n.get("contactId"), str):
            ids.add(n["contactId"])
        for v in n.values():
            _collect(v, ids, contacts)


def _walk_out(n, key, ctx):
    if isinstance(n, list):
        return [_walk_out(x, key, ctx) for x in n]
    if isinstance(n, dict):
        token = ctx
        o = {}
        if _is_contact(n):
            token = _token_for_contact_id(n["id"])
            o["kuerzel"] = token
        for k, v in n.items():
            if k.lower() in PERSONAL:
                o[k] = v if v is None or v == "" else REDACTED
            elif k == "contactName" and isinstance(v, str):
                o[k] = _token_for_contact_id(n["contactId"]) if isinstance(n.get("contactId"), str) else _address_token(v)
            elif k == "name" and isinstance(v, str) and key in ("company", "address"):
                if key == "company" and token:
                    o[k] = token
                elif isinstance(n.get("contactId"), str):
                    o[k] = _token_for_contact_id(n["contactId"])
                else:
                    o[k] = _address_token(v)
            else:
                o[k] = _walk_out(v, k, token)
        return o
    if isinstance(n, str):
        if key and (key in KEEP_KEYS or key.endswith("Id")):
            return n
        return scrub_text(n)
    return n


def filter_out(data, fetch_raw):
    if not isinstance(data, (dict, list)):
        return data
    ids, contacts = set(), []
    _collect(data, ids, contacts)
    c = _load()
    now = int(time.time() * 1000)
    missing = [i for i in ids if i not in c["kontakte"] and not (now - c["fehlend"].get(i, 0) < MAX_AGE_MS)]
    if not c.get("updated") or now - c["updated"] > MAX_AGE_MS or missing:
        sync(fetch_raw)
        for i in missing:
            if i not in c["kontakte"]:
                c["fehlend"][i] = now
        if missing:
            _save()
    global _index
    for k in contacts:
        c["kontakte"][k["id"]] = _eintrag(k)
        _dirty[0] = True
        _index = None
    out = _walk_out(data, None, None)
    if _dirty[0]:
        _save()
    return out


# ---------- Claude -> Lexware ----------

def _walk_in(n, key):
    if isinstance(n, list):
        return [_walk_in(x, key) for x in n]
    if isinstance(n, dict):
        return {k: _walk_in(v, k) for k, v in n.items()}
    if isinstance(n, str):
        tokens = _idx()["tokens"]
        if key == "contactId":
            t = tokens.get(n.strip())
            if t and t.get("id"):
                return t["id"]
            if t:
                raise RuntimeError(f"{n.strip()} ist eine Anschrift ohne Kontakt und keine contactId. "
                                   "Den Kontakt in Lexware anlegen oder die Kundennummer nennen.")
            return n
        return TOKEN.sub(lambda m: tokens[m.group(0)]["name"] if m.group(0) in tokens else m.group(0), n)
    return n


def prepare_in(path, query, body, fetch_raw):
    alles = json.dumps([path, query, body], ensure_ascii=False)
    for ph in (REDACTED, AMBIGUOUS):
        if ph in alles:
            raise RuntimeError(
                f"Die Anfrage enthält den Platzhalter „{ph}“ aus dem Datenschutz-Modus und würde ihn in Lexware "
                "schreiben. Statt kopierter Daten nur die contactId oder das Kürzel schicken "
                '(z. B. "address": {"contactId": "K-10023"}). Lexware ergänzt Name und Anschrift selbst.')
    if any(re.match(r"[KLX]-", t) and t not in _idx()["tokens"] for t in TOKEN.findall(alles)):
        sync(fetch_raw)
    tokens = _idx()["tokens"]
    path = "/".join(tokens[s]["id"] if s in tokens and tokens[s].get("id") else s for s in str(path).split("/"))
    return path, _walk_in(query, None), _walk_in(body, None)
