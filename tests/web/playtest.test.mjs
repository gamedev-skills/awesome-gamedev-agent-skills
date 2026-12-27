// Run the installed helper as a user would, with separate server, browser and output.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { once } from 'node:events';
import { createServer } from 'node:http';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const skill = new URL('../../skills/web-engines/web-game-playtest/', import.meta.url);
const runner = fileURLToPath(new URL('scripts/playtest.mjs', skill));
const pickup = JSON.parse((await readFile(new URL('SKILL.md', skill), 'utf8')).split('```json')[1].split('```')[0]);
const [phone, swipe] = [...(await readFile(new URL('references/browser-plans.md', skill), 'utf8'))
  .matchAll(/```json\r?\n([\s\S]*?)```/g)].map(m => JSON.parse(m[1]));

const game = `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"></head>
<body><button id="start">Start</button><span id="score">-</span><button id="retry">Retry</button>
<canvas width="300" height="200" style="display:block;background:teal"></canvas>
<script>
const score = document.querySelector('#score');
const canvas = document.querySelector('canvas');
let phase = 'ready';
window.render_game_to_text = () => JSON.stringify({phase, docked: phase === 'ready'});
document.querySelector('#start').onclick = () => { score.innerText = '0'; };
document.querySelector('#retry').onclick = () => { score.innerText = '0'; };
document.onkeydown = e => {
  if (e.key === 'ArrowRight' && score.innerText === '0') {
    score.innerText = '1';
    canvas.getContext('2d').fillRect(25, 25, 50, 50);
  }
};
canvas.onpointerdown = e => {
  if (e.pointerType === 'touch' && Math.abs(e.offsetX - 150) < 2 && Math.abs(e.offsetY - 150) < 2) {
    phase = 'sailing';
  }
};
if (location.search === '?broken') {
  console.error('lost-save');
  fetch('/missing.png');
  throw new Error('broken-route');
}
</script></body></html>`;

