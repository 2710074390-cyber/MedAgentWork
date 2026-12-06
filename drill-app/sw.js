/* MedKit 网页版 Service Worker：只缓存外壳与题库，不碰账号 /api。
   口径：
   - 静态资源 cache-first（版本号变更时清旧缓存）；
   - 题库分科文件 network-first，断网回缓存；
   - /api/* 一律走网络，绝不缓存（避免把别人的学习状态缓存给下一个人）。
*/
const VERSION = "medkit-web-v2";
/* 数据缓存版本：由 build_questions.py 在每次重建题库时自动改写为索引内容的哈希。
 * 题库一变，旧的 /data/ 缓存即作废，用户刷新一次就能看到新题，不再被 SW 旧缓存卡死。
 * 注意：/data/ 缓存单独用 DATA_VERSION，外壳（index.html/图标）仍用 VERSION，
 * 这样只改题库不会强迫浏览器重拉外壳。 */
const DATA_VERSION = "medkit-data-d6043e0e";
const CODE = (() => { try { return new URL(self.location.href).searchParams.get("sharecode") || ""; } catch (e) { return ""; } })();
const Q = CODE ? "?sharecode=" + encodeURIComponent(CODE) : "";
const SHELL = ["./" + Q, "./manifest.webmanifest" + Q, "./icon.svg" + Q, "./brand/medkit-192.png" + Q, "./brand/medkit-512.png" + Q];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(VERSION).then(cache => cache.addAll(SHELL).catch(() => undefined)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== DATA_VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.indexOf("/api/") === 0) return;
  const isData = url.pathname.indexOf("/data/") >= 0;
  const isNav = req.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith(".html");
  if (isNav) {
    event.respondWith(
      fetch(req).then(resp => {
        const copy = resp.clone();
        caches.open(VERSION).then(cache => cache.put(req, copy)).catch(() => undefined);
        return resp;
      }).catch(() => caches.match(req, { ignoreSearch: true }).then(hit => hit || caches.match("./", { ignoreSearch: true })))
    );
    return;
  }
  if (isData) {
    event.respondWith(
      fetch(req).then(resp => {
        const copy = resp.clone();
        caches.open(DATA_VERSION).then(cache => cache.put(req, copy)).catch(() => undefined);
        return resp;
      }).catch(() => caches.match(req))
    );
    return;
  }
  event.respondWith(
    caches.match(req).then(hit => hit || fetch(req).then(resp => {
      if (resp && resp.ok) {
        const copy = resp.clone();
        caches.open(VERSION).then(cache => cache.put(req, copy)).catch(() => undefined);
      }
      return resp;
    }))
  );
});
