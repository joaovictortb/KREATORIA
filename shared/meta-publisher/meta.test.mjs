import test from 'node:test';
import assert from 'node:assert/strict';

process.env.META_PAGE_TOKEN = 'tok';
process.env.IG_USER_ID = '1';
process.env.PAGE_ID = '2';
const m = await import('./meta.mjs');

test('carrossel exige 2 a 10 mídias', async () => {
  await assert.rejects(m.igCarousel({ urls: ['a'] }), /2 a 10/);
});

test('agendamento da Página rejeita menos de 10 min', async () => {
  await assert.rejects(m.pagePost({ message: 'x', scheduleAt: new Date(Date.now() + 60000).toISOString() }), /10 minutos/);
});

test('fluxo container -> publish (fetch simulado)', async () => {
  const calls = [];
  globalThis.fetch = async (url) => {
    calls.push(String(url));
    const u = String(url);
    let body = {};
    if (u.includes('content_publishing_limit')) body = { data: [{ quota_usage: 0, config: { quota_total: 100 } }] };
    else if (u.endsWith('/1/media')) body = { id: 'c1' };
    else if (u.includes('/c1?')) body = { status_code: 'FINISHED' };
    else if (u.endsWith('/media_publish')) body = { id: 'm1' };
    else if (u.includes('/m1?')) body = { permalink: 'https://instagram.com/p/x' };
    return { status: 200, json: async () => body };
  };
  const r = await m.igImage({ url: 'https://x/y.jpg', caption: 'oi' });
  assert.equal(r.permalink, 'https://instagram.com/p/x');
  assert.ok(calls.findIndex((c) => c.endsWith('/1/media')) < calls.findIndex((c) => c.endsWith('/media_publish')));
});

test('erro da API não vaza token', async () => {
  globalThis.fetch = async () => ({ status: 400, json: async () => ({ error: { message: 'bad access_token=SECRET123 x', code: 190 } }) });
  await assert.rejects(m.status('9'), (e) => !e.message.includes('SECRET123') && e.code === 190);
});
