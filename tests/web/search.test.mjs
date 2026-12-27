// Search the generated catalog at an isolated local origin.
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

async function openCatalog(t) {
  const dir = mkdtempSync(join(tmpdir(), 'skill-search-'));
  let browser;
  t.after(async () => {
    await browser?.close();
    rmSync(dir, { recursive: true, force: true });
  });
  const script = fileURLToPath(new URL('../../scripts/generate-site.py', import.meta.url));
  execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'),
    [script, '--out', dir], { env: { ...process.env, PYTHONUTF8: '1' } });
  browser = await chromium.launch({ channel: process.env.PLAYTEST_CHANNEL });
  const hosted = await browser.newPage({ viewport: { width: 320, height: 640 } });
  hosted.setDefaultTimeout(4000);
  const base = 'https://example.test/workflows/';
  await hosted.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin !== 'https://example.test') return route.abort();
    const path = url.pathname.endsWith('/') ? url.pathname + 'index.html' : url.pathname;
    return route.fulfill({ path: join(dir, path) });
  });
  await hosted.goto(base);
  return hosted;
}

test('site search understands beginner questions, visual descriptions and technical terms', async t => {
  const hosted = await openCatalog(t);
  await hosted.locator('[data-search-open]:visible').first().click();
  const input = hosted.locator('[data-palette-input]');
  const first = hosted.locator('#pr-0 a');
  await first.waitFor();
  const catalog = await hosted.evaluate(async () => (await fetch('../search.json')).json());
  for (const skill of catalog.skills.concat(catalog.pages.filter(p => p.n === 'router'))) {
    await input.fill(skill.n);
    assert.equal(await first.getAttribute('href'), '../' + skill.u, skill.n);
  }
  for (const query of ['my game uses zzz_engine', 'elimination tournament']) {
    await input.fill(query);
    assert.equal(await first.count(), 0, query);
  }
  for (const [query, target] of [
    ['How do I make my first game?', 'workflows/game-loop/'],
    ['I’m a beginner, where should I start?', 'workflows/game-loop/'],
    ['I don’t code', 'workflows/game-loop/'],
    ["I don't know how to code", 'workflows/game-loop/'],
    ['I have never coded', 'workflows/game-loop/'],
    ['How to make a game in Godot?', 'godot/'],
    ['Make the water sparkle', 'disciplines/game-visuals/'],
    ['I want some cool sparkling effects', 'disciplines/game-visuals/'],
    ['Make the lake sparkle', 'disciplines/game-visuals/'],
    ['I want that global elimination lighting thing', 'disciplines/game-visuals/'],
    ['ray tracing', 'disciplines/game-visuals/'],
    ['my game lags', 'disciplines/performance-optimization/'],
    ['my jump feels floaty', 'genres/platformer/'],
    ['Go', 'ebitengine/ebitengine-game/'],
    ['GI', 'disciplines/game-visuals/'],
    ['Unity UI', 'disciplines/game-ui-ux/'],
    ['Godot UI', 'godot/godot-ui-control/'],
    ['Roblox UI', 'other-engines/roblox-ui/'],
    ['Game AI', 'disciplines/game-ai/'],
    ['C#', 'godot/godot-csharp/'],
    ['C++', 'unreal/unreal-cpp-gameplay/'],
    ['three.js', 'web-engines/threejs-'],
    ['Make a game from a prompt', 'workflows/game-loop/'],
    ['Choose a game engine', 'workflows/game-loop/'],
    ['game-loop', 'workflows/game-loop/'],
  ]) {
    await input.fill(query);
    assert.equal(await first.count(), 1, query);
    assert.ok((await first.getAttribute('href')).startsWith('../' + target), query);
  }
  await input.press('Enter');
  await hosted.waitForURL('**/workflows/game-loop/');
  assert.match(await hosted.locator('h1').innerText(), /Game Loop/i);
  assert.match(await hosted.title(), /Make a game with AI/);
  const description = await hosted.locator('meta[name="description"]').getAttribute('content');
  assert.match(description, /choose an engine, build, playtest and improve/);
});

test('the catalog installs the library while individual skills stay scoped', async t => {
  const hosted = await openCatalog(t);
  const base = 'https://example.test';
  const command = 'npx skills add gamedev-skills/awesome-gamedev-agent-skills';
  const install = hosted.locator('.install [data-copy]').first();
  for (const page of ['/', '/install/']) {
    await hosted.goto(base + page);
    assert.equal(await install.getAttribute('data-copy'), command + ' -y');
    assert.ok(await hosted.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  const zip = hosted.locator('.next a[download]');
  assert.equal(await zip.count(), 1);
  assert.equal(await zip.getAttribute('href'),
    'https://gamedev-skills.github.io/awesome-gamedev-agent-skills/downloads/gamedev-skills.zip');
  const { skills } = await hosted.evaluate(async () => (await fetch('../search.json')).json());
  for (const group of new Set(skills.map(skill => skill.u.split('/')[0]))) {
    await hosted.goto(base + '/' + group + '/');
    const expected = skills.filter(skill => skill.u.startsWith(group + '/')).map(skill => skill.n);
    const copied = await hosted.locator('.bundle-btn').getAttribute('data-copy');
    assert.equal(copied, command + ' --skill ' + expected.join(' ') + ' -y', group);
  }
  await hosted.goto(base + '/workflows/game-loop/');
  assert.equal(await install.getAttribute('data-copy'), command + ' --skill game-loop');
});
