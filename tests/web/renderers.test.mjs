// Exercise the published examples against pinned, local distributions. No CDN.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { once } from 'node:events';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { chromium } from 'playwright';

function examples(name) {
  const path = new URL('../../skills/web-engines/' + name + '/SKILL.md', import.meta.url);
  const markdown = readFileSync(path, 'utf8').replaceAll('\r\n', '\n');
  return heading => markdown.split(heading)[1].split('```js\n')[1].split('```')[0];
}
const three = examples('threejs-scene-setup');
const pixi = examples('pixijs-rendering');

async function fixture(t, source) {
  const root = await mkdtemp(join(tmpdir(), 'game-render-'));
  const files = {
    '/three.module.js': 'three/build/three.module.js',
    '/three.core.js': 'three/build/three.core.js',
    '/pixi.mjs': 'pixi.js/dist/pixi.min.mjs',
  };
  const server = createServer((req, res) => {
    if (req.url === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(`<!doctype html><link rel="icon" href="data:,"><style>body {margin:0}</style>
        <script type="importmap">{"imports":{"three":"/three.module.js","pixi.js":"/pixi.mjs"}}</script>
        <body>` + source);
    } else if (Object.hasOwn(files, req.url)) {
      res.writeHead(200, { 'Content-Type': 'text/javascript' });
      res.end(readFileSync(new URL('./node_modules/' + files[req.url], import.meta.url)));
    } else if (req.url === '/assets/bunny.png') {
      res.writeHead(200, { 'Content-Type': 'image/png' });
      res.end(readFileSync(new URL('../../scripts/site/art/favicon-32.png', import.meta.url)));
    } else {
      res.writeHead(404).end();
    }
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(async () => {
    server.close();
    await rm(root, { recursive: true, force: true });
  });
  const url = 'http://127.0.0.1:' + server.address().port;
  async function smoke(example) {
    // The script lives outside node_modules. Resolve its only import here.
    const script = example('## Verify').replace("'playwright'", JSON.stringify(import.meta.resolve('playwright')));
    await writeFile(join(root, 'smoke.mjs'), script);
    const { stdout } = await promisify(execFile)(process.execPath, ['smoke.mjs', url], { cwd: root, timeout: 45000 });
    const result = JSON.parse(stdout);
    assert.deepEqual(result.errors, []);
    return result;
  }
  return { url, smoke, capture: name => readFile(join(root, name)) };
}

test('three.js renders an animated cube again after a WebGL context loss', async t => {
  const scene = [2, 3, 4].map(n => three('### ' + n + '.')).join('\n');
  const { smoke, capture } = await fixture(t, '<canvas id="c"></canvas><script type="module">' + scene + '</script>');
  await smoke(three);
  const before = await capture('smoke.png');
  const after = await capture('smoke-restored.png');
  assert.notDeepEqual(before, after, 'animated scene should advance after the restore');
});

test('three.js import paths and CDN links in the skills exist in the pinned release', () => {
  const { version } = JSON.parse(readFileSync(new URL('./node_modules/three/package.json', import.meta.url)));
  const skills = new URL('../../skills/', import.meta.url);
  const addons = new Set();
  for (const file of readdirSync(skills, { recursive: true }).filter(name => name.endsWith('.md'))) {
    const text = readFileSync(new URL(file.replaceAll('\\', '/'), skills), 'utf8');
    for (const [, path] of text.matchAll(/three\/addons\/([\w/.-]+\.js)/g)) addons.add(path);
    for (const [, pin] of text.matchAll(/npm\/three@([\d.]+)\//g)) assert.equal(pin, version, file);
  }
  assert.ok(addons.size > 5, 'expected the skills to import addons');
  for (const path of addons) {
    assert.ok(existsSync(new URL('./node_modules/three/examples/jsm/' + path, import.meta.url)), path);
  }
});

test('three.js ambient and hemisphere lights reflect on metal, as the lighting skill says', async t => {
  const { url } = await fixture(t, `<script type="module">
    import * as THREE from 'three';
    const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
    renderer.setSize(64, 64);
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 10);
    camera.position.z = 3;
    const metal = new THREE.MeshStandardMaterial({ metalness: 1, roughness: 0.4 });
    window.centre = light => {
      const scene = new THREE.Scene();
      scene.add(new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), metal));
      if (light) scene.add(new THREE[light](0xffffff, 1));
      renderer.render(scene, camera);
      const gl = renderer.getContext(), pixel = new Uint8Array(4);
      gl.readPixels(32, 32, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      return pixel[1];
    };
  </script>`);
  const browser = await chromium.launch({ channel: process.env.PLAYTEST_CHANNEL });
  t.after(() => browser.close());
  const page = await browser.newPage();
  await page.goto(url);
  await page.waitForFunction(() => window.centre);
  assert.equal(await page.evaluate(() => centre()), 0, 'no light and no environment');
  assert.ok(await page.evaluate(() => centre('AmbientLight')) > 50);
  assert.ok(await page.evaluate(() => centre('HemisphereLight')) > 50);
});

const sprite = '<script type="module">' + pixi('### 1. Async') + `
  import { Container } from 'pixi.js';
  const world = new Container();
  world.position.set(40, 20);
  world.scale.set(2);
  app.stage.addChild(world);
  world.addChild(bunny);
  bunny.position.set(60, 40);
  bunny.width = bunny.height = 32;
` + pixi('### 4. Pointer') + `
  window.bunny = bunny;
  window.removeDrag = removeDrag;
</script>`;

test('PixiJS waits for a loaded stage and advancing ticker', async t => {
  const { smoke } = await fixture(t, sprite);
  const result = await smoke(pixi);
  assert.equal(result.tickerRunning, true);
  assert.equal(result.stageChildren, 1);
  assert.ok(result.canvasSize.every(value => value > 0));
});

test('PixiJS keeps the grab point in a transformed world and stops dragging after release', async t => {
  const { url } = await fixture(t, sprite);
  const browser = await chromium.launch({ channel: process.env.PLAYTEST_CHANNEL });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 480, height: 320 }, hasTouch: true });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(url);
  await page.waitForFunction(() => window.bunny && app.ticker.lastTime > 0);
  const pos = () => page.evaluate(() => [bunny.x, bunny.y]);
  await page.mouse.move(172, 110); // grab 12px right and 10px below the centre
  await page.mouse.down();
  await page.mouse.move(292, 150);
  assert.deepEqual(await pos(), [120, 60]);
  await page.mouse.up();
  await page.mouse.move(348, 188);
  assert.deepEqual(await pos(), [120, 60]);
  await page.mouse.move(280, 140);
  await page.mouse.down();
  await page.evaluate(() => window.dispatchEvent(new Event('blur')));
  await page.mouse.move(330, 190);
  await page.mouse.up();
  assert.deepEqual(await pos(), [120, 60]);
  // The second finger must neither steal the drag nor move it on its own.
  const cdp = await page.context().newCDPSession(page);
  const touch = async (type, ...touchPoints) => {
    await cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
    // Let coalesced touch moves reach Pixi before measuring the sprite.
    await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  };
  const finger = { id: 1, x: 280, y: 140 };
  await touch('touchStart', finger);
  await touch('touchStart', finger, { id: 2, x: 286, y: 142 });
  await touch('touchMove', finger, { id: 2, x: 390, y: 180 });
  assert.deepEqual(await pos(), [120, 60]);
  await touch('touchMove', { id: 1, x: 330, y: 120 }, { id: 2, x: 390, y: 180 });
  assert.deepEqual(await pos(), [145, 50]);
  await touch('touchCancel');
  await touch('touchStart', { id: 3, x: 330, y: 120 });
  await touch('touchMove', { id: 3, x: 270, y: 100 });
  await touch('touchEnd');
  assert.deepEqual(await pos(), [115, 40]);
  await page.evaluate(() => removeDrag());
  assert.deepEqual(errors, []);
});
