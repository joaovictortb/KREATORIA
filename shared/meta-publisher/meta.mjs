#!/usr/bin/env node
// meta-publisher: CLI sem dependências para publicar no Instagram (Graph API) e na Página do Facebook.
// Segredos só via variáveis de ambiente (Cofre -> run_code keys). Nunca logamos tokens.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const VERSION = process.env.META_GRAPH_VERSION || 'v21.0';
const BASE = `https://graph.facebook.com/${VERSION}`;
const QUEUE_FILE = process.env.META_QUEUE_FILE || join(dirname(fileURLToPath(import.meta.url)), 'queue.json');
const MAX_RETRIES = 3;
const POLL_MS = 5000;
const POLL_MAX = 60; // 5 min

export class MetaError extends Error {
  constructor(message, { code, subcode, retryable = false } = {}) {
    super(message);
    this.name = 'MetaError';
    this.code = code;
    this.subcode = subcode;
    this.retryable = retryable;
  }
}

function env(name) {
  const v = process.env[name];
  if (!v) throw new MetaError(`Variável de ambiente ausente: ${name}`);
  return v;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** Chamada à Graph API com retry em erros transitórios (5xx, rate limit, códigos 1/2/4/17/32/613). */
export async function api(method, path, params = {}, token = env('META_PAGE_TOKEN')) {
  const transient = new Set([1, 2, 4, 17, 32, 341, 613]);
  for (let attempt = 1; ; attempt++) {
    const body = new URLSearchParams({ ...params, access_token: token });
    const url = method === 'GET' ? `${BASE}${path}?${body}` : `${BASE}${path}`;
    let res, json;
    try {
      res = await fetch(url, method === 'GET' ? {} : { method, body });
      json = await res.json();
    } catch (e) {
      if (attempt < MAX_RETRIES) { await sleep(1000 * 2 ** attempt); continue; }
      throw new MetaError(`Falha de rede: ${e.message}`, { retryable: true });
    }
    if (!json.error) return json;
    const { message, code, error_subcode: subcode } = json.error;
    const retryable = res.status >= 500 || transient.has(code);
    if (retryable && attempt < MAX_RETRIES) { await sleep(1000 * 2 ** attempt); continue; }
    // code 190 = token inválido/expirado -> agente deve cair no navegador e avisar
    throw new MetaError(redact(message), { code, subcode, retryable });
  }
}

function redact(s) {
  return String(s).replace(/access_token=[^&\s]+/g, 'access_token=***');
}

const igId = () => env('IG_USER_ID');

/** Limite oficial: 100 publicações via API / 24h. */
export async function publishingLimit() {
  const r = await api('GET', `/${igId()}/content_publishing_limit`, { fields: 'quota_usage,config' });
  const d = r.data?.[0] ?? {};
  return { used: d.quota_usage ?? 0, total: d.config?.quota_total ?? 100 };
}

async function assertQuota() {
  const { used, total } = await publishingLimit();
  if (used >= total) throw new MetaError(`Limite de ${total} posts/24h atingido (${used})`);
}

async function waitContainer(id) {
  for (let i = 0; i < POLL_MAX; i++) {
    const { status_code: s, status } = await api('GET', `/${id}`, { fields: 'status_code,status' });
    if (s === 'FINISHED') return;
    if (s === 'ERROR' || s === 'EXPIRED') throw new MetaError(`Container ${id} ${s}: ${status ?? ''}`);
    await sleep(POLL_MS);
  }
  throw new MetaError(`Container ${id} não terminou a tempo`, { retryable: true });
}

async function publishContainer(creationId) {
  await waitContainer(creationId);
  const { id } = await api('POST', `/${igId()}/media_publish`, { creation_id: creationId });
  const { permalink } = await api('GET', `/${id}`, { fields: 'permalink' });
  return { id, permalink };
}

async function createContainer(params) {
  const { id } = await api('POST', `/${igId()}/media`, params);
  return id;
}

export async function igImage({ url, caption = '' }) {
  await assertQuota();
  return publishContainer(await createContainer({ image_url: url, caption }));
}

export async function igStory({ url, video = false }) {
  await assertQuota();
  const p = { media_type: 'STORIES', [video ? 'video_url' : 'image_url']: url };
  return publishContainer(await createContainer(p));
}

export async function igReel({ url, caption = '', coverUrl, shareToFeed = true }) {
  await assertQuota();
  const p = { media_type: 'REELS', video_url: url, caption, share_to_feed: String(shareToFeed) };
  if (coverUrl) p.cover_url = coverUrl;
  return publishContainer(await createContainer(p));
}

export async function igCarousel({ urls, caption = '' }) {
  if (urls.length < 2 || urls.length > 10) throw new MetaError('Carrossel precisa de 2 a 10 mídias');
  await assertQuota();
  const children = [];
  for (const u of urls) {
    const isVideo = /\.(mp4|mov)(\?|$)/i.test(u);
    const id = await createContainer({
      is_carousel_item: 'true',
      [isVideo ? 'video_url' : 'image_url']: u,
      ...(isVideo ? { media_type: 'VIDEO' } : {}),
    });
    await waitContainer(id);
    children.push(id);
  }
  const parent = await createContainer({ media_type: 'CAROUSEL', children: children.join(','), caption });
  return publishContainer(parent);
}

/** Página do Facebook: texto, foto ou link; `scheduleAt` (ISO, 10 min a 30 dias à frente) agenda nativamente. */
export async function pagePost({ message = '', photoUrl, link, scheduleAt }) {
  const pageId = env('PAGE_ID');
  const params = {};
  if (scheduleAt) {
    const ts = Math.floor(new Date(scheduleAt).getTime() / 1000);
    const delta = ts - Date.now() / 1000;
    if (!Number.isFinite(ts) || delta < 600 || delta > 30 * 86400) {
      throw new MetaError('scheduleAt deve estar entre 10 minutos e 30 dias no futuro');
    }
    Object.assign(params, { published: 'false', scheduled_publish_time: String(ts) });
  }
  if (photoUrl) return api('POST', `/${pageId}/photos`, { ...params, url: photoUrl, caption: message });
  if (link) params.link = link;
  return api('POST', `/${pageId}/feed`, { ...params, message });
}

export async function status(id) {
  return api('GET', `/${id}`, { fields: 'id,status_code,status,permalink,media_type,timestamp' });
}

export async function igInsights(mediaId) {
  if (mediaId) {
    return api('GET', `/${mediaId}/insights`, { metric: 'reach,saved,likes,comments,shares,total_interactions' });
  }
  return api('GET', `/${igId()}/insights`, { metric: 'reach,profile_views', period: 'day' });
}

export async function pageInsights() {
  return api('GET', `/${env('PAGE_ID')}/insights`, { metric: 'page_impressions_unique,page_post_engagements', period: 'day' });
}

/** Agendamento do Instagram (a API não tem nativo): fila local, executada por `queue-run` (rotina a cada ~10 min). */
function loadQueue() {
  return existsSync(QUEUE_FILE) ? JSON.parse(readFileSync(QUEUE_FILE, 'utf8')) : [];
}
const saveQueue = (q) => writeFileSync(QUEUE_FILE, JSON.stringify(q, null, 2));

export function queueAdd(item) {
  if (!item.type || !item.at || Number.isNaN(Date.parse(item.at))) throw new MetaError('Item precisa de type e at (ISO)');
  const q = loadQueue();
  const entry = { id: `q${Date.now()}`, state: 'pending', ...item };
  q.push(entry);
  saveQueue(q);
  return entry;
}

export async function queueRun(now = Date.now()) {
  const q = loadQueue();
  const results = [];
  for (const e of q.filter((x) => x.state === 'pending' && Date.parse(x.at) <= now)) {
    try {
      e.result = await dispatch(e.type, e);
      e.state = 'done';
    } catch (err) {
      e.state = 'failed';
      e.error = err.message; // agente deve avisar e cair no navegador
    }
    results.push({ id: e.id, state: e.state, error: e.error, result: e.result });
    saveQueue(q);
  }
  return results;
}

function dispatch(type, o) {
  switch (type) {
    case 'image': return igImage(o);
    case 'story': return igStory(o);
    case 'reel': return igReel(o);
    case 'carousel': return igCarousel(o);
    case 'page': return pagePost(o);
    default: throw new MetaError(`Tipo desconhecido: ${type}`);
  }
}

function parseArgs(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) o[argv[i].slice(2)] = argv[i + 1]?.startsWith('--') || argv[i + 1] === undefined ? true : argv[++i];
    else o._.push(argv[i]);
  }
  return o;
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const a = parseArgs(rest);
  const caption = a.caption ?? '';
  switch (cmd) {
    case 'image': return igImage({ url: a.url, caption });
    case 'story': return igStory({ url: a.url, video: !!a.video });
    case 'reel': return igReel({ url: a.url, caption, coverUrl: a.cover });
    case 'carousel': return igCarousel({ urls: String(a.urls ?? '').split(',').filter(Boolean), caption });
    case 'page': return pagePost({ message: a.message ?? '', photoUrl: a.photo, link: a.link, scheduleAt: a.at });
    case 'status': return status(a._[0]);
    case 'limit': return publishingLimit();
    case 'insights': return a._[0] === 'page' ? pageInsights() : igInsights(a._[0]);
    case 'queue-add': return queueAdd({ type: a.type, at: a.at, url: a.url, urls: a.urls?.split(','), caption, message: a.message, photoUrl: a.photo });
    case 'queue-run': return queueRun();
    case 'queue-list': return loadQueue();
    case 'check': return api('GET', '/me', { fields: 'id,name' }); // valida o token
    default:
      throw new MetaError('Uso: meta.mjs <image|story|reel|carousel|page|status|limit|insights|queue-add|queue-run|queue-list|check> [--opções]. Veja README.md');
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main().then(
    (r) => console.log(JSON.stringify({ ok: true, result: r }, null, 2)),
    (e) => {
      // exit 2 = falha da API: @publisher deve usar o fallback no navegador e avisar
      console.error(JSON.stringify({ ok: false, error: e.message, code: e.code, retryable: e.retryable }));
      process.exit(2);
    },
  );
}
