// Optionaler Datenschutz-Modus (standardmäßig aus).
//
// Ist er an, verlassen Namen, Anschriften, E-Mail-Adressen, Telefonnummern,
// Bankdaten und Steuernummern von Kunden und Lieferanten diesen Rechner nicht:
//   Lexware → Claude: Kontakte werden zu Kürzeln (K-10023 = Kundennummer 10023,
//                     L-70001 = Lieferantennummer, X-… = Kontakt ohne Nummer,
//                     A-… = Anschrift ohne Kontakt), Kontaktdaten zu "[entfernt]".
//   Claude → Lexware: Kürzel werden vor dem Senden wieder zu Kontakt-ID bzw. Namen.
// Die Zuordnung liegt nur hier: ~/.config/lexware-skill/kontakte-lokal.json (chmod 600).
// Gleiche Logik wie skills/lexware/scripts/datenschutz.py, beide nutzen dieselbe Datei.
import { readFileSync, writeFileSync, mkdirSync, existsSync, rmSync, chmodSync } from "node:fs";
import { createHmac, randomBytes } from "node:crypto";
import { homedir } from "node:os";
import { join } from "node:path";

export const REDACTED = "[entfernt]";
export const AMBIGUOUS = "[Name]";
const dir = () => join(homedir(), ".config", "lexware-skill");
const switchFile = () => join(dir(), "datenschutz");
const cacheFile = () => join(dir(), "kontakte-lokal.json");
const MAX_AGE_MS = 15 * 60 * 1000;

const PERSONAL = new Set([
  "street", "supplement", "zip", "city", "emailaddress", "emailaddresses", "email",
  "phonenumber", "phonenumbers", "firstname", "lastname", "salutation", "taxnumber",
  "vatregistrationid", "iban", "bic", "accountholder", "birthday", "note", "contactperson",
  "buyerreference", "vendornumberatcustomer", "username", "useremail",
]);
const KEEP_KEYS = new Set(["id", "voucherNumber", "resourceUri", "version", "kuerzel"]);
const ON = ["1", "an", "ja", "true", "on"];
const OFF = ["0", "aus", "nein", "false", "off"];

const EMAIL = /[\p{L}\p{N}_.%+-]+@[\p{L}\p{N}_-]+(?:\.[\p{L}\p{N}_-]+)+/gu;
const IBAN = /\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b/g;
const PHONE = /(?<![\p{L}\p{N}_.,:-])(?:\+\d{1,3}|0)[\d \/()-]{6,}\d(?![\p{L}\p{N}_])/gu;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ISO = /^\d{4}-\d{2}-\d{2}(T[\d:.]+([+-]\d{2}:\d{2}|Z)?)?$/;
const TOKEN = /(?<![\p{L}\p{N}_-])[KLXA]-[0-9A-Za-z]{1,16}(?![\p{L}\p{N}_-])/gu;
const SUFFIX = /[\s,]+(gmbh\s*&\s*co\.?\s*kg|ug\s*\(haftungsbeschränkt\)|gmbh|mbh|ug|ag|kg|ohg|gbr|e\.\s?k\.|e\.\s?v\.|partgmbb|partg|ltd\.?|inc\.?|llc|se)$/i;

// ---------- Schalter ----------

export function envSetting() {
  const v = (process.env.LEXWARE_DATENSCHUTZ || "").trim().toLowerCase();
  if (!v || v.startsWith("${")) return null;
  if (ON.includes(v)) return true;
  if (OFF.includes(v)) return false;
  return null;
}

export function enabled() {
  const e = envSetting();
  if (e !== null) return e;
  return existsSync(switchFile()) && readFileSync(switchFile(), "utf8").trim() === "an";
}

export function setEnabled(on) {
  if (envSetting() !== null) {
    throw new Error("Der Datenschutz-Modus ist über die Umgebungsvariable LEXWARE_DATENSCHUTZ festgelegt und lässt sich hier nicht umschalten.");
  }
  mkdirSync(dir(), { recursive: true });
  if (on) {
    writeFileSync(switchFile(), "an\n", { mode: 0o600 });
  } else {
    rmSync(switchFile(), { force: true });
    rmSync(cacheFile(), { force: true });
    cache = null;
    index = null;
  }
}

// ---------- Lokale Zuordnung ----------

let cache = null;
let index = null;
let dirty = false;

function load() {
  if (cache) return cache;
  if (existsSync(cacheFile())) {
    try {
      cache = JSON.parse(readFileSync(cacheFile(), "utf8"));
    } catch {
      cache = null;
    }
  }
  if (!cache || !cache.salt) cache = { salt: randomBytes(16).toString("hex"), updated: 0, kontakte: {}, adressen: {}, fehlend: {} };
  cache.kontakte ||= {};
  cache.adressen ||= {};
  cache.fehlend ||= {};
  return cache;
}