async function setup(t) {
  const root = await mkdtemp(join(tmpdir(), 'web game '));
  const server = createServer((req, res) => {
    if (req.url === '/missing.png') { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end(game);
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(async () => {
    server.close();
    await rm(root, { recursive: true, force: true });
  });
  const url = 'http://127.0.0.1:' + server.address().port;
  const out = join(root, 'captures');
  async function run(plan, target = url, flags = [], directory = out, cwd = fileURLToPath(new URL('.', import.meta.url))) {
    const file = join(root, 'test plan.json');
    await writeFile(file, (plan.touch ? '\uFEFF' : '') + JSON.stringify(plan));
    const args = [runner, ...flags, target, '--plan', file, '--out', directory];
    if (!flags.includes('--timeout-ms')) args.push('--timeout-ms', '5000');
    if (process.env.PLAYTEST_CHANNEL) args.push('--channel', process.env.PLAYTEST_CHANNEL);
    const child = spawn(process.execPath, args, { cwd });
    let output = '';
    for (const stream of [child.stdout, child.stderr]) stream.on('data', chunk => { output += chunk; });
    const [code] = await once(child, 'close');
    return { code, output };
  }
  return { run, url, out, root, report: async () => JSON.parse(await readFile(join(out, 'report.json'), 'utf8')) };
}

test('an isolated project gets setup advice and can use the Playwright Test export', async t => {
  const { run, root, url, out } = await setup(t);
  // Mask packages from any parent node_modules, then expose Chromium at the test package path.
  for (const dependency of ['playwright', '@playwright/test']) {
    const dir = join(root, 'node_modules', dependency);
    await mkdir(dir, { recursive: true });
    await writeFile(join(dir, 'package.json'), JSON.stringify({ exports: './index.cjs' }));
  }
  const missing = await run(pickup, url, [], out, root);
  assert.equal(missing.code, 2, missing.output);
  assert.match(missing.output, /Run this script from a trusted folder/);
  const installed = createRequire(import.meta.url).resolve('playwright');
  await writeFile(join(root, 'node_modules/@playwright/test/index.cjs'),
    'module.exports = { chromium: require(' + JSON.stringify(installed) + ').chromium };');
  const result = await run(pickup, url, [], out, root);
  assert.equal(result.code, 0, result.output);
});

test('published keyboard plan plays, retries, captures distinct frames and refuses reuse', async t => {
  const { run, report, out } = await setup(t);
  const { code, output } = await run(pickup);
  assert.equal(code, 0, output);
  const r = await report();
  assert.equal(r.passed, true);
  assert.equal(r.video, undefined);
  assert.equal(r.completed, pickup.steps.length);
  assert.deepEqual(r.captures, ['ready.png', 'pickup.png', 'reset.png']);
  assert.notDeepEqual(await readFile(join(out, 'ready.png')), await readFile(join(out, 'pickup.png')));
  assert.equal((await run(pickup)).code, 2);
  assert.deepEqual(await report(), r);
});

test('a short in-game timeout still lets a cold browser launch and record the failure', async t => {
  const { run, url, report } = await setup(t);
  const plan = { steps: [{ visible: '#missing' }, ...pickup.steps] };
  const result = await run(plan, url, ['--timeout-ms', '50']);
  assert.equal(result.code, 1, result.output);
  const r = await report();
  assert.ok(r.browserVersion, result.output);
  assert.equal(r.completed, 0);
  assert.match(r.errors.join(' '), /Timeout 50ms exceeded/);
});

test('touch plan taps the intended canvas point and sees a state transition', async t => {
  const { run, report, out } = await setup(t);
  const { code, output } = await run(phone);
  assert.equal(code, 0, output);
  const r = await report();
  assert.equal(r.hasTouch, true);
  assert.deepEqual(JSON.parse(await readFile(join(out, r.plan), 'utf8')), phone);
  const png = await readFile(join(out, 'underway.png'));
  assert.equal(png.readUInt32BE(16), 390);
  assert.equal(png.readUInt32BE(20), 844);
});

test('the published swipe hits the middle of a bordered canvas before releasing', async t => {
  const { run, root } = await setup(t);
  const target = join(root, 'swipe.html');
  await writeFile(target, `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
    <canvas width="300" height="200" style="touch-action:none;border:6px solid"></canvas>
    <output id="result">Ready</output><script>
    const board = document.querySelector('canvas');
    const near = (e, x, y) => Math.hypot(e.offsetX - x, e.offsetY - y) < 8;
    let active, passed;
    board.onpointerdown = e => { active = e.pointerType === 'touch' && near(e, 60, 140); };
    board.onpointermove = e => { if (active && near(e, 150, 60)) passed = true; };
    board.onpointerup = e => {
      if (passed && near(e, 240, 140)) document.querySelector('output').textContent = 'Connected';
    };
    </script>`);
  const { code, output } = await run(swipe, target, ['--file']);
  assert.equal(code, 0, output);
});

for (const touch of [false, true]) {
  test('drags through a sequence of targets by ' + (touch ? 'touch with video' : 'mouse'), async t => {
    const { run, report, out, root } = await setup(t);
    const target = join(root, 'path.html');
    // Check the order, including a revisit. Tapping each point separately must fail.
    await writeFile(target, `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
      <style>body{touch-action:none} main{display:grid;grid-template-columns:80px 80px;gap:25px}
      button{height:80px}</style>
      <main><button id="a">A</button><button id="b">B</button>
      <button id="c">C</button><button id="d">D</button></main>
      <output>ready</output>
      <script>
        const out = document.querySelector('output');
        let path = '';
        function track(event) {
          const id = document.elementFromPoint(event.clientX, event.clientY)?.id;
          if (id && !path.endsWith(id)) path += id;
        }
        document.onpointerdown = event => { path = ''; track(event); };
        document.onpointermove = track;
        document.onpointerup = event => { track(event); out.innerText = path; };
      </script>`);
    const path = ['#a', '#b', '#d', '#c', '#a', '#b'];
    const plan = { viewport: touch ? [390, 844] : [1280, 720], touch, steps: [
      { expectText: ['output', 'ready'] },
      { drag: { path, ms: 1200 } },
      { expectText: ['output', 'abdcab'] },
      { capture: 'path' },
    ] };
    const { code, output } = await run(plan, target, touch ? ['--file', '--video'] : ['--file']);
    assert.equal(code, 0, output);
    const result = await report();
    assert.equal(result.completed, 4);
    if (touch) {
      assert.equal(result.video, 'replay.webm');
      const film = await readFile(join(out, result.video));
      assert.equal(film.readUInt32BE(0), 0x1a45dfa3);
      assert.ok(film.length > 1024);
    }
  });
}

test('console errors, exceptions and HTTP failures invalidate a completed run', async t => {
  const { run, url, report } = await setup(t);
  const { code, output } = await run(pickup, url + '/?broken');
  assert.equal(code, 1, output);
  const r = await report();
  assert.equal(r.passed, false);
  assert.equal(r.target, url + '/'); // never copy URL parameters into the target
  assert.equal(r.completed, pickup.steps.length);
  for (const issue of ['lost-save', 'broken-route', '404 /missing.png']) {
    assert.ok(r.errors.some(line => line.includes(issue)), output);
  }
});

test('a canvas that ignores input fails the actual postcondition', async t => {
  const { run, report, out } = await setup(t);
  const wrong = structuredClone(phone);
  wrong.steps[2].tap[1] = 0.22;
  const { code, output } = await run(wrong, undefined, ['--video']);
  assert.equal(code, 1, output);
  const r = await report();
  assert.deepEqual(r.failedStep, phone.steps[3]);
  assert.equal(r.completed, 3);
  assert.equal((await readFile(join(out, r.video))).readUInt32BE(0), 0x1a45dfa3);
  assert.ok((await readFile(join(out, '_failure.png'))).length > 100);
});

test('reject nonlocal targets and unusable plans before starting a browser', async t => {
  const { run, out } = await setup(t);
  for (const url of ['file:///test', 'https://example.org', 'http://localhost.example.org', 'http://me@localhost']) {
    assert.equal((await run(phone, url)).code, 2);
  }
  for (const step of [{ capture: '../escape' }, { capture: 'underway' }, { eval: 'alert(1)' },
    { visible: '', click: 'a' }, { up: 'a' }, { down: 'a' }, { tap: ['canvas', 0, 1] }]) {
    assert.equal((await run({ ...phone, steps: [...phone.steps, step] })).code, 2);
  }
  for (const plan of [{ steps: [] }, { steps: [{ visible: 'canvas' }, { capture: 'only' }] },
    { ...phone, steps: [...phone.steps, { press: 'Space' }] },
    { ...phone, steps: [...phone.steps, { capture: 'con' }] },
    { ...phone, steps: [...phone.steps, { click: '#retry' }, { capture: 'oops' }] },
    { ...phone, touch: false }, { ...phone, viewport: [0, 1] },
    { ...phone, steps: [{ hold: ['Space', 0] }, ...phone.steps] },
    { ...phone, steps: [{ holdTouch: ['canvas', 0, 0.1, 10001] }, ...phone.steps] },
    { ...phone, steps: [{ drag: { path: ['canvas'], ms: 400 } }, ...phone.steps] },
    { ...phone, steps: [{ drag: { path: ['canvas', ['canvas', 1, 0.1]], ms: 400 } }, ...phone.steps] },
    { ...phone, steps: [{ drag: { path: ['a', 'b'], ms: -5 } }, ...phone.steps] },
    { ...phone, steps: [...phone.steps, { drag: { path: ['a', 'b'], ms: 215 } }] },
    { ...phone, steps: [...phone.steps, { reload: true }] },
    { steps: [{ holdTouch: ['canvas', 0.4, 0.5, 180] }, ...pickup.steps] },
    { steps: [{ reload: true }, { expectState: { done: true } }, { capture: 'no-input' }] }]) assert.equal((await run(plan)).code, 2);
  await assert.rejects(readFile(join(out, 'report.json')), { code: 'ENOENT' });
});

test('keyboard and touch holds release once and local progress survives a reload', async t => {
  const { run, report, root } = await setup(t);
  const target = join(root, 'night.html');
  await writeFile(target, `<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
    <button style="width:200px;height:100px;border:4px solid">Hold</button>
    <output></output><script>
    const button = document.querySelector('button'), out = document.querySelector('output');
    out.textContent = localStorage.getItem('progress') || '0';
    let start;
    function begin() { start = performance.now(); }
    function end() {
      if (performance.now() - start < 75) throw Error('hold too short');
      out.textContent = Number(out.textContent) + 1;
      localStorage.setItem('progress', out.textContent);
    }
    document.onkeydown = e => { if (e.code === 'Space') begin(); };
    document.onkeyup = end;
    button.onpointerdown = e => {
      if (e.pointerType !== 'touch' || Math.abs(e.offsetX - button.clientWidth / 4) > 2)
        throw Error('wrong point');
      begin();
    };
    button.onpointerup = end;
    </script>`);
  const plan = { viewport: [360, 640], touch: true, steps: [
    { expectText: ['output', '0'] },
    { hold: ['Space', 180] }, { expectText: ['output', '1'] },
    { holdTouch: ['button', 0.25, 0.5, 210] }, { expectText: ['output', '2'] },
    { reload: true }, { expectText: ['output', '2'] }, { capture: 'saved' },
  ] };
  const { code, output } = await run(plan, target, ['--file']);
  assert.equal(code, 0, output);
  assert.equal((await report()).completed, plan.steps.length);
});

test('standalone HTML mode records the shipped file hash and a replayable plan', async t => {
  const { run, report, out, root } = await setup(t);
  const target = join(root, 'Input Probe.html');
  const html = Buffer.from(game);
  await writeFile(target, html);
  const plan = pickup;
  const { code, output } = await run(plan, target, ['--file']);
  assert.equal(code, 0, output);
  const r = await report();
  assert.equal(r.target, 'Input Probe.html');
  assert.equal(r.sha256, createHash('sha256').update(html).digest('hex'));
  assert.deepEqual(JSON.parse(await readFile(join(out, r.plan), 'utf8')), plan);
  assert.ok(r.browserVersion);
});

test('Game Loop reopens a standalone file and finishes only on a fresh replay', async t => {
  const { root, run, out } = await setup(t);
  const path = new URL('../../skills/workflows/game-loop/scripts/game_loop.py', import.meta.url);
  const python = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
  const journal = (action, ...options) => JSON.parse(execFileSync(python,
    [fileURLToPath(path), action, join(root, 'progress'), ...options],
    { cwd: root, encoding: 'utf8', stdio: 'pipe', timeout: 10000 }));
  const target = join(root, 'Input Probe.html');
  const html = Buffer.from(game);
  await writeFile(target, html);
  const plan = pickup;
  const before = await run(plan, target, ['--file']);
  assert.equal(before.code, 0, before.output);
  const first = join(out, 'report.json');
  const start = journal('start', '--brief', 'Test the input and reset sequence', '--evidence', 'Input and reset verified',
    '--effort', 'ultra', '--passes', '1', '--web-report', first, '--artifact', target, '--snapshot');
  assert.equal(start.remaining, 1);
  assert.deepEqual(journal('status', '--artifact', target), start);
  await writeFile(target, 'an untested change');
  assert.throws(() => journal('status', '--artifact', target), /artifact differs/);
  const recovered = join(root, 'recovered.html');
  const backup = journal('export', '--out', recovered);
  assert.equal(backup.best_sha256, start.best_sha256);
  assert.equal(await readFile(target, 'utf8'), 'an untested change');
  assert.deepEqual(await readFile(recovered), html);
  const checks = ['--play', 'Right arrow increments the counter', '--replay', 'Retry resets the counter', '--presentation',
    'Before and after frames captured', '--challenge', 'Full route', '--health', 'Clean browser log'];
  assert.throws(() => journal('finish', ...checks, '--web-report', first), /already been used/);
  const fresh = join(root, 'replay');
  const replay = JSON.parse(await readFile(join(out, 'plan.json'), 'utf8'));
  const after = await run(replay, recovered, ['--file'], fresh);
  assert.equal(after.code, 0, after.output);
  const finished = journal('finish', ...checks, '--web-report', join(fresh, 'report.json'), '--artifact', recovered);
  assert.equal(finished.phase, 'finished');
  assert.equal(finished.best_sha256, start.best_sha256);
  assert.equal(finished.best_artifact, backup.exported);
  assert.equal(finished.best_snapshot, start.best_snapshot);
});

test('standalone HTML cannot silently rely on a running server', async t => {
  const { run, report, url, root } = await setup(t);
  const target = join(root, 'online.html');
  await writeFile(target, game.replace('<body>', '<body><img src="' + url + '/network">'));
  const { code, output } = await run(pickup, target, ['--file']);
  assert.equal(code, 1, output);
  assert.ok((await report()).errors.some(e => e.includes('/network')), output);
});

test('offline play flags a game that only works beside another local file', async t => {
  const { run, report, root } = await setup(t);
  const target = join(root, 'local.html');
  await writeFile(join(root, 'palette.css'), 'body { color: teal }');
  await writeFile(target, game.replace('<head>', '<head><link rel="stylesheet" href="palette.css">'));
  const { code, output } = await run(pickup, target, ['--file']);
  assert.equal(code, 1, output);
  const result = await report();
  assert.equal(result.completed, pickup.steps.length);
  assert.ok(result.errors.some(e => e.endsWith('another file: palette.css')), output);
});
