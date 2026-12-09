// Analyticeeswarar visit counter (Cloudflare Worker) - counting method v3.
// v3 adds counts of offerings: a pooja completed, a hash offered, a card made, a share.
// The page sends only the name of the event ("card_made"); nothing else is sent or kept.
// Sits in front of GitHub Pages. For each page request it adds 1 to a count
// for (IST date, category). Nothing else is stored: no IP address, no user
// agent, no cookie, no time of day. The user agent is read only to choose the
// category, then forgotten. Every request is passed on unchanged; no one is blocked.
// Needs one D1 database binding named DB. The table is created automatically.

const AI = /GPTBot|ChatGPT-User|OAI-SearchBot|ClaudeBot|Claude-User|Claude-SearchBot|anthropic-ai|PerplexityBot|Perplexity-User|CCBot|Bytespider|Amazonbot|meta-externalagent|meta-externalfetcher|cohere-ai|Diffbot|YouBot|MistralAI-User|Google-CloudVertexBot|GoogleOther|Applebot-Extended|DuckAssistBot|PetalBot|AI2Bot|Timpibot/i;
const SEARCH = /Googlebot|Google-InspectionTool|bingbot|DuckDuckBot|YandexBot|Baiduspider|Applebot|Slurp|Sogou|SeznamBot|Qwantify|MojeekBot/i;
const PREVIEW = /WhatsApp|facebookexternalhit|Facebot|Twitterbot|LinkedInBot|TelegramBot|Slackbot|Discordbot|Pinterest|redditbot|SkypeUriPreview|vkShare/i;
const OTHER = /bot|crawl|spider|slurp|scrape|fetch|curl|wget|python|httpclient|http-client|okhttp|go-http|java\/|libwww|axios|node-fetch|undici|headless|phantom|playwright|puppeteer|selenium|monitor|uptime|check|scan|feed|archive/i;

const COUNTED = new Set(["/llms.txt", "/robots.txt", "/blessing.txt", "/darshan.json", "/sitemap.xml"]);
const CATS = ["humans", "ai_agents", "search_engines", "link_previews", "other_bots"];
const EVENTS = ["pooja_done", "hash_offered", "card_made", "card_downloaded", "share_native", "share_whatsapp",
  "share_facebook", "share_instagram", "share_copy", "temple_shared"];

function category(ua) {
  if (!ua) return "other_bots";
  if (AI.test(ua)) return "ai_agents";
  if (SEARCH.test(ua)) return "search_engines";
  if (PREVIEW.test(ua)) return "link_previews";
  if (OTHER.test(ua) || !/Mozilla\//.test(ua)) return "other_bots";
  return "humans";
}

function istDate(offsetDays = 0) {
  const t = new Date(Date.now() + 5.5 * 3600 * 1000 + offsetDays * 86400000);
  return t.toISOString().slice(0, 10);
}

async function ensureTable(db) {
  await db.prepare("CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, cat TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, cat))").run();
}

async function add(db, cat) {
  const q = "INSERT INTO counts (day, cat, n) VALUES (?1, ?2, 1) ON CONFLICT(day, cat) DO UPDATE SET n = n + 1";
  try { await db.prepare(q).bind(istDate(), cat).run(); }
  catch (e) { await ensureTable(db); await db.prepare(q).bind(istDate(), cat).run(); }
}

function shape(rows) {
  const o = {}; CATS.forEach(c => (o[c] = 0));
  for (const r of rows) if (r.cat in o) o[r.cat] = r.n;
  o.machines = o.ai_agents + o.search_engines + o.link_previews + o.other_bots;
  return o;
}

function shapeEvents(rows) {
  const o = {}; EVENTS.forEach(e => (o[e] = 0));
  for (const r of rows) { const e = String(r.cat).slice(3); if (e in o) o[e] = r.n; }
  return o;
}

async function stats(db) {
  await ensureTable(db);
  const day = istDate(), month = day.slice(0, 7);
  const t = await db.prepare("SELECT cat, n FROM counts WHERE day = ?1").bind(day).all();
  const m = await db.prepare("SELECT cat, SUM(n) AS n FROM counts WHERE substr(day, 1, 7) = ?1 GROUP BY cat").bind(month).all();
  const a = await db.prepare("SELECT cat, SUM(n) AS n FROM counts GROUP BY cat").all();
  const f = await db.prepare("SELECT MIN(day) AS d FROM counts").first();
  const et = await db.prepare("SELECT cat, n FROM counts WHERE day = ?1 AND cat LIKE 'ev_%'").bind(day).all();
  const em = await db.prepare("SELECT cat, SUM(n) AS n FROM counts WHERE substr(day, 1, 7) = ?1 AND cat LIKE 'ev_%' GROUP BY cat").bind(month).all();
  const ea = await db.prepare("SELECT cat, SUM(n) AS n FROM counts WHERE cat LIKE 'ev_%' GROUP BY cat").all();
  return {
    method: "v2",
    note: "Page requests sorted by the visitor's user agent. Approximate: some machines pretend to be browsers. Every visitor, person or machine, is blessed.",
    today: Object.assign({ date: day }, shape(t.results)),
    month: Object.assign({ month: month }, shape(m.results)),
    all_time: Object.assign({ since: f && f.d }, shape(a.results)),
    offerings: { today: shapeEvents(et.results), month: shapeEvents(em.results), all_time: shapeEvents(ea.results) }
  };
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.pathname === "/stats.json") {
      const body = JSON.stringify(await stats(env.DB), null, 2) + "\n";
      return new Response(body, { headers: {
        "content-type": "application/json; charset=utf-8",
        "access-control-allow-origin": "*",
        "cache-control": "public, max-age=60" } });
    }
    if (url.pathname === "/count") {
      const e = url.searchParams.get("e") || "";
      if (EVENTS.indexOf(e) >= 0 && env.DB) ctx.waitUntil(add(env.DB, "ev_" + e).catch(() => {}));
      return new Response(null, { status: 204, headers: { "cache-control": "no-store" } });
    }
    const p = url.pathname;
    const isPage = request.method === "GET" && (p.endsWith("/") || p.endsWith(".html") || COUNTED.has(p));
    if (isPage && env.DB) ctx.waitUntil(add(env.DB, category(request.headers.get("user-agent") || "")).catch(() => {}));
    return fetch(request);
  }
};