function save() {
  mkdirSync(dir(), { recursive: true });
  writeFileSync(cacheFile(), JSON.stringify(cache), { mode: 0o600 });
  chmodSync(cacheFile(), 0o600);
  dirty = false;
}

const short = (s) => createHmac("sha256", load().salt).update(s).digest("hex").slice(0, 6);
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function kuerzelFuer(c) {
  const r = c.roles || {};
  if (r.customer && r.customer.number != null) return "K-" + r.customer.number;
  if (r.vendor && r.vendor.number != null) return "L-" + r.vendor.number;
  return "X-" + short("id:" + c.id);
}

function anzeigeVon(c) {
  if (c.company && c.company.name) return c.company.name;
  const p = c.person || {};
  return [p.firstName, p.lastName].filter(Boolean).join(" ") || "Kontakt";
}

function namenVon(c) {
  const out = [];
  const add = (s) => {
    s = String(s || "").replace(/\s+/g, " ").trim();
    if (s.length >= 3 && !out.includes(s)) out.push(s);
  };
  const comp = c.company || {};
  if (comp.name) {
    add(comp.name);
    add(comp.name.replace(SUFFIX, ""));
  }
  for (const p of comp.contactPersons || []) {
    add([p.firstName, p.lastName].filter(Boolean).join(" "));
    add(p.lastName);
    add(p.firstName);
  }
  const pe = c.person || {};
  add([pe.firstName, pe.lastName].filter(Boolean).join(" "));
  add(pe.lastName);
  add(pe.firstName);
  return out;
}

function eintrag(c) {
  return { kuerzel: kuerzelFuer(c), anzeige: anzeigeVon(c), namen: namenVon(c) };
}

function isContact(o) {
  return o && typeof o.id === "string" && o.roles && typeof o.roles === "object" && ("company" in o || "person" in o);
}

function idx() {
  if (index) return index;
  const c = load();
  const tokens = {};
  const nameTok = new Map();
  for (const [id, k] of Object.entries(c.kontakte)) {
    tokens[k.kuerzel] = { id, name: k.anzeige };
    for (const n of k.namen) {
      const key = n.toLowerCase();
      if (nameTok.has(key) && nameTok.get(key) !== k.kuerzel) nameTok.set(key, AMBIGUOUS);
      else nameTok.set(key, k.kuerzel);
    }
  }
  for (const [t, n] of Object.entries(c.adressen)) {
    tokens[t] = { name: n };
    const key = n.toLowerCase();
    if (!nameTok.has(key)) nameTok.set(key, t);
  }
  const names = [...nameTok.keys()].sort((a, b) => b.length - a.length || (a < b ? -1 : 1));
  const re = names.length ? new RegExp("(?<![\\p{L}\\p{N}_])(?:" + names.map(esc).join("|") + ")(?![\\p{L}\\p{N}_])", "giu") : null;
  index = { tokens, nameTok, re };
  return index;
}

export async function sync(fetchRaw) {
  const c = load();
  const neu = {};
  for (let page = 0; page < 400; page++) {
    const res = await fetchRaw("/v1/contacts", { page, size: 250 });
    for (const k of res.content || []) neu[k.id] = eintrag(k);
    if (res.last !== false) break;
  }
  c.kontakte = neu;
  c.updated = Date.now();
  c.fehlend = {};
  index = null;
  save();
  return Object.keys(neu).length;
}

export function info() {
  const c = load();
  return { an: enabled(), quelle: envSetting() !== null ? "Umgebungsvariable" : "Schalter", kontakte: Object.keys(c.kontakte).length };
}

function tokenForContactId(id) {
  const k = load().kontakte[id];
  return k ? k.kuerzel : "X-" + short("id:" + id);
}

function addressToken(name) {
  const clean = String(name).replace(/\s+/g, " ").trim();
  const known = idx().nameTok.get(clean.toLowerCase());
  if (known && known !== AMBIGUOUS) return known;
  const t = "A-" + short("name:" + clean.toLowerCase());
  const c = load();
  if (c.adressen[t] !== clean) {
    c.adressen[t] = clean;
    dirty = true;
    index = null;
  }
  return t;
}

// ---------- Lexware → Claude ----------

export function scrubText(s) {
  if (typeof s !== "string" || UUID.test(s) || ISO.test(s)) return s;
  let out = s
    .replace(EMAIL, REDACTED)
    .replace(IBAN, REDACTED)
    .replace(PHONE, (m) => (m.replace(/\D/g, "").length >= 8 ? REDACTED : m));
  const { re, nameTok } = idx();
  if (re) out = out.replace(re, (m) => nameTok.get(m.toLowerCase()) || AMBIGUOUS);
  return out;
}

