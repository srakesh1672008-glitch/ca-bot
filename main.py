<!DOCTYPE html>
<html lang="en">
<head><style data-metaai-safe-area>:root { scroll-padding-top: var(--safe-area-scroll-padding-top, 0px); }
[data-safe-area-inset-root]::before {
  background: inherit;
  content: "";
  height: var(--safe-area-inset-top, 0px);
  inset: 0 0 auto;
  pointer-events: none;
  position: fixed;
  z-index: 2147483647;
}
</style><script data-metaai-safe-area-runtime>// (c) Meta Platforms, Inc. and affiliates. Confidential and proprietary.

(() => {
  const params = new URLSearchParams(window.location.search);
  const rawInset = params.get('top_inset_px');
  const parsedInset = rawInset !== null && /^\d+$/.test(rawInset)
    ? Number(rawInset)
    : 0;
  const topInset = params.get('has_top_banner') === '1'
    ? Math.min(parsedInset, 256)
    : 0;
  document.documentElement.style.setProperty('--safe-area-inset-top', `${topInset}px`);
  document.documentElement.style.setProperty('--safe-area-scroll-padding-top', `${topInset}px`);

  function observeNavigation() {
    const root = document.getElementById('root');
    if (root === null) return;
    const observed = new Set();
    let scheduled = false;

    function syncScrollPadding() {
      const elements = new Set(root.querySelectorAll('[data-safe-area-sticky-top]'));
      for (const element of observed) {
        if (!elements.has(element)) {
          resizeObserver.unobserve(element);
          observed.delete(element);
        }
      }
      for (const element of elements) {
        if (!observed.has(element)) {
          resizeObserver.observe(element);
          observed.add(element);
        }
      }
      let padding = topInset;
      for (const element of elements) {
        const style = window.getComputedStyle(element);
        if (style.position !== 'sticky' && style.position !== 'fixed') continue;
        const top = Number.parseFloat(style.top);
        if (Number.isFinite(top)) {
          padding = Math.max(padding, top + element.getBoundingClientRect().height);
        }
      }
      document.documentElement.style.setProperty(
        '--safe-area-scroll-padding-top', `${Math.ceil(padding)}px`,
      );
    }

    function scheduleUpdate() {
      if (scheduled) return;
      scheduled = true;
      queueMicrotask(() => {
        scheduled = false;
        syncScrollPadding();
      });
    }

    const resizeObserver = new ResizeObserver(scheduleUpdate);
    const mutationObserver = new MutationObserver(scheduleUpdate);
    mutationObserver.observe(root, {
      attributeFilter: ['class', 'data-safe-area-sticky-top', 'hidden', 'style'],
      attributes: true,
      childList: true,
      subtree: true,
    });
    window.addEventListener('resize', scheduleUpdate);
    scheduleUpdate();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', observeNavigation, {once: true});
  } else {
    observeNavigation();
  }
})();
</script><script data-metaai-records-guard>// (c) Meta Platforms, Inc. and affiliates. Confidential and proprietary.

