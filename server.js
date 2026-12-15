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
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="theme-color" content="#F2F2F7" media="(prefers-color-scheme: light)" />
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)" />
<title>CNG Planner</title>
<style>
:root{--ground:#F2F2F7;--surface:#fff;--label:#000;--label-2:rgba(60,60,67,.6);--tint:#007AFF;--bad:#FF3B30;
  --lg-blur:18px;--lg-sat:190%;--lg-bright:1.1;--lg-fill-a:.18;--lg-rim-a:.95;
  --font:-apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display",system-ui,sans-serif;
  color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--ground:#000;--surface:#1C1C1E;--label:#F5F5F7;--label-2:rgba(235,235,245,.6);
  --tint:#0A84FF;--lg-bright:1;--lg-fill-a:.32;--lg-rim-a:.5}}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;min-height:100dvh;display:grid;place-items:center;padding:24px;
  background:var(--ground);color:var(--label);font:17px/1.3 var(--font);-webkit-font-smoothing:antialiased;
  background-image:radial-gradient(900px 600px at 10% -10%,rgba(0,122,255,.12),transparent 55%),
    radial-gradient(700px 500px at 100% 0%,rgba(52,199,89,.08),transparent 50%),
    linear-gradient(180deg,var(--ground),#E5E5EA)}
@media (prefers-color-scheme:dark){body{background-image:radial-gradient(900px 600px at 12% -5%,rgba(10,132,255,.2),transparent 55%),
  radial-gradient(700px 500px at 95% 5%,rgba(48,209,88,.1),transparent 50%),linear-gradient(180deg,#000,#0A0A0C)}}
.card{position:relative;isolation:isolate;overflow:hidden;width:min(100%,380px);border-radius:28px;padding:22px 18px;
  background:linear-gradient(152deg,rgba(255,255,255,calc(var(--lg-fill-a)+.12)),rgba(255,255,255,var(--lg-fill-a)));
  -webkit-backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  backdrop-filter:blur(var(--lg-blur)) saturate(var(--lg-sat)) brightness(var(--lg-bright));
  box-shadow:0 34px 70px -30px rgba(0,0,0,.28),0 12px 26px -16px rgba(0,0,0,.18),
    inset 0 1.5px 0 rgba(255,255,255,.78),inset 0 -1px 0 rgba(255,255,255,.16)}
.card::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;pointer-events:none;
  background:linear-gradient(154deg,rgba(255,255,255,var(--lg-rim-a)),rgba(255,255,255,0) 44%,rgba(255,255,255,calc(var(--lg-rim-a)*.66)));
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);
  -webkit-mask-composite:xor;mask-composite:exclude}
.card > *{position:relative;z-index:1}
h1{font-size:34px;line-height:41px;font-weight:700;letter-spacing:.37px;margin:0 0 6px}
p{color:var(--label-2);font-size:15px;line-height:20px;margin:0 0 18px}
label{display:block;font-size:13px;color:var(--label-2);margin:0 0 6px}
input{width:100%;padding:14px 16px;border-radius:14px;border:0;background:rgba(120,120,128,.12);
  color:var(--label);font:inherit;margin:0 0 14px;outline:none}
button{width:100%;border:0;border-radius:999px;padding:14px;font:inherit;font-weight:600;
  background:var(--tint);color:#fff;cursor:pointer;box-shadow:0 8px 18px -10px rgba(0,122,255,.5),inset 0 1px 0 rgba(255,255,255,.35);
  transition:transform .18s cubic-bezier(.2,.9,.3,1)}
button:active{transform:scale(.965)}
.err{color:var(--bad);margin:0 0 12px;font-size:15px}
@media (prefers-color-scheme:dark){.card{background:linear-gradient(152deg,rgba(28,28,30,.44),rgba(28,28,30,.28));
  box-shadow:0 40px 80px -34px rgba(0,0,0,.85),inset 0 1px 0 rgba(255,255,255,.3)}}
</style>
</head>
<body>
  <form class="card" method="post" action="/login" autocomplete="current-password">
    <h1>CNG Planner</h1>
    <p>Enter the password to continue.</p>
    ${err}
    <label for="password">Password</label>
    <input id="password" name="password" type="password" required autofocus />
    <button type="submit">Continue</button>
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
