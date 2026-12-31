import test from 'node:test';
import assert from 'node:assert/strict';

const origin = 'https://typeerror-backend.vercel.app';
const frontend = 'https://djochrist.github.io';
const formats = ['windows-x64-10','linux-amd64-deb','linux-x86_64-rpm','linux-x86_64-tar'];
const version = /^(0|[1-9]\d{0,8})\.(0|[1-9]\d{0,8})\.(0|[1-9]\d{0,8})$/;

async function get(path, cors = false) {
  const res = await fetch(origin + path, {
    redirect: 'error',
    signal: AbortSignal.timeout(20000),
    headers: { Origin: frontend, Accept: 'application/json' }
  });
  assert.equal(res.status, 200, path + ' HTTP status');
  assert.match(res.headers.get('content-type') ?? '', /^application\/json\b/i);
  if (cors) {
    assert.equal(res.headers.get('access-control-allow-origin'), frontend);
    assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
    assert.match(res.headers.get('cache-control') ?? '', /\bpublic\b/);
  }
  const body = await res.text();
  assert.ok(body.length < 65536, 'Unexpected response size');
  return JSON.parse(body);
}

function verifyFile(f) {
  assert.ok(f && typeof f === 'object');
  assert.ok(formats.includes(f.target));
  assert.match(f.version, version);
  assert.match(f.sha256, /^[a-f0-9]{64}$/);
  const win = f.target === formats[0];
  if (!win) assert.ok(Number.isInteger(f.revision) && f.revision >= 1 && f.revision <= 999999);
  const tag = (win ? 'typeerror-uptodown' : 'typeerror-linux') + '-v' + f.version;
  const names = [
    tag + '-windows-x64-10.exe',
    'typeerror_' + f.version + '-' + f.revision + '_amd64.deb',
    'typeerror-' + f.version + '-' + f.revision + '.x86_64.rpm',
    'typeerror-' + f.version + '-linux-x86_64.tar.gz'
  ];
  assert.equal(f.url, 'https://github.com/Djochrist/software-releases/releases/download/' + tag + '/' + names[formats.indexOf(f.target)]);
}

test('production API health', async () => {
  const body = await get('/api/health');
  assert.equal(body.status, 'ok');
  assert.equal(body.service, 'typeerror-api');
});

test('release metadata, official URLs and browser headers', async () => {
  const body = await get('/api/releases', true);
  assert.ok(['available','pending'].includes(body.status));
  assert.ok(['available','pending','unavailable'].includes(body.linuxStatus));
  assert.ok(Array.isArray(body.releases));
  assert.ok(body.releases.length <= formats.length);
  const targets = new Set();
  for (const f of body.releases) {
    verifyFile(f);
    assert.ok(!targets.has(f.target), 'Duplicate target');
    targets.add(f.target);
  }
  const win = body.releases.find(f => f.target === formats[0]) ?? null;
  assert.deepEqual(body.release, win);
  assert.equal(body.status, win ? 'available' : 'pending');
  if (body.linuxStatus === 'available') {
    for (const target of formats.slice(1)) assert.ok(targets.has(target));
  } else {
    for (const target of formats.slice(1)) assert.ok(!targets.has(target));
  }
});

test('aggregate download counts and browser headers', async () => {
  const body = await get('/api/downloads', true);
  assert.ok(body.counts && typeof body.counts === 'object' && !Array.isArray(body.counts));
  assert.ok(Object.hasOwn(body.counts, 'legacy'));
  for (const [key, count] of Object.entries(body.counts)) {
    assert.ok(['legacy', ...formats].includes(key));
    assert.ok(Number.isSafeInteger(count) && count >= 0);
  }
  assert.equal(typeof body.checkedAt, 'string');
  assert.ok(Number.isFinite(Date.parse(body.checkedAt)));
});
