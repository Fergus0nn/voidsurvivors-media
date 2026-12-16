// VOID SURVIVORS – tabulka hráčů pro webovou verzi hry na CrazyGames.
//
// Hra pošle token hráče CrazyGames (getUserToken) a jeho nejlepší výsledky. Server token ověří veřejným
// klíčem CrazyGames, takže do tabulky se dostanou jen přihlášení hráči a cizí jméno nejde podvrhnout.
// Pro každého hráče se drží nejlepší čas, nejvíc zabití a nejvyšší úroveň (a hrdina, se kterým to uhrál).
//
//   GET  /            – kontrola, že server běží
//   GET  /top?limit=N – nejlepších N hráčů v každé kategorii (+ moje pořadí, když přijde token)
//   POST /submit      – uložit výsledky (hlavička Authorization: Bearer <token CrazyGames>)
//
// Databáze D1 (vazba DB) se založí sama při prvním dotazu.

const KEY_URL = "https://sdk.crazygames.com/publicKey.json";
const CATS = ["cas", "zabiti", "uroven"];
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

function ensureSchema(db) {
  if (!schemaReady) {
    schemaReady = db.batch([
      db.prepare(
        "CREATE TABLE IF NOT EXISTS scores (" +
        " user_id TEXT PRIMARY KEY, name TEXT NOT NULL," +
        " cas REAL NOT NULL DEFAULT 0, cas_h INTEGER NOT NULL DEFAULT 0," +
        " zabiti INTEGER NOT NULL DEFAULT 0, zabiti_h INTEGER NOT NULL DEFAULT 0," +
        " uroven INTEGER NOT NULL DEFAULT 0, uroven_h INTEGER NOT NULL DEFAULT 0," +
        " updated INTEGER NOT NULL DEFAULT 0)"),
      db.prepare("CREATE INDEX IF NOT EXISTS idx_cas ON scores (cas DESC)"),
      db.prepare("CREATE INDEX IF NOT EXISTS idx_zabiti ON scores (zabiti DESC)"),
      db.prepare("CREATE INDEX IF NOT EXISTS idx_uroven ON scores (uroven DESC)"),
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
  const num = (v) => (typeof v === "number" && isFinite(v) ? v : 0);
  const hero = (v) => Math.max(0, Math.min(9, Math.floor(num(v))));
  const cas = Math.max(0, num(b.cas));
  const zabiti = Math.max(0, Math.floor(num(b.zabiti)));
  const uroven = Math.max(0, Math.floor(num(b.uroven)));
  // hrubá kontrola, ať tabulku nezničí nesmyslná čísla (nejlepší zabití a úroveň jsou z běhu, který trval nejvýš „cas“)
  if (cas > 24 * 3600 || zabiti > (cas + 60) * 60 || uroven > cas / 2 + 60) {
    return json({ error: "implausible" }, 400);
  }
  await ensureSchema(env.DB);
  const now = Date.now();
  const prev = await env.DB.prepare("SELECT updated FROM scores WHERE user_id = ?1").bind(String(user.userId)).first();
  if (prev && now - Number(prev.updated) < SUBMIT_GAP_MS) {
    return json({ error: "too fast" }, 429);
  }
  await env.DB.prepare(
    "INSERT INTO scores (user_id, name, cas, cas_h, zabiti, zabiti_h, uroven, uroven_h, updated)" +
    " VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)" +
    " ON CONFLICT(user_id) DO UPDATE SET" +
    "  name = excluded.name," +
    "  cas_h = CASE WHEN excluded.cas > scores.cas THEN excluded.cas_h ELSE scores.cas_h END," +
    "  cas = MAX(scores.cas, excluded.cas)," +
    "  zabiti_h = CASE WHEN excluded.zabiti > scores.zabiti THEN excluded.zabiti_h ELSE scores.zabiti_h END," +
    "  zabiti = MAX(scores.zabiti, excluded.zabiti)," +
    "  uroven_h = CASE WHEN excluded.uroven > scores.uroven THEN excluded.uroven_h ELSE scores.uroven_h END," +
    "  uroven = MAX(scores.uroven, excluded.uroven)," +
    "  updated = excluded.updated"
  ).bind(String(user.userId), cleanName(user.username), cas, hero(b.cas_h), zabiti, hero(b.zabiti_h),
    uroven, hero(b.uroven_h), now).run();
  return json({ ok: true });
}

// ---------------------------------------------------------------- tabulka
async function top(request, env) {
  const url = new URL(request.url);
  const limit = Math.max(1, Math.min(MAX_LIMIT, parseInt(url.searchParams.get("limit") || "100", 10) || 100));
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
      "SELECT user_id, name, " + c + " AS value, " + c + "_h AS hero FROM scores WHERE " + c + " > 0" +
      " ORDER BY " + c + " DESC, updated ASC LIMIT ?1"
    ).bind(limit).all();
    boards[c] = (rows.results || []).map((r) => ({
      name: r.name, value: r.value, hero: r.hero, me: meId !== "" && r.user_id === meId,
    }));
    if (meId !== "") {
      const mine = await env.DB.prepare("SELECT " + c + " AS value, " + c + "_h AS hero FROM scores WHERE user_id = ?1").bind(meId).first();
      if (mine && Number(mine.value) > 0) {
        const better = await env.DB.prepare("SELECT COUNT(*) AS n FROM scores WHERE " + c + " > ?1").bind(mine.value).first();
        me[c] = { rank: Number(better.n) + 1, value: mine.value, hero: mine.hero };
      }
    }
  }
  return json({ boards: boards, me: me, me_name: user ? cleanName(user.username) : "" });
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
