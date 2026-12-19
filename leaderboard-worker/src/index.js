// VOID SURVIVORS – tabulka hráčů pro webovou verzi hry na CrazyGames.
//
// Hra pošle token hráče CrazyGames (getUserToken) a jeho nejlepší výsledky. Server token ověří veřejným
// klíčem CrazyGames, takže do tabulky se dostanou jen přihlášení hráči a cizí jméno nejde podvrhnout.
// Pro každého hráče se drží nejlepší čas, nejvíc zabití a nejvyšší úroveň (a hrdina, se kterým to uhrál),
// a to celkově i zvlášť za aktuální den, týden, měsíc a rok (světový čas UTC, týden začíná v pondělí).
//
//   GET  /                     – kontrola, že server běží
//   GET  /top?limit=N&period=P – nejlepších N hráčů v každé kategorii (+ moje pořadí, když přijde token);
//                                P = d (den), w (týden), m (měsíc), y (rok), all (celkově, výchozí)
//   POST /submit               – uložit výsledky (hlavička Authorization: Bearer <token CrazyGames>)
//
// Databáze D1 (vazba DB) se založí sama při prvním dotazu.

const KEY_URL = "https://sdk.crazygames.com/publicKey.json";
const CATS = ["cas", "zabiti", "uroven"];
const PERIODS = ["d", "w", "m", "y"];
const PERIOD_GRACE_MS = 5 * 60 * 1000;   // výsledek z běhu, který skončil těsně před půlnocí, se ještě započítá
const MAX_LIMIT = 100;
const SUBMIT_GAP_MS = 4000;   // jeden hráč smí posílat nejvýš jednou za 4 s

let keyCache = { key: null, at: 0 };
let schemaReady = null;

function cors(extra) {
  return Object.assign({
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Max-Age": "86400",
  }, extra || {});
}

function json(data, status) {
  return new Response(JSON.stringify(data), {
    status: status || 200,
    headers: cors({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }),
  });
}

// Klíč období (stejně jako ve hře, scripts/game_3d.gd → lb_period_key):
// d20261219 = den, w20261214 = týden od pondělí, m202612 = měsíc, y2026 = rok, all = celkově.
function periodKey(p, ms) {
  const pad = (n, w) => String(n).padStart(w, "0");
  const day = Math.floor(ms / 86400000);   // dny od 1. 1. 1970 (UTC), ten den byl čtvrtek
  const ymd = (dd) => {
    const x = new Date(dd * 86400000);
    return pad(x.getUTCFullYear(), 4) + pad(x.getUTCMonth() + 1, 2) + pad(x.getUTCDate(), 2);
  };
  const d = new Date(day * 86400000);
  switch (p) {
    case "d": return "d" + ymd(day);
    case "w": return "w" + ymd(day - (((day + 3) % 7) + 7) % 7);
    case "m": return "m" + pad(d.getUTCFullYear(), 4) + pad(d.getUTCMonth() + 1, 2);
    case "y": return "y" + pad(d.getUTCFullYear(), 4);
  }
  return "all";
}

function ensureSchema(db) {
  if (!schemaReady) {
    schemaReady = db.batch([
      db.prepare(
        "CREATE TABLE IF NOT EXISTS best (" +
        " period TEXT NOT NULL, user_id TEXT NOT NULL, name TEXT NOT NULL," +
        " cas REAL NOT NULL DEFAULT 0, cas_h INTEGER NOT NULL DEFAULT 0," +
        " zabiti INTEGER NOT NULL DEFAULT 0, zabiti_h INTEGER NOT NULL DEFAULT 0," +
        " uroven INTEGER NOT NULL DEFAULT 0, uroven_h INTEGER NOT NULL DEFAULT 0," +
        " updated INTEGER NOT NULL DEFAULT 0," +
        " PRIMARY KEY (period, user_id))"),
      db.prepare("CREATE INDEX IF NOT EXISTS best_cas ON best (period, cas DESC)"),
      db.prepare("CREATE INDEX IF NOT EXISTS best_zabiti ON best (period, zabiti DESC)"),
      db.prepare("CREATE INDEX IF NOT EXISTS best_uroven ON best (period, uroven DESC)"),
    ]).catch((e) => {
      schemaReady = null;
      throw e;
    });
  }
  return schemaReady;
}

// ---------------------------------------------------------------- ověření tokenu CrazyGames (RS256)
function b64urlToBytes(s) {
  s = s.replace(/-/g, "+").replace(/_/g, "/");
  while (s.length % 4) {
    s += "=";
  }
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    out[i] = bin.charCodeAt(i);
  }
  return out;
}