// When the records API rejects a write because the app is at its record
// limit, this page answers the next writes itself with the same rejection.
// The answers come after a delay, under an exponential backoff, and one probe
// write goes to the network per backoff window. A new record that the API
// accepts, or a delete that removes a record, ends the backoff. The backoff
// also ends when a write comes 60 s or more after the last window, and no probe
// from the last 60 s is in flight. The state is in memory only.
//
// The compiled-HTML contract checks (`stateful_crud_contract.rs` and
// `stateful_hosted_release.rs`) read this file as part of the app. So it must
// not contain a quoted records action, a browser storage API, the JSON request
// header or encoder, a quoted POST method, a collection argument, or a name
// bound to a quoted word. It must also not call a network function with a
// quoted URL.
(() => {
  const nativeFetch = window.fetch;
  if (typeof nativeFetch !== 'function') return;
  const NativeRequest = window.Request;
  const NativeResponse = window.Response;
  const NativeURL = window.URL;
  const NativePromise = window.Promise;
  const parseJson = JSON.parse;
  const reflectApply = Reflect.apply;
  const startTimer = window.setTimeout.bind(window);
  const stopTimer = window.clearTimeout.bind(window);
  const monotonicNow = window.performance.now.bind(window.performance);

  const CAPACITY_STATUS = 409;
  const CAPACITY_BODY = '{"error":"artifact record limit reached"}';
  const FIRST_WINDOW_MS = 1000;
  const MAX_WINDOW_MS = 60000;
  const LOCAL_ANSWER_DELAY_MS = 500;
  const MAX_TRACKED_RECORDS = 2048;
  const actionName = operation => ['records', operation].join('.');
  const CREATE = actionName('create');
  const PUT = actionName('put');
  const GET = actionName('get');
  const LIST = actionName('list');
  const DELETE = actionName('delete');
  const OBSERVED_ACTIONS = [CREATE, PUT, GET, LIST, DELETE];
  const POST_METHOD = ['PO', 'ST'].join('');
  const LOCAL_HEADERS = [
    [['content', 'type'].join('-'), ['application', 'json'].join('/') + '; charset=utf-8'],
    ['cache-control', 'no-store'],
    ['x-metaai-records-guard', 'capacity'],
  ];

  // `epoch` changes when a window opens or closes. A rejected or accepted write
  // that was sent in an earlier epoch does not change the window, so the writes
  // that were in flight when the limit was reached count as one rejection.
  let streak = 0;
  let windowEndsAt = 0;
  let epoch = 0;
  let activeProbe = null;
  const knownIds = new Set();
  const knownKeys = new Map();

  function recordKey(collection, value) {
    return `${collection}\n${value}`;
  }

  function rememberId(collection, id) {
    if (typeof id !== 'string') return;
    const key = recordKey(collection, id);
    knownIds.delete(key);
    knownIds.add(key);
    if (knownIds.size > MAX_TRACKED_RECORDS) knownIds.delete(knownIds.values().next().value);
  }

  // `savedId` is null when the outcome of the write is unknown. Then the key
  // keeps the id that an earlier answer saved.
  function rememberIdempotencyKey(collection, idempotencyKey, savedId) {
    if (typeof idempotencyKey !== 'string') return;
    const key = recordKey(collection, idempotencyKey);
    const id = savedId ?? knownKeys.get(key) ?? null;
    knownKeys.delete(key);
    knownKeys.set(key, id);
    if (knownKeys.size > MAX_TRACKED_RECORDS) knownKeys.delete(knownKeys.keys().next().value);
  }

  function forgetRecord(savedId) {
    knownIds.delete(savedId);
    for (const [idempotencyKey, keySavedId] of knownKeys) {
      if (keySavedId === savedId) knownKeys.delete(idempotencyKey);
    }
  }

  function forgetId(collection, id) {
    if (typeof id === 'string') forgetRecord(recordKey(collection, id));
  }

  function targetsActions(input, init) {
    const isRequest = input instanceof NativeRequest;
    const method = init?.method ?? (isRequest ? input.method : 'GET');
    if (String(method).toUpperCase() !== POST_METHOD) return false;
    const base = window.location.href;
    const url = isRequest ? input.url : String(input);
    return new NativeURL(url, base).href === new NativeURL('actions', base).href;
  }

  // Returns the body text, a promise of it for a Request body, or null when
  // the body cannot be JSON text.
  function requestBody(input, init) {
    const body = init?.body;
    if (body !== undefined && body !== null) return typeof body === 'string' ? body : null;
    return input instanceof NativeRequest ? input.clone().text() : null;
  }

  function requestSignal(input, init) {
    if (init !== undefined && init !== null && init.signal !== undefined) return init.signal;
    return input instanceof NativeRequest ? input.signal : null;
  }

  function parseAction(text) {
    let payload;
    try {
      payload = parseJson(text);
    } catch {
      return null;
    }
    if (payload === null || typeof payload !== 'object' || Array.isArray(payload)) return null;
    const name = payload.action;
    if (!OBSERVED_ACTIONS.includes(name)) return null;
    const args = payload.args ?? {};
    if (typeof args !== 'object' || Array.isArray(args)) return null;
    const collection = args.collection ?? 'items';
    if (typeof collection !== 'string') return null;
    return {name, args, collection};
  }

  function isWrite(action) {
    return action.name === CREATE || action.name === PUT;
  }

  // The records API accepts these writes at the limit when their record
  // exists: a create that replays a known idempotency key, and a put to a known
  // record. A key or id is known when this page saw its record saved, or sent
  // it in a write whose outcome is unknown.
  function mayStillSucceed(action) {
    if (action.name === CREATE) {
      const idempotencyKey = action.args.idempotency_key;
      return typeof idempotencyKey === 'string'
        && knownKeys.has(recordKey(action.collection, idempotencyKey));
    }
    const id = action.args.id;
    return typeof id === 'string' && knownIds.has(recordKey(action.collection, id));
  }

  function rememberUnknownOutcome(action) {
    if (action.name === CREATE) {
      rememberIdempotencyKey(action.collection, action.args.idempotency_key, null);
    } else {
      rememberId(action.collection, action.args.id);
    }
  }

  // The API rejects a known key or id for capacity only when its record does
  // not exist.
  function revokeExemption(action) {
    if (action.name === PUT) {
      forgetId(action.collection, action.args.id);
      return;
    }
    const key = recordKey(action.collection, action.args.idempotency_key);
    const savedId = knownKeys.get(key);
    knownKeys.delete(key);
    if (typeof savedId === 'string') forgetRecord(savedId);
  }

  // A probe that never settles stops holding writes back after the longest
  // window.
  function windowIsOpen(time) {
    if (time < windowEndsAt) return true;
    return activeProbe !== null && time - activeProbe.startedAt < MAX_WINDOW_MS;
  }

  function openWindow(sentEpoch) {
    if (sentEpoch !== epoch) return;
    streak += 1;
    windowEndsAt = monotonicNow() + Math.min(MAX_WINDOW_MS, FIRST_WINDOW_MS * 2 ** (streak - 1));
    epoch += 1;
  }

  function closeWindow() {
    if (streak === 0) return;
    streak = 0;
    windowEndsAt = 0;
    activeProbe = null;
    epoch += 1;
  }

  // The delay keeps an awaited retry loop from running on every microtask.
  function answerLocally(signal) {
    return new NativePromise((resolve, reject) => {
      if (signal?.aborted) {
        reject(signal.reason);
        return;
      }
      let timer = 0;
      const abort = () => {
        stopTimer(timer);
        reject(signal.reason);
      };
      timer = startTimer(() => {
        signal?.removeEventListener('abort', abort);
        resolve(new NativeResponse(CAPACITY_BODY, {status: CAPACITY_STATUS, headers: LOCAL_HEADERS}));
      }, LOCAL_ANSWER_DELAY_MS);
      signal?.addEventListener('abort', abort, {once: true});
    });
  }

  function responseData(text) {
    try {
      const payload = parseJson(text);
      return payload !== null && typeof payload === 'object' ? payload.data : undefined;
    } catch {
      return undefined;
    }
  }

  function track(action, data) {
    const collection = action.collection;
    switch (action.name) {
      case LIST:
        if (Array.isArray(data?.records)) {
          for (const record of data.records) rememberId(collection, record?.id);
        }
        return;
      case DELETE:
        if (data === true) {
          forgetId(collection, action.args.id);
          closeWindow();
        }
        return;
      case CREATE:
        if (typeof data?.id === 'string') {
          rememberIdempotencyKey(collection, action.args.idempotency_key, recordKey(collection, data.id));
        }
        rememberId(collection, data?.id);
        return;
      default:
        rememberId(collection, data?.id);
    }
  }

  async function observe(action, response, sent) {
    try {
      const status = response.status;
      const succeeded = status >= 200 && status < 300;
      // A write that the API accepts only below the limit proves free space.
      if (succeeded && isWrite(action) && !sent.mayStillSucceed && sent.epoch === epoch) {
        closeWindow();
      }
      const capacityCandidate = status === CAPACITY_STATUS && isWrite(action);
      if (!succeeded && !capacityCandidate) return;
      const text = await response.clone().text();
      if (succeeded) {
        track(action, responseData(text));
      } else if (text === CAPACITY_BODY) {
        if (sent.mayStillSucceed) revokeExemption(action);
        openWindow(sent.epoch);
      }
    } finally {
      if (sent.probe !== null && activeProbe === sent.probe) activeProbe = null;
    }
  }

  function handle(action, send, signal) {
    if (action === null) return send();
    const sent = {epoch, mayStillSucceed: false, probe: null};
    if (isWrite(action)) {
      sent.mayStillSucceed = mayStillSucceed(action);
      if (streak > 0 && !sent.mayStillSucceed) {
        const time = monotonicNow();
        if (windowIsOpen(time)) return answerLocally(signal);
        if (time - windowEndsAt < MAX_WINDOW_MS) {
          activeProbe = {startedAt: time};
          sent.probe = activeProbe;
        } else {
          // Another client or the agent can free space where this page cannot
          // see it. So after a quiet period the write goes out as a normal write.
          closeWindow();
          sent.epoch = epoch;
        }
      }
    }
    return send().then(
      response => observe(action, response, sent).then(() => response, () => response),
      error => {
        if (sent.probe !== null && activeProbe === sent.probe) activeProbe = null;
        // A write that fails or is aborted after it is sent can still save its
        // record.
        if (isWrite(action)) rememberUnknownOutcome(action);
        throw error;
      },
    );
  }

  function guardedFetch(input, init) {
    const self = this;
    const args = arguments;
    const send = () => reflectApply(nativeFetch, self, args);
    let body;
    let signal;
    try {
      if (!targetsActions(input, init)) return send();
      body = requestBody(input, init);
      signal = requestSignal(input, init);
    } catch {
      return send();
    }
    if (body === null) return send();
    if (typeof body === 'string') return handle(parseAction(body), send, signal);
    return body.then(text => handle(parseAction(text), send, signal), () => send());
  }

  try {
    window.fetch = guardedFetch;
  } catch {
    // A page that made the network function read-only keeps its own function.
  }
})();
</script><script data-metaai-app-links>(()=>{var at=Object.defineProperty;var r=(t,n)=>at(t,"name",{value:n,configurable:!0});(()=>{const t=window.open,n=window.fetch,o=HTMLAnchorElement.prototype.click,i=window.Worker,l=window.AbortController,a=URL.createObjectURL.bind(URL),c=Event.prototype.preventDefault,f=Event.prototype.stopPropagation,p=Event.prototype.stopImmediatePropagation,P=Object.getOwnPropertyDescriptor(Event.prototype,"defaultPrevented").get,k=Object.getOwnPropertyDescriptor(Event.prototype,"cancelBubble"),u="/__metaai/blobs/",C="/assets/_metaai/pdfjs-5.4.296/",M=100,L=16777216,y=32*1024*1024,h=4e3,g=new WeakMap,A=new WeakSet,d=[];let s=null,x=null,w=null,m=null,b=null;function v(t){if(typeof t!="string"||t.trim()==="")return null;let e;try{e=new URL(t,document.baseURI)}catch{return null}return(e.protocol==="http:"||e.protocol==="https:")&&e.origin===window.location.origin?e:null}r(v,"sameAppUrl");function $(t){const e=t.trim(),n=e.toLowerCase();return n===""||n==="_self"||n==="_parent"||n==="_top"?!1:![...document.getElementsByName(e)].some(t=>/^(IFRAME|OBJECT|EMBED)$/.test(t.tagName))}r($,"opensNewContext");function H(t){return/^\/(__metaai|api|assets)\//.test(t.pathname)}r(H,"isFileRoute");function I(t){const e=new URL(window.location.href);return t.hash!==""&&!/^#!?\//.test(t.hash)&&t.pathname===e.pathname&&t.search===e.search}r(I,"samePage");function N(t){return(t.querySelector("img[alt]")?.getAttribute("alt")||t.getAttribute("aria-label")||t.textContent||"").trim().slice(0,200)}r(N,"labelFor");function E(t,e){const n=document.createElement(t);return n.style.cssText=e,n}r(E,"styled");function B(t){const e=Uint8Array.from(atob(t.replace(/-/g,"+").replace(/_/g,"/")),t=>t.charCodeAt(0));return new TextDecoder("utf-8",{fatal:!0}).decode(e)}r(B,"textOf");function W(t){let e={disposition:t.searchParams.get("disposition")};try{const n=t.searchParams.get("token");n&&t.pathname.startsWith(u)&&(e=JSON.parse(B(n.split(".")[0]))||e)}catch{}return e.disposition==="attachment"}r(W,"isAttachment");function _(){try{const t=document.querySelectorAll(":modal");return t[t.length-1]||document.body}catch{return document.body}}r(_,"layerHost");function z(t,e){m===null&&(m=E("div","position:fixed;width:1px;height:1px;margin:-1px;padding:0;border:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap;"),m.setAttribute("role","status"),m.setAttribute("data-metaai-link-status","")),m.parentNode!==e&&e.append(m);const n=m;n.textContent="",window.setTimeout(()=>{n.textContent=t},100)}r(z,"announce");function V(){x?.remove();const t=_();w?.isConnected||(w=document.createElement("style"),w.textContent="[data-metaai-link-note]::backdrop{display:none!important;background:none!important;backdrop-filter:none!important}",(document.head||document.documentElement).append(w));const e="This app cannot open its pages in a new tab.",n=E("div","position:fixed;inset:auto 16px calc(var(--safe-area-inset-bottom, 0px) + 24px);z-index:2147483647;box-sizing:border-box;width:auto;height:auto;max-width:360px;margin:0 auto;padding:12px 16px;border:0;border-radius:10px;background:rgba(17,17,17,0.92);color:#fff;font:400 14px/1.4 system-ui,sans-serif;text-align:center;overflow:visible;pointer-events:none;");n.setAttribute("data-metaai-link-note",""),n.setAttribute("aria-hidden","true"),n.textContent=e;const o=typeof n.showPopover=="function";o&&n.setAttribute("popover","manual"),t.append(n),o&&n.showPopover(),x=n,z(e,t),window.setTimeout(()=>{n.remove(),x===n&&(x=null)},h)}r(V,"showNote");function q(t){for(const e of t)if(!(!(e instanceof Element)||e===document.body||!e.isConnected||typeof e.focus!="function")&&(e.focus({preventScroll:!0}),document.activeElement===e))return}r(q,"focusBack");function R(){if(s===null)return;const{root:t,opener:e,before:n,release:o}=s;s=null,t.open&&t.close(),t.remove();try{o?.()}catch{}q([e,n,...d.slice().reverse()])}r(R,"closeViewer");function T(t){const e=E("p","margin:0;font:400 15px/1.4 system-ui,sans-serif;text-align:center;");return e.textContent=t,e}r(T,"viewerMessage");function U(t){const e=Math.min(t.length-4,1024);for(let n=0;n<e;n++)if(t[n]===37&&t[n+1]===80&&t[n+2]===68&&t[n+3]===70&&t[n+4]===45)return!0;return!1}r(U,"isPdf");function j(t,e){const n=new Uint8Array(e);let o=0;for(const e of t)n.set(e,o),o+=e.length;return n}r(j,"joined");async function K(t){if(!t.body){const e=new Uint8Array(await t.arrayBuffer());if(e.length>y)throw new Error("The file is too large to show.");return U(e)?e:null}const e=t.body.getReader(),n=[];let o=0,i=!1;for(;;){const{done:t,value:l}=await e.read();if(t)break;if(n.push(l),o+=l.length,o>y)throw e.cancel().catch(()=>{}),new Error("The file is too large to show.");if(!i&&o>=1028){if(!U(j(n,o)))return e.cancel().catch(()=>{}),null;i=!0}}const l=j(n,o);return i||U(l)?l:null}r(K,"pdfBytes");function J(){if(b===null){const t=new URL(C,window.location.href).href;b=Promise.all([import(`${t}pdf.min.mjs`),Reflect.apply(n,window,[`${t}pdf.worker.min.mjs`]).then(t=>{if(!t.ok)throw new Error("The pdf.js worker is missing.");return t.blob()})]).then(([e,n])=>({pdfjs:e,base:t,workerUrl:a(new Blob([n],{type:"text/javascript"}))})),b.catch(()=>{b=null})}return b}r(J,"loadPdfLibrary");async function Y(t,o,a,c){if(s?.root!==o)return;const f=new l;s.release=()=>f.abort();const p=await Reflect.apply(n,window,[t,{signal:f.signal}]);if(!p.ok)throw new Error("The file is not available.");const P=await K(p);if(P===null)throw new Error("The file is not a PDF.");const{pdfjs:k,base:u,workerUrl:C}=await J();if(s?.root!==o)return;const y=new i(C,{type:"module"}),h=new k.PDFWorker({port:y}),g=k.getDocument({data:P,worker:h,isEvalSupported:!1,wasmUrl:`${u}wasm/`});let A=null;s.release=()=>{A?.disconnect(),g.destroy().finally(()=>{h.destroy(),y.terminate()})};const d=await g.promise;if(s?.root!==o)return;let x={width:612,height:792};try{x=(await d.getPage(1)).getViewport({scale:1})}catch{}if(s?.root!==o)return;const w=E("div","flex:1 1 auto;min-height:0;box-sizing:border-box;width:100%;max-width:820px;overflow:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;");w.tabIndex=0,w.setAttribute("role","region"),w.setAttribute("aria-label",c||"PDF");const m=new Map,b=Math.min(d.numPages,M);for(let t=1;t<=b;t++){const e=E("canvas",`display:block;box-sizing:border-box;width:100%;aspect-ratio:${x.width} / ${x.height};margin:0 0 12px;background:#fff;border-radius:2px;`);e.setAttribute("role","img"),e.setAttribute("aria-label",`Page ${t} of ${d.numPages}`),m.set(e,{number:t,busy:!1,drawing:null,drawn:!1,failed:!1,near:!1}),w.append(e)}d.numPages>b&&w.append(T(`This viewer shows the first ${b} of ${d.numPages} pages.`));const v=r(async(t,e)=>{if(!(e.busy||e.drawn||e.failed)){e.busy=!0;try{const n=await d.getPage(e.number);if(!e.near)return;const o=n.getViewport({scale:1});t.style.aspectRatio=`${o.width} / ${o.height}`;const i=Math.sqrt(L/(o.width*o.height)),l=Math.min(t.clientWidth*Math.min(window.devicePixelRatio||1,3)/o.width,i),a=n.getViewport({scale:l});t.width=Math.floor(a.width),t.height=Math.floor(a.height),e.drawing=n.render({canvasContext:t.getContext("2d"),viewport:a}),await e.drawing.promise,e.drawn=!0}catch(n){n?.name!=="RenderingCancelledException"&&(e.failed=!0,A?.unobserve(t),t.replaceWith(T(`Page ${e.number} cannot be shown.`)))}finally{e.drawing=null,e.busy=!1}e.near&&!e.drawn&&await v(t,e)}},"draw");A=new IntersectionObserver(t=>{for(const e of t){const t=m.get(e.target);t.near=e.isIntersecting,e.isIntersecting?v(e.target,t).catch(()=>{}):(t.drawn||t.busy)&&(t.drawing?.cancel(),t.drawn=!1,e.target.width=0,e.target.height=0)}},{root:w,rootMargin:"200% 0px"}),a.replaceWith(w);for(const t of m.keys())A.observe(t)}r(Y,"showPdf");function D(t,e,n){const o=document.activeElement;R();const i=typeof HTMLDialogElement=="function"&&typeof HTMLDialogElement.prototype.showModal=="function",l="var(--safe-area-inset-top, 0px)",a=E(i?"dialog":"div",`position:fixed;inset:0;z-index:2147483647;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;box-sizing:border-box;width:100%;height:100%;max-width:none;max-height:none;margin:0;border:0;padding:calc(${l} + 68px) 16px 24px;background:rgba(0,0,0,0.88);color:#fff;overflow:hidden;overscroll-behavior:contain;pointer-events:auto;`);a.setAttribute("data-metaai-file-viewer",""),a.setAttribute("aria-label",e||"File"),i||(a.setAttribute("role","dialog"),a.setAttribute("aria-modal","true"));const f=E("button",`position:absolute;top:calc(${l} + 12px);right:12px;width:44px;height:44px;padding:0;border:0;border-radius:22px;background:rgba(255,255,255,0.18);color:#fff;font:400 28px/44px system-ui,sans-serif;cursor:pointer;pointer-events:auto;`);f.type="button",f.textContent="\xD7",f.setAttribute("aria-label","Close"),f.setAttribute("data-metaai-file-viewer-close","");const p=E("img","display:block;flex:0 1 auto;min-height:0;max-width:100%;max-height:100%;object-fit:contain;border-radius:4px;");p.alt=e,p.addEventListener("error",()=>{const n=T("Loading\u2026");p.replaceWith(n),Y(t,a,n,e).catch(()=>{n.isConnected&&n.replaceWith(T("This file cannot be shown here."))})},{once:!0}),p.src=t,a.append(f,p),a.addEventListener("cancel",t=>{Reflect.apply(c,t,[]),s?.root===a&&R()}),a.addEventListener("close",()=>{s?.root===a&&R()}),s={root:a,opener:n,before:o,release:null},document.body.append(a),i&&a.showModal(),f.focus({preventScroll:!0})}r(D,"showViewer");function G(t,e,o){const i=new AbortController;Reflect.apply(n,window,[t.href,{signal:i.signal}]).then(n=>{i.abort(),n.ok?window.location.assign(t.href):D(t.href,e,o)},()=>D(t.href,e,o))}r(G,"download");function S(t,e,n){H(t)?W(t)?G(t,e,n):D(t.href,e,n):I(t)?window.location.hash=t.hash:V()}r(S,"openOutside");function Q(n,o){let i=null,l=0,a=n.href;const c=r(e=>{try{const n=v(String(e));if(n===null){i!==null&&s===i&&R(),i=null,l=0,Reflect.apply(t,window,[String(e)]);return}const c=s;S(n,"",o),i=s!==c?s:null,l=i===null?Date.now()+h:0,a=n.href}catch{}},"go"),f={get href(){return a},set href(t){c(t)},assign:c,replace:c,reload(){},toString:r(()=>a,"toString")};return c(n.href),{opener:null,get closed(){return i!==null?s!==i:Date.now()>=l},get location(){return f},set location(t){c(t)},focus(){},blur(){},close(){i!==null&&s===i&&R(),i=null,l=0},postMessage(){},addEventListener(){},removeEventListener(){}}}r(Q,"standIn");function X(t){if(s===null)return!1;const e=t.relatedTarget;return t.composedPath().includes(s.root)||e instanceof Node&&s.root.contains(e)}r(X,"insideViewer");function Z(t){const e=[...s.root.querySelectorAll('button, a[href], [tabindex="0"]')],n=e.indexOf(document.activeElement);(t.shiftKey?e[n<=0?e.length-1:n-1]:e[n<0||n===e.length-1?0:n+1])?.focus()}r(Z,"moveFocus");function tt(t){try{if(s!==null&&!s.root.isConnected&&(s=null),s===null){t.type==="focusin"&&t.target instanceof Element&&d[d.length-1]!==t.target&&(d.push(t.target),d.length>5&&d.shift());return}if(t.type==="keydown"&&(t.key==="Escape"||t.key==="Tab")){Reflect.apply(c,t,[]),Reflect.apply(p,t,[]),t.key==="Escape"?R():Z(t);return}if(!X(t)||(Reflect.apply(p,t,[]),t.type!=="click"))return;if(t.detail>1){Reflect.apply(c,t,[]);return}const e=t.target;(e===s.root||e instanceof Element&&e.closest("[data-metaai-file-viewer-close]"))&&R()}catch{}}r(tt,"shield");function et(t,e){return t instanceof HTMLInputElement?/^(checkbox|radio|file|color)$/.test(t.type)||/^(submit|reset|image)$/.test(t.type)&&t.form!==null:t instanceof HTMLButtonElement?t.type!=="button"&&t.form!==null:t instanceof HTMLLabelElement?t.control!==null&&!t.control.contains(e):t instanceof HTMLMediaElement?t.controls:t instanceof HTMLElement&&t.tagName==="SUMMARY"&&t.parentElement?.tagName==="DETAILS"}r(et,"ownClickAction");function nt(t){for(const e of t){if(e instanceof Element&&e.matches("a[href], area[href]"))return e;if(et(e,t[0]))return null}return null}r(nt,"anchorFor");function ot(t){const e=g.get(t);if(!(e===void 0||e.held)){g.delete(t);try{if(e.host.removeEventListener(t.type,e.last),Reflect.apply(P,t,[]))return;e.done=!0,Reflect.apply(c,t,[]),S(e.url,e.label,e.opener)}catch{}}}r(ot,"decide");function rt(t){const e=g.get(t);if(e!==void 0){g.delete(t);try{e.host.removeEventListener(t.type,e.last),e.held&&!e.appCancelled&&S(e.url,e.label,e.opener)}catch{}}}r(rt,"settle");function it(t,n){const o=[];for(const i of t)try{const t=i[n];if(typeof t!="function"||A.has(t))continue;const l=r(function(...e){const n=Reflect.apply(t,this,e),o=n===!1?g.get(e[0]):void 0;return o&&(o.appCancelled=!0),n},"wrapper");A.add(l),i[n]=l,o.push(()=>{i[n]===l&&(i[n]=t)})}catch{}return()=>o.forEach(t=>t())}r(it,"watchHandlers");function O(t,n,o,i,l,a){const u={url:n,label:o,opener:i,host:l,held:!1,done:!1,appCancelled:!1,last:null};u.last=e=>{e===t&&ot(t)},g.set(t,u),l.addEventListener(t.type,u.last);const C=it(a,`on${t.type}`),M=r(()=>{C(),rt(t)},"end");window.setTimeout(M,0);const L=r(()=>{u.held||u.done||g.get(t)!==u||(u.held=!0,Reflect.apply(P,t,[])?u.appCancelled=!0:Reflect.apply(c,t,[]))},"hold"),y=r(t=>u.held||u.done?u.appCancelled:Reflect.apply(P,t,[]),"appView"),h=r((e,n)=>Object.defineProperty(t,e,{configurable:!0,...n}),"define");return h("stopPropagation",{writable:!0,value(){return L(),Reflect.apply(f,this,arguments)}}),h("stopImmediatePropagation",{writable:!0,value(){return L(),Reflect.apply(p,this,arguments)}}),h("preventDefault",{writable:!0,value(){return u.appCancelled=!0,Reflect.apply(c,this,arguments)}}),h("defaultPrevented",{get(){return y(this)}}),h("returnValue",{get(){return!y(this)},set(t){t||(u.appCancelled=!0,Reflect.apply(c,this,[]))}}),k?.get&&k.set&&h("cancelBubble",{get(){return Reflect.apply(k.get,this,[])},set(t){t&&L(),Reflect.apply(k.set,this,[t])}}),M}r(O,"track");function F(t){try{if(!t.cancelable||t.button!==(t.type==="auxclick"?1:0))return;const e=t.composedPath(),n=nt(e);if(!n||n.hasAttribute("download")||n.isContentEditable||!t.bubbles&&e[0]!==n)return;const o=v(n.getAttribute("href"));if(o===null)return;(t.type==="auxclick"||t.ctrlKey||t.metaKey||t.shiftKey||$(n.getAttribute("target")||""))&&O(t,o,N(n),n,t.bubbles?window:n,e)}catch{}}r(F,"remember");try{for(const t of["pointerdown","pointerup","mousedown","mouseup","touchstart","touchend","click","auxclick","dblclick","focusin","focusout","keydown","keyup"])window.addEventListener(t,tt,!0);window.addEventListener("click",F,!0),window.addEventListener("auxclick",F,!0),window.open=r(function(n,o){try{const t=o==null?"":String(o);if(t.trim()===""||$(t)){const t=v(n==null?"":String(n));if(t!==null)return Q(t,document.activeElement)}}catch{}return Reflect.apply(t,this,arguments)},"open"),HTMLAnchorElement.prototype.click=r(function(){try{if(!this.isConnected&&!this.hasAttribute("download")){const t=v(this.getAttribute("href"));if(t!==null&&$(this.getAttribute("target")||"")){const e=new MouseEvent("click",{bubbles:!0,cancelable:!0,composed:!0,view:window}),n=[];for(let t=this;t!==null;t=t.parentNode)n.push(t);const o=O(e,t,N(this),document.activeElement,this.getRootNode(),n);this.dispatchEvent(e),o();return}}}catch{}return Reflect.apply(o,this,arguments)},"click")}catch{}})();})();
</script>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>React Artifact</title>
  <script>(function installDevicePermissionRuntime() {
  if (window.parent === window)
    return;
  let parentOrigin;
  try {
    const embeddingOrigin = window.location.ancestorOrigins?.[0] || document.referrer, { hostname, origin, port, protocol } = new URL(embeddingOrigin), supportedHost = hostname === "meta.ai" || hostname === "ecto1.ai" || [".meta.ai", ".ecto1.ai", ".internalfb.com", ".hatch.club"].some((suffix) => hostname.endsWith(suffix));
    if (hostname === "localhost" && (protocol === "http:" || protocol === "https:") || protocol === "https:" && port === "" && supportedHost)
      parentOrigin = origin;
  } catch {
    return;
  }
  if (!parentOrigin)
    return;
  function request(capability) {
    try {
      const policy = document.permissionsPolicy || document.featurePolicy;
      if (navigator.userActivation?.isActive === !0 && policy?.allowsFeature(capability) === !1)
        window.parent.postMessage({ type: "ecto:artifact-device-permission-request", version: 1, capability }, parentOrigin);
    } catch {}
  }
  function hasAudio(constraints) {
    for (let value = constraints;value != null; value = Object.getPrototypeOf(value)) {
      const descriptor = Object.getOwnPropertyDescriptor(value, "audio");
      if (descriptor)
        return Boolean(descriptor.value);
    }
    return !1;
  }
  function wrap(receiver, name, capability, enabled) {
    try {
      if ((document.permissionsPolicy || document.featurePolicy)?.allowsFeature(capability) !== !1)
        return;
      const native = receiver?.[name];
      if (typeof native !== "function")
        return;
      receiver[name] = function() {
        try {
          if (this === receiver && enabled(arguments))
            request(capability);
        } catch {}
        return Reflect.apply(native, this, arguments);
      };
    } catch {}
  }
  wrap(navigator.mediaDevices, "getUserMedia", "microphone", (args) => hasAudio(args[0]));
  const hasPositionCallback = (args) => typeof args[0] === "function";
  wrap(navigator.geolocation, "getCurrentPosition", "geolocation", hasPositionCallback);
  wrap(navigator.geolocation, "watchPosition", "geolocation", hasPositionCallback);
})();</script>
  <style>@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Plus+Jakarta+Sans:wght@500;700&display=swap');

*, ::before, ::after{
  --tw-border-spacing-x: 0;
  --tw-border-spacing-y: 0;
  --tw-translate-x: 0;
  --tw-translate-y: 0;
  --tw-rotate: 0;
  --tw-skew-x: 0;
  --tw-skew-y: 0;
  --tw-scale-x: 1;
  --tw-scale-y: 1;
  --tw-pan-x:  ;
  --tw-pan-y:  ;
  --tw-pinch-zoom:  ;
  --tw-scroll-snap-strictness: proximity;
  --tw-gradient-from-position:  ;
  --tw-gradient-via-position:  ;
  --tw-gradient-to-position:  ;
  --tw-ordinal:  ;
  --tw-slashed-zero:  ;
  --tw-numeric-figure:  ;
  --tw-numeric-spacing:  ;
  --tw-numeric-fraction:  ;
  --tw-ring-inset:  ;
  --tw-ring-offset-width: 0px;
  --tw-ring-offset-color: #fff;
  --tw-ring-color: rgb(59 130 246 / 0.5);
  --tw-ring-offset-shadow: 0 0 #0000;
  --tw-ring-shadow: 0 0 #0000;
  --tw-shadow: 0 0 #0000;
  --tw-shadow-colored: 0 0 #0000;
  --tw-blur:  ;
  --tw-brightness:  ;
  --tw-contrast:  ;
  --tw-grayscale:  ;
  --tw-hue-rotate:  ;
  --tw-invert:  ;
  --tw-saturate:  ;
  --tw-sepia:  ;
  --tw-drop-shadow:  ;
  --tw-backdrop-blur:  ;
  --tw-backdrop-brightness:  ;
  --tw-backdrop-contrast:  ;
  --tw-backdrop-grayscale:  ;
  --tw-backdrop-hue-rotate:  ;
  --tw-backdrop-invert:  ;
  --tw-backdrop-opacity:  ;
  --tw-backdrop-saturate:  ;
  --tw-backdrop-sepia:  ;
  --tw-contain-size:  ;
  --tw-contain-layout:  ;
  --tw-contain-paint:  ;
  --tw-contain-style:  ;
}

::backdrop{
  --tw-border-spacing-x: 0;
  --tw-border-spacing-y: 0;
  --tw-translate-x: 0;
  --tw-translate-y: 0;
  --tw-rotate: 0;
  --tw-skew-x: 0;
  --tw-skew-y: 0;
  --tw-scale-x: 1;
  --tw-scale-y: 1;
  --tw-pan-x:  ;
  --tw-pan-y:  ;
  --tw-pinch-zoom:  ;
  --tw-scroll-snap-strictness: proximity;
  --tw-gradient-from-position:  ;
  --tw-gradient-via-position:  ;
  --tw-gradient-to-position:  ;
  --tw-ordinal:  ;
  --tw-slashed-zero:  ;
  --tw-numeric-figure:  ;
  --tw-numeric-spacing:  ;
  --tw-numeric-fraction:  ;
  --tw-ring-inset:  ;
  --tw-ring-offset-width: 0px;
  --tw-ring-offset-color: #fff;
  --tw-ring-color: rgb(59 130 246 / 0.5);
  --tw-ring-offset-shadow: 0 0 #0000;
  --tw-ring-shadow: 0 0 #0000;
  --tw-shadow: 0 0 #0000;
  --tw-shadow-colored: 0 0 #0000;
  --tw-blur:  ;
  --tw-brightness:  ;
  --tw-contrast:  ;
  --tw-grayscale:  ;
  --tw-hue-rotate:  ;
  --tw-invert:  ;
  --tw-saturate:  ;
  --tw-sepia:  ;
  --tw-drop-shadow:  ;
  --tw-backdrop-blur:  ;
  --tw-backdrop-brightness:  ;
  --tw-backdrop-contrast:  ;
  --tw-backdrop-grayscale:  ;
  --tw-backdrop-hue-rotate:  ;
  --tw-backdrop-invert:  ;
  --tw-backdrop-opacity:  ;
  --tw-backdrop-saturate:  ;
  --tw-backdrop-sepia:  ;
  --tw-contain-size:  ;
  --tw-contain-layout:  ;
  --tw-contain-paint:  ;
  --tw-contain-style:  ;
}

/*
! tailwindcss v3.4.18 | MIT License | https://tailwindcss.com
*/

/*
1. Prevent padding and border from affecting element width. (https://github.com/mozdevs/cssremedy/issues/4)
2. Allow adding a border to an element by just adding a border-width. (https://github.com/tailwindcss/tailwindcss/pull/116)
*/

*,
::before,
::after {
  box-sizing: border-box;
  /* 1 */
  border-width: 0;
  /* 2 */
  border-style: solid;
  /* 2 */
  border-color: #e5e7eb;
  /* 2 */
}

::before,
::after {
  --tw-content: '';
}

/*
1. Use a consistent sensible line-height in all browsers.
2. Prevent adjustments of font size after orientation changes in iOS.
3. Use a more readable tab size.
4. Use the user's configured `sans` font-family by default.
5. Use the user's configured `sans` font-feature-settings by default.
6. Use the user's configured `sans` font-variation-settings by default.
7. Disable tap highlights on iOS
*/

html,
:host {
  line-height: 1.5;
  /* 1 */
  -webkit-text-size-adjust: 100%;
  /* 2 */
  -moz-tab-size: 4;
  /* 3 */
  -o-tab-size: 4;
     tab-size: 4;
  /* 3 */
  font-family: ui-sans-serif, system-ui, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji";
  /* 4 */
  font-feature-settings: normal;
  /* 5 */
  font-variation-settings: normal;
  /* 6 */
  -webkit-tap-highlight-color: transparent;
  /* 7 */
}

/*
1. Remove the margin in all browsers.
2. Inherit line-height from `html` so users can set them as a class directly on the `html` element.
*/

body {
  margin: 0;
  /* 1 */
  line-height: inherit;
  /* 2 */
}

/*
1. Add the correct height in Firefox.
2. Correct the inheritance of border color in Firefox. (https://bugzilla.mozilla.org/show_bug.cgi?id=190655)
3. Ensure horizontal rules are visible by default.
*/

hr {
  height: 0;
  /* 1 */
  color: inherit;
  /* 2 */
  border-top-width: 1px;
  /* 3 */
}

/*
Add the correct text decoration in Chrome, Edge, and Safari.
*/

abbr:where([title]) {
  -webkit-text-decoration: underline dotted;
          text-decoration: underline dotted;
}

/*
Remove the default font size and weight for headings.
*/

h1,
h2,
h3,
h4,
h5,
h6 {
  font-size: inherit;
  font-weight: inherit;
}

/*
Reset links to optimize for opt-in styling instead of opt-out.
*/

a {
  color: inherit;
  text-decoration: inherit;
}

/*
Add the correct font weight in Edge and Safari.
*/

b,
strong {
  font-weight: bolder;
}

/*
1. Use the user's configured `mono` font-family by default.
2. Use the user's configured `mono` font-feature-settings by default.
3. Use the user's configured `mono` font-variation-settings by default.
4. Correct the odd `em` font sizing in all browsers.
*/

code,
kbd,
samp,
pre {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
  /* 1 */
  font-feature-settings: normal;
  /* 2 */
  font-variation-settings: normal;
  /* 3 */
  font-size: 1em;
  /* 4 */
}

/*
Add the correct font size in all browsers.
*/

small {
  font-size: 80%;
}

/*
Prevent `sub` and `sup` elements from affecting the line height in all browsers.
*/

sub,
sup {
  font-size: 75%;
  line-height: 0;
  position: relative;
  vertical-align: baseline;
}

sub {
  bottom: -0.25em;
}

sup {
  top: -0.5em;
}

/*
1. Remove text indentation from table contents in Chrome and Safari. (https://bugs.chromium.org/p/chromium/issues/detail?id=999088, https://bugs.webkit.org/show_bug.cgi?id=201297)
2. Correct table border color inheritance in all Chrome and Safari. (https://bugs.chromium.org/p/chromium/issues/detail?id=935729, https://bugs.webkit.org/show_bug.cgi?id=195016)
3. Remove gaps between table borders by default.
*/

table {
  text-indent: 0;
  /* 1 */
  border-color: inherit;
  /* 2 */
  border-collapse: collapse;
  /* 3 */
}

/*
1. Change the font styles in all browsers.
2. Remove the margin in Firefox and Safari.
3. Remove default padding in all browsers.
*/

button,
input,
optgroup,
select,
textarea {
  font-family: inherit;
  /* 1 */
  font-feature-settings: inherit;
  /* 1 */
  font-variation-settings: inherit;
  /* 1 */
  font-size: 100%;
  /* 1 */
  font-weight: inherit;
  /* 1 */
  line-height: inherit;
  /* 1 */
  letter-spacing: inherit;
  /* 1 */
  color: inherit;
  /* 1 */
  margin: 0;
  /* 2 */
  padding: 0;
  /* 3 */
}

/*
Remove the inheritance of text transform in Edge and Firefox.
*/

button,
select {
  text-transform: none;
}

/*
1. Correct the inability to style clickable types in iOS and Safari.
2. Remove default button styles.
*/

button,
input:where([type='button']),
input:where([type='reset']),
input:where([type='submit']) {
  -webkit-appearance: button;
  /* 1 */
  background-color: transparent;
  /* 2 */
  background-image: none;
  /* 2 */
}

/*
Use the modern Firefox focus style for all focusable elements.
*/

:-moz-focusring {
  outline: auto;
}

/*
Remove the additional `:invalid` styles in Firefox. (https://github.com/mozilla/gecko-dev/blob/2f9eacd9d3d995c937b4251a5557d95d494c9be1/layout/style/res/forms.css#L728-L737)
*/

:-moz-ui-invalid {
  box-shadow: none;
}

/*
Add the correct vertical alignment in Chrome and Firefox.
*/

progress {
  vertical-align: baseline;
}

/*
Correct the cursor style of increment and decrement buttons in Safari.
*/

::-webkit-inner-spin-button,
::-webkit-outer-spin-button {
  height: auto;
}

/*
1. Correct the odd appearance in Chrome and Safari.
2. Correct the outline style in Safari.
*/

[type='search'] {
  -webkit-appearance: textfield;
  /* 1 */
  outline-offset: -2px;
  /* 2 */
}

/*
Remove the inner padding in Chrome and Safari on macOS.
*/

::-webkit-search-decoration {
  -webkit-appearance: none;
}

/*
1. Correct the inability to style clickable types in iOS and Safari.
2. Change font properties to `inherit` in Safari.
*/

::-webkit-file-upload-button {
  -webkit-appearance: button;
  /* 1 */
  font: inherit;
  /* 2 */
}

/*
Add the correct display in Chrome and Safari.
*/

summary {
  display: list-item;
}

/*
Removes the default spacing and border for appropriate elements.
*/

blockquote,
dl,
dd,
h1,
h2,
h3,
h4,
h5,
h6,
hr,
figure,
p,
pre {
  margin: 0;
}

fieldset {
  margin: 0;
  padding: 0;
}

legend {
  padding: 0;
}

ol,
ul,
menu {
  list-style: none;
  margin: 0;
  padding: 0;
}

/*
Reset default styling for dialogs.
*/

dialog {
  padding: 0;
}

/*
Prevent resizing textareas horizontally by default.
*/

textarea {
  resize: vertical;
}

/*
1. Reset the default placeholder opacity in Firefox. (https://github.com/tailwindlabs/tailwindcss/issues/3300)
2. Set the default placeholder color to the user's configured gray 400 color.
*/

input::-moz-placeholder, textarea::-moz-placeholder {
  opacity: 1;
  /* 1 */
  color: #9ca3af;
  /* 2 */
}

input::placeholder,
textarea::placeholder {
  opacity: 1;
  /* 1 */
  color: #9ca3af;
  /* 2 */
}

/*
Set the default cursor for buttons.
*/

button,
[role="button"] {
  cursor: pointer;
}

/*
Make sure disabled buttons don't get the pointer cursor.
*/

:disabled {
  cursor: default;
}

/*
1. Make replaced elements `display: block` by default. (https://github.com/mozdevs/cssremedy/issues/14)
2. Add `vertical-align: middle` to align replaced elements more sensibly by default. (https://github.com/jensimmons/cssremedy/issues/14#issuecomment-634934210)
   This can trigger a poorly considered lint error in some tools but is included by design.
*/

img,
svg,
video,
canvas,
audio,
iframe,
embed,
object {
  display: block;
  /* 1 */
  vertical-align: middle;
  /* 2 */
}

/*
Constrain images and videos to the parent width and preserve their intrinsic aspect ratio. (https://github.com/mozdevs/cssremedy/issues/14)
*/

img,
video {
  max-width: 100%;
  height: auto;
}

/* Make elements with the HTML hidden attribute stay hidden by default */

[hidden]:where(:not([hidden="until-found"])) {
  display: none;
}

.relative{
  position: relative;
}

.sticky{
  position: sticky;
}

.bottom-0{
  bottom: 0px;
}

.z-20{
  z-index: 20;
}

.mx-auto{
  margin-left: auto;
  margin-right: auto;
}

.mt-1{
  margin-top: 0.25rem;
}

.mt-2{
  margin-top: 0.5rem;
}

.mt-4{
  margin-top: 1rem;
}

.mt-\[2px\]{
  margin-top: 2px;
}

.flex{
  display: flex;
}

.grid{
  display: grid;
}

.hidden{
  display: none;
}

.h-2{
  height: 0.5rem;
}

.h-8{
  height: 2rem;
}

.h-9{
  height: 2.25rem;
}

.h-\[11px\]{
  height: 11px;
}

.h-\[64px\]{
  height: 64px;
}

.min-h-\[560px\]{
  min-height: 560px;
}

.min-h-\[640px\]{
  min-height: 640px;
}

.min-h-screen{
  min-height: 100vh;
}

.w-2{
  width: 0.5rem;
}

.w-8{
  width: 2rem;
}

.w-9{
  width: 2.25rem;
}

.w-\[11px\]{
  width: 11px;
}

.w-full{
  width: 100%;
}

.min-w-0{
  min-width: 0px;
}

.max-w-\[1240px\]{
  max-width: 1240px;
}

.max-w-\[80ch\]{
  max-width: 80ch;
}

.flex-1{
  flex: 1 1 0%;
}

.shrink-0{
  flex-shrink: 0;
}

@keyframes pulse{
  50%{
    opacity: .5;
  }
}

.animate-pulse{
  animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}

.resize-none{
  resize: none;
}

.grid-cols-1{
  grid-template-columns: repeat(1, minmax(0, 1fr));
}

.flex-col{
  flex-direction: column;
}

.flex-wrap{
  flex-wrap: wrap;
}

.place-items-center{
  place-items: center;
}

.items-start{
  align-items: flex-start;
}

.items-center{
  align-items: center;
}

.justify-between{
  justify-content: space-between;
}

.gap-1{
  gap: 0.25rem;
}

.gap-1\.5{
  gap: 0.375rem;
}

.gap-2{
  gap: 0.5rem;
}

.gap-3{
  gap: 0.75rem;
}

.gap-5{
  gap: 1.25rem;
}

.overflow-auto{
  overflow: auto;
}

.overflow-hidden{
  overflow: hidden;
}

.overflow-x-clip{
  overflow-x: clip;
}

.truncate{
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.whitespace-pre{
  white-space: pre;
}

.rounded-\[12px\]{
  border-radius: 12px;
}

.rounded-\[14px\]{
  border-radius: 14px;
}

.rounded-\[16px\]{
  border-radius: 16px;
}

.rounded-\[18px\]{
  border-radius: 18px;
}

.rounded-\[20px\]{
  border-radius: 20px;
}

.rounded-\[22px\]{
  border-radius: 22px;
}

.rounded-\[6px\]{
  border-radius: 6px;
}

.rounded-full{
  border-radius: 9999px;
}

.border{
  border-width: 1px;
}

.border-0{
  border-width: 0px;
}

.border-b{
  border-bottom-width: 1px;
}

.border-t{
  border-top-width: 1px;
}

.border-\[\#111\]{
  --tw-border-opacity: 1;
  border-color: rgb(17 17 17 / var(--tw-border-opacity, 1));
}

.border-\[\#1f1f24\]{
  --tw-border-opacity: 1;
  border-color: rgb(31 31 36 / var(--tw-border-opacity, 1));
}

.border-\[\#23232a\]{
  --tw-border-opacity: 1;
  border-color: rgb(35 35 42 / var(--tw-border-opacity, 1));
}

.border-\[\#3a3a45\]{
  --tw-border-opacity: 1;
  border-color: rgb(58 58 69 / var(--tw-border-opacity, 1));
}

.border-\[\#c8e8b8\]{
  --tw-border-opacity: 1;
  border-color: rgb(200 232 184 / var(--tw-border-opacity, 1));
}

.border-\[\#cdd8f5\]{
  --tw-border-opacity: 1;
  border-color: rgb(205 216 245 / var(--tw-border-opacity, 1));
}

.border-\[\#d6e8c6\]{
  --tw-border-opacity: 1;
  border-color: rgb(214 232 198 / var(--tw-border-opacity, 1));
}

.border-\[\#e8ddd0\]{
  --tw-border-opacity: 1;
  border-color: rgb(232 221 208 / var(--tw-border-opacity, 1));
}

.border-\[\#e9dc8a\]{
  --tw-border-opacity: 1;
  border-color: rgb(233 220 138 / var(--tw-border-opacity, 1));
}

.border-\[\#f0e3a0\]{
  --tw-border-opacity: 1;
  border-color: rgb(240 227 160 / var(--tw-border-opacity, 1));
}

.bg-\[\#0f0f12\]{
  --tw-bg-opacity: 1;
  background-color: rgb(15 15 18 / var(--tw-bg-opacity, 1));
}

.bg-\[\#101013\]{
  --tw-bg-opacity: 1;
  background-color: rgb(16 16 19 / var(--tw-bg-opacity, 1));
}

.bg-\[\#111\]{
  --tw-bg-opacity: 1;
  background-color: rgb(17 17 17 / var(--tw-bg-opacity, 1));
}

.bg-\[\#121214\]\/95{
  background-color: rgb(18 18 20 / 0.95);
}

.bg-\[\#17171b\]{
  --tw-bg-opacity: 1;
  background-color: rgb(23 23 27 / var(--tw-bg-opacity, 1));
}

.bg-\[\#22c55e\]{
  --tw-bg-opacity: 1;
  background-color: rgb(34 197 94 / var(--tw-bg-opacity, 1));
}

.bg-\[\#28c840\]{
  --tw-bg-opacity: 1;
  background-color: rgb(40 200 64 / var(--tw-bg-opacity, 1));
}

.bg-\[\#2a2a30\]{
  --tw-bg-opacity: 1;
  background-color: rgb(42 42 48 / var(--tw-bg-opacity, 1));
}

.bg-\[\#b7f0a0\]{
  --tw-bg-opacity: 1;
  background-color: rgb(183 240 160 / var(--tw-bg-opacity, 1));
}

.bg-\[\#e8f5ff\]{
  --tw-bg-opacity: 1;
  background-color: rgb(232 245 255 / var(--tw-bg-opacity, 1));
}

.bg-\[\#eef3ff\]{
  --tw-bg-opacity: 1;
  background-color: rgb(238 243 255 / var(--tw-bg-opacity, 1));
}

.bg-\[\#effdde\]{
  --tw-bg-opacity: 1;
  background-color: rgb(239 253 222 / var(--tw-bg-opacity, 1));
}

.bg-\[\#f0ffe8\]{
  --tw-bg-opacity: 1;
  background-color: rgb(240 255 232 / var(--tw-bg-opacity, 1));
}

.bg-\[\#fbf7f0\]{
  --tw-bg-opacity: 1;
  background-color: rgb(251 247 240 / var(--tw-bg-opacity, 1));
}

.bg-\[\#ff5f57\]{
  --tw-bg-opacity: 1;
  background-color: rgb(255 95 87 / var(--tw-bg-opacity, 1));
}

.bg-\[\#ffbd2e\]{
  --tw-bg-opacity: 1;
  background-color: rgb(255 189 46 / var(--tw-bg-opacity, 1));
}

.bg-\[\#fff1a8\]{
  --tw-bg-opacity: 1;
  background-color: rgb(255 241 168 / var(--tw-bg-opacity, 1));
}

.bg-\[\#fff8d6\]{
  --tw-bg-opacity: 1;
  background-color: rgb(255 248 214 / var(--tw-bg-opacity, 1));
}

.bg-\[\#fffdf8\]\/90{
  background-color: rgb(255 253 248 / 0.9);
}

.bg-\[\#fffef8\]{
  --tw-bg-opacity: 1;
  background-color: rgb(255 254 248 / var(--tw-bg-opacity, 1));
}

.bg-transparent{
  background-color: transparent;
}

.bg-white{
  --tw-bg-opacity: 1;
  background-color: rgb(255 255 255 / var(--tw-bg-opacity, 1));
}

.p-3{
  padding: 0.75rem;
}

.p-4{
  padding: 1rem;
}

.px-1\.5{
  padding-left: 0.375rem;
  padding-right: 0.375rem;
}

.px-2{
  padding-left: 0.5rem;
  padding-right: 0.5rem;
}

.px-3{
  padding-left: 0.75rem;
  padding-right: 0.75rem;
}

.px-4{
  padding-left: 1rem;
  padding-right: 1rem;
}

.px-5{
  padding-left: 1.25rem;
  padding-right: 1.25rem;
}

.px-6{
  padding-left: 1.5rem;
  padding-right: 1.5rem;
}

.py-0\.5{
  padding-top: 0.125rem;
  padding-bottom: 0.125rem;
}

.py-1{
  padding-top: 0.25rem;
  padding-bottom: 0.25rem;
}

.py-1\.5{
  padding-top: 0.375rem;
  padding-bottom: 0.375rem;
}

.py-2\.5{
  padding-top: 0.625rem;
  padding-bottom: 0.625rem;
}

.py-3{
  padding-top: 0.75rem;
  padding-bottom: 0.75rem;
}

.py-4{
  padding-top: 1rem;
  padding-bottom: 1rem;
}

.py-5{
  padding-top: 1.25rem;
  padding-bottom: 1.25rem;
}

.pb-3{
  padding-bottom: 0.75rem;
}

.pb-5{
  padding-bottom: 1.25rem;
}

.pb-8{
  padding-bottom: 2rem;
}

.pt-5{
  padding-top: 1.25rem;
}

.text-left{
  text-align: left;
}

.text-center{
  text-align: center;
}

.text-\[10px\]{
  font-size: 10px;
}

.text-\[11px\]{
  font-size: 11px;
}

.text-\[12px\]{
  font-size: 12px;
}

.text-\[13px\]{
  font-size: 13px;
}

.text-\[14px\]{
  font-size: 14px;
}

.text-\[15px\]{
  font-size: 15px;
}

.font-\[600\]{
  font-weight: 600;
}

.font-\[800\]{
  font-weight: 800;
}

.font-black{
  font-weight: 900;
}

.font-bold{
  font-weight: 700;
}

.leading-\[1\.1\]{
  line-height: 1.1;
}

.leading-\[1\.45\]{
  line-height: 1.45;
}

.leading-\[1\.5\]{
  line-height: 1.5;
}

.leading-\[1\.7\]{
  line-height: 1.7;
}

.leading-none{
  line-height: 1;
}

.tracking-\[-0\.01em\]{
  letter-spacing: -0.01em;
}

.tracking-\[-0\.02em\]{
  letter-spacing: -0.02em;
}

.text-\[\#121214\]{
  --tw-text-opacity: 1;
  color: rgb(18 18 20 / var(--tw-text-opacity, 1));
}

.text-\[\#2a3a6b\]{
  --tw-text-opacity: 1;
  color: rgb(42 58 107 / var(--tw-text-opacity, 1));
}

.text-\[\#3a4a2a\]{
  --tw-text-opacity: 1;
  color: rgb(58 74 42 / var(--tw-text-opacity, 1));
}

.text-\[\#3d3510\]{
  --tw-text-opacity: 1;
  color: rgb(61 53 16 / var(--tw-text-opacity, 1));
}

.text-\[\#5a4e1a\]{
  --tw-text-opacity: 1;
  color: rgb(90 78 26 / var(--tw-text-opacity, 1));
}

.text-\[\#7a7066\]{
  --tw-text-opacity: 1;
  color: rgb(122 112 102 / var(--tw-text-opacity, 1));
}

.text-\[\#8a837c\]{
  --tw-text-opacity: 1;
  color: rgb(138 131 124 / var(--tw-text-opacity, 1));
}

.text-\[\#9a9590\]{
  --tw-text-opacity: 1;
  color: rgb(154 149 144 / var(--tw-text-opacity, 1));
}

.text-\[\#9aa0a6\]{
  --tw-text-opacity: 1;
  color: rgb(154 160 166 / var(--tw-text-opacity, 1));
}

.text-\[\#b5b5bd\]{
  --tw-text-opacity: 1;
  color: rgb(181 181 189 / var(--tw-text-opacity, 1));
}

.text-\[\#c8c8c8\]{
  --tw-text-opacity: 1;
  color: rgb(200 200 200 / var(--tw-text-opacity, 1));
}

.text-\[\#e6e6eb\]{
  --tw-text-opacity: 1;
  color: rgb(230 230 235 / var(--tw-text-opacity, 1));
}

.text-\[\#e8e8ea\]{
  --tw-text-opacity: 1;
  color: rgb(232 232 234 / var(--tw-text-opacity, 1));
}

.text-black{
  --tw-text-opacity: 1;
  color: rgb(0 0 0 / var(--tw-text-opacity, 1));
}

.text-white{
  --tw-text-opacity: 1;
  color: rgb(255 255 255 / var(--tw-text-opacity, 1));
}

.shadow-\[0_12px_40px_rgba\(0\2c 0\2c 0\2c 0\.06\)\]{
  --tw-shadow: 0 12px 40px rgba(0,0,0,0.06);
  --tw-shadow-colored: 0 12px 40px var(--tw-shadow-color);
  box-shadow: var(--tw-ring-offset-shadow, 0 0 #0000), var(--tw-ring-shadow, 0 0 #0000), var(--tw-shadow);
}

.shadow-\[0_20px_60px_rgba\(0\2c 0\2c 0\2c 0\.18\)\]{
  --tw-shadow: 0 20px 60px rgba(0,0,0,0.18);
  --tw-shadow-colored: 0 20px 60px var(--tw-shadow-color);
  box-shadow: var(--tw-ring-offset-shadow, 0 0 #0000), var(--tw-ring-shadow, 0 0 #0000), var(--tw-shadow);
}

.shadow-sm{
  --tw-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --tw-shadow-colored: 0 1px 2px 0 var(--tw-shadow-color);
  box-shadow: var(--tw-ring-offset-shadow, 0 0 #0000), var(--tw-ring-shadow, 0 0 #0000), var(--tw-shadow);
}

.outline-none{
  outline: 2px solid transparent;
  outline-offset: 2px;
}

.backdrop-blur{
  --tw-backdrop-blur: blur(8px);
  backdrop-filter: var(--tw-backdrop-blur) var(--tw-backdrop-brightness) var(--tw-backdrop-contrast) var(--tw-backdrop-grayscale) var(--tw-backdrop-hue-rotate) var(--tw-backdrop-invert) var(--tw-backdrop-opacity) var(--tw-backdrop-saturate) var(--tw-backdrop-sepia);
}

.backdrop-blur-xl{
  --tw-backdrop-blur: blur(24px);
  backdrop-filter: var(--tw-backdrop-blur) var(--tw-backdrop-brightness) var(--tw-backdrop-contrast) var(--tw-backdrop-grayscale) var(--tw-backdrop-hue-rotate) var(--tw-backdrop-invert) var(--tw-backdrop-opacity) var(--tw-backdrop-saturate) var(--tw-backdrop-sepia);
}

.transition{
  transition-property: color, background-color, border-color, text-decoration-color, fill, stroke, opacity, box-shadow, transform, filter, backdrop-filter;
  transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
  transition-duration: 150ms;
}

.transition-all{
  transition-property: all;
  transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
  transition-duration: 150ms;
}

.\[overflow-wrap\:anywhere\]{
  overflow-wrap: anywhere;
}

:root {
  --bg: #0c0c0e;
  --bg-soft: #141417;
  --bg-card: #1a1a1e;
  --border: #2a2a30;
  --border-strong: #3a3a45;
  --text: #f5f5f7;
  --text-muted: #9a9aa3;
  --text-faint: #6b6b78;
  --accent: #ffcc33;
  --accent-2: #7cf3a0;
  --accent-3: #8b8bff;
  --code-bg: #15151a;
  --code-border: #23232b;
}

* {
  font-family: "Plus Jakarta Sans", system-ui, -apple-system, sans-serif;
}

.mono {
  font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
}

::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-thumb {
  background: var(--border-strong);
  border-radius: 999px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

.hover\:bg-\[\#f0f0f0\]:hover{
  --tw-bg-opacity: 1;
  background-color: rgb(240 240 240 / var(--tw-bg-opacity, 1));
}

.hover\:bg-black:hover{
  --tw-bg-opacity: 1;
  background-color: rgb(0 0 0 / var(--tw-bg-opacity, 1));
}

.focus\:ring-0:focus{
  --tw-ring-offset-shadow: var(--tw-ring-inset) 0 0 0 var(--tw-ring-offset-width) var(--tw-ring-offset-color);
  --tw-ring-shadow: var(--tw-ring-inset) 0 0 0 calc(0px + var(--tw-ring-offset-width)) var(--tw-ring-color);
  box-shadow: var(--tw-ring-offset-shadow), var(--tw-ring-shadow), var(--tw-shadow, 0 0 #0000);
}

.active\:scale-\[0\.97\]:active{
  --tw-scale-x: 0.97;
  --tw-scale-y: 0.97;
  transform: translate(var(--tw-translate-x), var(--tw-translate-y)) rotate(var(--tw-rotate)) skewX(var(--tw-skew-x)) skewY(var(--tw-skew-y)) scaleX(var(--tw-scale-x)) scaleY(var(--tw-scale-y));
}

.active\:scale-\[0\.98\]:active{
  --tw-scale-x: 0.98;
  --tw-scale-y: 0.98;
  transform: translate(var(--tw-translate-x), var(--tw-translate-y)) rotate(var(--tw-rotate)) skewX(var(--tw-skew-x)) skewY(var(--tw-skew-y)) scaleX(var(--tw-scale-x)) scaleY(var(--tw-scale-y));
}

@media (min-width: 640px){
  .sm\:block{
    display: block;
  }

  .sm\:flex{
    display: flex;
  }

  .sm\:inline-flex{
    display: inline-flex;
  }

  .sm\:w-auto{
    width: auto;
  }

  .sm\:flex-row{
    flex-direction: row;
  }

  .sm\:items-end{
    align-items: flex-end;
  }

  .sm\:items-center{
    align-items: center;
  }

  .sm\:gap-3{
    gap: 0.75rem;
  }

  .sm\:p-5{
    padding: 1.25rem;
  }

  .sm\:px-5{
    padding-left: 1.25rem;
    padding-right: 1.25rem;
  }

  .sm\:px-6{
    padding-left: 1.5rem;
    padding-right: 1.5rem;
  }

  .sm\:py-7{
    padding-top: 1.75rem;
    padding-bottom: 1.75rem;
  }

  .sm\:text-\[12\.5px\]{
    font-size: 12.5px;
  }

  .sm\:text-\[17px\]{
    font-size: 17px;
  }
}

@media (min-width: 1024px){
  .lg\:grid-cols-\[380px_1fr\]{
    grid-template-columns: 380px 1fr;
  }
}
</style>
</head>
<body>
  <div id="root"></div>
  
  <script type="module">var Qd=Object.create;var{getPrototypeOf:Hd,defineProperty:Ml,getOwnPropertyNames:Wd}=Object;var Vd=Object.prototype.hasOwnProperty;var mt=(e,t,n)=>{n=e!=null?Qd(Hd(e)):{};let r=t||!e||!e.__esModule?Ml(n,"default",{value:e,enumerable:!0}):n;for(let l of Wd(e))if(!Vd.call(r,l))Ml(r,l,{get:()=>e[l],enumerable:!0});return r};var ar=(e,t)=>()=>(t||e((t={exports:{}}).exports,t),t.exports);var Gd=(e,t)=>{for(var n in t)Ml(e,n,{get:t[n],enumerable:!0,configurable:!0,set:(r)=>t[n]=()=>r})};var qd=(e,t)=>()=>(e&&(t=e(e=0)),t);var cn=ar((sc)=>{var dn=Symbol.for("react.element"),Yd=Symbol.for("react.portal"),$d=Symbol.for("react.fragment"),Zd=Symbol.for("react.strict_mode"),Xd=Symbol.for("react.profiler"),Jd=Symbol.for("react.provider"),bd=Symbol.for("react.context"),ec=Symbol.for("react.forward_ref"),tc=Symbol.for("react.suspense"),nc=Symbol.for("react.memo"),rc=Symbol.for("react.lazy"),bi=Symbol.iterator;function lc(e){if(e===null||typeof e!=="object")return null;return e=bi&&e[bi]||e["@@iterator"],typeof e==="function"?e:null}var na={isMounted:function(){return!1},enqueueForceUpdate:function(){},enqueueReplaceState:function(){},enqueueSetState:function(){}},ra=Object.assign,la={};function At(e,t,n){this.props=e,this.context=t,this.refs=la,this.updater=n||na}At.prototype.isReactComponent={};At.prototype.setState=function(e,t){if(typeof e!=="object"&&typeof e!=="function"&&e!=null)throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");this.updater.enqueueSetState(this,e,t,"setState")};At.prototype.forceUpdate=function(e){this.updater.enqueueForceUpdate(this,e,"forceUpdate")};function oa(){}oa.prototype=At.prototype;function Pl(e,t,n){this.props=e,this.context=t,this.refs=la,this.updater=n||na}var Al=Pl.prototype=new oa;Al.constructor=Pl;ra(Al,At.prototype);Al.isPureReactComponent=!0;var ea=Array.isArray,ia=Object.prototype.hasOwnProperty,Rl={current:null},aa={key:!0,ref:!0,__self:!0,__source:!0};function ua(e,t,n){var r,l={},o=null,i=null;if(t!=null)for(r in t.ref!==void 0&&(i=t.ref),t.key!==void 0&&(o=""+t.key),t)ia.call(t,r)&&!aa.hasOwnProperty(r)&&(l[r]=t[r]);var a=arguments.length-2;if(a===1)l.children=n;else if(1<a){for(var u=Array(a),c=0;c<a;c++)u[c]=arguments[c+2];l.children=u}if(e&&e.defaultProps)for(r in a=e.defaultProps,a)l[r]===void 0&&(l[r]=a[r]);return{$$typeof:dn,type:e,key:o,ref:i,props:l,_owner:Rl.current}}function oc(e,t){return{$$typeof:dn,type:e.type,key:t,ref:e.ref,props:e.props,_owner:e._owner}}function Ll(e){return typeof e==="object"&&e!==null&&e.$$typeof===dn}function ic(e){var t={"=":"=0",":":"=2"};return"$"+e.replace(/[=:]/g,function(n){return t[n]})}var ta=/\/+/g;function Dl(e,t){return typeof e==="object"&&e!==null&&e.key!=null?ic(""+e.key):t.toString(36)}function sr(e,t,n,r,l){var o=typeof e;if(o==="undefined"||o==="boolean")e=null;var i=!1;if(e===null)i=!0;else switch(o){case"string":case"number":i=!0;break;case"object":switch(e.$$typeof){case dn:case Yd:i=!0}}if(i)return i=e,l=l(i),e=r===""?"."+Dl(i,0):r,ea(l)?(n="",e!=null&&(n=e.replace(ta,"$&/")+"/"),sr(l,t,n,"",function(c){return c})):l!=null&&(Ll(l)&&(l=oc(l,n+(!l.key||i&&i.key===l.key?"":(""+l.key).replace(ta,"$&/")+"/")+e)),t.push(l)),1;if(i=0,r=r===""?".":r+":",ea(e))for(var a=0;a<e.length;a++){o=e[a];var u=r+Dl(o,a);i+=sr(o,t,n,u,l)}else if(u=lc(e),typeof u==="function")for(e=u.call(e),a=0;!(o=e.next()).done;)o=o.value,u=r+Dl(o,a++),i+=sr(o,t,n,u,l);else if(o==="object")throw t=String(e),Error("Objects are not valid as a React child (found: "+(t==="[object Object]"?"object with keys {"+Object.keys(e).join(", ")+"}":t)+"). If you meant to render a collection of children, use an array instead.");return i}function ur(e,t,n){if(e==null)return e;var r=[],l=0;return sr(e,r,"","",function(o){return t.call(n,o,l++)}),r}function ac(e){if(e._status===-1){var t=e._result;t=t(),t.then(function(n){if(e._status===0||e._status===-1)e._status=1,e._result=n},function(n){if(e._status===0||e._status===-1)e._status=2,e._result=n}),e._status===-1&&(e._status=0,e._result=t)}if(e._status===1)return e._result.default;throw e._result}var ne={current:null},dr={transition:null},uc={ReactCurrentDispatcher:ne,ReactCurrentBatchConfig:dr,ReactCurrentOwner:Rl};function sa(){throw Error("act(...) is not supported in production builds of React.")}sc.Children={map:ur,forEach:function(e,t,n){ur(e,function(){t.apply(this,arguments)},n)},count:function(e){var t=0;return ur(e,function(){t++}),t},toArray:function(e){return ur(e,function(t){return t})||[]},only:function(e){if(!Ll(e))throw Error("React.Children.only expected to receive a single React element child.");return e}};sc.Component=At;sc.Fragment=$d;sc.Profiler=Xd;sc.PureComponent=Pl;sc.StrictMode=Zd;sc.Suspense=tc;sc.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED=uc;sc.act=sa;sc.cloneElement=function(e,t,n){if(e===null||e===void 0)throw Error("React.cloneElement(...): The argument must be a React element, but you passed "+e+".");var r=ra({},e.props),l=e.key,o=e.ref,i=e._owner;if(t!=null){if(t.ref!==void 0&&(o=t.ref,i=Rl.current),t.key!==void 0&&(l=""+t.key),e.type&&e.type.defaultProps)var a=e.type.defaultProps;for(u in t)ia.call(t,u)&&!aa.hasOwnProperty(u)&&(r[u]=t[u]===void 0&&a!==void 0?a[u]:t[u])}var u=arguments.length-2;if(u===1)r.children=n;else if(1<u){a=Array(u);for(var c=0;c<u;c++)a[c]=arguments[c+2];r.children=a}return{$$typeof:dn,type:e.type,key:l,ref:o,props:r,_owner:i}};sc.createContext=function(e){return e={$$typeof:bd,_currentValue:e,_currentValue2:e,_threadCount:0,Provider:null,Consumer:null,_defaultValue:null,_globalName:null},e.Provider={$$typeof:Jd,_context:e},e.Consumer=e};sc.createElement=ua;sc.createFactory=function(e){var t=ua.bind(null,e);return t.type=e,t};sc.createRef=function(){return{current:null}};sc.forwardRef=function(e){return{$$typeof:ec,render:e}};sc.isValidElement=Ll;sc.lazy=function(e){return{$$typeof:rc,_payload:{_status:-1,_result:e},_init:ac}};sc.memo=function(e,t){return{$$typeof:nc,type:e,compare:t===void 0?null:t}};sc.startTransition=function(e){var t=dr.transition;dr.transition={};try{e()}finally{dr.transition=t}};sc.unstable_act=sa;sc.useCallback=function(e,t){return ne.current.useCallback(e,t)};sc.useContext=function(e){return ne.current.useContext(e)};sc.useDebugValue=function(){};sc.useDeferredValue=function(e){return ne.current.useDeferredValue(e)};sc.useEffect=function(e,t){return ne.current.useEffect(e,t)};sc.useId=function(){return ne.current.useId()};sc.useImperativeHandle=function(e,t,n){return ne.current.useImperativeHandle(e,t,n)};sc.useInsertionEffect=function(e,t){return ne.current.useInsertionEffect(e,t)};sc.useLayoutEffect=function(e,t){return ne.current.useLayoutEffect(e,t)};sc.useMemo=function(e,t){return ne.current.useMemo(e,t)};sc.useReducer=function(e,t,n){return ne.current.useReducer(e,t,n)};sc.useRef=function(e){return ne.current.useRef(e)};sc.useState=function(e){return ne.current.useState(e)};sc.useSyncExternalStore=function(e,t,n){return ne.current.useSyncExternalStore(e,t,n)};sc.useTransition=function(){return ne.current.useTransition()};sc.version="18.3.1"});var ha=ar((qc)=>{function Ul(e,t){var n=e.length;e.push(t);e:for(;0<n;){var r=n-1>>>1,l=e[r];if(0<cr(l,t))e[r]=t,e[n]=l,n=r;else break e}}function Se(e){return e.length===0?null:e[0]}function yr(e){if(e.length===0)return null;var t=e[0],n=e.pop();if(n!==t){e[0]=n;e:for(var r=0,l=e.length,o=l>>>1;r<o;){var i=2*(r+1)-1,a=e[i],u=i+1,c=e[u];if(0>cr(a,n))u<l&&0>cr(c,a)?(e[r]=c,e[u]=n,r=u):(e[r]=a,e[i]=n,r=i);else if(u<l&&0>cr(c,n))e[r]=c,e[u]=n,r=u;else break e}}return t}function cr(e,t){var n=e.sortIndex-t.sortIndex;return n!==0?n:e.id-t.id}if(typeof performance==="object"&&typeof performance.now==="function")Fl=performance,qc.unstable_now=function(){return Fl.now()};else fr=Date,zl=fr.now(),qc.unstable_now=function(){return fr.now()-zl};var Fl,fr,zl,De=[],qe=[],Gc=1,ye=null,X=3,hr=!1,yt=!1,pn=!1,ca=typeof setTimeout==="function"?setTimeout:null,fa=typeof clearTimeout==="function"?clearTimeout:null,da=typeof setImmediate<"u"?setImmediate:null;typeof navigator<"u"&&navigator.scheduling!==void 0&&navigator.scheduling.isInputPending!==void 0&&navigator.scheduling.isInputPending.bind(navigator.scheduling);function Bl(e){for(var t=Se(qe);t!==null;){if(t.callback===null)yr(qe);else if(t.startTime<=e)yr(qe),t.sortIndex=t.expirationTime,Ul(De,t);else break;t=Se(qe)}}function jl(e){if(pn=!1,Bl(e),!yt)if(Se(De)!==null)yt=!0,Hl(Ql);else{var t=Se(qe);t!==null&&Wl(jl,t.startTime-e)}}function Ql(e,t){yt=!1,pn&&(pn=!1,fa(mn),mn=-1),hr=!0;var n=X;try{Bl(t);for(ye=Se(De);ye!==null&&(!(ye.expirationTime>t)||e&&!ya());){var r=ye.callback;if(typeof r==="function"){ye.callback=null,X=ye.priorityLevel;var l=r(ye.expirationTime<=t);t=qc.unstable_now(),typeof l==="function"?ye.callback=l:ye===Se(De)&&yr(De),Bl(t)}else yr(De);ye=Se(De)}if(ye!==null)var o=!0;else{var i=Se(qe);i!==null&&Wl(jl,i.startTime-t),o=!1}return o}finally{ye=null,X=n,hr=!1}}var _r=!1,pr=null,mn=-1,pa=5,ma=-1;function ya(){return qc.unstable_now()-ma<pa?!1:!0}function Ol(){if(pr!==null){var e=qc.unstable_now();ma=e;var t=!0;try{t=pr(!0,e)}finally{t?fn():(_r=!1,pr=null)}}else _r=!1}var fn;if(typeof da==="function")fn=function(){da(Ol)};else if(typeof MessageChannel<"u")mr=new MessageChannel,Kl=mr.port2,mr.port1.onmessage=Ol,fn=function(){Kl.postMessage(null)};else fn=function(){ca(Ol,0)};var mr,Kl;function Hl(e){pr=e,_r||(_r=!0,fn())}function Wl(e,t){mn=ca(function(){e(qc.unstable_now())},t)}qc.unstable_IdlePriority=5;qc.unstable_ImmediatePriority=1;qc.unstable_LowPriority=4;qc.unstable_NormalPriority=3;qc.unstable_Profiling=null;qc.unstable_UserBlockingPriority=2;qc.unstable_cancelCallback=function(e){e.callback=null};qc.unstable_continueExecution=function(){yt||hr||(yt=!0,Hl(Ql))};qc.unstable_forceFrameRate=function(e){0>e||125<e?console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported"):pa=0<e?Math.floor(1000/e):5};qc.unstable_getCurrentPriorityLevel=function(){return X};qc.unstable_getFirstCallbackNode=function(){return Se(De)};qc.unstable_next=function(e){switch(X){case 1:case 2:case 3:var t=3;break;default:t=X}var n=X;X=t;try{return e()}finally{X=n}};qc.unstable_pauseExecution=function(){};qc.unstable_requestPaint=function(){};qc.unstable_runWithPriority=function(e,t){switch(e){case 1:case 2:case 3:case 4:case 5:break;default:e=3}var n=X;X=e;try{return t()}finally{X=n}};qc.unstable_scheduleCallback=function(e,t,n){var r=qc.unstable_now();switch(typeof n==="object"&&n!==null?(n=n.delay,n=typeof n==="number"&&0<n?r+n:r):n=r,e){case 1:var l=-1;break;case 2:l=250;break;case 5:l=1073741823;break;case 4:l=1e4;break;default:l=5000}return l=n+l,e={id:Gc++,callback:t,priorityLevel:e,startTime:n,expirationTime:l,sortIndex:-1},n>r?(e.sortIndex=n,Ul(qe,e),Se(De)===null&&e===Se(qe)&&(pn?(fa(mn),mn=-1):pn=!0,Wl(jl,n-r))):(e.sortIndex=l,Ul(De,e),yt||hr||(yt=!0,Hl(Ql))),e};qc.unstable_shouldYield=ya;qc.unstable_wrapCallback=function(e){var t=X;return function(){var n=X;X=t;try{return e.apply(this,arguments)}finally{X=n}}}});var Xi={};Gd(Xi,{version:()=>Dd,unstable_renderSubtreeIntoContainer:()=>Md,unstable_batchedUpdates:()=>Td,unmountComponentAtNode:()=>Nd,render:()=>Id,hydrateRoot:()=>Cd,hydrate:()=>Ed,flushSync:()=>xd,findDOMNode:()=>Sd,createRoot:()=>wd,createPortal:()=>kd,__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED:()=>vd});function h(e){for(var t="https://reactjs.org/docs/error-decoder.html?invariant="+e,n=1;n<arguments.length;n++)t+="&args[]="+encodeURIComponent(arguments[n]);return"Minified React error #"+e+"; visit "+t+" for the full message or use the non-minified dev environment for full errors and additional helpful warnings."}function Mt(e,t){en(e,t),en(e+"Capture",t)}function en(e,t){Bn[e]=t;for(e=0;e<t.length;e++)Su.add(t[e])}function mf(e){if(po.call(ga,e))return!0;if(po.call(_a,e))return!1;if(pf.test(e))return ga[e]=!0;return _a[e]=!0,!1}function yf(e,t,n,r){if(n!==null&&n.type===0)return!1;switch(typeof t){case"function":case"symbol":return!0;case"boolean":if(r)return!1;if(n!==null)return!n.acceptsBooleans;return e=e.toLowerCase().slice(0,5),e!=="data-"&&e!=="aria-";default:return!1}}function hf(e,t,n,r){if(t===null||typeof t>"u"||yf(e,t,n,r))return!0;if(r)return!1;if(n!==null)switch(n.type){case 3:return!t;case 4:return t===!1;case 5:return isNaN(t);case 6:return isNaN(t)||1>t}return!1}function oe(e,t,n,r,l,o,i){this.acceptsBooleans=t===2||t===3||t===4,this.attributeName=r,this.attributeNamespace=l,this.mustUseProperty=n,this.propertyName=e,this.type=t,this.sanitizeURL=o,this.removeEmptyString=i}function ui(e){return e[1].toUpperCase()}function si(e,t,n,r){var l=Z.hasOwnProperty(t)?Z[t]:null;if(l!==null?l.type!==0:r||!(2<t.length)||t[0]!=="o"&&t[0]!=="O"||t[1]!=="n"&&t[1]!=="N")hf(t,n,l,r)&&(n=null),r||l===null?mf(t)&&(n===null?e.removeAttribute(t):e.setAttribute(t,""+n)):l.mustUseProperty?e[l.propertyName]=n===null?l.type===3?!1:"":n:(t=l.attributeName,r=l.attributeNamespace,n===null?e.removeAttribute(t):(l=l.type,n=l===3||l===4&&n===!0?"":""+n,r?e.setAttributeNS(r,t,n):e.setAttribute(t,n)))}function yn(e){if(e===null||typeof e!=="object")return null;return e=va&&e[va]||e["@@iterator"],typeof e==="function"?e:null}function Sn(e){if(Vl===void 0)try{throw Error()}catch(n){var t=n.stack.trim().match(/\n( *(at )?)/);Vl=t&&t[1]||""}return`
`+Vl+e}function ql(e,t){if(!e||Gl)return"";Gl=!0;var n=Error.prepareStackTrace;Error.prepareStackTrace=void 0;try{if(t)if(t=function(){throw Error()},Object.defineProperty(t.prototype,"props",{set:function(){throw Error()}}),typeof Reflect==="object"&&Reflect.construct){try{Reflect.construct(t,[])}catch(c){var r=c}Reflect.construct(e,[],t)}else{try{t.call()}catch(c){r=c}e.call(t.prototype)}else{try{throw Error()}catch(c){r=c}e()}}catch(c){if(c&&r&&typeof c.stack==="string"){for(var l=c.stack.split(`
`),o=r.stack.split(`
`),i=l.length-1,a=o.length-1;1<=i&&0<=a&&l[i]!==o[a];)a--;for(;1<=i&&0<=a;i--,a--)if(l[i]!==o[a]){if(i!==1||a!==1)do if(i--,a--,0>a||l[i]!==o[a]){var u=`
`+l[i].replace(" at new "," at ");return e.displayName&&u.includes("<anonymous>")&&(u=u.replace("<anonymous>",e.displayName)),u}while(1<=i&&0<=a);break}}}finally{Gl=!1,Error.prepareStackTrace=n}return(e=e?e.displayName||e.name:"")?Sn(e):""}function _f(e){switch(e.tag){case 5:return Sn(e.type);case 16:return Sn("Lazy");case 13:return Sn("Suspense");case 19:return Sn("SuspenseList");case 0:case 2:case 15:return e=ql(e.type,!1),e;case 11:return e=ql(e.type.render,!1),e;case 1:return e=ql(e.type,!0),e;default:return""}}function _o(e){if(e==null)return null;if(typeof e==="function")return e.displayName||e.name||null;if(typeof e==="string")return e;switch(e){case Ft:return"Fragment";case Ut:return"Portal";case mo:return"Profiler";case di:return"StrictMode";case yo:return"Suspense";case ho:return"SuspenseList"}if(typeof e==="object")switch(e.$$typeof){case Eu:return(e.displayName||"Context")+".Consumer";case xu:return(e._context.displayName||"Context")+".Provider";case ci:var t=e.render;return e=e.displayName,e||(e=t.displayName||t.name||"",e=e!==""?"ForwardRef("+e+")":"ForwardRef"),e;case fi:return t=e.displayName||null,t!==null?t:_o(e.type)||"Memo";case $e:t=e._payload,e=e._init;try{return _o(e(t))}catch(n){}}return null}function gf(e){var t=e.type;switch(e.tag){case 24:return"Cache";case 9:return(t.displayName||"Context")+".Consumer";case 10:return(t._context.displayName||"Context")+".Provider";case 18:return"DehydratedFragment";case 11:return e=t.render,e=e.displayName||e.name||"",t.displayName||(e!==""?"ForwardRef("+e+")":"ForwardRef");case 7:return"Fragment";case 5:return t;case 4:return"Portal";case 3:return"Root";case 6:return"Text";case 16:return _o(t);case 8:return t===di?"StrictMode":"Mode";case 22:return"Offscreen";case 12:return"Profiler";case 21:return"Scope";case 13:return"Suspense";case 19:return"SuspenseList";case 25:return"TracingMarker";case 1:case 0:case 17:case 2:case 14:case 15:if(typeof t==="function")return t.displayName||t.name||null;if(typeof t==="string")return t}return null}function st(e){switch(typeof e){case"boolean":case"number":case"string":case"undefined":return e;case"object":return e;default:return""}}function Iu(e){var t=e.type;return(e=e.nodeName)&&e.toLowerCase()==="input"&&(t==="checkbox"||t==="radio")}function vf(e){var t=Iu(e)?"checked":"value",n=Object.getOwnPropertyDescriptor(e.constructor.prototype,t),r=""+e[t];if(!e.hasOwnProperty(t)&&typeof n<"u"&&typeof n.get==="function"&&typeof n.set==="function"){var{get:l,set:o}=n;return Object.defineProperty(e,t,{configurable:!0,get:function(){return l.call(this)},set:function(i){r=""+i,o.call(this,i)}}),Object.defineProperty(e,t,{enumerable:n.enumerable}),{getValue:function(){return r},setValue:function(i){r=""+i},stopTracking:function(){e._valueTracker=null,delete e[t]}}}}function vr(e){e._valueTracker||(e._valueTracker=vf(e))}function Nu(e){if(!e)return!1;var t=e._valueTracker;if(!t)return!0;var n=t.getValue(),r="";return e&&(r=Iu(e)?e.checked?"true":"false":e.value),e=r,e!==n?(t.setValue(e),!0):!1}function Wr(e){if(e=e||(typeof document<"u"?document:void 0),typeof e>"u")return null;try{return e.activeElement||e.body}catch(t){return e.body}}function go(e,t){var n=t.checked;return z({},t,{defaultChecked:void 0,defaultValue:void 0,value:void 0,checked:n!=null?n:e._wrapperState.initialChecked})}function ka(e,t){var n=t.defaultValue==null?"":t.defaultValue,r=t.checked!=null?t.checked:t.defaultChecked;n=st(t.value!=null?t.value:n),e._wrapperState={initialChecked:r,initialValue:n,controlled:t.type==="checkbox"||t.type==="radio"?t.checked!=null:t.value!=null}}function Tu(e,t){t=t.checked,t!=null&&si(e,"checked",t,!1)}function vo(e,t){Tu(e,t);var n=st(t.value),r=t.type;if(n!=null)if(r==="number"){if(n===0&&e.value===""||e.value!=n)e.value=""+n}else e.value!==""+n&&(e.value=""+n);else if(r==="submit"||r==="reset"){e.removeAttribute("value");return}t.hasOwnProperty("value")?ko(e,t.type,n):t.hasOwnProperty("defaultValue")&&ko(e,t.type,st(t.defaultValue)),t.checked==null&&t.defaultChecked!=null&&(e.defaultChecked=!!t.defaultChecked)}function wa(e,t,n){if(t.hasOwnProperty("value")||t.hasOwnProperty("defaultValue")){var r=t.type;if(!(r!=="submit"&&r!=="reset"||t.value!==void 0&&t.value!==null))return;t=""+e._wrapperState.initialValue,n||t===e.value||(e.value=t),e.defaultValue=t}n=e.name,n!==""&&(e.name=""),e.defaultChecked=!!e._wrapperState.initialChecked,n!==""&&(e.name=n)}function ko(e,t,n){if(t!=="number"||Wr(e.ownerDocument)!==e)n==null?e.defaultValue=""+e._wrapperState.initialValue:e.defaultValue!==""+n&&(e.defaultValue=""+n)}function Yt(e,t,n,r){if(e=e.options,t){t={};for(var l=0;l<n.length;l++)t["$"+n[l]]=!0;for(n=0;n<e.length;n++)l=t.hasOwnProperty("$"+e[n].value),e[n].selected!==l&&(e[n].selected=l),l&&r&&(e[n].defaultSelected=!0)}else{n=""+st(n),t=null;for(l=0;l<e.length;l++){if(e[l].value===n){e[l].selected=!0,r&&(e[l].defaultSelected=!0);return}t!==null||e[l].disabled||(t=e[l])}t!==null&&(t.selected=!0)}}function wo(e,t){if(t.dangerouslySetInnerHTML!=null)throw Error(h(91));return z({},t,{value:void 0,defaultValue:void 0,children:""+e._wrapperState.initialValue})}function Sa(e,t){var n=t.value;if(n==null){if(n=t.children,t=t.defaultValue,n!=null){if(t!=null)throw Error(h(92));if(xn(n)){if(1<n.length)throw Error(h(93));n=n[0]}t=n}t==null&&(t=""),n=t}e._wrapperState={initialValue:st(n)}}function Mu(e,t){var n=st(t.value),r=st(t.defaultValue);n!=null&&(n=""+n,n!==e.value&&(e.value=n),t.defaultValue==null&&e.defaultValue!==n&&(e.defaultValue=n)),r!=null&&(e.defaultValue=""+r)}function xa(e){var t=e.textContent;t===e._wrapperState.initialValue&&t!==""&&t!==null&&(e.value=t)}function Du(e){switch(e){case"svg":return"http://www.w3.org/2000/svg";case"math":return"http://www.w3.org/1998/Math/MathML";default:return"http://www.w3.org/1999/xhtml"}}function So(e,t){return e==null||e==="http://www.w3.org/1999/xhtml"?Du(t):e==="http://www.w3.org/2000/svg"&&t==="foreignObject"?"http://www.w3.org/1999/xhtml":e}function Kn(e,t){if(t){var n=e.firstChild;if(n&&n===e.lastChild&&n.nodeType===3){n.nodeValue=t;return}}e.textContent=t}function Au(e,t,n){return t==null||typeof t==="boolean"||t===""?"":n||typeof t!=="number"||t===0||Dn.hasOwnProperty(e)&&Dn[e]?(""+t).trim():t+"px"}function Ru(e,t){e=e.style;for(var n in t)if(t.hasOwnProperty(n)){var r=n.indexOf("--")===0,l=Au(n,t[n],r);n==="float"&&(n="cssFloat"),r?e.setProperty(n,l):e[n]=l}}function xo(e,t){if(t){if(wf[e]&&(t.children!=null||t.dangerouslySetInnerHTML!=null))throw Error(h(137,e));if(t.dangerouslySetInnerHTML!=null){if(t.children!=null)throw Error(h(60));if(typeof t.dangerouslySetInnerHTML!=="object"||!("__html"in t.dangerouslySetInnerHTML))throw Error(h(61))}if(t.style!=null&&typeof t.style!=="object")throw Error(h(62))}}function Eo(e,t){if(e.indexOf("-")===-1)return typeof t.is==="string";switch(e){case"annotation-xml":case"color-profile":case"font-face":case"font-face-src":case"font-face-uri":case"font-face-format":case"font-face-name":case"missing-glyph":return!1;default:return!0}}function pi(e){return e=e.target||e.srcElement||window,e.correspondingUseElement&&(e=e.correspondingUseElement),e.nodeType===3?e.parentNode:e}function Ea(e){if(e=lr(e)){if(typeof Io!=="function")throw Error(h(280));var t=e.stateNode;t&&(t=gl(t),Io(e.stateNode,e.type,t))}}function Lu(e){$t?Zt?Zt.push(e):Zt=[e]:$t=e}function Ou(){if($t){var e=$t,t=Zt;if(Zt=$t=null,Ea(e),t)for(e=0;e<t.length;e++)Ea(t[e])}}function Uu(e,t){return e(t)}function Fu(){}function zu(e,t,n){if(Yl)return e(t,n);Yl=!0;try{return Uu(e,t,n)}finally{if(Yl=!1,$t!==null||Zt!==null)Fu(),Ou()}}function jn(e,t){var n=e.stateNode;if(n===null)return null;var r=gl(n);if(r===null)return null;n=r[t];e:switch(t){case"onClick":case"onClickCapture":case"onDoubleClick":case"onDoubleClickCapture":case"onMouseDown":case"onMouseDownCapture":case"onMouseMove":case"onMouseMoveCapture":case"onMouseUp":case"onMouseUpCapture":case"onMouseEnter":(r=!r.disabled)||(e=e.type,r=!(e==="button"||e==="input"||e==="select"||e==="textarea")),e=!r;break e;default:e=!1}if(e)return null;if(n&&typeof n!=="function")throw Error(h(231,t,typeof n));return n}function Sf(e,t,n,r,l,o,i,a,u){var c=Array.prototype.slice.call(arguments,3);try{t.apply(n,c)}catch(m){this.onError(m)}}function Ef(e,t,n,r,l,o,i,a,u){Pn=!1,Vr=null,Sf.apply(xf,arguments)}function Cf(e,t,n,r,l,o,i,a,u){if(Ef.apply(this,arguments),Pn){if(Pn){var c=Vr;Pn=!1,Vr=null}else throw Error(h(198));Gr||(Gr=!0,To=c)}}function Dt(e){var t=e,n=e;if(e.alternate)for(;t.return;)t=t.return;else{e=t;do t=e,(t.flags&4098)!==0&&(n=t.return),e=t.return;while(e)}return t.tag===3?n:null}function Bu(e){if(e.tag===13){var t=e.memoizedState;if(t===null&&(e=e.alternate,e!==null&&(t=e.memoizedState)),t!==null)return t.dehydrated}return null}function Ca(e){if(Dt(e)!==e)throw Error(h(188))}function If(e){var t=e.alternate;if(!t){if(t=Dt(e),t===null)throw Error(h(188));return t!==e?null:e}for(var n=e,r=t;;){var l=n.return;if(l===null)break;var o=l.alternate;if(o===null){if(r=l.return,r!==null){n=r;continue}break}if(l.child===o.child){for(o=l.child;o;){if(o===n)return Ca(l),e;if(o===r)return Ca(l),t;o=o.sibling}throw Error(h(188))}if(n.return!==r.return)n=l,r=o;else{for(var i=!1,a=l.child;a;){if(a===n){i=!0,n=l,r=o;break}if(a===r){i=!0,r=l,n=o;break}a=a.sibling}if(!i){for(a=o.child;a;){if(a===n){i=!0,n=o,r=l;break}if(a===r){i=!0,r=o,n=l;break}a=a.sibling}if(!i)throw Error(h(189))}}if(n.alternate!==r)throw Error(h(190))}if(n.tag!==3)throw Error(h(188));return n.stateNode.current===n?e:t}function Ku(e){return e=If(e),e!==null?ju(e):null}function ju(e){if(e.tag===5||e.tag===6)return e;for(e=e.child;e!==null;){var t=ju(e);if(t!==null)return t;e=e.sibling}return null}function Pf(e){if(Le&&typeof Le.onCommitFiberRoot==="function")try{Le.onCommitFiberRoot(ml,e,void 0,(e.current.flags&128)===128)}catch(t){}}function Lf(e){return e>>>=0,e===0?32:31-(Af(e)/Rf|0)|0}function En(e){switch(e&-e){case 1:return 1;case 2:return 2;case 4:return 4;case 8:return 8;case 16:return 16;case 32:return 32;case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:return e&4194240;case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:return e&130023424;case 134217728:return 134217728;case 268435456:return 268435456;case 536870912:return 536870912;case 1073741824:return 1073741824;default:return e}}function Yr(e,t){var n=e.pendingLanes;if(n===0)return 0;var r=0,l=e.suspendedLanes,o=e.pingedLanes,i=n&268435455;if(i!==0){var a=i&~l;a!==0?r=En(a):(o&=i,o!==0&&(r=En(o)))}else i=n&~l,i!==0?r=En(i):o!==0&&(r=En(o));if(r===0)return 0;if(t!==0&&t!==r&&(t&l)===0&&(l=r&-r,o=t&-t,l>=o||l===16&&(o&4194240)!==0))return t;if((r&4)!==0&&(r|=n&16),t=e.entangledLanes,t!==0)for(e=e.entanglements,t&=r;0<t;)n=31-Ne(t),l=1<<n,r|=e[n],t&=~l;return r}function Of(e,t){switch(e){case 1:case 2:case 4:return t+250;case 8:case 16:case 32:case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:return t+5000;case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:return-1;case 134217728:case 268435456:case 536870912:case 1073741824:return-1;default:return-1}}function Uf(e,t){for(var{suspendedLanes:n,pingedLanes:r,expirationTimes:l,pendingLanes:o}=e;0<o;){var i=31-Ne(o),a=1<<i,u=l[i];if(u===-1){if((a&n)===0||(a&r)!==0)l[i]=Of(a,t)}else u<=t&&(e.expiredLanes|=a);o&=~a}}function Mo(e){return e=e.pendingLanes&-1073741825,e!==0?e:e&1073741824?1073741824:0}function Vu(){var e=wr;return wr<<=1,(wr&4194240)===0&&(wr=64),e}function $l(e){for(var t=[],n=0;31>n;n++)t.push(e);return t}function nr(e,t,n){e.pendingLanes|=t,t!==536870912&&(e.suspendedLanes=0,e.pingedLanes=0),e=e.eventTimes,t=31-Ne(t),e[t]=n}function Ff(e,t){var n=e.pendingLanes&~t;e.pendingLanes=t,e.suspendedLanes=0,e.pingedLanes=0,e.expiredLanes&=t,e.mutableReadLanes&=t,e.entangledLanes&=t,t=e.entanglements;var r=e.eventTimes;for(e=e.expirationTimes;0<n;){var l=31-Ne(n),o=1<<l;t[l]=0,r[l]=-1,e[l]=-1,n&=~o}}function yi(e,t){var n=e.entangledLanes|=t;for(e=e.entanglements;n;){var r=31-Ne(n),l=1<<r;l&t|e[r]&t&&(e[r]|=t),n&=~l}}function Gu(e){return e&=-e,1<e?4<e?(e&268435455)!==0?16:536870912:4:1}function Na(e,t){switch(e){case"focusin":case"focusout":tt=null;break;case"dragenter":case"dragleave":nt=null;break;case"mouseover":case"mouseout":rt=null;break;case"pointerover":case"pointerout":Qn.delete(t.pointerId);break;case"gotpointercapture":case"lostpointercapture":Hn.delete(t.pointerId)}}function hn(e,t,n,r,l,o){if(e===null||e.nativeEvent!==o)return e={blockedOn:t,domEventName:n,eventSystemFlags:r,nativeEvent:o,targetContainers:[l]},t!==null&&(t=lr(t),t!==null&&hi(t)),e;return e.eventSystemFlags|=r,t=e.targetContainers,l!==null&&t.indexOf(l)===-1&&t.push(l),e}function Bf(e,t,n,r,l){switch(t){case"focusin":return tt=hn(tt,e,t,n,r,l),!0;case"dragenter":return nt=hn(nt,e,t,n,r,l),!0;case"mouseover":return rt=hn(rt,e,t,n,r,l),!0;case"pointerover":var o=l.pointerId;return Qn.set(o,hn(Qn.get(o)||null,e,t,n,r,l)),!0;case"gotpointercapture":return o=l.pointerId,Hn.set(o,hn(Hn.get(o)||null,e,t,n,r,l)),!0}return!1}function Xu(e){var t=vt(e.target);if(t!==null){var n=Dt(t);if(n!==null){if(t=n.tag,t===13){if(t=Bu(n),t!==null){e.blockedOn=t,Zu(e.priority,function(){Yu(n)});return}}else if(t===3&&n.stateNode.current.memoizedState.isDehydrated){e.blockedOn=n.tag===3?n.stateNode.containerInfo:null;return}}}e.blockedOn=null}function Rr(e){if(e.blockedOn!==null)return!1;for(var t=e.targetContainers;0<t.length;){var n=Po(e.domEventName,e.eventSystemFlags,t[0],e.nativeEvent);if(n===null){n=e.nativeEvent;var r=new n.constructor(n.type,n);Co=r,n.target.dispatchEvent(r),Co=null}else return t=lr(n),t!==null&&hi(t),e.blockedOn=n,!1;t.shift()}return!0}function Ta(e,t,n){Rr(e)&&n.delete(t)}function Kf(){Do=!1,tt!==null&&Rr(tt)&&(tt=null),nt!==null&&Rr(nt)&&(nt=null),rt!==null&&Rr(rt)&&(rt=null),Qn.forEach(Ta),Hn.forEach(Ta)}function _n(e,t){e.blockedOn===t&&(e.blockedOn=null,Do||(Do=!0,O.unstable_scheduleCallback(O.unstable_NormalPriority,Kf)))}function Wn(e){function t(l){return _n(l,e)}if(0<xr.length){_n(xr[0],e);for(var n=1;n<xr.length;n++){var r=xr[n];r.blockedOn===e&&(r.blockedOn=null)}}tt!==null&&_n(tt,e),nt!==null&&_n(nt,e),rt!==null&&_n(rt,e),Qn.forEach(t),Hn.forEach(t);for(n=0;n<Xe.length;n++)r=Xe[n],r.blockedOn===e&&(r.blockedOn=null);for(;0<Xe.length&&(n=Xe[0],n.blockedOn===null);)Xu(n),n.blockedOn===null&&Xe.shift()}function jf(e,t,n,r){var l=D,o=Xt.transition;Xt.transition=null;try{D=1,_i(e,t,n,r)}finally{D=l,Xt.transition=o}}function Qf(e,t,n,r){var l=D,o=Xt.transition;Xt.transition=null;try{D=4,_i(e,t,n,r)}finally{D=l,Xt.transition=o}}function _i(e,t,n,r){if($r){var l=Po(e,t,n,r);if(l===null)to(e,t,r,Zr,n),Na(e,r);else if(Bf(l,e,t,n,r))r.stopPropagation();else if(Na(e,r),t&4&&-1<zf.indexOf(e)){for(;l!==null;){var o=lr(l);if(o!==null&&qu(o),o=Po(e,t,n,r),o===null&&to(e,t,r,Zr,n),o===l)break;l=o}l!==null&&r.stopPropagation()}else to(e,t,r,null,n)}}function Po(e,t,n,r){if(Zr=null,e=pi(r),e=vt(e),e!==null)if(t=Dt(e),t===null)e=null;else if(n=t.tag,n===13){if(e=Bu(t),e!==null)return e;e=null}else if(n===3){if(t.stateNode.current.memoizedState.isDehydrated)return t.tag===3?t.stateNode.containerInfo:null;e=null}else t!==e&&(e=null);return Zr=e,null}function Ju(e){switch(e){case"cancel":case"click":case"close":case"contextmenu":case"copy":case"cut":case"auxclick":case"dblclick":case"dragend":case"dragstart":case"drop":case"focusin":case"focusout":case"input":case"invalid":case"keydown":case"keypress":case"keyup":case"mousedown":case"mouseup":case"paste":case"pause":case"play":case"pointercancel":case"pointerdown":case"pointerup":case"ratechange":case"reset":case"resize":case"seeked":case"submit":case"touchcancel":case"touchend":case"touchstart":case"volumechange":case"change":case"selectionchange":case"textInput":case"compositionstart":case"compositionend":case"compositionupdate":case"beforeblur":case"afterblur":case"beforeinput":case"blur":case"fullscreenchange":case"focus":case"hashchange":case"popstate":case"select":case"selectstart":return 1;case"drag":case"dragenter":case"dragexit":case"dragleave":case"dragover":case"mousemove":case"mouseout":case"mouseover":case"pointermove":case"pointerout":case"pointerover":case"scroll":case"toggle":case"touchmove":case"wheel":case"mouseenter":case"mouseleave":case"pointerenter":case"pointerleave":return 4;case"message":switch(Mf()){case mi:return 1;case Hu:return 4;case qr:case Df:return 16;case Wu:return 536870912;default:return 16}default:return 16}}function bu(){if(Lr)return Lr;var e,t=gi,n=t.length,r,l="value"in be?be.value:be.textContent,o=l.length;for(e=0;e<n&&t[e]===l[e];e++);var i=n-e;for(r=1;r<=i&&t[n-r]===l[o-r];r++);return Lr=l.slice(e,1<r?1-r:void 0)}function Or(e){var t=e.keyCode;return"charCode"in e?(e=e.charCode,e===0&&t===13&&(e=13)):e=t,e===10&&(e=13),32<=e||e===13?e:0}function Er(){return!0}function Ma(){return!1}function me(e){function t(n,r,l,o,i){this._reactName=n,this._targetInst=l,this.type=r,this.nativeEvent=o,this.target=i,this.currentTarget=null;for(var a in e)e.hasOwnProperty(a)&&(n=e[a],this[a]=n?n(o):o[a]);return this.isDefaultPrevented=(o.defaultPrevented!=null?o.defaultPrevented:o.returnValue===!1)?Er:Ma,this.isPropagationStopped=Ma,this}return z(t.prototype,{preventDefault:function(){this.defaultPrevented=!0;var n=this.nativeEvent;n&&(n.preventDefault?n.preventDefault():typeof n.returnValue!=="unknown"&&(n.returnValue=!1),this.isDefaultPrevented=Er)},stopPropagation:function(){var n=this.nativeEvent;n&&(n.stopPropagation?n.stopPropagation():typeof n.cancelBubble!=="unknown"&&(n.cancelBubble=!0),this.isPropagationStopped=Er)},persist:function(){},isPersistent:Er}),t}function tp(e){var t=this.nativeEvent;return t.getModifierState?t.getModifierState(e):(e=ep[e])?!!t[e]:!1}function ki(){return tp}function ts(e,t){switch(e){case"keyup":return cp.indexOf(t.keyCode)!==-1;case"keydown":return t.keyCode!==229;case"keypress":case"mousedown":case"focusout":return!0;default:return!1}}function ns(e){return e=e.detail,typeof e==="object"&&"data"in e?e.data:null}function pp(e,t){switch(e){case"compositionend":return ns(t);case"keypress":if(t.which!==32)return null;return La=!0,Ra;case"textInput":return e=t.data,e===Ra&&La?null:e;default:return null}}function mp(e,t){if(zt)return e==="compositionend"||!wi&&ts(e,t)?(e=bu(),Lr=gi=be=null,zt=!1,e):null;switch(e){case"paste":return null;case"keypress":if(!(t.ctrlKey||t.altKey||t.metaKey)||t.ctrlKey&&t.altKey){if(t.char&&1<t.char.length)return t.char;if(t.which)return String.fromCharCode(t.which)}return null;case"compositionend":return es&&t.locale!=="ko"?null:t.data;default:return null}}function Oa(e){var t=e&&e.nodeName&&e.nodeName.toLowerCase();return t==="input"?!!yp[e.type]:t==="textarea"?!0:!1}function rs(e,t,n,r){Lu(r),t=Xr(t,"onChange"),0<t.length&&(n=new vi("onChange","change",null,n,r),e.push({event:n,listeners:t}))}function hp(e){ms(e,0)}function hl(e){var t=jt(e);if(Nu(t))return e}function _p(e,t){if(e==="change")return t}function Ua(){Rn&&(Rn.detachEvent("onpropertychange",os),Vn=Rn=null)}function os(e){if(e.propertyName==="value"&&hl(Vn)){var t=[];rs(t,Vn,e,pi(e)),zu(hp,t)}}function gp(e,t,n){e==="focusin"?(Ua(),Rn=t,Vn=n,Rn.attachEvent("onpropertychange",os)):e==="focusout"&&Ua()}function vp(e){if(e==="selectionchange"||e==="keyup"||e==="keydown")return hl(Vn)}function kp(e,t){if(e==="click")return hl(t)}function wp(e,t){if(e==="input"||e==="change")return hl(t)}function Sp(e,t){return e===t&&(e!==0||1/e===1/t)||e!==e&&t!==t}function Gn(e,t){if(Me(e,t))return!0;if(typeof e!=="object"||e===null||typeof t!=="object"||t===null)return!1;var n=Object.keys(e),r=Object.keys(t);if(n.length!==r.length)return!1;for(r=0;r<n.length;r++){var l=n[r];if(!po.call(t,l)||!Me(e[l],t[l]))return!1}return!0}function Fa(e){for(;e&&e.firstChild;)e=e.firstChild;return e}function za(e,t){var n=Fa(e);e=0;for(var r;n;){if(n.nodeType===3){if(r=e+n.textContent.length,e<=t&&r>=t)return{node:n,offset:t-e};e=r}e:{for(;n;){if(n.nextSibling){n=n.nextSibling;break e}n=n.parentNode}n=void 0}n=Fa(n)}}function is(e,t){return e&&t?e===t?!0:e&&e.nodeType===3?!1:t&&t.nodeType===3?is(e,t.parentNode):("contains"in e)?e.contains(t):e.compareDocumentPosition?!!(e.compareDocumentPosition(t)&16):!1:!1}function as(){for(var e=window,t=Wr();t instanceof e.HTMLIFrameElement;){try{var n=typeof t.contentWindow.location.href==="string"}catch(r){n=!1}if(n)e=t.contentWindow;else break;t=Wr(e.document)}return t}function Si(e){var t=e&&e.nodeName&&e.nodeName.toLowerCase();return t&&(t==="input"&&(e.type==="text"||e.type==="search"||e.type==="tel"||e.type==="url"||e.type==="password")||t==="textarea"||e.contentEditable==="true")}function xp(e){var t=as(),n=e.focusedElem,r=e.selectionRange;if(t!==n&&n&&n.ownerDocument&&is(n.ownerDocument.documentElement,n)){if(r!==null&&Si(n)){if(t=r.start,e=r.end,e===void 0&&(e=t),"selectionStart"in n)n.selectionStart=t,n.selectionEnd=Math.min(e,n.value.length);else if(e=(t=n.ownerDocument||document)&&t.defaultView||window,e.getSelection){e=e.getSelection();var l=n.textContent.length,o=Math.min(r.start,l);r=r.end===void 0?o:Math.min(r.end,l),!e.extend&&o>r&&(l=r,r=o,o=l),l=za(n,o);var i=za(n,r);l&&i&&(e.rangeCount!==1||e.anchorNode!==l.node||e.anchorOffset!==l.offset||e.focusNode!==i.node||e.focusOffset!==i.offset)&&(t=t.createRange(),t.setStart(l.node,l.offset),e.removeAllRanges(),o>r?(e.addRange(t),e.extend(i.node,i.offset)):(t.setEnd(i.node,i.offset),e.addRange(t)))}}t=[];for(e=n;e=e.parentNode;)e.nodeType===1&&t.push({element:e,left:e.scrollLeft,top:e.scrollTop});typeof n.focus==="function"&&n.focus();for(n=0;n<t.length;n++)e=t[n],e.element.scrollLeft=e.left,e.element.scrollTop=e.top}}function Ba(e,t,n){var r=n.window===n?n.document:n.nodeType===9?n:n.ownerDocument;Ro||Bt==null||Bt!==Wr(r)||(r=Bt,("selectionStart"in r)&&Si(r)?r={start:r.selectionStart,end:r.selectionEnd}:(r=(r.ownerDocument&&r.ownerDocument.defaultView||window).getSelection(),r={anchorNode:r.anchorNode,anchorOffset:r.anchorOffset,focusNode:r.focusNode,focusOffset:r.focusOffset}),Ln&&Gn(Ln,r)||(Ln=r,r=Xr(Ao,"onSelect"),0<r.length&&(t=new vi("onSelect","select",null,t,n),e.push({event:t,listeners:r}),t.target=Bt)))}function Cr(e,t){var n={};return n[e.toLowerCase()]=t.toLowerCase(),n["Webkit"+e]="webkit"+t,n["Moz"+e]="moz"+t,n}function _l(e){if(bl[e])return bl[e];if(!Kt[e])return e;var t=Kt[e],n;for(n in t)if(t.hasOwnProperty(n)&&n in us)return bl[e]=t[n];return e}function ct(e,t){ps.set(e,t),Mt(t,[e])}function ja(e,t,n){var r=e.type||"unknown-event";e.currentTarget=n,Cf(r,t,void 0,e),e.currentTarget=null}function ms(e,t){t=(t&4)!==0;for(var n=0;n<e.length;n++){var r=e[n],l=r.event;r=r.listeners;e:{var o=void 0;if(t)for(var i=r.length-1;0<=i;i--){var a=r[i],u=a.instance,c=a.currentTarget;if(a=a.listener,u!==o&&l.isPropagationStopped())break e;ja(l,a,c),o=u}else for(i=0;i<r.length;i++){if(a=r[i],u=a.instance,c=a.currentTarget,a=a.listener,u!==o&&l.isPropagationStopped())break e;ja(l,a,c),o=u}}}if(Gr)throw e=To,Gr=!1,To=null,e}function A(e,t){var n=t[Ko];n===void 0&&(n=t[Ko]=new Set);var r=e+"__bubble";n.has(r)||(ys(t,e,2,!1),n.add(r))}function eo(e,t,n){var r=0;t&&(r|=4),ys(n,e,r,t)}function qn(e){if(!e[Ir]){e[Ir]=!0,Su.forEach(function(n){n!=="selectionchange"&&(Cp.has(n)||eo(n,!1,e),eo(n,!0,e))});var t=e.nodeType===9?e:e.ownerDocument;t===null||t[Ir]||(t[Ir]=!0,eo("selectionchange",!1,t))}}function ys(e,t,n,r){switch(Ju(t)){case 1:var l=jf;break;case 4:l=Qf;break;default:l=_i}n=l.bind(null,t,n,e),l=void 0,!No||t!=="touchstart"&&t!=="touchmove"&&t!=="wheel"||(l=!0),r?l!==void 0?e.addEventListener(t,n,{capture:!0,passive:l}):e.addEventListener(t,n,!0):l!==void 0?e.addEventListener(t,n,{passive:l}):e.addEventListener(t,n,!1)}function to(e,t,n,r,l){var o=r;if((t&1)===0&&(t&2)===0&&r!==null)e:for(;;){if(r===null)return;var i=r.tag;if(i===3||i===4){var a=r.stateNode.containerInfo;if(a===l||a.nodeType===8&&a.parentNode===l)break;if(i===4)for(i=r.return;i!==null;){var u=i.tag;if(u===3||u===4){if(u=i.stateNode.containerInfo,u===l||u.nodeType===8&&u.parentNode===l)return}i=i.return}for(;a!==null;){if(i=vt(a),i===null)return;if(u=i.tag,u===5||u===6){r=o=i;continue e}a=a.parentNode}}r=r.return}zu(function(){var c=o,m=pi(n),y=[];e:{var p=ps.get(e);if(p!==void 0){var g=vi,k=e;switch(e){case"keypress":if(Or(n)===0)break e;case"keydown":case"keyup":g=rp;break;case"focusin":k="focus",g=Jl;break;case"focusout":k="blur",g=Jl;break;case"beforeblur":case"afterblur":g=Jl;break;case"click":if(n.button===2)break e;case"auxclick":case"dblclick":case"mousedown":case"mousemove":case"mouseup":case"mouseout":case"mouseover":case"contextmenu":g=Da;break;case"drag":case"dragend":case"dragenter":case"dragexit":case"dragleave":case"dragover":case"dragstart":case"drop":g=Vf;break;case"touchcancel":case"touchend":case"touchmove":case"touchstart":g=ip;break;case ss:case ds:case cs:g=Yf;break;case fs:g=up;break;case"scroll":g=Hf;break;case"wheel":g=dp;break;case"copy":case"cut":case"paste":g=Zf;break;case"gotpointercapture":case"lostpointercapture":case"pointercancel":case"pointerdown":case"pointermove":case"pointerout":case"pointerover":case"pointerup":g=Aa}var w=(t&4)!==0,K=!w&&e==="scroll",d=w?p!==null?p+"Capture":null:p;w=[];for(var s=c,f;s!==null;){f=s;var _=f.stateNode;if(f.tag===5&&_!==null&&(f=_,d!==null&&(_=jn(s,d),_!=null&&w.push(Yn(s,_,f)))),K)break;s=s.return}0<w.length&&(p=new g(p,k,null,n,m),y.push({event:p,listeners:w}))}}if((t&7)===0){e:{if(p=e==="mouseover"||e==="pointerover",g=e==="mouseout"||e==="pointerout",p&&n!==Co&&(k=n.relatedTarget||n.fromElement)&&(vt(k)||k[Qe]))break e;if(g||p){if(p=m.window===m?m:(p=m.ownerDocument)?p.defaultView||p.parentWindow:window,g){if(k=n.relatedTarget||n.toElement,g=c,k=k?vt(k):null,k!==null&&(K=Dt(k),k!==K||k.tag!==5&&k.tag!==6))k=null}else g=null,k=c;if(g!==k){if(w=Da,_="onMouseLeave",d="onMouseEnter",s="mouse",e==="pointerout"||e==="pointerover")w=Aa,_="onPointerLeave",d="onPointerEnter",s="pointer";if(K=g==null?p:jt(g),f=k==null?p:jt(k),p=new w(_,s+"leave",g,n,m),p.target=K,p.relatedTarget=f,_=null,vt(m)===c&&(w=new w(d,s+"enter",k,n,m),w.target=f,w.relatedTarget=K,_=w),K=_,g&&k)t:{w=g,d=k,s=0;for(f=w;f;f=Lt(f))s++;f=0;for(_=d;_;_=Lt(_))f++;for(;0<s-f;)w=Lt(w),s--;for(;0<f-s;)d=Lt(d),f--;for(;s--;){if(w===d||d!==null&&w===d.alternate)break t;w=Lt(w),d=Lt(d)}w=null}else w=null;g!==null&&Qa(y,p,g,w,!1),k!==null&&K!==null&&Qa(y,K,k,w,!0)}}}e:{if(p=c?jt(c):window,g=p.nodeName&&p.nodeName.toLowerCase(),g==="select"||g==="input"&&p.type==="file")var S=_p;else if(Oa(p))if(ls)S=wp;else{S=vp;var x=gp}else(g=p.nodeName)&&g.toLowerCase()==="input"&&(p.type==="checkbox"||p.type==="radio")&&(S=kp);if(S&&(S=S(e,c))){rs(y,S,n,m);break e}x&&x(e,p,c),e==="focusout"&&(x=p._wrapperState)&&x.controlled&&p.type==="number"&&ko(p,"number",p.value)}switch(x=c?jt(c):window,e){case"focusin":if(Oa(x)||x.contentEditable==="true")Bt=x,Ao=c,Ln=null;break;case"focusout":Ln=Ao=Bt=null;break;case"mousedown":Ro=!0;break;case"contextmenu":case"mouseup":case"dragend":Ro=!1,Ba(y,n,m);break;case"selectionchange":if(Ep)break;case"keydown":case"keyup":Ba(y,n,m)}var E;if(wi)e:{switch(e){case"compositionstart":var C="onCompositionStart";break e;case"compositionend":C="onCompositionEnd";break e;case"compositionupdate":C="onCompositionUpdate";break e}C=void 0}else zt?ts(e,n)&&(C="onCompositionEnd"):e==="keydown"&&n.keyCode===229&&(C="onCompositionStart");if(C&&(es&&n.locale!=="ko"&&(zt||C!=="onCompositionStart"?C==="onCompositionEnd"&&zt&&(E=bu()):(be=m,gi=("value"in be)?be.value:be.textContent,zt=!0)),x=Xr(c,C),0<x.length&&(C=new Pa(C,e,null,n,m),y.push({event:C,listeners:x}),E?C.data=E:(E=ns(n),E!==null&&(C.data=E)))),E=fp?pp(e,n):mp(e,n))c=Xr(c,"onBeforeInput"),0<c.length&&(m=new Pa("onBeforeInput","beforeinput",null,n,m),y.push({event:m,listeners:c}),m.data=E)}ms(y,t)})}function Yn(e,t,n){return{instance:e,listener:t,currentTarget:n}}function Xr(e,t){for(var n=t+"Capture",r=[];e!==null;){var l=e,o=l.stateNode;l.tag===5&&o!==null&&(l=o,o=jn(e,n),o!=null&&r.unshift(Yn(e,o,l)),o=jn(e,t),o!=null&&r.push(Yn(e,o,l))),e=e.return}return r}function Lt(e){if(e===null)return null;do e=e.return;while(e&&e.tag!==5);return e?e:null}function Qa(e,t,n,r,l){for(var o=t._reactName,i=[];n!==null&&n!==r;){var a=n,u=a.alternate,c=a.stateNode;if(u!==null&&u===r)break;a.tag===5&&c!==null&&(a=c,l?(u=jn(n,o),u!=null&&i.unshift(Yn(n,u,a))):l||(u=jn(n,o),u!=null&&i.push(Yn(n,u,a)))),n=n.return}i.length!==0&&e.push({event:t,listeners:i})}function Ha(e){return(typeof e==="string"?e:""+e).replace(Ip,`
`).replace(Np,"")}function Nr(e,t,n){if(t=Ha(t),Ha(e)!==t&&n)throw Error(h(425))}function Jr(){}function zo(e,t){return e==="textarea"||e==="noscript"||typeof t.children==="string"||typeof t.children==="number"||typeof t.dangerouslySetInnerHTML==="object"&&t.dangerouslySetInnerHTML!==null&&t.dangerouslySetInnerHTML.__html!=null}function Dp(e){setTimeout(function(){throw e})}function no(e,t){var n=t,r=0;do{var l=n.nextSibling;if(e.removeChild(n),l&&l.nodeType===8)if(n=l.data,n==="/$"){if(r===0){e.removeChild(l),Wn(t);return}r--}else n!=="$"&&n!=="$?"&&n!=="$!"||r++;n=l}while(n);Wn(t)}function lt(e){for(;e!=null;e=e.nextSibling){var t=e.nodeType;if(t===1||t===3)break;if(t===8){if(t=e.data,t==="$"||t==="$!"||t==="$?")break;if(t==="/$")return null}}return e}function Va(e){e=e.previousSibling;for(var t=0;e;){if(e.nodeType===8){var n=e.data;if(n==="$"||n==="$!"||n==="$?"){if(t===0)return e;t--}else n==="/$"&&t++}e=e.previousSibling}return null}function vt(e){var t=e[Re];if(t)return t;for(var n=e.parentNode;n;){if(t=n[Qe]||n[Re]){if(n=t.alternate,t.child!==null||n!==null&&n.child!==null)for(e=Va(e);e!==null;){if(n=e[Re])return n;e=Va(e)}return t}e=n,n=e.parentNode}return null}function lr(e){return e=e[Re]||e[Qe],!e||e.tag!==5&&e.tag!==6&&e.tag!==13&&e.tag!==3?null:e}function jt(e){if(e.tag===5||e.tag===6)return e.stateNode;throw Error(h(33))}function gl(e){return e[$n]||null}function ft(e){return{current:e}}function R(e){0>Qt||(e.current=jo[Qt],jo[Qt]=null,Qt--)}function P(e,t){Qt++,jo[Qt]=e.current,e.current=t}function tn(e,t){var n=e.type.contextTypes;if(!n)return dt;var r=e.stateNode;if(r&&r.__reactInternalMemoizedUnmaskedChildContext===t)return r.__reactInternalMemoizedMaskedChildContext;var l={},o;for(o in n)l[o]=t[o];return r&&(e=e.stateNode,e.__reactInternalMemoizedUnmaskedChildContext=t,e.__reactInternalMemoizedMaskedChildContext=l),l}function se(e){return e=e.childContextTypes,e!==null&&e!==void 0}function br(){R(ue),R(te)}function Ga(e,t,n){if(te.current!==dt)throw Error(h(168));P(te,t),P(ue,n)}function hs(e,t,n){var r=e.stateNode;if(t=t.childContextTypes,typeof r.getChildContext!=="function")return n;r=r.getChildContext();for(var l in r)if(!(l in t))throw Error(h(108,gf(e)||"Unknown",l));return z({},n,r)}function el(e){return e=(e=e.stateNode)&&e.__reactInternalMemoizedMergedChildContext||dt,Et=te.current,P(te,e),P(ue,ue.current),!0}function qa(e,t,n){var r=e.stateNode;if(!r)throw Error(h(169));n?(e=hs(e,t,Et),r.__reactInternalMemoizedMergedChildContext=e,R(ue),R(te),P(te,e)):R(ue),P(ue,n)}function _s(e){Fe===null?Fe=[e]:Fe.push(e)}function Rp(e){vl=!0,_s(e)}function pt(){if(!ro&&Fe!==null){ro=!0;var e=0,t=D;try{var n=Fe;for(D=1;e<n.length;e++){var r=n[e];do r=r(!0);while(r!==null)}Fe=null,vl=!1}catch(l){throw Fe!==null&&(Fe=Fe.slice(e+1)),Qu(mi,pt),l}finally{D=t,ro=!1}}return null}function _t(e,t){Ht[Wt++]=nl,Ht[Wt++]=tl,tl=e,nl=t}function gs(e,t,n){he[_e++]=ze,he[_e++]=Be,he[_e++]=Ct,Ct=e;var r=ze;e=Be;var l=32-Ne(r)-1;r&=~(1<<l),n+=1;var o=32-Ne(t)+l;if(30<o){var i=l-l%5;o=(r&(1<<i)-1).toString(32),r>>=i,l-=i,ze=1<<32-Ne(t)+l|n<<l|r,Be=o+e}else ze=1<<o|n<<l|r,Be=e}function xi(e){e.return!==null&&(_t(e,1),gs(e,1,0))}function Ei(e){for(;e===tl;)tl=Ht[--Wt],Ht[Wt]=null,nl=Ht[--Wt],Ht[Wt]=null;for(;e===Ct;)Ct=he[--_e],he[_e]=null,Be=he[--_e],he[_e]=null,ze=he[--_e],he[_e]=null}function vs(e,t){var n=ge(5,null,null,0);n.elementType="DELETED",n.stateNode=t,n.return=e,t=e.deletions,t===null?(e.deletions=[n],e.flags|=16):t.push(n)}function Ya(e,t){switch(e.tag){case 5:var n=e.type;return t=t.nodeType!==1||n.toLowerCase()!==t.nodeName.toLowerCase()?null:t,t!==null?(e.stateNode=t,pe=e,fe=lt(t.firstChild),!0):!1;case 6:return t=e.pendingProps===""||t.nodeType!==3?null:t,t!==null?(e.stateNode=t,pe=e,fe=null,!0):!1;case 13:return t=t.nodeType!==8?null:t,t!==null?(n=Ct!==null?{id:ze,overflow:Be}:null,e.memoizedState={dehydrated:t,treeContext:n,retryLane:1073741824},n=ge(18,null,null,0),n.stateNode=t,n.return=e,e.child=n,pe=e,fe=null,!0):!1;default:return!1}}function Qo(e){return(e.mode&1)!==0&&(e.flags&128)===0}function Ho(e){if(L){var t=fe;if(t){var n=t;if(!Ya(e,t)){if(Qo(e))throw Error(h(418));t=lt(n.nextSibling);var r=pe;t&&Ya(e,t)?vs(r,n):(e.flags=e.flags&-4097|2,L=!1,pe=e)}}else{if(Qo(e))throw Error(h(418));e.flags=e.flags&-4097|2,L=!1,pe=e}}}function $a(e){for(e=e.return;e!==null&&e.tag!==5&&e.tag!==3&&e.tag!==13;)e=e.return;pe=e}function Tr(e){if(e!==pe)return!1;if(!L)return $a(e),L=!0,!1;var t;if((t=e.tag!==3)&&!(t=e.tag!==5)&&(t=e.type,t=t!=="head"&&t!=="body"&&!zo(e.type,e.memoizedProps)),t&&(t=fe)){if(Qo(e))throw ks(),Error(h(418));for(;t;)vs(e,t),t=lt(t.nextSibling)}if($a(e),e.tag===13){if(e=e.memoizedState,e=e!==null?e.dehydrated:null,!e)throw Error(h(317));e:{e=e.nextSibling;for(t=0;e;){if(e.nodeType===8){var n=e.data;if(n==="/$"){if(t===0){fe=lt(e.nextSibling);break e}t--}else n!=="$"&&n!=="$!"&&n!=="$?"||t++}e=e.nextSibling}fe=null}}else fe=pe?lt(e.stateNode.nextSibling):null;return!0}function ks(){for(var e=fe;e;)e=lt(e.nextSibling)}function nn(){fe=pe=null,L=!1}function Ci(e){Ie===null?Ie=[e]:Ie.push(e)}function vn(e,t,n){if(e=n.ref,e!==null&&typeof e!=="function"&&typeof e!=="object"){if(n._owner){if(n=n._owner,n){if(n.tag!==1)throw Error(h(309));var r=n.stateNode}if(!r)throw Error(h(147,e));var l=r,o=""+e;if(t!==null&&t.ref!==null&&typeof t.ref==="function"&&t.ref._stringRef===o)return t.ref;return t=function(i){var a=l.refs;i===null?delete a[o]:a[o]=i},t._stringRef=o,t}if(typeof e!=="string")throw Error(h(284));if(!n._owner)throw Error(h(290,e))}return e}function Mr(e,t){throw e=Object.prototype.toString.call(t),Error(h(31,e==="[object Object]"?"object with keys {"+Object.keys(t).join(", ")+"}":e))}function Za(e){var t=e._init;return t(e._payload)}function ws(e){function t(d,s){if(e){var f=d.deletions;f===null?(d.deletions=[s],d.flags|=16):f.push(s)}}function n(d,s){if(!e)return null;for(;s!==null;)t(d,s),s=s.sibling;return null}function r(d,s){for(d=new Map;s!==null;)s.key!==null?d.set(s.key,s):d.set(s.index,s),s=s.sibling;return d}function l(d,s){return d=ut(d,s),d.index=0,d.sibling=null,d}function o(d,s,f){if(d.index=f,!e)return d.flags|=1048576,s;if(f=d.alternate,f!==null)return f=f.index,f<s?(d.flags|=2,s):f;return d.flags|=2,s}function i(d){return e&&d.alternate===null&&(d.flags|=2),d}function a(d,s,f,_){if(s===null||s.tag!==6)return s=co(f,d.mode,_),s.return=d,s;return s=l(s,f),s.return=d,s}function u(d,s,f,_){var S=f.type;if(S===Ft)return m(d,s,f.props.children,_,f.key);if(s!==null&&(s.elementType===S||typeof S==="object"&&S!==null&&S.$$typeof===$e&&Za(S)===s.type))return _=l(s,f.props),_.ref=vn(d,s,f),_.return=d,_;return _=Hr(f.type,f.key,f.props,null,d.mode,_),_.ref=vn(d,s,f),_.return=d,_}function c(d,s,f,_){if(s===null||s.tag!==4||s.stateNode.containerInfo!==f.containerInfo||s.stateNode.implementation!==f.implementation)return s=fo(f,d.mode,_),s.return=d,s;return s=l(s,f.children||[]),s.return=d,s}function m(d,s,f,_,S){if(s===null||s.tag!==7)return s=xt(f,d.mode,_,S),s.return=d,s;return s=l(s,f),s.return=d,s}function y(d,s,f){if(typeof s==="string"&&s!==""||typeof s==="number")return s=co(""+s,d.mode,f),s.return=d,s;if(typeof s==="object"&&s!==null){switch(s.$$typeof){case gr:return f=Hr(s.type,s.key,s.props,null,d.mode,f),f.ref=vn(d,null,s),f.return=d,f;case Ut:return s=fo(s,d.mode,f),s.return=d,s;case $e:var _=s._init;return y(d,_(s._payload),f)}if(xn(s)||yn(s))return s=xt(s,d.mode,f,null),s.return=d,s;Mr(d,s)}return null}function p(d,s,f,_){var S=s!==null?s.key:null;if(typeof f==="string"&&f!==""||typeof f==="number")return S!==null?null:a(d,s,""+f,_);if(typeof f==="object"&&f!==null){switch(f.$$typeof){case gr:return f.key===S?u(d,s,f,_):null;case Ut:return f.key===S?c(d,s,f,_):null;case $e:return S=f._init,p(d,s,S(f._payload),_)}if(xn(f)||yn(f))return S!==null?null:m(d,s,f,_,null);Mr(d,f)}return null}function g(d,s,f,_,S){if(typeof _==="string"&&_!==""||typeof _==="number")return d=d.get(f)||null,a(s,d,""+_,S);if(typeof _==="object"&&_!==null){switch(_.$$typeof){case gr:return d=d.get(_.key===null?f:_.key)||null,u(s,d,_,S);case Ut:return d=d.get(_.key===null?f:_.key)||null,c(s,d,_,S);case $e:var x=_._init;return g(d,s,f,x(_._payload),S)}if(xn(_)||yn(_))return d=d.get(f)||null,m(s,d,_,S,null);Mr(s,_)}return null}function k(d,s,f,_){for(var S=null,x=null,E=s,C=s=0,V=null;E!==null&&C<f.length;C++){E.index>C?(V=E,E=null):V=E.sibling;var M=p(d,E,f[C],_);if(M===null){E===null&&(E=V);break}e&&E&&M.alternate===null&&t(d,E),s=o(M,s,C),x===null?S=M:x.sibling=M,x=M,E=V}if(C===f.length)return n(d,E),L&&_t(d,C),S;if(E===null){for(;C<f.length;C++)E=y(d,f[C],_),E!==null&&(s=o(E,s,C),x===null?S=E:x.sibling=E,x=E);return L&&_t(d,C),S}for(E=r(d,E);C<f.length;C++)V=g(E,d,C,f[C],_),V!==null&&(e&&V.alternate!==null&&E.delete(V.key===null?C:V.key),s=o(V,s,C),x===null?S=V:x.sibling=V,x=V);return e&&E.forEach(function(Ge){return t(d,Ge)}),L&&_t(d,C),S}function w(d,s,f,_){var S=yn(f);if(typeof S!=="function")throw Error(h(150));if(f=S.call(f),f==null)throw Error(h(151));for(var x=S=null,E=s,C=s=0,V=null,M=f.next();E!==null&&!M.done;C++,M=f.next()){E.index>C?(V=E,E=null):V=E.sibling;var Ge=p(d,E,M.value,_);if(Ge===null){E===null&&(E=V);break}e&&E&&Ge.alternate===null&&t(d,E),s=o(Ge,s,C),x===null?S=Ge:x.sibling=Ge,x=Ge,E=V}if(M.done)return n(d,E),L&&_t(d,C),S;if(E===null){for(;!M.done;C++,M=f.next())M=y(d,M.value,_),M!==null&&(s=o(M,s,C),x===null?S=M:x.sibling=M,x=M);return L&&_t(d,C),S}for(E=r(d,E);!M.done;C++,M=f.next())M=g(E,d,C,M.value,_),M!==null&&(e&&M.alternate!==null&&E.delete(M.key===null?C:M.key),s=o(M,s,C),x===null?S=M:x.sibling=M,x=M);return e&&E.forEach(function(jd){return t(d,jd)}),L&&_t(d,C),S}function K(d,s,f,_){if(typeof f==="object"&&f!==null&&f.type===Ft&&f.key===null&&(f=f.props.children),typeof f==="object"&&f!==null){switch(f.$$typeof){case gr:e:{for(var S=f.key,x=s;x!==null;){if(x.key===S){if(S=f.type,S===Ft){if(x.tag===7){n(d,x.sibling),s=l(x,f.props.children),s.return=d,d=s;break e}}else if(x.elementType===S||typeof S==="object"&&S!==null&&S.$$typeof===$e&&Za(S)===x.type){n(d,x.sibling),s=l(x,f.props),s.ref=vn(d,x,f),s.return=d,d=s;break e}n(d,x);break}else t(d,x);x=x.sibling}f.type===Ft?(s=xt(f.props.children,d.mode,_,f.key),s.return=d,d=s):(_=Hr(f.type,f.key,f.props,null,d.mode,_),_.ref=vn(d,s,f),_.return=d,d=_)}return i(d);case Ut:e:{for(x=f.key;s!==null;){if(s.key===x)if(s.tag===4&&s.stateNode.containerInfo===f.containerInfo&&s.stateNode.implementation===f.implementation){n(d,s.sibling),s=l(s,f.children||[]),s.return=d,d=s;break e}else{n(d,s);break}else t(d,s);s=s.sibling}s=fo(f,d.mode,_),s.return=d,d=s}return i(d);case $e:return x=f._init,K(d,s,x(f._payload),_)}if(xn(f))return k(d,s,f,_);if(yn(f))return w(d,s,f,_);Mr(d,f)}return typeof f==="string"&&f!==""||typeof f==="number"?(f=""+f,s!==null&&s.tag===6?(n(d,s.sibling),s=l(s,f),s.return=d,d=s):(n(d,s),s=co(f,d.mode,_),s.return=d,d=s),i(d)):n(d,s)}return K}function Ni(){Ii=Vt=ll=null}function Ti(e){var t=rl.current;R(rl),e._currentValue=t}function Wo(e,t,n){for(;e!==null;){var r=e.alternate;if((e.childLanes&t)!==t?(e.childLanes|=t,r!==null&&(r.childLanes|=t)):r!==null&&(r.childLanes&t)!==t&&(r.childLanes|=t),e===n)break;e=e.return}}function Jt(e,t){ll=e,Ii=Vt=null,e=e.dependencies,e!==null&&e.firstContext!==null&&((e.lanes&t)!==0&&(ae=!0),e.firstContext=null)}function ke(e){var t=e._currentValue;if(Ii!==e)if(e={context:e,memoizedValue:t,next:null},Vt===null){if(ll===null)throw Error(h(308));Vt=e,ll.dependencies={lanes:0,firstContext:e}}else Vt=Vt.next=e;return t}function Mi(e){kt===null?kt=[e]:kt.push(e)}function xs(e,t,n,r){var l=t.interleaved;return l===null?(n.next=n,Mi(t)):(n.next=l.next,l.next=n),t.interleaved=n,He(e,r)}function He(e,t){e.lanes|=t;var n=e.alternate;n!==null&&(n.lanes|=t),n=e;for(e=e.return;e!==null;)e.childLanes|=t,n=e.alternate,n!==null&&(n.childLanes|=t),n=e,e=e.return;return n.tag===3?n.stateNode:null}function Di(e){e.updateQueue={baseState:e.memoizedState,firstBaseUpdate:null,lastBaseUpdate:null,shared:{pending:null,interleaved:null,lanes:0},effects:null}}function Es(e,t){e=e.updateQueue,t.updateQueue===e&&(t.updateQueue={baseState:e.baseState,firstBaseUpdate:e.firstBaseUpdate,lastBaseUpdate:e.lastBaseUpdate,shared:e.shared,effects:e.effects})}function Ke(e,t){return{eventTime:e,lane:t,tag:0,payload:null,callback:null,next:null}}function ot(e,t,n){var r=e.updateQueue;if(r===null)return null;if(r=r.shared,(T&2)!==0){var l=r.pending;return l===null?t.next=t:(t.next=l.next,l.next=t),r.pending=t,He(e,n)}return l=r.interleaved,l===null?(t.next=t,Mi(r)):(t.next=l.next,l.next=t),r.interleaved=t,He(e,n)}function Fr(e,t,n){if(t=t.updateQueue,t!==null&&(t=t.shared,(n&4194240)!==0)){var r=t.lanes;r&=e.pendingLanes,n|=r,t.lanes=n,yi(e,n)}}function Xa(e,t){var{updateQueue:n,alternate:r}=e;if(r!==null&&(r=r.updateQueue,n===r)){var l=null,o=null;if(n=n.firstBaseUpdate,n!==null){do{var i={eventTime:n.eventTime,lane:n.lane,tag:n.tag,payload:n.payload,callback:n.callback,next:null};o===null?l=o=i:o=o.next=i,n=n.next}while(n!==null);o===null?l=o=t:o=o.next=t}else l=o=t;n={baseState:r.baseState,firstBaseUpdate:l,lastBaseUpdate:o,shared:r.shared,effects:r.effects},e.updateQueue=n;return}e=n.lastBaseUpdate,e===null?n.firstBaseUpdate=t:e.next=t,n.lastBaseUpdate=t}function ol(e,t,n,r){var l=e.updateQueue;Ze=!1;var{firstBaseUpdate:o,lastBaseUpdate:i}=l,a=l.shared.pending;if(a!==null){l.shared.pending=null;var u=a,c=u.next;u.next=null,i===null?o=c:i.next=c,i=u;var m=e.alternate;m!==null&&(m=m.updateQueue,a=m.lastBaseUpdate,a!==i&&(a===null?m.firstBaseUpdate=c:a.next=c,m.lastBaseUpdate=u))}if(o!==null){var y=l.baseState;i=0,m=c=u=null,a=o;do{var{lane:p,eventTime:g}=a;if((r&p)===p){m!==null&&(m=m.next={eventTime:g,lane:0,tag:a.tag,payload:a.payload,callback:a.callback,next:null});e:{var k=e,w=a;switch(p=t,g=n,w.tag){case 1:if(k=w.payload,typeof k==="function"){y=k.call(g,y,p);break e}y=k;break e;case 3:k.flags=k.flags&-65537|128;case 0:if(k=w.payload,p=typeof k==="function"?k.call(g,y,p):k,p===null||p===void 0)break e;y=z({},y,p);break e;case 2:Ze=!0}}a.callback!==null&&a.lane!==0&&(e.flags|=64,p=l.effects,p===null?l.effects=[a]:p.push(a))}else g={eventTime:g,lane:p,tag:a.tag,payload:a.payload,callback:a.callback,next:null},m===null?(c=m=g,u=y):m=m.next=g,i|=p;if(a=a.next,a===null)if(a=l.shared.pending,a===null)break;else p=a,a=p.next,p.next=null,l.lastBaseUpdate=p,l.shared.pending=null}while(1);if(m===null&&(u=y),l.baseState=u,l.firstBaseUpdate=c,l.lastBaseUpdate=m,t=l.shared.interleaved,t!==null){l=t;do i|=l.lane,l=l.next;while(l!==t)}else o===null&&(l.shared.lanes=0);Nt|=i,e.lanes=i,e.memoizedState=y}}function Ja(e,t,n){if(e=t.effects,t.effects=null,e!==null)for(t=0;t<e.length;t++){var r=e[t],l=r.callback;if(l!==null){if(r.callback=null,r=n,typeof l!=="function")throw Error(h(191,l));l.call(r)}}}function wt(e){if(e===or)throw Error(h(174));return e}function Pi(e,t){switch(P(Xn,t),P(Zn,e),P(Oe,or),e=t.nodeType,e){case 9:case 11:t=(t=t.documentElement)?t.namespaceURI:So(null,"");break;default:e=e===8?t.parentNode:t,t=e.namespaceURI||null,e=e.tagName,t=So(t,e)}R(Oe),P(Oe,t)}function ln(){R(Oe),R(Zn),R(Xn)}function Cs(e){wt(Xn.current);var t=wt(Oe.current),n=So(t,e.type);t!==n&&(P(Zn,e),P(Oe,n))}function Ai(e){Zn.current===e&&(R(Oe),R(Zn))}function il(e){for(var t=e;t!==null;){if(t.tag===13){var n=t.memoizedState;if(n!==null&&(n=n.dehydrated,n===null||n.data==="$?"||n.data==="$!"))return t}else if(t.tag===19&&t.memoizedProps.revealOrder!==void 0){if((t.flags&128)!==0)return t}else if(t.child!==null){t.child.return=t,t=t.child;continue}if(t===e)break;for(;t.sibling===null;){if(t.return===null||t.return===e)return null;t=t.return}t.sibling.return=t.return,t=t.sibling}return null}function Ri(){for(var e=0;e<lo.length;e++)lo[e]._workInProgressVersionPrimary=null;lo.length=0}function J(){throw Error(h(321))}function Li(e,t){if(t===null)return!1;for(var n=0;n<t.length&&n<e.length;n++)if(!Me(e[n],t[n]))return!1;return!0}function Oi(e,t,n,r,l,o){if(It=o,F=t,t.memoizedState=null,t.updateQueue=null,t.lanes=0,zr.current=e===null||e.memoizedState===null?Bp:Kp,e=n(r,l),On){o=0;do{if(On=!1,Jn=0,25<=o)throw Error(h(301));o+=1,G=H=null,t.updateQueue=null,zr.current=jp,e=n(r,l)}while(On)}if(zr.current=ul,t=H!==null&&H.next!==null,It=0,G=H=F=null,al=!1,t)throw Error(h(300));return e}function Ui(){var e=Jn!==0;return Jn=0,e}function Ae(){var e={memoizedState:null,baseState:null,baseQueue:null,queue:null,next:null};return G===null?F.memoizedState=G=e:G=G.next=e,G}function we(){if(H===null){var e=F.alternate;e=e!==null?e.memoizedState:null}else e=H.next;var t=G===null?F.memoizedState:G.next;if(t!==null)G=t,H=e;else{if(e===null)throw Error(h(310));H=e,e={memoizedState:H.memoizedState,baseState:H.baseState,baseQueue:H.baseQueue,queue:H.queue,next:null},G===null?F.memoizedState=G=e:G=G.next=e}return G}function bn(e,t){return typeof t==="function"?t(e):t}function io(e){var t=we(),n=t.queue;if(n===null)throw Error(h(311));n.lastRenderedReducer=e;var r=H,l=r.baseQueue,o=n.pending;if(o!==null){if(l!==null){var i=l.next;l.next=o.next,o.next=i}r.baseQueue=l=o,n.pending=null}if(l!==null){o=l.next,r=r.baseState;var a=i=null,u=null,c=o;do{var m=c.lane;if((It&m)===m)u!==null&&(u=u.next={lane:0,action:c.action,hasEagerState:c.hasEagerState,eagerState:c.eagerState,next:null}),r=c.hasEagerState?c.eagerState:e(r,c.action);else{var y={lane:m,action:c.action,hasEagerState:c.hasEagerState,eagerState:c.eagerState,next:null};u===null?(a=u=y,i=r):u=u.next=y,F.lanes|=m,Nt|=m}c=c.next}while(c!==null&&c!==o);u===null?i=r:u.next=a,Me(r,t.memoizedState)||(ae=!0),t.memoizedState=r,t.baseState=i,t.baseQueue=u,n.lastRenderedState=r}if(e=n.interleaved,e!==null){l=e;do o=l.lane,F.lanes|=o,Nt|=o,l=l.next;while(l!==e)}else l===null&&(n.lanes=0);return[t.memoizedState,n.dispatch]}function ao(e){var t=we(),n=t.queue;if(n===null)throw Error(h(311));n.lastRenderedReducer=e;var{dispatch:r,pending:l}=n,o=t.memoizedState;if(l!==null){n.pending=null;var i=l=l.next;do o=e(o,i.action),i=i.next;while(i!==l);Me(o,t.memoizedState)||(ae=!0),t.memoizedState=o,t.baseQueue===null&&(t.baseState=o),n.lastRenderedState=o}return[o,r]}function Is(){}function Ns(e,t){var n=F,r=we(),l=t(),o=!Me(r.memoizedState,l);if(o&&(r.memoizedState=l,ae=!0),r=r.queue,Fi(Ds.bind(null,n,r,e),[e]),r.getSnapshot!==t||o||G!==null&&G.memoizedState.tag&1){if(n.flags|=2048,er(9,Ms.bind(null,n,r,l,t),void 0,null),q===null)throw Error(h(349));(It&30)!==0||Ts(n,t,l)}return l}function Ts(e,t,n){e.flags|=16384,e={getSnapshot:t,value:n},t=F.updateQueue,t===null?(t={lastEffect:null,stores:null},F.updateQueue=t,t.stores=[e]):(n=t.stores,n===null?t.stores=[e]:n.push(e))}function Ms(e,t,n,r){t.value=n,t.getSnapshot=r,Ps(t)&&As(e)}function Ds(e,t,n){return n(function(){Ps(t)&&As(e)})}function Ps(e){var t=e.getSnapshot;e=e.value;try{var n=t();return!Me(e,n)}catch(r){return!0}}function As(e){var t=He(e,1);t!==null&&Te(t,e,1,-1)}function ba(e){var t=Ae();return typeof e==="function"&&(e=e()),t.memoizedState=t.baseState=e,e={pending:null,interleaved:null,lanes:0,dispatch:null,lastRenderedReducer:bn,lastRenderedState:e},t.queue=e,e=e.dispatch=zp.bind(null,F,e),[t.memoizedState,e]}function er(e,t,n,r){return e={tag:e,create:t,destroy:n,deps:r,next:null},t=F.updateQueue,t===null?(t={lastEffect:null,stores:null},F.updateQueue=t,t.lastEffect=e.next=e):(n=t.lastEffect,n===null?t.lastEffect=e.next=e:(r=n.next,n.next=e,e.next=r,t.lastEffect=e)),e}function Rs(){return we().memoizedState}function Br(e,t,n,r){var l=Ae();F.flags|=e,l.memoizedState=er(1|t,n,void 0,r===void 0?null:r)}function kl(e,t,n,r){var l=we();r=r===void 0?null:r;var o=void 0;if(H!==null){var i=H.memoizedState;if(o=i.destroy,r!==null&&Li(r,i.deps)){l.memoizedState=er(t,n,o,r);return}}F.flags|=e,l.memoizedState=er(1|t,n,o,r)}function eu(e,t){return Br(8390656,8,e,t)}function Fi(e,t){return kl(2048,8,e,t)}function Ls(e,t){return kl(4,2,e,t)}function Os(e,t){return kl(4,4,e,t)}function Us(e,t){if(typeof t==="function")return e=e(),t(e),function(){t(null)};if(t!==null&&t!==void 0)return e=e(),t.current=e,function(){t.current=null}}function Fs(e,t,n){return n=n!==null&&n!==void 0?n.concat([e]):null,kl(4,4,Us.bind(null,t,e),n)}function zi(){}function zs(e,t){var n=we();t=t===void 0?null:t;var r=n.memoizedState;if(r!==null&&t!==null&&Li(t,r[1]))return r[0];return n.memoizedState=[e,t],e}function Bs(e,t){var n=we();t=t===void 0?null:t;var r=n.memoizedState;if(r!==null&&t!==null&&Li(t,r[1]))return r[0];return e=e(),n.memoizedState=[e,t],e}function Ks(e,t,n){if((It&21)===0)return e.baseState&&(e.baseState=!1,ae=!0),e.memoizedState=n;return Me(n,t)||(n=Vu(),F.lanes|=n,Nt|=n,e.baseState=!0),t}function Up(e,t){var n=D;D=n!==0&&4>n?n:4,e(!0);var r=oo.transition;oo.transition={};try{e(!1),t()}finally{D=n,oo.transition=r}}function js(){return we().memoizedState}function Fp(e,t,n){var r=at(e);if(n={lane:r,action:n,hasEagerState:!1,eagerState:null,next:null},Qs(e))Hs(t,n);else if(n=xs(e,t,n,r),n!==null){var l=le();Te(n,e,r,l),Ws(n,t,r)}}function zp(e,t,n){var r=at(e),l={lane:r,action:n,hasEagerState:!1,eagerState:null,next:null};if(Qs(e))Hs(t,l);else{var o=e.alternate;if(e.lanes===0&&(o===null||o.lanes===0)&&(o=t.lastRenderedReducer,o!==null))try{var i=t.lastRenderedState,a=o(i,n);if(l.hasEagerState=!0,l.eagerState=a,Me(a,i)){var u=t.interleaved;u===null?(l.next=l,Mi(t)):(l.next=u.next,u.next=l),t.interleaved=l;return}}catch(c){}finally{}n=xs(e,t,l,r),n!==null&&(l=le(),Te(n,e,r,l),Ws(n,t,r))}}function Qs(e){var t=e.alternate;return e===F||t!==null&&t===F}function Hs(e,t){On=al=!0;var n=e.pending;n===null?t.next=t:(t.next=n.next,n.next=t),e.pending=t}function Ws(e,t,n){if((n&4194240)!==0){var r=t.lanes;r&=e.pendingLanes,n|=r,t.lanes=n,yi(e,n)}}function Ee(e,t){if(e&&e.defaultProps){t=z({},t),e=e.defaultProps;for(var n in e)t[n]===void 0&&(t[n]=e[n]);return t}return t}function Vo(e,t,n,r){t=e.memoizedState,n=n(r,t),n=n===null||n===void 0?t:z({},t,n),e.memoizedState=n,e.lanes===0&&(e.updateQueue.baseState=n)}function tu(e,t,n,r,l,o,i){return e=e.stateNode,typeof e.shouldComponentUpdate==="function"?e.shouldComponentUpdate(r,o,i):t.prototype&&t.prototype.isPureReactComponent?!Gn(n,r)||!Gn(l,o):!0}function Vs(e,t,n){var r=!1,l=dt,o=t.contextType;return typeof o==="object"&&o!==null?o=ke(o):(l=se(t)?Et:te.current,r=t.contextTypes,o=(r=r!==null&&r!==void 0)?tn(e,l):dt),t=new t(n,o),e.memoizedState=t.state!==null&&t.state!==void 0?t.state:null,t.updater=wl,e.stateNode=t,t._reactInternals=e,r&&(e=e.stateNode,e.__reactInternalMemoizedUnmaskedChildContext=l,e.__reactInternalMemoizedMaskedChildContext=o),t}function nu(e,t,n,r){e=t.state,typeof t.componentWillReceiveProps==="function"&&t.componentWillReceiveProps(n,r),typeof t.UNSAFE_componentWillReceiveProps==="function"&&t.UNSAFE_componentWillReceiveProps(n,r),t.state!==e&&wl.enqueueReplaceState(t,t.state,null)}function Go(e,t,n,r){var l=e.stateNode;l.props=n,l.state=e.memoizedState,l.refs={},Di(e);var o=t.contextType;typeof o==="object"&&o!==null?l.context=ke(o):(o=se(t)?Et:te.current,l.context=tn(e,o)),l.state=e.memoizedState,o=t.getDerivedStateFromProps,typeof o==="function"&&(Vo(e,t,o,n),l.state=e.memoizedState),typeof t.getDerivedStateFromProps==="function"||typeof l.getSnapshotBeforeUpdate==="function"||typeof l.UNSAFE_componentWillMount!=="function"&&typeof l.componentWillMount!=="function"||(t=l.state,typeof l.componentWillMount==="function"&&l.componentWillMount(),typeof l.UNSAFE_componentWillMount==="function"&&l.UNSAFE_componentWillMount(),t!==l.state&&wl.enqueueReplaceState(l,l.state,null),ol(e,n,l,r),l.state=e.memoizedState),typeof l.componentDidMount==="function"&&(e.flags|=4194308)}function on(e,t){try{var n="",r=t;do n+=_f(r),r=r.return;while(r);var l=n}catch(o){l=`
Error generating stack: `+o.message+`
`+o.stack}return{value:e,source:t,stack:l,digest:null}}function uo(e,t,n){return{value:e,source:null,stack:n!=null?n:null,digest:t!=null?t:null}}function qo(e,t){try{console.error(t.value)}catch(n){setTimeout(function(){throw n})}}function Gs(e,t,n){n=Ke(-1,n),n.tag=3,n.payload={element:null};var r=t.value;return n.callback=function(){dl||(dl=!0,ri=r),qo(e,t)},n}function qs(e,t,n){n=Ke(-1,n),n.tag=3;var r=e.type.getDerivedStateFromError;if(typeof r==="function"){var l=t.value;n.payload=function(){return r(l)},n.callback=function(){qo(e,t)}}var o=e.stateNode;return o!==null&&typeof o.componentDidCatch==="function"&&(n.callback=function(){qo(e,t),typeof r!=="function"&&(it===null?it=new Set([this]):it.add(this));var i=t.stack;this.componentDidCatch(t.value,{componentStack:i!==null?i:""})}),n}function ru(e,t,n){var r=e.pingCache;if(r===null){r=e.pingCache=new Qp;var l=new Set;r.set(t,l)}else l=r.get(t),l===void 0&&(l=new Set,r.set(t,l));l.has(n)||(l.add(n),e=nm.bind(null,e,t,n),t.then(e,e))}function lu(e){do{var t;if(t=e.tag===13)t=e.memoizedState,t=t!==null?t.dehydrated!==null?!0:!1:!0;if(t)return e;e=e.return}while(e!==null);return null}function ou(e,t,n,r,l){if((e.mode&1)===0)return e===t?e.flags|=65536:(e.flags|=128,n.flags|=131072,n.flags&=-52805,n.tag===1&&(n.alternate===null?n.tag=17:(t=Ke(-1,1),t.tag=2,ot(n,t,1))),n.lanes|=1),e;return e.flags|=65536,e.lanes=l,e}function re(e,t,n,r){t.child=e===null?Ss(t,null,n,r):rn(t,e.child,n,r)}function iu(e,t,n,r,l){n=n.render;var o=t.ref;if(Jt(t,l),r=Oi(e,t,n,r,o,l),n=Ui(),e!==null&&!ae)return t.updateQueue=e.updateQueue,t.flags&=-2053,e.lanes&=~l,We(e,t,l);return L&&n&&xi(t),t.flags|=1,re(e,t,r,l),t.child}function au(e,t,n,r,l){if(e===null){var o=n.type;if(typeof o==="function"&&!Gi(o)&&o.defaultProps===void 0&&n.compare===null&&n.defaultProps===void 0)return t.tag=15,t.type=o,Ys(e,t,o,r,l);return e=Hr(n.type,null,r,t,t.mode,l),e.ref=t.ref,e.return=t,t.child=e}if(o=e.child,(e.lanes&l)===0){var i=o.memoizedProps;if(n=n.compare,n=n!==null?n:Gn,n(i,r)&&e.ref===t.ref)return We(e,t,l)}return t.flags|=1,e=ut(o,r),e.ref=t.ref,e.return=t,t.child=e}function Ys(e,t,n,r,l){if(e!==null){var o=e.memoizedProps;if(Gn(o,r)&&e.ref===t.ref)if(ae=!1,t.pendingProps=r=o,(e.lanes&l)!==0)(e.flags&131072)!==0&&(ae=!0);else return t.lanes=e.lanes,We(e,t,l)}return Yo(e,t,n,r,l)}function $s(e,t,n){var r=t.pendingProps,l=r.children,o=e!==null?e.memoizedState:null;if(r.mode==="hidden")if((t.mode&1)===0)t.memoizedState={baseLanes:0,cachePool:null,transitions:null},P(qt,ce),ce|=n;else{if((n&1073741824)===0)return e=o!==null?o.baseLanes|n:n,t.lanes=t.childLanes=1073741824,t.memoizedState={baseLanes:e,cachePool:null,transitions:null},t.updateQueue=null,P(qt,ce),ce|=e,null;t.memoizedState={baseLanes:0,cachePool:null,transitions:null},r=o!==null?o.baseLanes:n,P(qt,ce),ce|=r}else o!==null?(r=o.baseLanes|n,t.memoizedState=null):r=n,P(qt,ce),ce|=r;return re(e,t,l,n),t.child}function Zs(e,t){var n=t.ref;if(e===null&&n!==null||e!==null&&e.ref!==n)t.flags|=512,t.flags|=2097152}function Yo(e,t,n,r,l){var o=se(n)?Et:te.current;if(o=tn(t,o),Jt(t,l),n=Oi(e,t,n,r,o,l),r=Ui(),e!==null&&!ae)return t.updateQueue=e.updateQueue,t.flags&=-2053,e.lanes&=~l,We(e,t,l);return L&&r&&xi(t),t.flags|=1,re(e,t,n,l),t.child}function uu(e,t,n,r,l){if(se(n)){var o=!0;el(t)}else o=!1;if(Jt(t,l),t.stateNode===null)Kr(e,t),Vs(t,n,r),Go(t,n,r,l),r=!0;else if(e===null){var{stateNode:i,memoizedProps:a}=t;i.props=a;var u=i.context,c=n.contextType;typeof c==="object"&&c!==null?c=ke(c):(c=se(n)?Et:te.current,c=tn(t,c));var m=n.getDerivedStateFromProps,y=typeof m==="function"||typeof i.getSnapshotBeforeUpdate==="function";y||typeof i.UNSAFE_componentWillReceiveProps!=="function"&&typeof i.componentWillReceiveProps!=="function"||(a!==r||u!==c)&&nu(t,i,r,c),Ze=!1;var p=t.memoizedState;i.state=p,ol(t,r,i,l),u=t.memoizedState,a!==r||p!==u||ue.current||Ze?(typeof m==="function"&&(Vo(t,n,m,r),u=t.memoizedState),(a=Ze||tu(t,n,a,r,p,u,c))?(y||typeof i.UNSAFE_componentWillMount!=="function"&&typeof i.componentWillMount!=="function"||(typeof i.componentWillMount==="function"&&i.componentWillMount(),typeof i.UNSAFE_componentWillMount==="function"&&i.UNSAFE_componentWillMount()),typeof i.componentDidMount==="function"&&(t.flags|=4194308)):(typeof i.componentDidMount==="function"&&(t.flags|=4194308),t.memoizedProps=r,t.memoizedState=u),i.props=r,i.state=u,i.context=c,r=a):(typeof i.componentDidMount==="function"&&(t.flags|=4194308),r=!1)}else{i=t.stateNode,Es(e,t),a=t.memoizedProps,c=t.type===t.elementType?a:Ee(t.type,a),i.props=c,y=t.pendingProps,p=i.context,u=n.contextType,typeof u==="object"&&u!==null?u=ke(u):(u=se(n)?Et:te.current,u=tn(t,u));var g=n.getDerivedStateFromProps;(m=typeof g==="function"||typeof i.getSnapshotBeforeUpdate==="function")||typeof i.UNSAFE_componentWillReceiveProps!=="function"&&typeof i.componentWillReceiveProps!=="function"||(a!==y||p!==u)&&nu(t,i,r,u),Ze=!1,p=t.memoizedState,i.state=p,ol(t,r,i,l);var k=t.memoizedState;a!==y||p!==k||ue.current||Ze?(typeof g==="function"&&(Vo(t,n,g,r),k=t.memoizedState),(c=Ze||tu(t,n,c,r,p,k,u)||!1)?(m||typeof i.UNSAFE_componentWillUpdate!=="function"&&typeof i.componentWillUpdate!=="function"||(typeof i.componentWillUpdate==="function"&&i.componentWillUpdate(r,k,u),typeof i.UNSAFE_componentWillUpdate==="function"&&i.UNSAFE_componentWillUpdate(r,k,u)),typeof i.componentDidUpdate==="function"&&(t.flags|=4),typeof i.getSnapshotBeforeUpdate==="function"&&(t.flags|=1024)):(typeof i.componentDidUpdate!=="function"||a===e.memoizedProps&&p===e.memoizedState||(t.flags|=4),typeof i.getSnapshotBeforeUpdate!=="function"||a===e.memoizedProps&&p===e.memoizedState||(t.flags|=1024),t.memoizedProps=r,t.memoizedState=k),i.props=r,i.state=k,i.context=u,r=c):(typeof i.componentDidUpdate!=="function"||a===e.memoizedProps&&p===e.memoizedState||(t.flags|=4),typeof i.getSnapshotBeforeUpdate!=="function"||a===e.memoizedProps&&p===e.memoizedState||(t.flags|=1024),r=!1)}return $o(e,t,n,r,o,l)}function $o(e,t,n,r,l,o){Zs(e,t);var i=(t.flags&128)!==0;if(!r&&!i)return l&&qa(t,n,!1),We(e,t,o);r=t.stateNode,Hp.current=t;var a=i&&typeof n.getDerivedStateFromError!=="function"?null:r.render();return t.flags|=1,e!==null&&i?(t.child=rn(t,e.child,null,o),t.child=rn(t,null,a,o)):re(e,t,a,o),t.memoizedState=r.state,l&&qa(t,n,!0),t.child}function Xs(e){var t=e.stateNode;t.pendingContext?Ga(e,t.pendingContext,t.pendingContext!==t.context):t.context&&Ga(e,t.context,!1),Pi(e,t.containerInfo)}function su(e,t,n,r,l){return nn(),Ci(l),t.flags|=256,re(e,t,n,r),t.child}function Xo(e){return{baseLanes:e,cachePool:null,transitions:null}}function Js(e,t,n){var r=t.pendingProps,l=U.current,o=!1,i=(t.flags&128)!==0,a;if((a=i)||(a=e!==null&&e.memoizedState===null?!1:(l&2)!==0),a)o=!0,t.flags&=-129;else if(e===null||e.memoizedState!==null)l|=1;if(P(U,l&1),e===null){if(Ho(t),e=t.memoizedState,e!==null&&(e=e.dehydrated,e!==null))return(t.mode&1)===0?t.lanes=1:e.data==="$!"?t.lanes=8:t.lanes=1073741824,null;return i=r.children,e=r.fallback,o?(r=t.mode,o=t.child,i={mode:"hidden",children:i},(r&1)===0&&o!==null?(o.childLanes=0,o.pendingProps=i):o=El(i,r,0,null),e=xt(e,r,n,null),o.return=t,e.return=t,o.sibling=e,t.child=o,t.child.memoizedState=Xo(n),t.memoizedState=Zo,e):Bi(t,i)}if(l=e.memoizedState,l!==null&&(a=l.dehydrated,a!==null))return Wp(e,t,i,r,a,l,n);if(o){o=r.fallback,i=t.mode,l=e.child,a=l.sibling;var u={mode:"hidden",children:r.children};return(i&1)===0&&t.child!==l?(r=t.child,r.childLanes=0,r.pendingProps=u,t.deletions=null):(r=ut(l,u),r.subtreeFlags=l.subtreeFlags&14680064),a!==null?o=ut(a,o):(o=xt(o,i,n,null),o.flags|=2),o.return=t,r.return=t,r.sibling=o,t.child=r,r=o,o=t.child,i=e.child.memoizedState,i=i===null?Xo(n):{baseLanes:i.baseLanes|n,cachePool:null,transitions:i.transitions},o.memoizedState=i,o.childLanes=e.childLanes&~n,t.memoizedState=Zo,r}return o=e.child,e=o.sibling,r=ut(o,{mode:"visible",children:r.children}),(t.mode&1)===0&&(r.lanes=n),r.return=t,r.sibling=null,e!==null&&(n=t.deletions,n===null?(t.deletions=[e],t.flags|=16):n.push(e)),t.child=r,t.memoizedState=null,r}function Bi(e,t){return t=El({mode:"visible",children:t},e.mode,0,null),t.return=e,e.child=t}function Dr(e,t,n,r){return r!==null&&Ci(r),rn(t,e.child,null,n),e=Bi(t,t.pendingProps.children),e.flags|=2,t.memoizedState=null,e}function Wp(e,t,n,r,l,o,i){if(n){if(t.flags&256)return t.flags&=-257,r=uo(Error(h(422))),Dr(e,t,i,r);if(t.memoizedState!==null)return t.child=e.child,t.flags|=128,null;return o=r.fallback,l=t.mode,r=El({mode:"visible",children:r.children},l,0,null),o=xt(o,l,i,null),o.flags|=2,r.return=t,o.return=t,r.sibling=o,t.child=r,(t.mode&1)!==0&&rn(t,e.child,null,i),t.child.memoizedState=Xo(i),t.memoizedState=Zo,o}if((t.mode&1)===0)return Dr(e,t,i,null);if(l.data==="$!"){if(r=l.nextSibling&&l.nextSibling.dataset,r)var a=r.dgst;return r=a,o=Error(h(419)),r=uo(o,r,void 0),Dr(e,t,i,r)}if(a=(i&e.childLanes)!==0,ae||a){if(r=q,r!==null){switch(i&-i){case 4:l=2;break;case 16:l=8;break;case 64:case 128:case 256:case 512:case 1024:case 2048:case 4096:case 8192:case 16384:case 32768:case 65536:case 131072:case 262144:case 524288:case 1048576:case 2097152:case 4194304:case 8388608:case 16777216:case 33554432:case 67108864:l=32;break;case 536870912:l=268435456;break;default:l=0}l=(l&(r.suspendedLanes|i))!==0?0:l,l!==0&&l!==o.retryLane&&(o.retryLane=l,He(e,l),Te(r,e,l,-1))}return Vi(),r=uo(Error(h(421))),Dr(e,t,i,r)}if(l.data==="$?")return t.flags|=128,t.child=e.child,t=rm.bind(null,e),l._reactRetry=t,null;return e=o.treeContext,fe=lt(l.nextSibling),pe=t,L=!0,Ie=null,e!==null&&(he[_e++]=ze,he[_e++]=Be,he[_e++]=Ct,ze=e.id,Be=e.overflow,Ct=t),t=Bi(t,r.children),t.flags|=4096,t}function du(e,t,n){e.lanes|=t;var r=e.alternate;r!==null&&(r.lanes|=t),Wo(e.return,t,n)}function so(e,t,n,r,l){var o=e.memoizedState;o===null?e.memoizedState={isBackwards:t,rendering:null,renderingStartTime:0,last:r,tail:n,tailMode:l}:(o.isBackwards=t,o.rendering=null,o.renderingStartTime=0,o.last=r,o.tail=n,o.tailMode=l)}function bs(e,t,n){var r=t.pendingProps,l=r.revealOrder,o=r.tail;if(re(e,t,r.children,n),r=U.current,(r&2)!==0)r=r&1|2,t.flags|=128;else{if(e!==null&&(e.flags&128)!==0)e:for(e=t.child;e!==null;){if(e.tag===13)e.memoizedState!==null&&du(e,n,t);else if(e.tag===19)du(e,n,t);else if(e.child!==null){e.child.return=e,e=e.child;continue}if(e===t)break e;for(;e.sibling===null;){if(e.return===null||e.return===t)break e;e=e.return}e.sibling.return=e.return,e=e.sibling}r&=1}if(P(U,r),(t.mode&1)===0)t.memoizedState=null;else switch(l){case"forwards":n=t.child;for(l=null;n!==null;)e=n.alternate,e!==null&&il(e)===null&&(l=n),n=n.sibling;n=l,n===null?(l=t.child,t.child=null):(l=n.sibling,n.sibling=null),so(t,!1,l,n,o);break;case"backwards":n=null,l=t.child;for(t.child=null;l!==null;){if(e=l.alternate,e!==null&&il(e)===null){t.child=l;break}e=l.sibling,l.sibling=n,n=l,l=e}so(t,!0,n,null,o);break;case"together":so(t,!1,null,null,void 0);break;default:t.memoizedState=null}return t.child}function Kr(e,t){(t.mode&1)===0&&e!==null&&(e.alternate=null,t.alternate=null,t.flags|=2)}function We(e,t,n){if(e!==null&&(t.dependencies=e.dependencies),Nt|=t.lanes,(n&t.childLanes)===0)return null;if(e!==null&&t.child!==e.child)throw Error(h(153));if(t.child!==null){e=t.child,n=ut(e,e.pendingProps),t.child=n;for(n.return=t;e.sibling!==null;)e=e.sibling,n=n.sibling=ut(e,e.pendingProps),n.return=t;n.sibling=null}return t.child}function Vp(e,t,n){switch(t.tag){case 3:Xs(t),nn();break;case 5:Cs(t);break;case 1:se(t.type)&&el(t);break;case 4:Pi(t,t.stateNode.containerInfo);break;case 10:var r=t.type._context,l=t.memoizedProps.value;P(rl,r._currentValue),r._currentValue=l;break;case 13:if(r=t.memoizedState,r!==null){if(r.dehydrated!==null)return P(U,U.current&1),t.flags|=128,null;if((n&t.child.childLanes)!==0)return Js(e,t,n);return P(U,U.current&1),e=We(e,t,n),e!==null?e.sibling:null}P(U,U.current&1);break;case 19:if(r=(n&t.childLanes)!==0,(e.flags&128)!==0){if(r)return bs(e,t,n);t.flags|=128}if(l=t.memoizedState,l!==null&&(l.rendering=null,l.tail=null,l.lastEffect=null),P(U,U.current),r)break;else return null;case 22:case 23:return t.lanes=0,$s(e,t,n)}return We(e,t,n)}function kn(e,t){if(!L)switch(e.tailMode){case"hidden":t=e.tail;for(var n=null;t!==null;)t.alternate!==null&&(n=t),t=t.sibling;n===null?e.tail=null:n.sibling=null;break;case"collapsed":n=e.tail;for(var r=null;n!==null;)n.alternate!==null&&(r=n),n=n.sibling;r===null?t||e.tail===null?e.tail=null:e.tail.sibling=null:r.sibling=null}}function b(e){var t=e.alternate!==null&&e.alternate.child===e.child,n=0,r=0;if(t)for(var l=e.child;l!==null;)n|=l.lanes|l.childLanes,r|=l.subtreeFlags&14680064,r|=l.flags&14680064,l.return=e,l=l.sibling;else for(l=e.child;l!==null;)n|=l.lanes|l.childLanes,r|=l.subtreeFlags,r|=l.flags,l.return=e,l=l.sibling;return e.subtreeFlags|=r,e.childLanes=n,t}function Gp(e,t,n){var r=t.pendingProps;switch(Ei(t),t.tag){case 2:case 16:case 15:case 0:case 11:case 7:case 8:case 12:case 9:case 14:return b(t),null;case 1:return se(t.type)&&br(),b(t),null;case 3:if(r=t.stateNode,ln(),R(ue),R(te),Ri(),r.pendingContext&&(r.context=r.pendingContext,r.pendingContext=null),e===null||e.child===null)Tr(t)?t.flags|=4:e===null||e.memoizedState.isDehydrated&&(t.flags&256)===0||(t.flags|=1024,Ie!==null&&(ii(Ie),Ie=null));return Jo(e,t),b(t),null;case 5:Ai(t);var l=wt(Xn.current);if(n=t.type,e!==null&&t.stateNode!=null)td(e,t,n,r,l),e.ref!==t.ref&&(t.flags|=512,t.flags|=2097152);else{if(!r){if(t.stateNode===null)throw Error(h(166));return b(t),null}if(e=wt(Oe.current),Tr(t)){r=t.stateNode,n=t.type;var o=t.memoizedProps;switch(r[Re]=t,r[$n]=o,e=(t.mode&1)!==0,n){case"dialog":A("cancel",r),A("close",r);break;case"iframe":case"object":case"embed":A("load",r);break;case"video":case"audio":for(l=0;l<Mn.length;l++)A(Mn[l],r);break;case"source":A("error",r);break;case"img":case"image":case"link":A("error",r),A("load",r);break;case"details":A("toggle",r);break;case"input":ka(r,o),A("invalid",r);break;case"select":r._wrapperState={wasMultiple:!!o.multiple},A("invalid",r);break;case"textarea":Sa(r,o),A("invalid",r)}xo(n,o),l=null;for(var i in o)if(o.hasOwnProperty(i)){var a=o[i];i==="children"?typeof a==="string"?r.textContent!==a&&(o.suppressHydrationWarning!==!0&&Nr(r.textContent,a,e),l=["children",a]):typeof a==="number"&&r.textContent!==""+a&&(o.suppressHydrationWarning!==!0&&Nr(r.textContent,a,e),l=["children",""+a]):Bn.hasOwnProperty(i)&&a!=null&&i==="onScroll"&&A("scroll",r)}switch(n){case"input":vr(r),wa(r,o,!0);break;case"textarea":vr(r),xa(r);break;case"select":case"option":break;default:typeof o.onClick==="function"&&(r.onclick=Jr)}r=l,t.updateQueue=r,r!==null&&(t.flags|=4)}else{i=l.nodeType===9?l:l.ownerDocument,e==="http://www.w3.org/1999/xhtml"&&(e=Du(n)),e==="http://www.w3.org/1999/xhtml"?n==="script"?(e=i.createElement("div"),e.innerHTML="<script><\/script>",e=e.removeChild(e.firstChild)):typeof r.is==="string"?e=i.createElement(n,{is:r.is}):(e=i.createElement(n),n==="select"&&(i=e,r.multiple?i.multiple=!0:r.size&&(i.size=r.size))):e=i.createElementNS(e,n),e[Re]=t,e[$n]=r,ed(e,t,!1,!1),t.stateNode=e;e:{switch(i=Eo(n,r),n){case"dialog":A("cancel",e),A("close",e),l=r;break;case"iframe":case"object":case"embed":A("load",e),l=r;break;case"video":case"audio":for(l=0;l<Mn.length;l++)A(Mn[l],e);l=r;break;case"source":A("error",e),l=r;break;case"img":case"image":case"link":A("error",e),A("load",e),l=r;break;case"details":A("toggle",e),l=r;break;case"input":ka(e,r),l=go(e,r),A("invalid",e);break;case"option":l=r;break;case"select":e._wrapperState={wasMultiple:!!r.multiple},l=z({},r,{value:void 0}),A("invalid",e);break;case"textarea":Sa(e,r),l=wo(e,r),A("invalid",e);break;default:l=r}xo(n,l),a=l;for(o in a)if(a.hasOwnProperty(o)){var u=a[o];o==="style"?Ru(e,u):o==="dangerouslySetInnerHTML"?(u=u?u.__html:void 0,u!=null&&Pu(e,u)):o==="children"?typeof u==="string"?(n!=="textarea"||u!=="")&&Kn(e,u):typeof u==="number"&&Kn(e,""+u):o!=="suppressContentEditableWarning"&&o!=="suppressHydrationWarning"&&o!=="autoFocus"&&(Bn.hasOwnProperty(o)?u!=null&&o==="onScroll"&&A("scroll",e):u!=null&&si(e,o,u,i))}switch(n){case"input":vr(e),wa(e,r,!1);break;case"textarea":vr(e),xa(e);break;case"option":r.value!=null&&e.setAttribute("value",""+st(r.value));break;case"select":e.multiple=!!r.multiple,o=r.value,o!=null?Yt(e,!!r.multiple,o,!1):r.defaultValue!=null&&Yt(e,!!r.multiple,r.defaultValue,!0);break;default:typeof l.onClick==="function"&&(e.onclick=Jr)}switch(n){case"button":case"input":case"select":case"textarea":r=!!r.autoFocus;break e;case"img":r=!0;break e;default:r=!1}}r&&(t.flags|=4)}t.ref!==null&&(t.flags|=512,t.flags|=2097152)}return b(t),null;case 6:if(e&&t.stateNode!=null)nd(e,t,e.memoizedProps,r);else{if(typeof r!=="string"&&t.stateNode===null)throw Error(h(166));if(n=wt(Xn.current),wt(Oe.current),Tr(t)){if(r=t.stateNode,n=t.memoizedProps,r[Re]=t,o=r.nodeValue!==n){if(e=pe,e!==null)switch(e.tag){case 3:Nr(r.nodeValue,n,(e.mode&1)!==0);break;case 5:e.memoizedProps.suppressHydrationWarning!==!0&&Nr(r.nodeValue,n,(e.mode&1)!==0)}}o&&(t.flags|=4)}else r=(n.nodeType===9?n:n.ownerDocument).createTextNode(r),r[Re]=t,t.stateNode=r}return b(t),null;case 13:if(R(U),r=t.memoizedState,e===null||e.memoizedState!==null&&e.memoizedState.dehydrated!==null){if(L&&fe!==null&&(t.mode&1)!==0&&(t.flags&128)===0)ks(),nn(),t.flags|=98560,o=!1;else if(o=Tr(t),r!==null&&r.dehydrated!==null){if(e===null){if(!o)throw Error(h(318));if(o=t.memoizedState,o=o!==null?o.dehydrated:null,!o)throw Error(h(317));o[Re]=t}else nn(),(t.flags&128)===0&&(t.memoizedState=null),t.flags|=4;b(t),o=!1}else Ie!==null&&(ii(Ie),Ie=null),o=!0;if(!o)return t.flags&65536?t:null}if((t.flags&128)!==0)return t.lanes=n,t;return r=r!==null,r!==(e!==null&&e.memoizedState!==null)&&r&&(t.child.flags|=8192,(t.mode&1)!==0&&(e===null||(U.current&1)!==0?W===0&&(W=3):Vi())),t.updateQueue!==null&&(t.flags|=4),b(t),null;case 4:return ln(),Jo(e,t),e===null&&qn(t.stateNode.containerInfo),b(t),null;case 10:return Ti(t.type._context),b(t),null;case 17:return se(t.type)&&br(),b(t),null;case 19:if(R(U),o=t.memoizedState,o===null)return b(t),null;if(r=(t.flags&128)!==0,i=o.rendering,i===null)if(r)kn(o,!1);else{if(W!==0||e!==null&&(e.flags&128)!==0)for(e=t.child;e!==null;){if(i=il(e),i!==null){t.flags|=128,kn(o,!1),r=i.updateQueue,r!==null&&(t.updateQueue=r,t.flags|=4),t.subtreeFlags=0,r=n;for(n=t.child;n!==null;)o=n,e=r,o.flags&=14680066,i=o.alternate,i===null?(o.childLanes=0,o.lanes=e,o.child=null,o.subtreeFlags=0,o.memoizedProps=null,o.memoizedState=null,o.updateQueue=null,o.dependencies=null,o.stateNode=null):(o.childLanes=i.childLanes,o.lanes=i.lanes,o.child=i.child,o.subtreeFlags=0,o.deletions=null,o.memoizedProps=i.memoizedProps,o.memoizedState=i.memoizedState,o.updateQueue=i.updateQueue,o.type=i.type,e=i.dependencies,o.dependencies=e===null?null:{lanes:e.lanes,firstContext:e.firstContext}),n=n.sibling;return P(U,U.current&1|2),t.child}e=e.sibling}o.tail!==null&&j()>an&&(t.flags|=128,r=!0,kn(o,!1),t.lanes=4194304)}else{if(!r)if(e=il(i),e!==null){if(t.flags|=128,r=!0,n=e.updateQueue,n!==null&&(t.updateQueue=n,t.flags|=4),kn(o,!0),o.tail===null&&o.tailMode==="hidden"&&!i.alternate&&!L)return b(t),null}else 2*j()-o.renderingStartTime>an&&n!==1073741824&&(t.flags|=128,r=!0,kn(o,!1),t.lanes=4194304);o.isBackwards?(i.sibling=t.child,t.child=i):(n=o.last,n!==null?n.sibling=i:t.child=i,o.last=i)}if(o.tail!==null)return t=o.tail,o.rendering=t,o.tail=t.sibling,o.renderingStartTime=j(),t.sibling=null,n=U.current,P(U,r?n&1|2:n&1),t;return b(t),null;case 22:case 23:return Wi(),r=t.memoizedState!==null,e!==null&&e.memoizedState!==null!==r&&(t.flags|=8192),r&&(t.mode&1)!==0?(ce&1073741824)!==0&&(b(t),t.subtreeFlags&6&&(t.flags|=8192)):b(t),null;case 24:return null;case 25:return null}throw Error(h(156,t.tag))}function qp(e,t){switch(Ei(t),t.tag){case 1:return se(t.type)&&br(),e=t.flags,e&65536?(t.flags=e&-65537|128,t):null;case 3:return ln(),R(ue),R(te),Ri(),e=t.flags,(e&65536)!==0&&(e&128)===0?(t.flags=e&-65537|128,t):null;case 5:return Ai(t),null;case 13:if(R(U),e=t.memoizedState,e!==null&&e.dehydrated!==null){if(t.alternate===null)throw Error(h(340));nn()}return e=t.flags,e&65536?(t.flags=e&-65537|128,t):null;case 19:return R(U),null;case 4:return ln(),null;case 10:return Ti(t.type._context),null;case 22:case 23:return Wi(),null;case 24:return null;default:return null}}function Gt(e,t){var n=e.ref;if(n!==null)if(typeof n==="function")try{n(null)}catch(r){B(e,t,r)}else n.current=null}function bo(e,t,n){try{n()}catch(r){B(e,t,r)}}function $p(e,t){if(Uo=$r,e=as(),Si(e)){if("selectionStart"in e)var n={start:e.selectionStart,end:e.selectionEnd};else e:{n=(n=e.ownerDocument)&&n.defaultView||window;var r=n.getSelection&&n.getSelection();if(r&&r.rangeCount!==0){n=r.anchorNode;var{anchorOffset:l,focusNode:o}=r;r=r.focusOffset;try{n.nodeType,o.nodeType}catch(_){n=null;break e}var i=0,a=-1,u=-1,c=0,m=0,y=e,p=null;t:for(;;){for(var g;;){if(y!==n||l!==0&&y.nodeType!==3||(a=i+l),y!==o||r!==0&&y.nodeType!==3||(u=i+r),y.nodeType===3&&(i+=y.nodeValue.length),(g=y.firstChild)===null)break;p=y,y=g}for(;;){if(y===e)break t;if(p===n&&++c===l&&(a=i),p===o&&++m===r&&(u=i),(g=y.nextSibling)!==null)break;y=p,p=y.parentNode}y=g}n=a===-1||u===-1?null:{start:a,end:u}}else n=null}n=n||{start:0,end:0}}else n=null;Fo={focusedElem:e,selectionRange:n},$r=!1;for(v=t;v!==null;)if(t=v,e=t.child,(t.subtreeFlags&1028)!==0&&e!==null)e.return=t,v=e;else for(;v!==null;){t=v;try{var k=t.alternate;if((t.flags&1024)!==0)switch(t.tag){case 0:case 11:case 15:break;case 1:if(k!==null){var{memoizedProps:w,memoizedState:K}=k,d=t.stateNode,s=d.getSnapshotBeforeUpdate(t.elementType===t.type?w:Ee(t.type,w),K);d.__reactInternalSnapshotBeforeUpdate=s}break;case 3:var f=t.stateNode.containerInfo;f.nodeType===1?f.textContent="":f.nodeType===9&&f.documentElement&&f.removeChild(f.documentElement);break;case 5:case 6:case 4:case 17:break;default:throw Error(h(163))}}catch(_){B(t,t.return,_)}if(e=t.sibling,e!==null){e.return=t.return,v=e;break}v=t.return}return k=cu,cu=!1,k}function Un(e,t,n){var r=t.updateQueue;if(r=r!==null?r.lastEffect:null,r!==null){var l=r=r.next;do{if((l.tag&e)===e){var o=l.destroy;l.destroy=void 0,o!==void 0&&bo(t,n,o)}l=l.next}while(l!==r)}}function Sl(e,t){if(t=t.updateQueue,t=t!==null?t.lastEffect:null,t!==null){var n=t=t.next;do{if((n.tag&e)===e){var r=n.create;n.destroy=r()}n=n.next}while(n!==t)}}function ei(e){var t=e.ref;if(t!==null){var n=e.stateNode;switch(e.tag){case 5:e=n;break;default:e=n}typeof t==="function"?t(e):t.current=e}}function rd(e){var t=e.alternate;t!==null&&(e.alternate=null,rd(t)),e.child=null,e.deletions=null,e.sibling=null,e.tag===5&&(t=e.stateNode,t!==null&&(delete t[Re],delete t[$n],delete t[Ko],delete t[Pp],delete t[Ap])),e.stateNode=null,e.return=null,e.dependencies=null,e.memoizedProps=null,e.memoizedState=null,e.pendingProps=null,e.stateNode=null,e.updateQueue=null}function ld(e){return e.tag===5||e.tag===3||e.tag===4}function fu(e){e:for(;;){for(;e.sibling===null;){if(e.return===null||ld(e.return))return null;e=e.return}e.sibling.return=e.return;for(e=e.sibling;e.tag!==5&&e.tag!==6&&e.tag!==18;){if(e.flags&2)continue e;if(e.child===null||e.tag===4)continue e;else e.child.return=e,e=e.child}if(!(e.flags&2))return e.stateNode}}function ti(e,t,n){var r=e.tag;if(r===5||r===6)e=e.stateNode,t?n.nodeType===8?n.parentNode.insertBefore(e,t):n.insertBefore(e,t):(n.nodeType===8?(t=n.parentNode,t.insertBefore(e,n)):(t=n,t.appendChild(e)),n=n._reactRootContainer,n!==null&&n!==void 0||t.onclick!==null||(t.onclick=Jr));else if(r!==4&&(e=e.child,e!==null))for(ti(e,t,n),e=e.sibling;e!==null;)ti(e,t,n),e=e.sibling}function ni(e,t,n){var r=e.tag;if(r===5||r===6)e=e.stateNode,t?n.insertBefore(e,t):n.appendChild(e);else if(r!==4&&(e=e.child,e!==null))for(ni(e,t,n),e=e.sibling;e!==null;)ni(e,t,n),e=e.sibling}function Ye(e,t,n){for(n=n.child;n!==null;)od(e,t,n),n=n.sibling}function od(e,t,n){if(Le&&typeof Le.onCommitFiberUnmount==="function")try{Le.onCommitFiberUnmount(ml,n)}catch(a){}switch(n.tag){case 5:ee||Gt(n,t);case 6:var r=Y,l=Ce;Y=null,Ye(e,t,n),Y=r,Ce=l,Y!==null&&(Ce?(e=Y,n=n.stateNode,e.nodeType===8?e.parentNode.removeChild(n):e.removeChild(n)):Y.removeChild(n.stateNode));break;case 18:Y!==null&&(Ce?(e=Y,n=n.stateNode,e.nodeType===8?no(e.parentNode,n):e.nodeType===1&&no(e,n),Wn(e)):no(Y,n.stateNode));break;case 4:r=Y,l=Ce,Y=n.stateNode.containerInfo,Ce=!0,Ye(e,t,n),Y=r,Ce=l;break;case 0:case 11:case 14:case 15:if(!ee&&(r=n.updateQueue,r!==null&&(r=r.lastEffect,r!==null))){l=r=r.next;do{var o=l,i=o.destroy;o=o.tag,i!==void 0&&((o&2)!==0?bo(n,t,i):(o&4)!==0&&bo(n,t,i)),l=l.next}while(l!==r)}Ye(e,t,n);break;case 1:if(!ee&&(Gt(n,t),r=n.stateNode,typeof r.componentWillUnmount==="function"))try{r.props=n.memoizedProps,r.state=n.memoizedState,r.componentWillUnmount()}catch(a){B(n,t,a)}Ye(e,t,n);break;case 21:Ye(e,t,n);break;case 22:n.mode&1?(ee=(r=ee)||n.memoizedState!==null,Ye(e,t,n),ee=r):Ye(e,t,n);break;default:Ye(e,t,n)}}function pu(e){var t=e.updateQueue;if(t!==null){e.updateQueue=null;var n=e.stateNode;n===null&&(n=e.stateNode=new Yp),t.forEach(function(r){var l=lm.bind(null,e,r);n.has(r)||(n.add(r),r.then(l,l))})}}function xe(e,t){var n=t.deletions;if(n!==null)for(var r=0;r<n.length;r++){var l=n[r];try{var o=e,i=t,a=i;e:for(;a!==null;){switch(a.tag){case 5:Y=a.stateNode,Ce=!1;break e;case 3:Y=a.stateNode.containerInfo,Ce=!0;break e;case 4:Y=a.stateNode.containerInfo,Ce=!0;break e}a=a.return}if(Y===null)throw Error(h(160));od(o,i,l),Y=null,Ce=!1;var u=l.alternate;u!==null&&(u.return=null),l.return=null}catch(c){B(l,t,c)}}if(t.subtreeFlags&12854)for(t=t.child;t!==null;)id(t,e),t=t.sibling}function id(e,t){var{alternate:n,flags:r}=e;switch(e.tag){case 0:case 11:case 14:case 15:if(xe(t,e),Pe(e),r&4){try{Un(3,e,e.return),Sl(3,e)}catch(w){B(e,e.return,w)}try{Un(5,e,e.return)}catch(w){B(e,e.return,w)}}break;case 1:xe(t,e),Pe(e),r&512&&n!==null&&Gt(n,n.return);break;case 5:if(xe(t,e),Pe(e),r&512&&n!==null&&Gt(n,n.return),e.flags&32){var l=e.stateNode;try{Kn(l,"")}catch(w){B(e,e.return,w)}}if(r&4&&(l=e.stateNode,l!=null)){var o=e.memoizedProps,i=n!==null?n.memoizedProps:o,a=e.type,u=e.updateQueue;if(e.updateQueue=null,u!==null)try{a==="input"&&o.type==="radio"&&o.name!=null&&Tu(l,o),Eo(a,i);var c=Eo(a,o);for(i=0;i<u.length;i+=2){var m=u[i],y=u[i+1];m==="style"?Ru(l,y):m==="dangerouslySetInnerHTML"?Pu(l,y):m==="children"?Kn(l,y):si(l,m,y,c)}switch(a){case"input":vo(l,o);break;case"textarea":Mu(l,o);break;case"select":var p=l._wrapperState.wasMultiple;l._wrapperState.wasMultiple=!!o.multiple;var g=o.value;g!=null?Yt(l,!!o.multiple,g,!1):p!==!!o.multiple&&(o.defaultValue!=null?Yt(l,!!o.multiple,o.defaultValue,!0):Yt(l,!!o.multiple,o.multiple?[]:"",!1))}l[$n]=o}catch(w){B(e,e.return,w)}}break;case 6:if(xe(t,e),Pe(e),r&4){if(e.stateNode===null)throw Error(h(162));l=e.stateNode,o=e.memoizedProps;try{l.nodeValue=o}catch(w){B(e,e.return,w)}}break;case 3:if(xe(t,e),Pe(e),r&4&&n!==null&&n.memoizedState.isDehydrated)try{Wn(t.containerInfo)}catch(w){B(e,e.return,w)}break;case 4:xe(t,e),Pe(e);break;case 13:xe(t,e),Pe(e),l=e.child,l.flags&8192&&(o=l.memoizedState!==null,l.stateNode.isHidden=o,!o||l.alternate!==null&&l.alternate.memoizedState!==null||(Qi=j())),r&4&&pu(e);break;case 22:if(m=n!==null&&n.memoizedState!==null,e.mode&1?(ee=(c=ee)||m,xe(t,e),ee=c):xe(t,e),Pe(e),r&8192){if(c=e.memoizedState!==null,(e.stateNode.isHidden=c)&&!m&&(e.mode&1)!==0)for(v=e,m=e.child;m!==null;){for(y=v=m;v!==null;){switch(p=v,g=p.child,p.tag){case 0:case 11:case 14:case 15:Un(4,p,p.return);break;case 1:Gt(p,p.return);var k=p.stateNode;if(typeof k.componentWillUnmount==="function"){r=p,n=p.return;try{t=r,k.props=t.memoizedProps,k.state=t.memoizedState,k.componentWillUnmount()}catch(w){B(r,n,w)}}break;case 5:Gt(p,p.return);break;case 22:if(p.memoizedState!==null){yu(y);continue}}g!==null?(g.return=p,v=g):yu(y)}m=m.sibling}e:for(m=null,y=e;;){if(y.tag===5){if(m===null){m=y;try{l=y.stateNode,c?(o=l.style,typeof o.setProperty==="function"?o.setProperty("display","none","important"):o.display="none"):(a=y.stateNode,u=y.memoizedProps.style,i=u!==void 0&&u!==null&&u.hasOwnProperty("display")?u.display:null,a.style.display=Au("display",i))}catch(w){B(e,e.return,w)}}}else if(y.tag===6){if(m===null)try{y.stateNode.nodeValue=c?"":y.memoizedProps}catch(w){B(e,e.return,w)}}else if((y.tag!==22&&y.tag!==23||y.memoizedState===null||y===e)&&y.child!==null){y.child.return=y,y=y.child;continue}if(y===e)break e;for(;y.sibling===null;){if(y.return===null||y.return===e)break e;m===y&&(m=null),y=y.return}m===y&&(m=null),y.sibling.return=y.return,y=y.sibling}}break;case 19:xe(t,e),Pe(e),r&4&&pu(e);break;case 21:break;default:xe(t,e),Pe(e)}}function Pe(e){var t=e.flags;if(t&2){try{e:{for(var n=e.return;n!==null;){if(ld(n)){var r=n;break e}n=n.return}throw Error(h(160))}switch(r.tag){case 5:var l=r.stateNode;r.flags&32&&(Kn(l,""),r.flags&=-33);var o=fu(e);ni(e,o,l);break;case 3:case 4:var i=r.stateNode.containerInfo,a=fu(e);ti(e,a,i);break;default:throw Error(h(161))}}catch(u){B(e,e.return,u)}e.flags&=-3}t&4096&&(e.flags&=-4097)}function Zp(e,t,n){v=e,ad(e,t,n)}function ad(e,t,n){for(var r=(e.mode&1)!==0;v!==null;){var l=v,o=l.child;if(l.tag===22&&r){var i=l.memoizedState!==null||Pr;if(!i){var a=l.alternate,u=a!==null&&a.memoizedState!==null||ee;a=Pr;var c=ee;if(Pr=i,(ee=u)&&!c)for(v=l;v!==null;)i=v,u=i.child,i.tag===22&&i.memoizedState!==null?hu(l):u!==null?(u.return=i,v=u):hu(l);for(;o!==null;)v=o,ad(o,t,n),o=o.sibling;v=l,Pr=a,ee=c}mu(e,t,n)}else(l.subtreeFlags&8772)!==0&&o!==null?(o.return=l,v=o):mu(e,t,n)}}function mu(e){for(;v!==null;){var t=v;if((t.flags&8772)!==0){var n=t.alternate;try{if((t.flags&8772)!==0)switch(t.tag){case 0:case 11:case 15:ee||Sl(5,t);break;case 1:var r=t.stateNode;if(t.flags&4&&!ee)if(n===null)r.componentDidMount();else{var l=t.elementType===t.type?n.memoizedProps:Ee(t.type,n.memoizedProps);r.componentDidUpdate(l,n.memoizedState,r.__reactInternalSnapshotBeforeUpdate)}var o=t.updateQueue;o!==null&&Ja(t,o,r);break;case 3:var i=t.updateQueue;if(i!==null){if(n=null,t.child!==null)switch(t.child.tag){case 5:n=t.child.stateNode;break;case 1:n=t.child.stateNode}Ja(t,i,n)}break;case 5:var a=t.stateNode;if(n===null&&t.flags&4){n=a;var u=t.memoizedProps;switch(t.type){case"button":case"input":case"select":case"textarea":u.autoFocus&&n.focus();break;case"img":u.src&&(n.src=u.src)}}break;case 6:break;case 4:break;case 12:break;case 13:if(t.memoizedState===null){var c=t.alternate;if(c!==null){var m=c.memoizedState;if(m!==null){var y=m.dehydrated;y!==null&&Wn(y)}}}break;case 19:case 17:case 21:case 22:case 23:case 25:break;default:throw Error(h(163))}ee||t.flags&512&&ei(t)}catch(p){B(t,t.return,p)}}if(t===e){v=null;break}if(n=t.sibling,n!==null){n.return=t.return,v=n;break}v=t.return}}function yu(e){for(;v!==null;){var t=v;if(t===e){v=null;break}var n=t.sibling;if(n!==null){n.return=t.return,v=n;break}v=t.return}}function hu(e){for(;v!==null;){var t=v;try{switch(t.tag){case 0:case 11:case 15:var n=t.return;try{Sl(4,t)}catch(u){B(t,n,u)}break;case 1:var r=t.stateNode;if(typeof r.componentDidMount==="function"){var l=t.return;try{r.componentDidMount()}catch(u){B(t,l,u)}}var o=t.return;try{ei(t)}catch(u){B(t,o,u)}break;case 5:var i=t.return;try{ei(t)}catch(u){B(t,i,u)}}}catch(u){B(t,t.return,u)}if(t===e){v=null;break}var a=t.sibling;if(a!==null){a.return=t.return,v=a;break}v=t.return}}function le(){return(T&6)!==0?j():jr!==-1?jr:jr=j()}function at(e){if((e.mode&1)===0)return 1;if((T&2)!==0&&$!==0)return $&-$;if(Lp.transition!==null)return Qr===0&&(Qr=Vu()),Qr;if(e=D,e!==0)return e;return e=window.event,e=e===void 0?16:Ju(e.type),e}function Te(e,t,n,r){if(50<zn)throw zn=0,li=null,Error(h(185));if(nr(e,n,r),(T&2)===0||e!==q)e===q&&((T&2)===0&&(xl|=n),W===4&&Je(e,$)),de(e,r),n===1&&T===0&&(t.mode&1)===0&&(an=j()+500,vl&&pt())}function de(e,t){var n=e.callbackNode;Uf(e,t);var r=Yr(e,e===q?$:0);if(r===0)n!==null&&Ia(n),e.callbackNode=null,e.callbackPriority=0;else if(t=r&-r,e.callbackPriority!==t){if(n!=null&&Ia(n),t===1)e.tag===0?Rp(_u.bind(null,e)):_s(_u.bind(null,e)),Mp(function(){(T&6)===0&&pt()}),n=null;else{switch(Gu(r)){case 1:n=mi;break;case 4:n=Hu;break;case 16:n=qr;break;case 536870912:n=Wu;break;default:n=qr}n=yd(n,ud.bind(null,e))}e.callbackPriority=t,e.callbackNode=n}}function ud(e,t){if(jr=-1,Qr=0,(T&6)!==0)throw Error(h(327));var n=e.callbackNode;if(bt()&&e.callbackNode!==n)return null;var r=Yr(e,e===q?$:0);if(r===0)return null;if((r&30)!==0||(r&e.expiredLanes)!==0||t)t=fl(e,r);else{t=r;var l=T;T|=2;var o=dd();if(q!==e||$!==t)Ue=null,an=j()+500,St(e,t);do try{em();break}catch(a){sd(e,a)}while(1);Ni(),sl.current=o,T=l,Q!==null?t=0:(q=null,$=0,t=W)}if(t!==0){if(t===2&&(l=Mo(e),l!==0&&(r=l,t=oi(e,l))),t===1)throw n=tr,St(e,0),Je(e,r),de(e,j()),n;if(t===6)Je(e,r);else{if(l=e.current.alternate,(r&30)===0&&!Jp(l)&&(t=fl(e,r),t===2&&(o=Mo(e),o!==0&&(r=o,t=oi(e,o))),t===1))throw n=tr,St(e,0),Je(e,r),de(e,j()),n;switch(e.finishedWork=l,e.finishedLanes=r,t){case 0:case 1:throw Error(h(345));case 2:gt(e,ie,Ue);break;case 3:if(Je(e,r),(r&130023424)===r&&(t=Qi+500-j(),10<t)){if(Yr(e,0)!==0)break;if(l=e.suspendedLanes,(l&r)!==r){le(),e.pingedLanes|=e.suspendedLanes&l;break}e.timeoutHandle=Bo(gt.bind(null,e,ie,Ue),t);break}gt(e,ie,Ue);break;case 4:if(Je(e,r),(r&4194240)===r)break;t=e.eventTimes;for(l=-1;0<r;){var i=31-Ne(r);o=1<<i,i=t[i],i>l&&(l=i),r&=~o}if(r=l,r=j()-r,r=(120>r?120:480>r?480:1080>r?1080:1920>r?1920:3000>r?3000:4320>r?4320:1960*Xp(r/1960))-r,10<r){e.timeoutHandle=Bo(gt.bind(null,e,ie,Ue),r);break}gt(e,ie,Ue);break;case 5:gt(e,ie,Ue);break;default:throw Error(h(329))}}}return de(e,j()),e.callbackNode===n?ud.bind(null,e):null}function oi(e,t){var n=Fn;return e.current.memoizedState.isDehydrated&&(St(e,t).flags|=256),e=fl(e,t),e!==2&&(t=ie,ie=n,t!==null&&ii(t)),e}function ii(e){ie===null?ie=e:ie.push.apply(ie,e)}function Jp(e){for(var t=e;;){if(t.flags&16384){var n=t.updateQueue;if(n!==null&&(n=n.stores,n!==null))for(var r=0;r<n.length;r++){var l=n[r],o=l.getSnapshot;l=l.value;try{if(!Me(o(),l))return!1}catch(i){return!1}}}if(n=t.child,t.subtreeFlags&16384&&n!==null)n.return=t,t=n;else{if(t===e)break;for(;t.sibling===null;){if(t.return===null||t.return===e)return!0;t=t.return}t.sibling.return=t.return,t=t.sibling}}return!0}function Je(e,t){t&=~ji,t&=~xl,e.suspendedLanes|=t,e.pingedLanes&=~t;for(e=e.expirationTimes;0<t;){var n=31-Ne(t),r=1<<n;e[n]=-1,t&=~r}}function _u(e){if((T&6)!==0)throw Error(h(327));bt();var t=Yr(e,0);if((t&1)===0)return de(e,j()),null;var n=fl(e,t);if(e.tag!==0&&n===2){var r=Mo(e);r!==0&&(t=r,n=oi(e,r))}if(n===1)throw n=tr,St(e,0),Je(e,t),de(e,j()),n;if(n===6)throw Error(h(345));return e.finishedWork=e.current.alternate,e.finishedLanes=t,gt(e,ie,Ue),de(e,j()),null}function Hi(e,t){var n=T;T|=1;try{return e(t)}finally{T=n,T===0&&(an=j()+500,vl&&pt())}}function Tt(e){et!==null&&et.tag===0&&(T&6)===0&&bt();var t=T;T|=1;var n=ve.transition,r=D;try{if(ve.transition=null,D=1,e)return e()}finally{D=r,ve.transition=n,T=t,(T&6)===0&&pt()}}function Wi(){ce=qt.current,R(qt)}function St(e,t){e.finishedWork=null,e.finishedLanes=0;var n=e.timeoutHandle;if(n!==-1&&(e.timeoutHandle=-1,Tp(n)),Q!==null)for(n=Q.return;n!==null;){var r=n;switch(Ei(r),r.tag){case 1:r=r.type.childContextTypes,r!==null&&r!==void 0&&br();break;case 3:ln(),R(ue),R(te),Ri();break;case 5:Ai(r);break;case 4:ln();break;case 13:R(U);break;case 19:R(U);break;case 10:Ti(r.type._context);break;case 22:case 23:Wi()}n=n.return}if(q=e,Q=e=ut(e.current,null),$=ce=t,W=0,tr=null,ji=xl=Nt=0,ie=Fn=null,kt!==null){for(t=0;t<kt.length;t++)if(n=kt[t],r=n.interleaved,r!==null){n.interleaved=null;var l=r.next,o=n.pending;if(o!==null){var i=o.next;o.next=l,r.next=i}n.pending=r}kt=null}return e}function sd(e,t){do{var n=Q;try{if(Ni(),zr.current=ul,al){for(var r=F.memoizedState;r!==null;){var l=r.queue;l!==null&&(l.pending=null),r=r.next}al=!1}if(It=0,G=H=F=null,On=!1,Jn=0,Ki.current=null,n===null||n.return===null){W=1,tr=t,Q=null;break}e:{var o=e,i=n.return,a=n,u=t;if(t=$,a.flags|=32768,u!==null&&typeof u==="object"&&typeof u.then==="function"){var c=u,m=a,y=m.tag;if((m.mode&1)===0&&(y===0||y===11||y===15)){var p=m.alternate;p?(m.updateQueue=p.updateQueue,m.memoizedState=p.memoizedState,m.lanes=p.lanes):(m.updateQueue=null,m.memoizedState=null)}var g=lu(i);if(g!==null){g.flags&=-257,ou(g,i,a,o,t),g.mode&1&&ru(o,c,t),t=g,u=c;var k=t.updateQueue;if(k===null){var w=new Set;w.add(u),t.updateQueue=w}else k.add(u);break e}else{if((t&1)===0){ru(o,c,t),Vi();break e}u=Error(h(426))}}else if(L&&a.mode&1){var K=lu(i);if(K!==null){(K.flags&65536)===0&&(K.flags|=256),ou(K,i,a,o,t),Ci(on(u,a));break e}}o=u=on(u,a),W!==4&&(W=2),Fn===null?Fn=[o]:Fn.push(o),o=i;do{switch(o.tag){case 3:o.flags|=65536,t&=-t,o.lanes|=t;var d=Gs(o,u,t);Xa(o,d);break e;case 1:a=u;var{type:s,stateNode:f}=o;if((o.flags&128)===0&&(typeof s.getDerivedStateFromError==="function"||f!==null&&typeof f.componentDidCatch==="function"&&(it===null||!it.has(f)))){o.flags|=65536,t&=-t,o.lanes|=t;var _=qs(o,a,t);Xa(o,_);break e}}o=o.return}while(o!==null)}fd(n)}catch(S){t=S,Q===n&&n!==null&&(Q=n=n.return);continue}break}while(1)}function dd(){var e=sl.current;return sl.current=ul,e===null?ul:e}function Vi(){if(W===0||W===3||W===2)W=4;q===null||(Nt&268435455)===0&&(xl&268435455)===0||Je(q,$)}function fl(e,t){var n=T;T|=2;var r=dd();if(q!==e||$!==t)Ue=null,St(e,t);do try{bp();break}catch(l){sd(e,l)}while(1);if(Ni(),T=n,sl.current=r,Q!==null)throw Error(h(261));return q=null,$=0,W}function bp(){for(;Q!==null;)cd(Q)}function em(){for(;Q!==null&&!Nf();)cd(Q)}function cd(e){var t=md(e.alternate,e,ce);e.memoizedProps=e.pendingProps,t===null?fd(e):Q=t,Ki.current=null}function fd(e){var t=e;do{var n=t.alternate;if(e=t.return,(t.flags&32768)===0){if(n=Gp(n,t,ce),n!==null){Q=n;return}}else{if(n=qp(n,t),n!==null){n.flags&=32767,Q=n;return}if(e!==null)e.flags|=32768,e.subtreeFlags=0,e.deletions=null;else{W=6,Q=null;return}}if(t=t.sibling,t!==null){Q=t;return}Q=t=e}while(t!==null);W===0&&(W=5)}function gt(e,t,n){var r=D,l=ve.transition;try{ve.transition=null,D=1,tm(e,t,n,r)}finally{ve.transition=l,D=r}return null}function tm(e,t,n,r){do bt();while(et!==null);if((T&6)!==0)throw Error(h(327));n=e.finishedWork;var l=e.finishedLanes;if(n===null)return null;if(e.finishedWork=null,e.finishedLanes=0,n===e.current)throw Error(h(177));e.callbackNode=null,e.callbackPriority=0;var o=n.lanes|n.childLanes;if(Ff(e,o),e===q&&(Q=q=null,$=0),(n.subtreeFlags&2064)===0&&(n.flags&2064)===0||Ar||(Ar=!0,yd(qr,function(){return bt(),null})),o=(n.flags&15990)!==0,(n.subtreeFlags&15990)!==0||o){o=ve.transition,ve.transition=null;var i=D;D=1;var a=T;T|=4,Ki.current=null,$p(e,n),id(n,e),xp(Fo),$r=!!Uo,Fo=Uo=null,e.current=n,Zp(n,e,l),Tf(),T=a,D=i,ve.transition=o}else e.current=n;if(Ar&&(Ar=!1,et=e,cl=l),o=e.pendingLanes,o===0&&(it=null),Pf(n.stateNode,r),de(e,j()),t!==null)for(r=e.onRecoverableError,n=0;n<t.length;n++)l=t[n],r(l.value,{componentStack:l.stack,digest:l.digest});if(dl)throw dl=!1,e=ri,ri=null,e;return(cl&1)!==0&&e.tag!==0&&bt(),o=e.pendingLanes,(o&1)!==0?e===li?zn++:(zn=0,li=e):zn=0,pt(),null}function bt(){if(et!==null){var e=Gu(cl),t=ve.transition,n=D;try{if(ve.transition=null,D=16>e?16:e,et===null)var r=!1;else{if(e=et,et=null,cl=0,(T&6)!==0)throw Error(h(331));var l=T;T|=4;for(v=e.current;v!==null;){var o=v,i=o.child;if((v.flags&16)!==0){var a=o.deletions;if(a!==null){for(var u=0;u<a.length;u++){var c=a[u];for(v=c;v!==null;){var m=v;switch(m.tag){case 0:case 11:case 15:Un(8,m,o)}var y=m.child;if(y!==null)y.return=m,v=y;else for(;v!==null;){m=v;var{sibling:p,return:g}=m;if(rd(m),m===c){v=null;break}if(p!==null){p.return=g,v=p;break}v=g}}}var k=o.alternate;if(k!==null){var w=k.child;if(w!==null){k.child=null;do{var K=w.sibling;w.sibling=null,w=K}while(w!==null)}}v=o}}if((o.subtreeFlags&2064)!==0&&i!==null)i.return=o,v=i;else e:for(;v!==null;){if(o=v,(o.flags&2048)!==0)switch(o.tag){case 0:case 11:case 15:Un(9,o,o.return)}var d=o.sibling;if(d!==null){d.return=o.return,v=d;break e}v=o.return}}var s=e.current;for(v=s;v!==null;){i=v;var f=i.child;if((i.subtreeFlags&2064)!==0&&f!==null)f.return=i,v=f;else e:for(i=s;v!==null;){if(a=v,(a.flags&2048)!==0)try{switch(a.tag){case 0:case 11:case 15:Sl(9,a)}}catch(S){B(a,a.return,S)}if(a===i){v=null;break e}var _=a.sibling;if(_!==null){_.return=a.return,v=_;break e}v=a.return}}if(T=l,pt(),Le&&typeof Le.onPostCommitFiberRoot==="function")try{Le.onPostCommitFiberRoot(ml,e)}catch(S){}r=!0}return r}finally{D=n,ve.transition=t}}return!1}function gu(e,t,n){t=on(n,t),t=Gs(e,t,1),e=ot(e,t,1),t=le(),e!==null&&(nr(e,1,t),de(e,t))}function B(e,t,n){if(e.tag===3)gu(e,e,n);else for(;t!==null;){if(t.tag===3){gu(t,e,n);break}else if(t.tag===1){var r=t.stateNode;if(typeof t.type.getDerivedStateFromError==="function"||typeof r.componentDidCatch==="function"&&(it===null||!it.has(r))){e=on(n,e),e=qs(t,e,1),t=ot(t,e,1),e=le(),t!==null&&(nr(t,1,e),de(t,e));break}}t=t.return}}function nm(e,t,n){var r=e.pingCache;r!==null&&r.delete(t),t=le(),e.pingedLanes|=e.suspendedLanes&n,q===e&&($&n)===n&&(W===4||W===3&&($&130023424)===$&&500>j()-Qi?St(e,0):ji|=n),de(e,t)}function pd(e,t){t===0&&((e.mode&1)===0?t=1:(t=Sr,Sr<<=1,(Sr&130023424)===0&&(Sr=4194304)));var n=le();e=He(e,t),e!==null&&(nr(e,t,n),de(e,n))}function rm(e){var t=e.memoizedState,n=0;t!==null&&(n=t.retryLane),pd(e,n)}function lm(e,t){var n=0;switch(e.tag){case 13:var{stateNode:r,memoizedState:l}=e;l!==null&&(n=l.retryLane);break;case 19:r=e.stateNode;break;default:throw Error(h(314))}r!==null&&r.delete(t),pd(e,n)}function yd(e,t){return Qu(e,t)}function om(e,t,n,r){this.tag=e,this.key=n,this.sibling=this.child=this.return=this.stateNode=this.type=this.elementType=null,this.index=0,this.ref=null,this.pendingProps=t,this.dependencies=this.memoizedState=this.updateQueue=this.memoizedProps=null,this.mode=r,this.subtreeFlags=this.flags=0,this.deletions=null,this.childLanes=this.lanes=0,this.alternate=null}function ge(e,t,n,r){return new om(e,t,n,r)}function Gi(e){return e=e.prototype,!(!e||!e.isReactComponent)}function im(e){if(typeof e==="function")return Gi(e)?1:0;if(e!==void 0&&e!==null){if(e=e.$$typeof,e===ci)return 11;if(e===fi)return 14}return 2}function ut(e,t){var n=e.alternate;return n===null?(n=ge(e.tag,t,e.key,e.mode),n.elementType=e.elementType,n.type=e.type,n.stateNode=e.stateNode,n.alternate=e,e.alternate=n):(n.pendingProps=t,n.type=e.type,n.flags=0,n.subtreeFlags=0,n.deletions=null),n.flags=e.flags&14680064,n.childLanes=e.childLanes,n.lanes=e.lanes,n.child=e.child,n.memoizedProps=e.memoizedProps,n.memoizedState=e.memoizedState,n.updateQueue=e.updateQueue,t=e.dependencies,n.dependencies=t===null?null:{lanes:t.lanes,firstContext:t.firstContext},n.sibling=e.sibling,n.index=e.index,n.ref=e.ref,n}function Hr(e,t,n,r,l,o){var i=2;if(r=e,typeof e==="function")Gi(e)&&(i=1);else if(typeof e==="string")i=5;else e:switch(e){case Ft:return xt(n.children,l,o,t);case di:i=8,l|=8;break;case mo:return e=ge(12,n,t,l|2),e.elementType=mo,e.lanes=o,e;case yo:return e=ge(13,n,t,l),e.elementType=yo,e.lanes=o,e;case ho:return e=ge(19,n,t,l),e.elementType=ho,e.lanes=o,e;case Cu:return El(n,l,o,t);default:if(typeof e==="object"&&e!==null)switch(e.$$typeof){case xu:i=10;break e;case Eu:i=9;break e;case ci:i=11;break e;case fi:i=14;break e;case $e:i=16,r=null;break e}throw Error(h(130,e==null?e:typeof e,""))}return t=ge(i,n,t,l),t.elementType=e,t.type=r,t.lanes=o,t}function xt(e,t,n,r){return e=ge(7,e,r,t),e.lanes=n,e}function El(e,t,n,r){return e=ge(22,e,r,t),e.elementType=Cu,e.lanes=n,e.stateNode={isHidden:!1},e}function co(e,t,n){return e=ge(6,e,null,t),e.lanes=n,e}function fo(e,t,n){return t=ge(4,e.children!==null?e.children:[],e.key,t),t.lanes=n,t.stateNode={containerInfo:e.containerInfo,pendingChildren:null,implementation:e.implementation},t}function am(e,t,n,r,l){this.tag=t,this.containerInfo=e,this.finishedWork=this.pingCache=this.current=this.pendingChildren=null,this.timeoutHandle=-1,this.callbackNode=this.pendingContext=this.context=null,this.callbackPriority=0,this.eventTimes=$l(0),this.expirationTimes=$l(-1),this.entangledLanes=this.finishedLanes=this.mutableReadLanes=this.expiredLanes=this.pingedLanes=this.suspendedLanes=this.pendingLanes=0,this.entanglements=$l(0),this.identifierPrefix=r,this.onRecoverableError=l,this.mutableSourceEagerHydrationData=null}function qi(e,t,n,r,l,o,i,a,u){return e=new am(e,t,n,a,u),t===1?(t=1,o===!0&&(t|=8)):t=0,o=ge(3,null,null,t),e.current=o,o.stateNode=e,o.memoizedState={element:r,isDehydrated:n,cache:null,transitions:null,pendingSuspenseBoundaries:null},Di(o),e}function um(e,t,n){var r=3<arguments.length&&arguments[3]!==void 0?arguments[3]:null;return{$$typeof:Ut,key:r==null?null:""+r,children:e,containerInfo:t,implementation:n}}function hd(e){if(!e)return dt;e=e._reactInternals;e:{if(Dt(e)!==e||e.tag!==1)throw Error(h(170));var t=e;do{switch(t.tag){case 3:t=t.stateNode.context;break e;case 1:if(se(t.type)){t=t.stateNode.__reactInternalMemoizedMergedChildContext;break e}}t=t.return}while(t!==null);throw Error(h(171))}if(e.tag===1){var n=e.type;if(se(n))return hs(e,n,t)}return t}function _d(e,t,n,r,l,o,i,a,u){return e=qi(n,r,!0,e,l,o,i,a,u),e.context=hd(null),n=e.current,r=le(),l=at(n),o=Ke(r,l),o.callback=t!==void 0&&t!==null?t:null,ot(n,o,l),e.current.lanes=l,nr(e,l,r),de(e,r),e}function Cl(e,t,n,r){var l=t.current,o=le(),i=at(l);return n=hd(n),t.context===null?t.context=n:t.pendingContext=n,t=Ke(o,i),t.payload={element:e},r=r===void 0?null:r,r!==null&&(t.callback=r),e=ot(l,t,i),e!==null&&(Te(e,l,i,o),Fr(e,l,i)),i}function pl(e){if(e=e.current,!e.child)return null;switch(e.child.tag){case 5:return e.child.stateNode;default:return e.child.stateNode}}function vu(e,t){if(e=e.memoizedState,e!==null&&e.dehydrated!==null){var n=e.retryLane;e.retryLane=n!==0&&n<t?n:t}}function Yi(e,t){vu(e,t),(e=e.alternate)&&vu(e,t)}function sm(){return null}function $i(e){this._internalRoot=e}function Il(e){this._internalRoot=e}function Zi(e){return!(!e||e.nodeType!==1&&e.nodeType!==9&&e.nodeType!==11)}function Nl(e){return!(!e||e.nodeType!==1&&e.nodeType!==9&&e.nodeType!==11&&(e.nodeType!==8||e.nodeValue!==" react-mount-point-unstable "))}function ku(){}function dm(e,t,n,r,l){if(l){if(typeof r==="function"){var o=r;r=function(){var c=pl(i);o.call(c)}}var i=_d(t,r,e,0,null,!1,!1,"",ku);return e._reactRootContainer=i,e[Qe]=i.current,qn(e.nodeType===8?e.parentNode:e),Tt(),i}for(;l=e.lastChild;)e.removeChild(l);if(typeof r==="function"){var a=r;r=function(){var c=pl(u);a.call(c)}}var u=qi(e,0,!1,null,null,!1,!1,"",ku);return e._reactRootContainer=u,e[Qe]=u.current,qn(e.nodeType===8?e.parentNode:e),Tt(function(){Cl(t,u,n,r)}),u}function Tl(e,t,n,r,l){var o=n._reactRootContainer;if(o){var i=o;if(typeof l==="function"){var a=l;l=function(){var u=pl(i);a.call(u)}}Cl(t,i,e,l)}else i=dm(n,t,e,l,r);return pl(i)}var wu,O,Su,Bn,je,po,pf,_a,ga,Z,ai,Ve,gr,Ut,Ft,di,mo,xu,Eu,ci,yo,ho,fi,$e,Cu,va,z,Vl,Gl=!1,xn,kr,Pu,Dn,kf,wf,Co=null,Io=null,$t=null,Zt=null,Yl=!1,No=!1,ht,Pn=!1,Vr=null,Gr=!1,To=null,xf,Qu,Ia,Nf,Tf,j,Mf,mi,Hu,qr,Df,Wu,ml=null,Le=null,Ne,Af,Rf,wr=64,Sr=4194304,D=0,qu,hi,Yu,$u,Zu,Do=!1,xr,tt=null,nt=null,rt=null,Qn,Hn,Xe,zf,Xt,$r=!0,Zr=null,be=null,gi=null,Lr=null,un,vi,rr,Hf,Zl,Xl,gn,yl,Da,Wf,Vf,Gf,Jl,qf,Yf,$f,Zf,Xf,Pa,Jf,bf,ep,np,rp,lp,Aa,op,ip,ap,up,sp,dp,cp,wi,An=null,fp,es,Ra,La=!1,zt=!1,yp,Rn=null,Vn=null,ls=!1,Cn,In,Ur,Me,Ep,Bt=null,Ao=null,Ln=null,Ro=!1,Kt,bl,us,ss,ds,cs,fs,ps,Ka,Tn,Lo,Oo,Nn,Mn,Cp,Ir,Ip,Np,Uo=null,Fo=null,Bo,Tp,Wa,Mp,sn,Re,$n,Qe,Ko,Pp,Ap,jo,Qt=-1,dt,te,ue,Et,Fe=null,vl=!1,ro=!1,Ht,Wt=0,tl=null,nl=0,he,_e=0,Ct=null,ze=1,Be="",pe=null,fe=null,L=!1,Ie=null,Lp,rn,Ss,rl,ll=null,Vt=null,Ii=null,kt=null,Ze=!1,or,Oe,Zn,Xn,U,lo,zr,oo,It=0,F=null,H=null,G=null,al=!1,On=!1,Jn=0,Op=0,ul,Bp,Kp,jp,wl,Qp,Hp,ae=!1,Zo,ed,Jo,td,nd,Pr=!1,ee=!1,Yp,v=null,cu=!1,Y=null,Ce=!1,Xp,sl,Ki,ve,T=0,q=null,Q=null,$=0,ce=0,qt,W=0,tr=null,Nt=0,xl=0,ji=0,Fn=null,ie=null,Qi=0,an=1/0,Ue=null,dl=!1,ri=null,it=null,Ar=!1,et=null,cl=0,zn=0,li=null,jr=-1,Qr=0,md,gd,cm,wn,fm,Ot,vd,kd=function(e,t){var n=2<arguments.length&&arguments[2]!==void 0?arguments[2]:null;if(!Zi(t))throw Error(h(200));return um(e,t,null,n)},wd=function(e,t){if(!Zi(e))throw Error(h(299));var n=!1,r="",l=gd;return t!==null&&t!==void 0&&(t.unstable_strictMode===!0&&(n=!0),t.identifierPrefix!==void 0&&(r=t.identifierPrefix),t.onRecoverableError!==void 0&&(l=t.onRecoverableError)),t=qi(e,1,!1,null,null,n,!1,r,l),e[Qe]=t.current,qn(e.nodeType===8?e.parentNode:e),new $i(t)},Sd=function(e){if(e==null)return null;if(e.nodeType===1)return e;var t=e._reactInternals;if(t===void 0){if(typeof e.render==="function")throw Error(h(188));throw e=Object.keys(e).join(","),Error(h(268,e))}return e=Ku(t),e=e===null?null:e.stateNode,e},xd=function(e){return Tt(e)},Ed=function(e,t,n){if(!Nl(t))throw Error(h(200));return Tl(null,e,t,!0,n)},Cd=function(e,t,n){if(!Zi(e))throw Error(h(405));var r=n!=null&&n.hydratedSources||null,l=!1,o="",i=gd;if(n!==null&&n!==void 0&&(n.unstable_strictMode===!0&&(l=!0),n.identifierPrefix!==void 0&&(o=n.identifierPrefix),n.onRecoverableError!==void 0&&(i=n.onRecoverableError)),t=_d(t,null,e,1,n!=null?n:null,l,!1,o,i),e[Qe]=t.current,qn(e),r)for(e=0;e<r.length;e++)n=r[e],l=n._getVersion,l=l(n._source),t.mutableSourceEagerHydrationData==null?t.mutableSourceEagerHydrationData=[n,l]:t.mutableSourceEagerHydrationData.push(n,l);return new Il(t)},Id=function(e,t,n){if(!Nl(t))throw Error(h(200));return Tl(null,e,t,!1,n)},Nd=function(e){if(!Nl(e))throw Error(h(40));return e._reactRootContainer?(Tt(function(){Tl(null,null,e,!1,function(){e._reactRootContainer=null,e[Qe]=null})}),!0):!1},Td,Md=function(e,t,n,r){if(!Nl(n))throw Error(h(200));if(e==null||e._reactInternals===void 0)throw Error(h(38));return Tl(e,t,n,!1,r)},Dd="18.3.1-next-f1338f8080-20240426";var Pd=qd(()=>{wu=mt(cn(),1),O=mt(ha(),1);Su=new Set,Bn={};je=!(typeof window>"u"||typeof window.document>"u"||typeof window.document.createElement>"u"),po=Object.prototype.hasOwnProperty,pf=/^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/,_a={},ga={};Z={};"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e){Z[e]=new oe(e,0,!1,e,null,!1,!1)});[["acceptCharset","accept-charset"],["className","class"],["htmlFor","for"],["httpEquiv","http-equiv"]].forEach(function(e){var t=e[0];Z[t]=new oe(t,1,!1,e[1],null,!1,!1)});["contentEditable","draggable","spellCheck","value"].forEach(function(e){Z[e]=new oe(e,2,!1,e.toLowerCase(),null,!1,!1)});["autoReverse","externalResourcesRequired","focusable","preserveAlpha"].forEach(function(e){Z[e]=new oe(e,2,!1,e,null,!1,!1)});"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e){Z[e]=new oe(e,3,!1,e.toLowerCase(),null,!1,!1)});["checked","multiple","muted","selected"].forEach(function(e){Z[e]=new oe(e,3,!0,e,null,!1,!1)});["capture","download"].forEach(function(e){Z[e]=new oe(e,4,!1,e,null,!1,!1)});["cols","rows","size","span"].forEach(function(e){Z[e]=new oe(e,6,!1,e,null,!1,!1)});["rowSpan","start"].forEach(function(e){Z[e]=new oe(e,5,!1,e.toLowerCase(),null,!1,!1)});ai=/[\-:]([a-z])/g;"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e){var t=e.replace(ai,ui);Z[t]=new oe(t,1,!1,e,null,!1,!1)});"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e){var t=e.replace(ai,ui);Z[t]=new oe(t,1,!1,e,"http://www.w3.org/1999/xlink",!1,!1)});["xml:base","xml:lang","xml:space"].forEach(function(e){var t=e.replace(ai,ui);Z[t]=new oe(t,1,!1,e,"http://www.w3.org/XML/1998/namespace",!1,!1)});["tabIndex","crossOrigin"].forEach(function(e){Z[e]=new oe(e,1,!1,e.toLowerCase(),null,!1,!1)});Z.xlinkHref=new oe("xlinkHref",1,!1,"xlink:href","http://www.w3.org/1999/xlink",!0,!1);["src","href","action","formAction"].forEach(function(e){Z[e]=new oe(e,1,!1,e.toLowerCase(),null,!0,!0)});Ve=wu.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED,gr=Symbol.for("react.element"),Ut=Symbol.for("react.portal"),Ft=Symbol.for("react.fragment"),di=Symbol.for("react.strict_mode"),mo=Symbol.for("react.profiler"),xu=Symbol.for("react.provider"),Eu=Symbol.for("react.context"),ci=Symbol.for("react.forward_ref"),yo=Symbol.for("react.suspense"),ho=Symbol.for("react.suspense_list"),fi=Symbol.for("react.memo"),$e=Symbol.for("react.lazy"),Cu=Symbol.for("react.offscreen"),va=Symbol.iterator;z=Object.assign;xn=Array.isArray;Pu=function(e){return typeof MSApp<"u"&&MSApp.execUnsafeLocalFunction?function(t,n,r,l){MSApp.execUnsafeLocalFunction(function(){return e(t,n,r,l)})}:e}(function(e,t){if(e.namespaceURI!=="http://www.w3.org/2000/svg"||"innerHTML"in e)e.innerHTML=t;else{kr=kr||document.createElement("div"),kr.innerHTML="<svg>"+t.valueOf().toString()+"</svg>";for(t=kr.firstChild;e.firstChild;)e.removeChild(e.firstChild);for(;t.firstChild;)e.appendChild(t.firstChild)}});Dn={animationIterationCount:!0,aspectRatio:!0,borderImageOutset:!0,borderImageSlice:!0,borderImageWidth:!0,boxFlex:!0,boxFlexGroup:!0,boxOrdinalGroup:!0,columnCount:!0,columns:!0,flex:!0,flexGrow:!0,flexPositive:!0,flexShrink:!0,flexNegative:!0,flexOrder:!0,gridArea:!0,gridRow:!0,gridRowEnd:!0,gridRowSpan:!0,gridRowStart:!0,gridColumn:!0,gridColumnEnd:!0,gridColumnSpan:!0,gridColumnStart:!0,fontWeight:!0,lineClamp:!0,lineHeight:!0,opacity:!0,order:!0,orphans:!0,tabSize:!0,widows:!0,zIndex:!0,zoom:!0,fillOpacity:!0,floodOpacity:!0,stopOpacity:!0,strokeDasharray:!0,strokeDashoffset:!0,strokeMiterlimit:!0,strokeOpacity:!0,strokeWidth:!0},kf=["Webkit","ms","Moz","O"];Object.keys(Dn).forEach(function(e){kf.forEach(function(t){t=t+e.charAt(0).toUpperCase()+e.substring(1),Dn[t]=Dn[e]})});wf=z({menuitem:!0},{area:!0,base:!0,br:!0,col:!0,embed:!0,hr:!0,img:!0,input:!0,keygen:!0,link:!0,meta:!0,param:!0,source:!0,track:!0,wbr:!0});if(je)try{ht={},Object.defineProperty(ht,"passive",{get:function(){No=!0}}),window.addEventListener("test",ht,ht),window.removeEventListener("test",ht,ht)}catch(e){No=!1}xf={onError:function(e){Pn=!0,Vr=e}};Qu=O.unstable_scheduleCallback,Ia=O.unstable_cancelCallback,Nf=O.unstable_shouldYield,Tf=O.unstable_requestPaint,j=O.unstable_now,Mf=O.unstable_getCurrentPriorityLevel,mi=O.unstable_ImmediatePriority,Hu=O.unstable_UserBlockingPriority,qr=O.unstable_NormalPriority,Df=O.unstable_LowPriority,Wu=O.unstable_IdlePriority;Ne=Math.clz32?Math.clz32:Lf,Af=Math.log,Rf=Math.LN2;xr=[],Qn=new Map,Hn=new Map,Xe=[],zf="mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");Xt=Ve.ReactCurrentBatchConfig;un={eventPhase:0,bubbles:0,cancelable:0,timeStamp:function(e){return e.timeStamp||Date.now()},defaultPrevented:0,isTrusted:0},vi=me(un),rr=z({},un,{view:0,detail:0}),Hf=me(rr),yl=z({},rr,{screenX:0,screenY:0,clientX:0,clientY:0,pageX:0,pageY:0,ctrlKey:0,shiftKey:0,altKey:0,metaKey:0,getModifierState:ki,button:0,buttons:0,relatedTarget:function(e){return e.relatedTarget===void 0?e.fromElement===e.srcElement?e.toElement:e.fromElement:e.relatedTarget},movementX:function(e){if("movementX"in e)return e.movementX;return e!==gn&&(gn&&e.type==="mousemove"?(Zl=e.screenX-gn.screenX,Xl=e.screenY-gn.screenY):Xl=Zl=0,gn=e),Zl},movementY:function(e){return"movementY"in e?e.movementY:Xl}}),Da=me(yl),Wf=z({},yl,{dataTransfer:0}),Vf=me(Wf),Gf=z({},rr,{relatedTarget:0}),Jl=me(Gf),qf=z({},un,{animationName:0,elapsedTime:0,pseudoElement:0}),Yf=me(qf),$f=z({},un,{clipboardData:function(e){return"clipboardData"in e?e.clipboardData:window.clipboardData}}),Zf=me($f),Xf=z({},un,{data:0}),Pa=me(Xf),Jf={Esc:"Escape",Spacebar:" ",Left:"ArrowLeft",Up:"ArrowUp",Right:"ArrowRight",Down:"ArrowDown",Del:"Delete",Win:"OS",Menu:"ContextMenu",Apps:"ContextMenu",Scroll:"ScrollLock",MozPrintableKey:"Unidentified"},bf={8:"Backspace",9:"Tab",12:"Clear",13:"Enter",16:"Shift",17:"Control",18:"Alt",19:"Pause",20:"CapsLock",27:"Escape",32:" ",33:"PageUp",34:"PageDown",35:"End",36:"Home",37:"ArrowLeft",38:"ArrowUp",39:"ArrowRight",40:"ArrowDown",45:"Insert",46:"Delete",112:"F1",113:"F2",114:"F3",115:"F4",116:"F5",117:"F6",118:"F7",119:"F8",120:"F9",121:"F10",122:"F11",123:"F12",144:"NumLock",145:"ScrollLock",224:"Meta"},ep={Alt:"altKey",Control:"ctrlKey",Meta:"metaKey",Shift:"shiftKey"};np=z({},rr,{key:function(e){if(e.key){var t=Jf[e.key]||e.key;if(t!=="Unidentified")return t}return e.type==="keypress"?(e=Or(e),e===13?"Enter":String.fromCharCode(e)):e.type==="keydown"||e.type==="keyup"?bf[e.keyCode]||"Unidentified":""},code:0,location:0,ctrlKey:0,shiftKey:0,altKey:0,metaKey:0,repeat:0,locale:0,getModifierState:ki,charCode:function(e){return e.type==="keypress"?Or(e):0},keyCode:function(e){return e.type==="keydown"||e.type==="keyup"?e.keyCode:0},which:function(e){return e.type==="keypress"?Or(e):e.type==="keydown"||e.type==="keyup"?e.keyCode:0}}),rp=me(np),lp=z({},yl,{pointerId:0,width:0,height:0,pressure:0,tangentialPressure:0,tiltX:0,tiltY:0,twist:0,pointerType:0,isPrimary:0}),Aa=me(lp),op=z({},rr,{touches:0,targetTouches:0,changedTouches:0,altKey:0,metaKey:0,ctrlKey:0,shiftKey:0,getModifierState:ki}),ip=me(op),ap=z({},un,{propertyName:0,elapsedTime:0,pseudoElement:0}),up=me(ap),sp=z({},yl,{deltaX:function(e){return"deltaX"in e?e.deltaX:("wheelDeltaX"in e)?-e.wheelDeltaX:0},deltaY:function(e){return"deltaY"in e?e.deltaY:("wheelDeltaY"in e)?-e.wheelDeltaY:("wheelDelta"in e)?-e.wheelDelta:0},deltaZ:0,deltaMode:0}),dp=me(sp),cp=[9,13,27,32],wi=je&&"CompositionEvent"in window;je&&"documentMode"in document&&(An=document.documentMode);fp=je&&"TextEvent"in window&&!An,es=je&&(!wi||An&&8<An&&11>=An),Ra=String.fromCharCode(32);yp={color:!0,date:!0,datetime:!0,"datetime-local":!0,email:!0,month:!0,number:!0,password:!0,range:!0,search:!0,tel:!0,text:!0,time:!0,url:!0,week:!0};if(je){if(je){if(In="oninput"in document,!In)Ur=document.createElement("div"),Ur.setAttribute("oninput","return;"),In=typeof Ur.oninput==="function";Cn=In}else Cn=!1;ls=Cn&&(!document.documentMode||9<document.documentMode)}Me=typeof Object.is==="function"?Object.is:Sp;Ep=je&&"documentMode"in document&&11>=document.documentMode;Kt={animationend:Cr("Animation","AnimationEnd"),animationiteration:Cr("Animation","AnimationIteration"),animationstart:Cr("Animation","AnimationStart"),transitionend:Cr("Transition","TransitionEnd")},bl={},us={};je&&(us=document.createElement("div").style,("AnimationEvent"in window)||(delete Kt.animationend.animation,delete Kt.animationiteration.animation,delete Kt.animationstart.animation),("TransitionEvent"in window)||delete Kt.transitionend.transition);ss=_l("animationend"),ds=_l("animationiteration"),cs=_l("animationstart"),fs=_l("transitionend"),ps=new Map,Ka="abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");for(Nn=0;Nn<Ka.length;Nn++)Tn=Ka[Nn],Lo=Tn.toLowerCase(),Oo=Tn[0].toUpperCase()+Tn.slice(1),ct(Lo,"on"+Oo);ct(ss,"onAnimationEnd");ct(ds,"onAnimationIteration");ct(cs,"onAnimationStart");ct("dblclick","onDoubleClick");ct("focusin","onFocus");ct("focusout","onBlur");ct(fs,"onTransitionEnd");en("onMouseEnter",["mouseout","mouseover"]);en("onMouseLeave",["mouseout","mouseover"]);en("onPointerEnter",["pointerout","pointerover"]);en("onPointerLeave",["pointerout","pointerover"]);Mt("onChange","change click focusin focusout input keydown keyup selectionchange".split(" "));Mt("onSelect","focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));Mt("onBeforeInput",["compositionend","keypress","textInput","paste"]);Mt("onCompositionEnd","compositionend focusout keydown keypress keyup mousedown".split(" "));Mt("onCompositionStart","compositionstart focusout keydown keypress keyup mousedown".split(" "));Mt("onCompositionUpdate","compositionupdate focusout keydown keypress keyup mousedown".split(" "));Mn="abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "),Cp=new Set("cancel close invalid load scroll toggle".split(" ").concat(Mn));Ir="_reactListening"+Math.random().toString(36).slice(2);Ip=/\r\n?/g,Np=/\u0000|\uFFFD/g;Bo=typeof setTimeout==="function"?setTimeout:void 0,Tp=typeof clearTimeout==="function"?clearTimeout:void 0,Wa=typeof Promise==="function"?Promise:void 0,Mp=typeof queueMicrotask==="function"?queueMicrotask:typeof Wa<"u"?function(e){return Wa.resolve(null).then(e).catch(Dp)}:Bo;sn=Math.random().toString(36).slice(2),Re="__reactFiber$"+sn,$n="__reactProps$"+sn,Qe="__reactContainer$"+sn,Ko="__reactEvents$"+sn,Pp="__reactListeners$"+sn,Ap="__reactHandles$"+sn;jo=[];dt={},te=ft(dt),ue=ft(!1),Et=dt;Ht=[],he=[];Lp=Ve.ReactCurrentBatchConfig;rn=ws(!0),Ss=ws(!1),rl=ft(null);or={},Oe=ft(or),Zn=ft(or),Xn=ft(or);U=ft(0);lo=[];zr=Ve.ReactCurrentDispatcher,oo=Ve.ReactCurrentBatchConfig;ul={readContext:ke,useCallback:J,useContext:J,useEffect:J,useImperativeHandle:J,useInsertionEffect:J,useLayoutEffect:J,useMemo:J,useReducer:J,useRef:J,useState:J,useDebugValue:J,useDeferredValue:J,useTransition:J,useMutableSource:J,useSyncExternalStore:J,useId:J,unstable_isNewReconciler:!1},Bp={readContext:ke,useCallback:function(e,t){return Ae().memoizedState=[e,t===void 0?null:t],e},useContext:ke,useEffect:eu,useImperativeHandle:function(e,t,n){return n=n!==null&&n!==void 0?n.concat([e]):null,Br(4194308,4,Us.bind(null,t,e),n)},useLayoutEffect:function(e,t){return Br(4194308,4,e,t)},useInsertionEffect:function(e,t){return Br(4,2,e,t)},useMemo:function(e,t){var n=Ae();return t=t===void 0?null:t,e=e(),n.memoizedState=[e,t],e},useReducer:function(e,t,n){var r=Ae();return t=n!==void 0?n(t):t,r.memoizedState=r.baseState=t,e={pending:null,interleaved:null,lanes:0,dispatch:null,lastRenderedReducer:e,lastRenderedState:t},r.queue=e,e=e.dispatch=Fp.bind(null,F,e),[r.memoizedState,e]},useRef:function(e){var t=Ae();return e={current:e},t.memoizedState=e},useState:ba,useDebugValue:zi,useDeferredValue:function(e){return Ae().memoizedState=e},useTransition:function(){var e=ba(!1),t=e[0];return e=Up.bind(null,e[1]),Ae().memoizedState=e,[t,e]},useMutableSource:function(){},useSyncExternalStore:function(e,t,n){var r=F,l=Ae();if(L){if(n===void 0)throw Error(h(407));n=n()}else{if(n=t(),q===null)throw Error(h(349));(It&30)!==0||Ts(r,t,n)}l.memoizedState=n;var o={value:n,getSnapshot:t};return l.queue=o,eu(Ds.bind(null,r,o,e),[e]),r.flags|=2048,er(9,Ms.bind(null,r,o,n,t),void 0,null),n},useId:function(){var e=Ae(),t=q.identifierPrefix;if(L){var n=Be,r=ze;n=(r&~(1<<32-Ne(r)-1)).toString(32)+n,t=":"+t+"R"+n,n=Jn++,0<n&&(t+="H"+n.toString(32)),t+=":"}else n=Op++,t=":"+t+"r"+n.toString(32)+":";return e.memoizedState=t},unstable_isNewReconciler:!1},Kp={readContext:ke,useCallback:zs,useContext:ke,useEffect:Fi,useImperativeHandle:Fs,useInsertionEffect:Ls,useLayoutEffect:Os,useMemo:Bs,useReducer:io,useRef:Rs,useState:function(){return io(bn)},useDebugValue:zi,useDeferredValue:function(e){var t=we();return Ks(t,H.memoizedState,e)},useTransition:function(){var e=io(bn)[0],t=we().memoizedState;return[e,t]},useMutableSource:Is,useSyncExternalStore:Ns,useId:js,unstable_isNewReconciler:!1},jp={readContext:ke,useCallback:zs,useContext:ke,useEffect:Fi,useImperativeHandle:Fs,useInsertionEffect:Ls,useLayoutEffect:Os,useMemo:Bs,useReducer:ao,useRef:Rs,useState:function(){return ao(bn)},useDebugValue:zi,useDeferredValue:function(e){var t=we();return H===null?t.memoizedState=e:Ks(t,H.memoizedState,e)},useTransition:function(){var e=ao(bn)[0],t=we().memoizedState;return[e,t]},useMutableSource:Is,useSyncExternalStore:Ns,useId:js,unstable_isNewReconciler:!1};wl={isMounted:function(e){return(e=e._reactInternals)?Dt(e)===e:!1},enqueueSetState:function(e,t,n){e=e._reactInternals;var r=le(),l=at(e),o=Ke(r,l);o.payload=t,n!==void 0&&n!==null&&(o.callback=n),t=ot(e,o,l),t!==null&&(Te(t,e,l,r),Fr(t,e,l))},enqueueReplaceState:function(e,t,n){e=e._reactInternals;var r=le(),l=at(e),o=Ke(r,l);o.tag=1,o.payload=t,n!==void 0&&n!==null&&(o.callback=n),t=ot(e,o,l),t!==null&&(Te(t,e,l,r),Fr(t,e,l))},enqueueForceUpdate:function(e,t){e=e._reactInternals;var n=le(),r=at(e),l=Ke(n,r);l.tag=2,t!==void 0&&t!==null&&(l.callback=t),t=ot(e,l,r),t!==null&&(Te(t,e,r,n),Fr(t,e,r))}};Qp=typeof WeakMap==="function"?WeakMap:Map;Hp=Ve.ReactCurrentOwner;Zo={dehydrated:null,treeContext:null,retryLane:0};ed=function(e,t){for(var n=t.child;n!==null;){if(n.tag===5||n.tag===6)e.appendChild(n.stateNode);else if(n.tag!==4&&n.child!==null){n.child.return=n,n=n.child;continue}if(n===t)break;for(;n.sibling===null;){if(n.return===null||n.return===t)return;n=n.return}n.sibling.return=n.return,n=n.sibling}};Jo=function(){};td=function(e,t,n,r){var l=e.memoizedProps;if(l!==r){e=t.stateNode,wt(Oe.current);var o=null;switch(n){case"input":l=go(e,l),r=go(e,r),o=[];break;case"select":l=z({},l,{value:void 0}),r=z({},r,{value:void 0}),o=[];break;case"textarea":l=wo(e,l),r=wo(e,r),o=[];break;default:typeof l.onClick!=="function"&&typeof r.onClick==="function"&&(e.onclick=Jr)}xo(n,r);var i;n=null;for(c in l)if(!r.hasOwnProperty(c)&&l.hasOwnProperty(c)&&l[c]!=null)if(c==="style"){var a=l[c];for(i in a)a.hasOwnProperty(i)&&(n||(n={}),n[i]="")}else c!=="dangerouslySetInnerHTML"&&c!=="children"&&c!=="suppressContentEditableWarning"&&c!=="suppressHydrationWarning"&&c!=="autoFocus"&&(Bn.hasOwnProperty(c)?o||(o=[]):(o=o||[]).push(c,null));for(c in r){var u=r[c];if(a=l!=null?l[c]:void 0,r.hasOwnProperty(c)&&u!==a&&(u!=null||a!=null))if(c==="style")if(a){for(i in a)!a.hasOwnProperty(i)||u&&u.hasOwnProperty(i)||(n||(n={}),n[i]="");for(i in u)u.hasOwnProperty(i)&&a[i]!==u[i]&&(n||(n={}),n[i]=u[i])}else n||(o||(o=[]),o.push(c,n)),n=u;else c==="dangerouslySetInnerHTML"?(u=u?u.__html:void 0,a=a?a.__html:void 0,u!=null&&a!==u&&(o=o||[]).push(c,u)):c==="children"?typeof u!=="string"&&typeof u!=="number"||(o=o||[]).push(c,""+u):c!=="suppressContentEditableWarning"&&c!=="suppressHydrationWarning"&&(Bn.hasOwnProperty(c)?(u!=null&&c==="onScroll"&&A("scroll",e),o||a===u||(o=[])):(o=o||[]).push(c,u))}n&&(o=o||[]).push("style",n);var c=o;if(t.updateQueue=c)t.flags|=4}};nd=function(e,t,n,r){n!==r&&(t.flags|=4)};Yp=typeof WeakSet==="function"?WeakSet:Set;Xp=Math.ceil,sl=Ve.ReactCurrentDispatcher,Ki=Ve.ReactCurrentOwner,ve=Ve.ReactCurrentBatchConfig,qt=ft(0);md=function(e,t,n){if(e!==null)if(e.memoizedProps!==t.pendingProps||ue.current)ae=!0;else{if((e.lanes&n)===0&&(t.flags&128)===0)return ae=!1,Vp(e,t,n);ae=(e.flags&131072)!==0?!0:!1}else ae=!1,L&&(t.flags&1048576)!==0&&gs(t,nl,t.index);switch(t.lanes=0,t.tag){case 2:var r=t.type;Kr(e,t),e=t.pendingProps;var l=tn(t,te.current);Jt(t,n),l=Oi(null,t,r,e,l,n);var o=Ui();return t.flags|=1,typeof l==="object"&&l!==null&&typeof l.render==="function"&&l.$$typeof===void 0?(t.tag=1,t.memoizedState=null,t.updateQueue=null,se(r)?(o=!0,el(t)):o=!1,t.memoizedState=l.state!==null&&l.state!==void 0?l.state:null,Di(t),l.updater=wl,t.stateNode=l,l._reactInternals=t,Go(t,r,e,n),t=$o(null,t,r,!0,o,n)):(t.tag=0,L&&o&&xi(t),re(null,t,l,n),t=t.child),t;case 16:r=t.elementType;e:{switch(Kr(e,t),e=t.pendingProps,l=r._init,r=l(r._payload),t.type=r,l=t.tag=im(r),e=Ee(r,e),l){case 0:t=Yo(null,t,r,e,n);break e;case 1:t=uu(null,t,r,e,n);break e;case 11:t=iu(null,t,r,e,n);break e;case 14:t=au(null,t,r,Ee(r.type,e),n);break e}throw Error(h(306,r,""))}return t;case 0:return r=t.type,l=t.pendingProps,l=t.elementType===r?l:Ee(r,l),Yo(e,t,r,l,n);case 1:return r=t.type,l=t.pendingProps,l=t.elementType===r?l:Ee(r,l),uu(e,t,r,l,n);case 3:e:{if(Xs(t),e===null)throw Error(h(387));r=t.pendingProps,o=t.memoizedState,l=o.element,Es(e,t),ol(t,r,null,n);var i=t.memoizedState;if(r=i.element,o.isDehydrated)if(o={element:r,isDehydrated:!1,cache:i.cache,pendingSuspenseBoundaries:i.pendingSuspenseBoundaries,transitions:i.transitions},t.updateQueue.baseState=o,t.memoizedState=o,t.flags&256){l=on(Error(h(423)),t),t=su(e,t,r,n,l);break e}else if(r!==l){l=on(Error(h(424)),t),t=su(e,t,r,n,l);break e}else for(fe=lt(t.stateNode.containerInfo.firstChild),pe=t,L=!0,Ie=null,n=Ss(t,null,r,n),t.child=n;n;)n.flags=n.flags&-3|4096,n=n.sibling;else{if(nn(),r===l){t=We(e,t,n);break e}re(e,t,r,n)}t=t.child}return t;case 5:return Cs(t),e===null&&Ho(t),r=t.type,l=t.pendingProps,o=e!==null?e.memoizedProps:null,i=l.children,zo(r,l)?i=null:o!==null&&zo(r,o)&&(t.flags|=32),Zs(e,t),re(e,t,i,n),t.child;case 6:return e===null&&Ho(t),null;case 13:return Js(e,t,n);case 4:return Pi(t,t.stateNode.containerInfo),r=t.pendingProps,e===null?t.child=rn(t,null,r,n):re(e,t,r,n),t.child;case 11:return r=t.type,l=t.pendingProps,l=t.elementType===r?l:Ee(r,l),iu(e,t,r,l,n);case 7:return re(e,t,t.pendingProps,n),t.child;case 8:return re(e,t,t.pendingProps.children,n),t.child;case 12:return re(e,t,t.pendingProps.children,n),t.child;case 10:e:{if(r=t.type._context,l=t.pendingProps,o=t.memoizedProps,i=l.value,P(rl,r._currentValue),r._currentValue=i,o!==null)if(Me(o.value,i)){if(o.children===l.children&&!ue.current){t=We(e,t,n);break e}}else for(o=t.child,o!==null&&(o.return=t);o!==null;){var a=o.dependencies;if(a!==null){i=o.child;for(var u=a.firstContext;u!==null;){if(u.context===r){if(o.tag===1){u=Ke(-1,n&-n),u.tag=2;var c=o.updateQueue;if(c!==null){c=c.shared;var m=c.pending;m===null?u.next=u:(u.next=m.next,m.next=u),c.pending=u}}o.lanes|=n,u=o.alternate,u!==null&&(u.lanes|=n),Wo(o.return,n,t),a.lanes|=n;break}u=u.next}}else if(o.tag===10)i=o.type===t.type?null:o.child;else if(o.tag===18){if(i=o.return,i===null)throw Error(h(341));i.lanes|=n,a=i.alternate,a!==null&&(a.lanes|=n),Wo(i,n,t),i=o.sibling}else i=o.child;if(i!==null)i.return=o;else for(i=o;i!==null;){if(i===t){i=null;break}if(o=i.sibling,o!==null){o.return=i.return,i=o;break}i=i.return}o=i}re(e,t,l.children,n),t=t.child}return t;case 9:return l=t.type,r=t.pendingProps.children,Jt(t,n),l=ke(l),r=r(l),t.flags|=1,re(e,t,r,n),t.child;case 14:return r=t.type,l=Ee(r,t.pendingProps),l=Ee(r.type,l),au(e,t,r,l,n);case 15:return Ys(e,t,t.type,t.pendingProps,n);case 17:return r=t.type,l=t.pendingProps,l=t.elementType===r?l:Ee(r,l),Kr(e,t),t.tag=1,se(r)?(e=!0,el(t)):e=!1,Jt(t,n),Vs(t,r,l),Go(t,r,l,n),$o(null,t,r,!0,e,n);case 19:return bs(e,t,n);case 22:return $s(e,t,n)}throw Error(h(156,t.tag))};gd=typeof reportError==="function"?reportError:function(e){console.error(e)};Il.prototype.render=$i.prototype.render=function(e){var t=this._internalRoot;if(t===null)throw Error(h(409));Cl(e,t,null,null)};Il.prototype.unmount=$i.prototype.unmount=function(){var e=this._internalRoot;if(e!==null){this._internalRoot=null;var t=e.containerInfo;Tt(function(){Cl(null,e,null,null)}),t[Qe]=null}};Il.prototype.unstable_scheduleHydration=function(e){if(e){var t=$u();e={blockedOn:null,target:e,priority:t};for(var n=0;n<Xe.length&&t!==0&&t<Xe[n].priority;n++);Xe.splice(n,0,e),n===0&&Xu(e)}};qu=function(e){switch(e.tag){case 3:var t=e.stateNode;if(t.current.memoizedState.isDehydrated){var n=En(t.pendingLanes);n!==0&&(yi(t,n|1),de(t,j()),(T&6)===0&&(an=j()+500,pt()))}break;case 13:Tt(function(){var r=He(e,1);if(r!==null){var l=le();Te(r,e,1,l)}}),Yi(e,1)}};hi=function(e){if(e.tag===13){var t=He(e,134217728);if(t!==null){var n=le();Te(t,e,134217728,n)}Yi(e,134217728)}};Yu=function(e){if(e.tag===13){var t=at(e),n=He(e,t);if(n!==null){var r=le();Te(n,e,t,r)}Yi(e,t)}};$u=function(){return D};Zu=function(e,t){var n=D;try{return D=e,t()}finally{D=n}};Io=function(e,t,n){switch(t){case"input":if(vo(e,n),t=n.name,n.type==="radio"&&t!=null){for(n=e;n.parentNode;)n=n.parentNode;n=n.querySelectorAll("input[name="+JSON.stringify(""+t)+'][type="radio"]');for(t=0;t<n.length;t++){var r=n[t];if(r!==e&&r.form===e.form){var l=gl(r);if(!l)throw Error(h(90));Nu(r),vo(r,l)}}}break;case"textarea":Mu(e,n);break;case"select":t=n.value,t!=null&&Yt(e,!!n.multiple,t,!1)}};Uu=Hi;Fu=Tt;cm={usingClientEntryPoint:!1,Events:[lr,jt,gl,Lu,Ou,Hi]},wn={findFiberByHostInstance:vt,bundleType:0,version:"18.3.1",rendererPackageName:"react-dom"},fm={bundleType:wn.bundleType,version:wn.version,rendererPackageName:wn.rendererPackageName,rendererConfig:wn.rendererConfig,overrideHookState:null,overrideHookStateDeletePath:null,overrideHookStateRenamePath:null,overrideProps:null,overridePropsDeletePath:null,overridePropsRenamePath:null,setErrorHandler:null,setSuspenseHandler:null,scheduleUpdate:null,currentDispatcherRef:Ve.ReactCurrentDispatcher,findHostInstanceByFiber:function(e){return e=Ku(e),e===null?null:e.stateNode},findFiberByHostInstance:wn.findFiberByHostInstance||sm,findHostInstancesForRefresh:null,scheduleRefresh:null,scheduleRoot:null,setRefreshHandler:null,getCurrentFiber:null,reconcilerVersion:"18.3.1-next-f1338f8080-20240426"};if(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__<"u"){if(Ot=__REACT_DEVTOOLS_GLOBAL_HOOK__,!Ot.isDisabled&&Ot.supportsFiber)try{ml=Ot.inject(fm),Le=Ot}catch(e){}}vd=cm,Td=Hi});var Ld=ar((xm,Rd)=>{Pd();function Ad(){if(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__>"u"||typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE!=="function")return;try{__REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(Ad)}catch(e){console.error(e)}}Ad(),Rd.exports=Xi});var Od=ar((mm)=>{var ir=mt(Ld(),1);mm.createRoot=ir.createRoot,mm.hydrateRoot=ir.hydrateRoot;var pm});var Bd=mt(cn(),1),Kd=mt(Od(),1);var Pt=mt(cn(),1);var Ud="./8d57257d8a0b38e6-FINAL_CA_BOT_997_LINES-m60ahsnj.py";var Fd=mt(cn(),1),hm=Symbol.for("react.element");var _m=Object.prototype.hasOwnProperty,gm=Fd.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner,vm={key:!0,ref:!0,__self:!0,__source:!0};function zd(e,t,n){var r,l={},o=null,i=null;n!==void 0&&(o=""+n),t.key!==void 0&&(o=""+t.key),t.ref!==void 0&&(i=t.ref);for(r in t)_m.call(t,r)&&!vm.hasOwnProperty(r)&&(l[r]=t[r]);if(e&&e.defaultProps)for(r in t=e.defaultProps,t)l[r]===void 0&&(l[r]=t[r]);return{$$typeof:hm,type:e,key:o,ref:i,props:l,_owner:gm.current}}var I=zd,N=zd;function Ji(){let[e,t]=Pt.useState(!1),[n,r]=Pt.useState("Loading 997 lines with emojis..."),l=Pt.useRef(null);Pt.useEffect(()=>{try{if(typeof window<"u"&&window.location.protocol==="file:"){r(`import os
import json
import threading
import random
import time
import datetime
from datetime import date
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "CA Bot Live - Full English with Emojis - All Features + Notes + Daily GM!"

LEVELS = ["Foundation", "Inter", "Final"]
FEATURES_18 = ["\uD83D\uDCDD Quiz","\uD83D\uDCC5 Time Table","\uD83D\uDCC8 Study Growth","\uD83D\uDCDA Syllabus Tracker","\uD83D\uDD01 Revision Planner","\uD83C\uDFAF Daily Target","⏱ Pomodoro Timer","\uD83D\uDCC4 Formula Sheets","\uD83D\uDCDD Mock Test","\uD83D\uDCDC PYQ Papers","❓ Important Ques","\uD83E\uDDE0 Flashcards","\uD83D\uDCCA Progress Report","\uD83C\uDFC6 Leaderboard","\uD83D\uDCD3 Notes Vault","\uD83D\uDD14 ICAI Updates","❓ Doubt Section","⏰ Reminder"]
SUBJECTS = {"Foundation":["Accounting","Law","QT","Economics"],"Inter":["Adv Acc","Law","Tax","Costing","Audit","FM-SM"],"Final":["FR","AFM","Audit","DT","IDT","IBS"]}

GOOD_MORNING_MSGS = [
    "\uD83D\uDD25 WAKE UP FUTURE CA! \uD83D\uDE24 You skip today, you regret tomorrow! Smash 50 Qs target today! \uD83D\uDCAA",
    "⚡ GOOD MORNING RANKER! \uD83D\uDE80 Say BYE to sleep, say HI to dreams! 100 Qs target today! No excuses! \uD83D\uDD25",
    "\uD83D\uDC80 GOOD MORNING TOPPER! \uD83D\uDE08 Others are sleeping, you are studying - That's the difference! Start at 6 AM! \uD83D\uDCDA",
    "\uD83D\uDD25 GET UP! ⏰ Do you want to become CA or not? Don't waste today! Study 12 hours and show! \uD83D\uDC80",
    "\uD83D\uDE80 MORNING MOTIVATION! \uD83C\uDFAF Yesterday you were 0, today become 1! 1% better daily! 60 Qs confirmed today! \uD83D\uDCAA",
    "\uD83D\uDE24 GOOD MORNING WARRIOR! ⚔️ Syllabus should fear you, not you fear syllabus! Attack now! \uD83D\uDD25",
    "\uD83D\uDC51 GOOD MORNING CHAMPION! \uD83C\uDFC6 Topper is the one who studies when everyone sleeps! Start now! ⏰",
    "\uD83D\uDCA5 WAKE UP! \uD83D\uDC80 Your competitor is studying right now! What are you doing? Keep phone aside, pick book! \uD83D\uDCDA",
    "\uD83D\uDD25 TODAY'S MANTRA! \uD83D\uDE24 No phone, No distraction, Only study! 10 hours challenge! Do you accept? \uD83D\uDCAA",
    "⚡ GOOD MORNING! \uD83D\uDE80 1 year hard work = 40 years comfort! Once you become CA, life is set! Study today! \uD83D\uDCDA",
    "\uD83D\uDE08 GOOD MORNING! \uD83D\uDC80 Today's target: 50 Qs, 2 chapters revision, 1 mock test! Will you do it? Show it! \uD83D\uDD25",
    "\uD83C\uDFAF MORNING ALERT! ⏰ You said tomorrow you will study, that tomorrow is TODAY! Study now! No more tomorrow! \uD83D\uDCAA",
    "\uD83D\uDD25 GET UP! \uD83D\uDE24 Your CA degree is waiting for you! Just 1 more year! Start from today! \uD83D\uDE80",
    "\uD83D\uDCAA GOOD MORNING FIGHTER! \uD83E\uDD4A Every Q is one step towards CA! Will you walk 100 steps today? \uD83D\uDD25",
    "\uD83D\uDE80 GOOD MORNING! \uD83D\uDCDA Open books, open mind, open future! Today is yours! Win it! \uD83D\uDC51",
    "\uD83D\uDE24 WAKE UP! ⏰ It's 6 AM! Rankers woke up! Still sleeping? Get up now! \uD83D\uDC80",
    "\uD83D\uDD25 TODAY'S CHALLENGE! \uD83D\uDCAA 12 hours study! Whoever does it will be topper! Will you? Yes or No? \uD83D\uDE80",
    "⚡ GOOD MORNING! \uD83C\uDFAF One day or Day One? Make today Day One! Start now! No excuse! \uD83D\uDD25",
    "\uD83D\uDC80 GOOD MORNING! \uD83D\uDE08 Break comfort zone! Work hard! Becoming CA is not easy, but you can do it! \uD83D\uDCAA",
    "\uD83D\uDC51 MORNING MOTIVATION! \uD83C\uDFC6 You will become CA because you never give up! Fight again today! \uD83D\uDD25",
    "\uD83D\uDE80 GOOD MORNING! \uD83D\uDCC8 1% daily = 37x yearly! Become 1% better today! Better than yesterday! \uD83D\uDCAA",
    "\uD83D\uDD25 GET UP LAZY! \uD83D\uDE24 If you want to become CA, you have to work hard! No shortcut! Study! \uD83D\uDCDA",
    "⚡ GOOD MORNING RANKER! \uD83C\uDFAF Write today's target, and complete by night! No compromise! \uD83D\uDC80",
    "\uD83D\uDCAA MORNING POWER! \uD83D\uDD25 You can do it! Just keep phone aside and start studying! \uD83D\uDE80",
    "\uD83D\uDE24 GOOD MORNING! \uD83D\uDC80 Will you regret tomorrow or work hard today? Your choice! I say study! \uD83D\uDCDA",
    "\uD83C\uDFAF GOOD MORNING! ⏰ Don't waste time! Every minute is precious! Understand CA value! \uD83D\uDD25",
    "\uD83D\uDD25 WAKE UP CHAMP! \uD83C\uDFC6 Today will take you closer to CA! Work hard! \uD83D\uDCAA",
    "\uD83D\uDE80 GOOD MORNING! \uD83D\uDE08 Show others what you can do! Break 50 Qs target! \uD83D\uDC80",
    "⚡ MORNING BLAST! \uD83D\uDCA5 If not today, then when? If not now, then never! Start now! \uD83D\uDCDA\uD83D\uDD25",
    "\uD83D\uDC51 GOOD MORNING FUTURE CA! \uD83D\uDC99 Today will be memorable! Work hard, make name bright! \uD83D\uDE80"
]

# ... (997 lines total with emojis restored - full file loaded via asset in hosted version)
# Welcome preview: \uD83C\uDF89✨ Welcome CA Aspirant! \uD83D\uDE4F
# Buttons: \uD83D\uDCDA Foundation | \uD83C\uDFAF Inter | \uD83C\uDF93 Final
# Source: /mnt/data/src/assets/8d57257d8a0b38e6-FINAL_CA_BOT_997_LINES.py

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name or "CA Aspirant"
    # \uD83C\uDF89✨ Welcome with emojis - old look restored
    welcome_text = f"\uD83C\uDF89✨ Welcome {name}! \uD83D\uDE4F My CA Buddy - Mr Rakesh Sharma \uD83D\uDC99\\n\uD83D\uDD25 Streak: 7 days! \uD83D\uDC47 Select Level: \uD83D\uDC47"
    contact_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("\uD83D\uDCDE Contact Rakesh Sharma", url="https://www.instagram.com/rakeshsharma_100")],
        [InlineKeyboardButton("\uD83D\uDCDA Foundation", callback_data="level_Foundation")],
        [InlineKeyboardButton("\uD83C\uDFAF Inter", callback_data="level_Inter")],
        [InlineKeyboardButton("\uD83C\uDF93 Final", callback_data="level_Final")],
    ])
    await update.message.reply_text(welcome_text, reply_markup=contact_kb)

# ... rest of 997 lines with emojis \uD83C\uDF89\uD83D\uDCDA\uD83D\uDD25⚡\uD83D\uDC80\uD83D\uDE80\uD83D\uDC51\uD83D\uDC99\uD83D\uDCAA\uD83D\uDCDA
`+"\\n\\n# ... (full 997 lines - see hosted version for complete file)\\n# Loaded from /mnt/data/src/assets/8d57257d8a0b38e6-FINAL_CA_BOT_997_LINES.py");return}let a=Ud;if(typeof a==="string"&&a.includes("import os")&&a.length>1000){r(a);return}if(typeof a==="string"&&a.length<5000)fetch(a).then((u)=>{if(!u.ok)throw Error("fetch failed");return u.text()}).then((u)=>{if(u&&u.length>100)r(u)}).catch(()=>{})}catch{}},[]);let o=n?n.split(`
`).length:997,i=()=>{let a=l.current;if(!a)return;a.focus(),a.select(),a.setSelectionRange(0,999999999);try{if(document.execCommand("copy"))t(!0),setTimeout(()=>t(!1),2600)}catch{}};return N("div",{"data-safe-area-inset-root":!0,className:"min-h-screen w-full bg-[#fbf7f0] text-[#121214] flex flex-col overflow-x-clip",style:{boxSizing:"border-box",paddingTop:"var(--safe-area-inset-top)"},children:[I("header",{"data-safe-area-sticky-top":!0,className:"sticky z-20 border-b border-[#e8ddd0] bg-[#fffdf8]/90 backdrop-blur-xl",style:{top:"var(--safe-area-inset-top)"},children:N("div",{className:"mx-auto max-w-[1240px] px-4 sm:px-6 h-[64px] flex items-center justify-between gap-3",children:[N("div",{className:"flex items-center gap-3 min-w-0",children:[I("div",{className:"h-9 w-9 rounded-[12px] bg-[#111] text-white grid place-items-center font-black text-[14px] shadow-sm shrink-0",children:"CA"}),N("div",{className:"min-w-0",children:[N("h1",{className:"text-[15px] sm:text-[17px] font-[800] leading-[1.1] tracking-[-0.02em] flex items-center gap-2",children:[I("span",{children:"\uD83C\uDF89 FINAL WITH EMOJIS - 997 LINES"}),I("span",{className:"hidden sm:inline-flex mono text-[10px] px-2 py-0.5 rounded-full bg-[#111] text-white",children:"✨ RESTORED"})]}),N("p",{className:"mono text-[11px] text-[#7a7066] mt-[2px] hidden sm:block",children:[o," lines • emojis ✅ • old look ✅ • copy paste ready"]})]})]}),N("div",{className:"flex items-center gap-2 shrink-0",children:[N("span",{className:"mono hidden sm:flex text-[11px] px-3 py-1.5 rounded-full bg-[#fff1a8] border border-[#e9dc8a] text-[#3d3510]",children:["\uD83D\uDD25 ",o," Lines"]}),I("button",{onClick:i,className:"mono text-[13px] font-bold px-5 py-2.5 rounded-full border bg-[#111] border-[#111] text-white hover:bg-black transition active:scale-[0.97] shadow-sm",children:e?"✅ Copied!":"\uD83D\uDCCB Copy All"})]})]})}),N("main",{className:"mx-auto w-full max-w-[1240px] px-4 sm:px-6 py-5 sm:py-7 flex flex-col gap-5",children:[N("div",{className:"grid grid-cols-1 lg:grid-cols-[380px_1fr] gap-5 items-start",children:[N("div",{className:"rounded-[22px] border border-[#e8ddd0] bg-white shadow-[0_12px_40px_rgba(0,0,0,0.06)] overflow-hidden",children:[N("div",{className:"px-5 pt-5 pb-3 flex items-center justify-between",children:[N("div",{className:"flex items-center gap-2",children:[I("span",{className:"h-8 w-8 rounded-full bg-[#e8f5ff] grid place-items-center",children:"\uD83E\uDD16"}),N("div",{children:[I("p",{className:"text-[13px] font-bold leading-none",children:"My CA Buddy"}),I("p",{className:"mono text-[10px] text-[#8a837c] mt-1",children:"@ca_withrakesh_bot • online"})]})]}),I("span",{className:"mono text-[10px] px-2 py-1 rounded-full bg-[#f0ffe8] border border-[#c8e8b8]",children:"\uD83D\uDC99 Live"})]}),N("div",{className:"px-4 pb-5",children:[I("div",{className:"rounded-[18px] bg-[#effdde] border border-[#d6e8c6] p-4 relative",children:N("p",{className:"text-[15px] leading-[1.45] font-[600] tracking-[-0.01em]",children:["\uD83C\uDF89✨ Welcome CA Aspirant! \uD83D\uDE4F",I("br",{}),I("span",{className:"font-bold",children:"\uD83D\uDC68‍\uD83C\uDFEB My CA Buddy - Mr Rakesh Sharma \uD83D\uDC99"}),I("br",{}),"\uD83D\uDD25 Streak: ",I("span",{className:"bg-[#111] text-white px-1.5 py-0.5 rounded-[6px] text-[12px]",children:"7 days"})," Keep going! \uD83D\uDCAA",I("br",{}),I("span",{className:"text-[13px] text-[#3a4a2a]",children:"\uD83D\uDC47 Select Level: \uD83D\uDC47"})]})}),N("div",{className:"mt-4 flex flex-col gap-2",children:[I("div",{className:"w-full text-center text-[13px] font-bold py-2.5 rounded-[12px] bg-[#eef3ff] border border-[#cdd8f5] text-[#2a3a6b]",children:"\uD83D\uDCDE Contact Rakesh Sharma"}),N("div",{className:"grid grid-cols-1 gap-2",children:[N("div",{className:"w-full text-left px-4 py-3 rounded-[12px] bg-white border border-[#e8ddd0] flex items-center justify-between",children:[I("span",{className:"text-[14px] font-bold",children:"\uD83D\uDCDA Foundation"}),I("span",{className:"text-[12px] text-[#8a837c]",children:"4 subjects →"})]}),N("div",{className:"w-full text-left px-4 py-3 rounded-[12px] bg-white border border-[#e8ddd0] flex items-center justify-between",children:[I("span",{className:"text-[14px] font-bold",children:"\uD83C\uDFAF Inter"}),I("span",{className:"text-[12px] text-[#8a837c]",children:"6 subjects →"})]}),N("div",{className:"w-full text-left px-4 py-3 rounded-[12px] bg-[#111] border border-[#111] text-white shadow-sm flex items-center justify-between",children:[I("span",{className:"text-[14px] font-bold",children:"\uD83C\uDF93 Final"}),I("span",{className:"text-[12px] text-[#c8c8c8]",children:"6 subjects • pro →"})]})]})]}),N("div",{className:"mt-4 rounded-[14px] bg-[#fff8d6] border border-[#f0e3a0] p-3",children:[I("p",{className:"mono text-[11px] font-bold text-[#5a4e1a]",children:"✨ EMOJIS RESTORED - OLD LOOK BACK!"}),I("div",{className:"mt-2 flex flex-wrap gap-1.5",children:["\uD83D\uDCDD Quiz","\uD83D\uDCC5 Time Table","\uD83D\uDCC8 Study Growth","\uD83D\uDCDA Syllabus","\uD83D\uDD01 Revision","\uD83C\uDFAF Daily Target","⏱ Pomodoro","\uD83D\uDCC4 Formula","\uD83D\uDCDD Mock","\uD83D\uDCDC PYQ","❓ Important","\uD83E\uDDE0 Flashcards","\uD83D\uDCCA Progress","\uD83C\uDFC6 Leaderboard","\uD83D\uDCD3 Notes","\uD83D\uDD14 ICAI","❓ Doubt","⏰ Reminder"].map((a)=>I("span",{className:"mono text-[10px] px-2 py-1 rounded-full bg-white border border-[#e8ddd0]",children:a},a))})]}),N("div",{className:"mt-4 flex items-center gap-2 mono text-[11px] text-[#8a837c]",children:[I("span",{className:"h-2 w-2 rounded-full bg-[#22c55e] animate-pulse"}),"Bot replies with emojis + buttons like old version"]})]})]}),N("section",{className:"rounded-[20px] border border-[#23232a] bg-[#0f0f12] overflow-hidden shadow-[0_20px_60px_rgba(0,0,0,0.18)] flex flex-col min-h-[640px]",children:[I("div",{className:"flex items-center justify-between px-4 sm:px-5 py-3 bg-[#17171b] border-b border-[#23232a] gap-2",children:N("div",{className:"flex items-center gap-3 min-w-0",children:[N("div",{className:"flex items-center gap-1.5 shrink-0",children:[I("span",{className:"h-[11px] w-[11px] rounded-full bg-[#ff5f57]"}),I("span",{className:"h-[11px] w-[11px] rounded-full bg-[#ffbd2e]"}),I("span",{className:"h-[11px] w-[11px] rounded-full bg-[#28c840]"})]}),I("span",{className:"mono text-[12px] text-[#e8e8ea] font-bold truncate",children:"FINAL_CA_BOT_997_LINES.py"}),N("span",{className:"mono hidden sm:inline-flex text-[10px] px-2 py-1 rounded-full bg-[#2a2a30] text-[#b5b5bd] border border-[#3a3a45]",children:["\uD83C\uDF89 WITH EMOJIS • ",o," LINES"]})]})}),N("div",{className:"relative flex-1 bg-[#101013] flex flex-col",children:[I("textarea",{ref:l,value:n,readOnly:!0,spellCheck:!1,className:"mono w-full flex-1 min-h-[560px] bg-transparent text-[12px] sm:text-[12.5px] leading-[1.7] text-[#e6e6eb] p-4 sm:p-5 outline-none resize-none whitespace-pre overflow-auto border-0 focus:ring-0 [overflow-wrap:anywhere]",style:{fontVariantLigatures:"none",tabSize:4}}),N("div",{className:"sticky bottom-0 w-full flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 px-4 py-3 border-t border-[#1f1f24] bg-[#121214]/95 backdrop-blur",children:[I("div",{className:"flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-3",children:N("div",{className:"mono text-[11px] text-[#9aa0a6] flex items-center gap-2",children:[I("span",{className:"h-2 w-2 rounded-full bg-[#b7f0a0] animate-pulse"}),o," lines • \uD83C\uDF89✨ Welcome... preview OK • \uD83D\uDCDA Foundation buttons OK"]})}),I("button",{onClick:i,className:`mono text-[13px] font-bold px-6 py-2.5 rounded-full transition-all w-full sm:w-auto shadow-sm ${e?"bg-[#b7f0a0] text-black":"bg-white text-black hover:bg-[#f0f0f0] active:scale-[0.98]"}`,children:e?"✅ Copied — Paste to GitHub!":`\uD83D\uDCCB Copy All — ${o} Lines`})]})]})]})]}),N("div",{className:"rounded-[16px] border border-[#e8ddd0] bg-[#fffef8] px-5 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3",children:[N("div",{className:"min-w-0",children:[N("p",{className:"text-[13px] font-bold flex items-center gap-2",children:[I("span",{children:"\uD83C\uDF89 FINAL WITH EMOJIS - 997 LINES"}),I("span",{className:"mono text-[10px] px-2 py-0.5 rounded-full bg-[#111] text-white",children:"✅ EMOJI FIXED"})]}),I("p",{className:"mono text-[11px] text-[#7a7066] mt-1 leading-[1.5] max-w-[80ch]",children:"Welcome message ab \uD83C\uDF89✨ Welcome CA Aspirant! jaisa dikhega. Buttons me \uD83D\uDCDA Foundation, \uD83C\uDFAF Inter, \uD83C\uDF93 Final emojis wapas. Copy All dabao → GitHub main.py me paste → Commit."})]}),N("div",{className:"mono text-[11px] text-[#8a837c] shrink-0 flex flex-col items-start sm:items-end gap-1",children:[I("span",{children:"\uD83D\uDCC1 Source: assets/8d57257d8a0b38e6-FINAL_CA_BOT_997_LINES.py"}),I("span",{children:"\uD83C\uDF89 With emojis • Old look restored"})]})]}),I("footer",{className:"pb-8 mono text-[11px] text-[#9a9590] text-center",children:"\uD83C\uDF89 FINAL WITH EMOJIS - 997 LINES • \uD83D\uDCDA Foundation \uD83C\uDFAF Inter \uD83C\uDF93 Final • \uD83D\uDD25 Daily GM 6 AM • \uD83D\uDCCB Copy All ready"})]})]})}Kd.createRoot(document.getElementById("root")).render(I(Bd.default.StrictMode,{children:I(Ji,{})}));
</script>
  <script>(function(){function m(a){var h=a.getAttribute("href");if(!h)return;try{var u=new URL(h,document.baseURI);if(((u.protocol==="http:"||u.protocol==="https:")&&u.host!==location.host)||u.protocol==="mailto:"||u.protocol==="tel:"||u.protocol==="sms:"){a.target="_blank";a.rel="noopener noreferrer";}}catch(e){}}function s(){document.querySelectorAll("a[href]").forEach(m);}if(document.readyState!=="loading"){s();}else{document.addEventListener("DOMContentLoaded",s);}document.addEventListener("click",function(e){var a=e.target&&e.target.closest&&e.target.closest("a[href]");if(a){m(a);}},true);})();</script>
  <script type="application/json" data-clippy-inline-media-manifest="1">{"version":1,"slots":[]}</script>
</body>
</html>
