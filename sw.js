/* 자산 변동률 · 서비스 워커
   - 같은 출처(정적 파일·페이지)만 다룬다. 시세 API(naver·yahoo·hyperliquid·okx 등)는 그대로 통과.
   - network-first: 항상 최신 HTML/아이콘을 먼저 받고, 실패했을 때만 캐시로 연다.
   - GitHub Pages 는 Cache-Control: max-age=600 을 주므로, 페이지(HTML)·precache 요청은
     cache: 'no-store' 로 브라우저 HTTP 캐시를 우회한다.
   - CACHE 이름을 올리면 activate 단계에서 이전 캐시를 즉시 삭제한다(v1 → v63). */
const CACHE = 'asset-monitor-v63';
const PRECACHE = ['./', './index.html', './widget.html', './share-codec.js?v=23', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon.svg', './data/kb_buy_index.json', './data/rone_supply_index.json'];

const INDEX_URL = new URL('./index.html', self.location.href).href;
const ROOT_URL = new URL('./', self.location.href).href;

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    try {
      const cache = await caches.open(CACHE);
      await Promise.all(PRECACHE.map((path) => {
        const url = new URL(path, self.location.href).href;
        return fetch(new Request(url, { cache: 'no-store' }))
          .then((res) => { if (res && res.ok) return cache.put(url, res); })
          .catch(() => {});
      }));
    } catch (e) { /* precache 실패는 설치를 막지 않는다 */ }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      /* 자기 앱(asset-monitor-) 캐시만 지운다 — 같은 도메인의 다른 앱 캐시는 남긴다 */
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('asset-monitor-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;   // 외부 시세 API는 브라우저가 직접 호출

  const isNav = req.mode === 'navigate';
  const path = url.pathname;
  if (path !== '/asset-monitor' && !path.startsWith('/asset-monitor/')) return;   // 같은 도메인의 다른 앱 경로는 가로채지 않는다
  /* 페이지 문서 자체(HTML)인지: navigate, document, '/', './'(루트), '*.html' */
  const isHtml = isNav || req.destination === 'document' ||
    path.endsWith('/') || path.endsWith('.html');
  /* 루트 문서(index.html)만 INDEX_URL 키로 모은다 — widget.html 은 자기 주소로 따로 저장해
     오프라인에서 두 페이지가 서로를 덮어쓰지 않게 한다(2026-12-09 widget 추가). */
  const isRootDoc = path.endsWith('/') || path.endsWith('/index.html');
  /* v59·v60 KB 서울 매수우위 · R-ONE 매매수급 주간 시계열 — 매주 목/금요일 갱신되는 정적 JSON이라 항상 network-first(no-store)로
     최신을 먼저 받고, 실패(오프라인)일 때만 캐시로 연다. */
  const isKbbData = path.endsWith('/data/kb_buy_index.json') || path.endsWith('/data/rone_supply_index.json');

  event.respondWith((async () => {
    let res = null;
    try {
      if (isHtml) {
        /* HTTP 캐시(max-age=600)를 건너뛰고 항상 GitHub Pages 최신 HTML을 받는다.
           (navigate 요청은 mode를 바꿔 새로 만들 수 없으므로 URL 문자열로 fetch 한다) */
        res = isNav
          ? await fetch(req.url, { cache: 'no-store', credentials: 'same-origin' })
          : await fetch(new Request(req.url, { cache: 'no-store' }));
      } else if (isKbbData) {
        res = await fetch(new Request(req.url, { cache: 'no-store', credentials: 'same-origin' }));
      } else {
        res = await fetch(req);
      }
    } catch (e) {
      res = null;
    }

    if (res && res.ok && res.type === 'basic') {
      const copy = res.clone();
      const key = (isHtml && isRootDoc) ? INDEX_URL : req.url;
      caches.open(CACHE).then((c) => c.put(key, copy)).catch(() => {});
    }
    if (res) return res;

    /* 네트워크 실패(오프라인)일 때만 자기 앱(CACHE) 안에서만 찾는다 — 다른 앱 캐시는 읽지 않는다 */
    const own = await caches.open(CACHE);
    const hit = await own.match((isHtml && isRootDoc) ? INDEX_URL : req);
    if (hit) return hit;
    const any = await own.match(req);
    if (any) return any;
    if (isNav) {
      const root = await own.match(ROOT_URL);
      if (root) return root;
    }
    return Response.error();
  })());
});