// Fehlertexte von Lexware sind oft JSON mit \u00fc-Schreibweise. Erst lesbar machen, dann filtern.
export function scrubError(s) {
  const plain = String(s).replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
  return scrubText(plain);
}

function collect(n, ids, contacts) {
  if (Array.isArray(n)) return n.forEach((x) => collect(x, ids, contacts));
  if (n && typeof n === "object") {
    if (isContact(n)) contacts.push(n);
    if (typeof n.contactId === "string") ids.add(n.contactId);
    for (const v of Object.values(n)) collect(v, ids, contacts);
  }
}

function walkOut(n, key, ctx) {
  if (Array.isArray(n)) return n.map((x) => walkOut(x, key, ctx));
  if (n && typeof n === "object") {
    let token = ctx;
    const o = {};
    if (isContact(n)) {
      token = tokenForContactId(n.id);
      o.kuerzel = token;
    }
    for (const [k, v] of Object.entries(n)) {
      if (PERSONAL.has(k.toLowerCase())) {
        o[k] = v === null || v === undefined || v === "" ? v : REDACTED;
      } else if (k === "contactName" && typeof v === "string") {
        o[k] = typeof n.contactId === "string" ? tokenForContactId(n.contactId) : addressToken(v);
      } else if (k === "name" && typeof v === "string" && (key === "company" || key === "address")) {
        if (key === "company" && token) o[k] = token;
        else o[k] = typeof n.contactId === "string" ? tokenForContactId(n.contactId) : addressToken(v);
      } else {
        o[k] = walkOut(v, k, token);
      }
    }
    return o;
  }
  if (typeof n === "string") {
    if (key && (KEEP_KEYS.has(key) || /Id$/.test(key))) return n;
    return scrubText(n);
  }
  return n;
}

export async function filterOut(data, fetchRaw) {
  if (data === null || typeof data !== "object") return data;
  const ids = new Set();
  const contacts = [];
  collect(data, ids, contacts);
  const c = load();
  const now = Date.now();
  const missing = [...ids].filter((id) => !c.kontakte[id] && !(now - (c.fehlend[id] || 0) < MAX_AGE_MS));
  if (!c.updated || now - c.updated > MAX_AGE_MS || missing.length) {
    await sync(fetchRaw);
    for (const id of missing) if (!c.kontakte[id]) c.fehlend[id] = now;
    if (missing.length) save();
  }
  for (const k of contacts) {
    c.kontakte[k.id] = eintrag(k);
    dirty = true;
    index = null;
  }
  const out = walkOut(data, null, null);
  if (dirty) save();
  return out;
}

// ---------- Claude → Lexware ----------

function walkIn(n, key) {
  if (Array.isArray(n)) return n.map((x) => walkIn(x, key));
  if (n && typeof n === "object") {
    const o = {};
    for (const [k, v] of Object.entries(n)) o[k] = walkIn(v, k);
    return o;
  }
  if (typeof n === "string") {
    const { tokens } = idx();
    if (key === "contactId") {
      const t = tokens[n.trim()];
      if (t && t.id) return t.id;
      if (t) throw new Error(`${n.trim()} ist eine Anschrift ohne Kontakt und keine contactId. Den Kontakt in Lexware anlegen oder die Kundennummer nennen.`);
      return n;
    }
    return n.replace(TOKEN, (m) => (tokens[m] ? tokens[m].name : m));
  }
  return n;
}

export async function prepareIn({ path, query, body }, fetchRaw) {
  const all = JSON.stringify([path, query ?? null, body ?? null]);
  for (const ph of [REDACTED, AMBIGUOUS]) {
    if (all.includes(ph)) {
      throw new Error(`Die Anfrage enthält den Platzhalter „${ph}“ aus dem Datenschutz-Modus und würde ihn in Lexware schreiben. Statt kopierter Daten nur die contactId oder das Kürzel schicken (z. B. "address": {"contactId": "K-10023"}). Lexware ergänzt Name und Anschrift selbst.`);
    }
  }
  const found = all.match(TOKEN) || [];
  if (found.some((t) => /^[KLX]-/.test(t) && !idx().tokens[t])) await sync(fetchRaw);
  const { tokens } = idx();
  const p = String(path)
    .split("/")
    .map((seg) => (tokens[seg] && tokens[seg].id ? tokens[seg].id : seg))
    .join("/");
  return { path: p, query: walkIn(query, null), body: walkIn(body, null) };
}
