"use strict";

const path = require("path");
const crypto = require("crypto");
const express = require("express");
const cookieParser = require("cookie-parser");
require("dotenv").config();

const PORT = Number(process.env.PORT) || 3080;
const SITE_PASSWORD = process.env.SITE_PASSWORD || "";
const MAPS_KEY = process.env.GOOGLE_MAPS_API_KEY || "";
const SESSION_SECRET = process.env.SESSION_SECRET || crypto.randomBytes(32).toString("hex");
const COOKIE_NAME = "cng_auth";
const COOKIE_MAX_AGE_MS = 1000 * 60 * 60 * 24 * 14; // 14 days

const root = __dirname;
const app = express();

app.disable("x-powered-by");
app.use(express.urlencoded({ extended: false }));
app.use(express.json({ limit: "32kb" }));
app.use(cookieParser(SESSION_SECRET));

function signToken() {
  const exp = Date.now() + COOKIE_MAX_AGE_MS;
  const payload = `ok.${exp}`;
  const sig = crypto.createHmac("sha256", SESSION_SECRET).update(payload).digest("hex");
  return `${payload}.${sig}`;
}

function validToken(token) {
  if (!token || typeof token !== "string") return false;
  const parts = token.split(".");
  if (parts.length !== 3) return false;
  const [flag, expStr, sig] = parts;
  if (flag !== "ok") return false;
  const exp = Number(expStr);
  if (!Number.isFinite(exp) || Date.now() > exp) return false;
  const payload = `${flag}.${expStr}`;
  const expected = crypto.createHmac("sha256", SESSION_SECRET).update(payload).digest("hex");
  try {
    return crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected));
  } catch {
    return false;
  }
}

function isAuthed(req) {
  if (!SITE_PASSWORD) return true; // open mode if no password configured
  return validToken(req.signedCookies[COOKIE_NAME] || req.cookies[COOKIE_NAME]);
}

function setAuthCookie(res) {
  res.cookie(COOKIE_NAME, signToken(), {
    httpOnly: true,
    signed: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    maxAge: COOKIE_MAX_AGE_MS,
  });
}

function loginPage(errorMsg) {
  const err = errorMsg
    ? `<p class="err">${errorMsg}</p>`
    : "";
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>CNG Planner · Login</title>
<style>
:root{--bg:#0c1410;--card:#142019;--ink:#e8f2ea;--muted:#8aa894;--acc:#3dd68c;--line:#24352b;--bad:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;min-height:100dvh;display:grid;place-items:center;padding:20px;
  background:var(--bg);color:var(--ink);font:16px/1.4 system-ui,sans-serif}
.card{width:min(100%,380px);background:var(--card);border:1px solid var(--line);
  border-radius:16px;padding:22px}
h1{font-size:1.15rem;margin:0 0 6px}
p{color:var(--muted);font-size:.9rem;margin:0 0 14px}
label{display:block;font-size:.75rem;color:var(--muted);margin:0 0 6px;text-transform:uppercase;letter-spacing:.04em}
input{width:100%;padding:12px;border-radius:12px;border:1px solid var(--line);
  background:#0d1812;color:var(--ink);font:inherit;margin:0 0 12px}
button{width:100%;border:0;border-radius:12px;padding:13px;font:inherit;font-weight:650;
  background:var(--acc);color:#062016;cursor:pointer}
.err{color:var(--bad);margin:0 0 12px}
</style>
</head>
<body>
  <form class="card" method="post" action="/login" autocomplete="current-password">
    <h1>Leon TGI · CNG Planner</h1>
    <p>Password required to open the planner.</p>
    ${err}
    <label for="password">Password</label>
    <input id="password" name="password" type="password" required autofocus />
    <button type="submit">Sign in</button>
  </form>
</body>
</html>`;
}

function injectMapsKey(html) {
  const safe = JSON.stringify(MAPS_KEY || "");
  const inject = `window.__CNG_SERVER__=true;window.__GMAPS_KEY__=${safe};`;
  if (html.includes("/*__GMAPS_INJECT__*/")) {
    return html.replace("/*__GMAPS_INJECT__*/", inject);
  }
  return html.replace(
    /(<script>\s*const META =)/,
    `<script>${inject}</script>\n$1`
  );
}

app.get("/login", (req, res) => {
  if (isAuthed(req)) return res.redirect("/");
  res.type("html").send(loginPage());
});

app.post("/login", (req, res) => {
  const password = String((req.body && req.body.password) || "");
  if (!SITE_PASSWORD) {
    setAuthCookie(res);
    return res.redirect("/");
  }
  const a = Buffer.from(password);
  const b = Buffer.from(SITE_PASSWORD);
  const ok =
    a.length === b.length && crypto.timingSafeEqual(a, b);
  if (!ok) {
    res.status(401).type("html").send(loginPage("Wrong password."));
    return;
  }
  setAuthCookie(res);
  res.redirect("/");
});

app.post("/logout", (req, res) => {
  res.clearCookie(COOKIE_NAME);
  res.redirect("/login");
});

app.get("/logout", (req, res) => {
  res.clearCookie(COOKIE_NAME);
  res.redirect("/login");
});

app.get("/healthz", (_req, res) => {
  res.json({ ok: true });
});

app.use((req, res, next) => {
  if (req.path === "/login" || req.path === "/healthz") return next();
  if (isAuthed(req)) return next();
  if (req.accepts("html")) return res.redirect("/login");
  return res.status(401).json({ error: "unauthorized" });
});

app.get("/", (_req, res) => {
  const file = path.join(root, "index.html");
  let html = require("fs").readFileSync(file, "utf8");
  html = injectMapsKey(html);
  res.type("html").send(html);
});

app.get("/index.html", (_req, res) => res.redirect("/"));

// Static extras (readme assets etc.) behind auth — not the HTML entry
app.use(express.static(root, {
  index: false,
  extensions: ["json"],
  setHeaders(res, filePath) {
    if (filePath.endsWith(".html")) {
      res.setHeader("Cache-Control", "no-store");
    }
  },
}));

if (!SITE_PASSWORD) {
  console.warn("[warn] SITE_PASSWORD is empty — site is open (dev mode).");
}
if (!MAPS_KEY) {
  console.warn("[warn] GOOGLE_MAPS_API_KEY is empty — map will use OpenStreetMap pins.");
}

app.listen(PORT, () => {
  console.log(`CNG planner listening on http://127.0.0.1:${PORT}`);
});