function pemToDer(pem) {
  const b64 = pem.replace(/-----BEGIN [^-]+-----/, "").replace(/-----END [^-]+-----/, "").replace(/\s+/g, "");
  return b64urlToBytes(b64.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""));
}

async function publicKey(env, fresh) {
  if (!fresh && keyCache.key && Date.now() - keyCache.at < 3600 * 1000) {
    return keyCache.key;
  }
  const r = await fetch(env.CG_KEY_URL || KEY_URL);
  if (!r.ok) {
    throw new Error("public key HTTP " + r.status);
  }
  const d = await r.json();
  const key = await crypto.subtle.importKey("spki", pemToDer(String(d.publicKey || "")),
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  keyCache = { key: key, at: Date.now() };
  return key;
}

function decodePart(part) {
  return JSON.parse(new TextDecoder().decode(b64urlToBytes(part)));
}

async function verifyToken(token, env) {
  if (!token) {
    return null;
  }
  const parts = token.split(".");
  if (parts.length !== 3) {
    return null;
  }
  let header;
  let payload;
  try {
    header = decodePart(parts[0]);
    payload = decodePart(parts[1]);
  } catch (e) {
    return null;
  }
  if (header.alg !== "RS256") {
    return null;
  }
  const data = new TextEncoder().encode(parts[0] + "." + parts[1]);
  const sig = b64urlToBytes(parts[2]);
  let ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", await publicKey(env, false), sig, data);
  if (!ok) {
    // CrazyGames mohlo klíč vyměnit: jednou zkusit čerstvý
    ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", await publicKey(env, true), sig, data);
  }
  if (!ok) {
    return null;
  }
  const now = Math.floor(Date.now() / 1000);
  if (payload.exp && payload.exp < now - 60) {
    return null;
  }
  if (!payload.userId) {
    return null;
  }
  if (env.GAME_ID && payload.gameId && String(payload.gameId) !== String(env.GAME_ID)) {
    return null;
  }
  return payload;
}

function bearer(request) {
  const h = request.headers.get("Authorization") || "";
  return h.startsWith("Bearer ") ? h.slice(7).trim() : "";
}

function cleanName(n) {
  const s = String(n || "").replace(/[\u0000-\u001f\u007f]/g, "").trim();
  return (s || "Player").slice(0, 32);
}

// ---------------------------------------------------------------- odeslání výsledků
async function submit(request, env) {
  const user = await verifyToken(bearer(request), env);
  if (!user) {
    return json({ error: "unauthorized" }, 401);
  }
  let b;
  try {
    b = await request.json();
  } catch (e) {
    return json({ error: "bad json" }, 400);
  }
  if (!b || typeof b !== "object") {
    return json({ error: "bad json" }, 400);
  }
  const num = (v) => (typeof v === "number" && isFinite(v) ? v : 0);
  const hero = (v) => Math.max(0, Math.min(9, Math.floor(num(v))));
  const now = Date.now();
  // celkové nejlepší výsledky + nejlepší za aktuální den / týden / měsíc / rok (jen když hra posílá aktuální období)
  const entries = [["all", b]];
  const per = (b.periods && typeof b.periods === "object") ? b.periods : {};
  for (const p of PERIODS) {
    const e = per[p];
    if (!e || typeof e !== "object") {
      continue;
    }
    const k = String(e.k || "");
    if (k === periodKey(p, now) || k === periodKey(p, now - PERIOD_GRACE_MS)) {
      entries.push([k, e]);
    }
  }
  const rows = [];
  for (const [pk, e] of entries) {
    const cas = Math.max(0, num(e.cas));
    const zabiti = Math.max(0, Math.floor(num(e.zabiti)));
    const uroven = Math.max(0, Math.floor(num(e.uroven)));
    // hrubá kontrola, ať tabulku nezničí nesmyslná čísla (nejlepší zabití a úroveň jsou z běhu, který trval nejvýš „cas“)
    if (cas > 24 * 3600 || zabiti > (cas + 60) * 60 || uroven > cas / 2 + 60) {
      return json({ error: "implausible" }, 400);
    }
    if (cas > 0 || zabiti > 0 || uroven > 0) {
      rows.push([pk, cas, hero(e.cas_h), zabiti, hero(e.zabiti_h), uroven, hero(e.uroven_h)]);
    }
  }
  await ensureSchema(env.DB);
  const uid = String(user.userId);
  const prev = await env.DB.prepare("SELECT MAX(updated) AS updated FROM best WHERE user_id = ?1").bind(uid).first();
  if (prev && prev.updated !== null && now - Number(prev.updated) < SUBMIT_GAP_MS) {
    return json({ error: "too fast" }, 429);
  }
  if (rows.length === 0) {
    return json({ ok: true, saved: 0 });
  }
  const name = cleanName(user.username);
  const stmt = env.DB.prepare(
    "INSERT INTO best (period, user_id, name, cas, cas_h, zabiti, zabiti_h, uroven, uroven_h, updated)" +
    " VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10)" +
    " ON CONFLICT(period, user_id) DO UPDATE SET" +
    "  name = excluded.name," +
    "  cas_h = CASE WHEN excluded.cas > best.cas THEN excluded.cas_h ELSE best.cas_h END," +
    "  cas = MAX(best.cas, excluded.cas)," +
    "  zabiti_h = CASE WHEN excluded.zabiti > best.zabiti THEN excluded.zabiti_h ELSE best.zabiti_h END," +
    "  zabiti = MAX(best.zabiti, excluded.zabiti)," +
    "  uroven_h = CASE WHEN excluded.uroven > best.uroven THEN excluded.uroven_h ELSE best.uroven_h END," +
    "  uroven = MAX(best.uroven, excluded.uroven)," +
    "  updated = excluded.updated");
  await env.DB.batch(rows.map((r) => stmt.bind(r[0], uid, name, r[1], r[2], r[3], r[4], r[5], r[6], now)));
  // občas uklidit stará období (dny starší než týden, týdny než 4 týdny, měsíce než 3 měsíce; roky zůstávají)
  if (Math.random() < 0.02) {
    await env.DB.prepare(
      "DELETE FROM best WHERE (period LIKE 'd%' AND period < ?1) OR (period LIKE 'w%' AND period < ?2)" +
      " OR (period LIKE 'm%' AND period < ?3)"
    ).bind(periodKey("d", now - 7 * 86400000), periodKey("w", now - 28 * 86400000),
      periodKey("m", now - 92 * 86400000)).run();
  }
  return json({ ok: true, saved: rows.length });
}

// ---------------------------------------------------------------- tabulka
async function top(request, env) {
  const url = new URL(request.url);
  const limit = Math.max(1, Math.min(MAX_LIMIT, parseInt(url.searchParams.get("limit") || "100", 10) || 100));
  const p = String(url.searchParams.get("period") || "all");
  const pk = PERIODS.includes(p) ? periodKey(p, Date.now()) : "all";
  let user = null;
  try {
    user = await verifyToken(bearer(request), env);
  } catch (e) {
    user = null;
  }
  await ensureSchema(env.DB);
  const meId = user ? String(user.userId) : "";
  const boards = {};
  const me = {};
  for (const c of CATS) {
    const rows = await env.DB.prepare(
      "SELECT user_id, name, " + c + " AS value, " + c + "_h AS hero FROM best WHERE period = ?2 AND " + c + " > 0" +
      " ORDER BY " + c + " DESC, updated ASC LIMIT ?1"
    ).bind(limit, pk).all();
    boards[c] = (rows.results || []).map((r) => ({
      name: r.name, value: r.value, hero: r.hero, me: meId !== "" && r.user_id === meId,
    }));
    if (meId !== "") {
      const mine = await env.DB.prepare("SELECT " + c + " AS value, " + c + "_h AS hero FROM best WHERE period = ?2 AND user_id = ?1")
        .bind(meId, pk).first();
      if (mine && Number(mine.value) > 0) {
        const better = await env.DB.prepare("SELECT COUNT(*) AS n FROM best WHERE period = ?2 AND " + c + " > ?1")
          .bind(mine.value, pk).first();
        me[c] = { rank: Number(better.n) + 1, value: mine.value, hero: mine.hero };
      }
    }
  }
  return json({ period: PERIODS.includes(p) ? p : "all", key: pk, boards: boards, me: me, me_name: user ? cleanName(user.username) : "" });
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: cors() });
    }
    const path = new URL(request.url).pathname.replace(/\/+$/, "");
    try {
      if (request.method === "GET" && (path === "" || path === "/")) {
        return json({ ok: true, game: "VOID SURVIVORS" });
      }
      if (request.method === "GET" && path === "/top") {
        return await top(request, env);
      }
      if (request.method === "POST" && path === "/submit") {
        return await submit(request, env);
      }
      return json({ error: "not found" }, 404);
    } catch (e) {
      console.error(e);
      return json({ error: "server" }, 500);
    }
  },
};
