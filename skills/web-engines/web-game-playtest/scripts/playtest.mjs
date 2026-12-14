#!/usr/bin/env node
// Run from a directory that already has Playwright. Plans are data, never evaluated as code.
import { lstat, mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { createHash, randomUUID } from 'node:crypto';
import { createRequire } from 'node:module';
import { basename, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const help = `Usage: node playtest.mjs URL_OR_PATH [--file] --plan PLAN.json --out NEW_DIRECTORY
       [--channel chrome|msedge] [--timeout-ms 10000] [--video]

Run from a directory with playwright or @playwright/test. Use a trusted loopback HTTP(S) URL or
pass --file with a path to a standalone HTML game for an offline run.
Holds and drags accept 1–10000 ms. Outputs viewport PNGs, plan.json and report.json.
--timeout-ms limits waits in the game. Browser startup has its own Playwright timeout.
Optional --video records a silent replay.webm using Playwright's FFmpeg.
Exit 0 on success, 1 on test or browser failure, 2 on invalid setup.

Example plan:
{"steps":[{"click":"#start"},{"press":"Space"},{"expectText":["#score","1"]},{"capture":"first"}]}
Optional viewport: [width,height], touch: true. Other steps:
visible: selector, click or tap: selector or [selector,xFraction,yFraction],
hold: [key,ms], holdTouch: [selector,xFraction,yFraction,ms], reload: true,
drag: {"path":["#start",["canvas",0.6,0.4],"#end"],"ms":800} (mouse or touch),
down / up: key, expectState: flat subset of render_game_to_text() JSON.
After the last action, include an expectation then a capture.`;

const text = v => typeof v === 'string' && v.trim().length > 0;
const object = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const point = v => text(v) || (Array.isArray(v) && v.length === 3 && text(v[0]) &&
  v.slice(1).every(n => Number.isFinite(n) && n >= 0 && n < 1));

const duration = ms => Number.isInteger(ms) && ms >= 1 && ms <= 10000;

function checkPlan(plan) {
  if (!object(plan) || !Array.isArray(plan.steps) ||
      Object.keys(plan).some(k => !['steps', 'viewport', 'touch'].includes(k))) {
    throw new Error('Expected an object with steps, optional viewport and touch');
  }
  const { viewport = [1280, 720], touch = false, steps } = plan;
  if (!Array.isArray(viewport) || viewport.length !== 2 ||
      !viewport.every(n => Number.isInteger(n) && n > 0 && n <= 4096) || typeof touch !== 'boolean') {
    throw new Error('Invalid viewport or touch setting');
  }
  const names = new Set();
  const held = new Set();
  let input = false, checked = false, captured = false;
  for (const [i, step] of steps.entries()) {
    const invalid = () => { throw new Error('Invalid step ' + (i + 1) + ': ' + JSON.stringify(step)); };
    if (!object(step) || Object.keys(step).length !== 1) invalid();
    const [[op, arg]] = Object.entries(step);
    // A passing earlier interaction cannot vouch for a later one. Releasing
    // a held key after an assertion is allowed before capturing the frame.
    if (['press', 'down', 'click', 'tap', 'hold', 'holdTouch', 'drag', 'reload'].includes(op)) checked = captured = false;
    switch (op) {
      case 'click': case 'tap':
        if (!point(arg) || (op === 'tap' && !touch)) invalid();
        input = true;
        break;
      case 'hold':
        if (!Array.isArray(arg) || arg.length !== 2 || !text(arg[0]) || held.has(arg[0]) || !duration(arg[1])) invalid();
        input = true;
        break;
      case 'holdTouch':
        if (!touch || !Array.isArray(arg) || arg.length !== 4 || !point(arg.slice(0, 3)) || !duration(arg[3])) invalid();
        input = true;
        break;
      case 'drag':
        if (!object(arg) || Object.keys(arg).length !== 2 || !duration(arg.ms) ||
            !Array.isArray(arg.path) || arg.path.length < 2 || arg.path.length > 64 || !arg.path.every(point)) invalid();
        input = true;
        break;
      case 'reload':
        if (arg !== true || held.size) invalid();
        break;
      case 'press': case 'down': case 'up':
        if (!text(arg) || (op === 'up' ? !held.delete(arg) : held.has(arg))) invalid();
        if (op === 'down') held.add(arg);
        input = true;
        break;
      case 'visible':
        if (!text(arg)) invalid();
        break;
      case 'expectText':
        if (!Array.isArray(arg) || arg.length !== 2 || !text(arg[0]) || typeof arg[1] !== 'string') invalid();
        checked = input;
        break;
      case 'expectState':
        if (!object(arg) || !Object.keys(arg).length ||
            !Object.values(arg).every(v => v === null || Number.isFinite(v) || ['string', 'boolean'].includes(typeof v))) invalid();
        checked = input;
        break;
      case 'capture':
        if (!text(arg) || !/^[a-z0-9][a-z0-9_-]{0,62}$/.test(arg) ||
            /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/.test(arg) || names.has(arg)) invalid();
        names.add(arg);
        captured = checked;
        break;
      default: invalid();
    }
  }
  if (held.size) throw new Error('Release held keys with up: ' + [...held].join(', '));
  if (!captured) throw new Error('After the final input, include expectText or expectState, then capture');
  return { steps, viewport: { width: viewport[0], height: viewport[1] }, hasTouch: touch };
}

async function locatePoint(page, [selector, x, y]) {
  const target = page.locator(selector);
  await target.waitFor({ state: 'visible' });
  const position = await target.evaluate((el, [x, y]) =>
    ({ x: el.clientWidth * x, y: el.clientHeight * y }), [x, y]);
  return { target, position };
}

// Resolve the entire route before pressing. A moving piece may obscure its destination
// during a drag. The initial trial scrolls and checks that the player can reach it.
async function gesture(page, path, ms, touch) {
  const nodes = await Promise.all(path.map(p =>
    text(p) ? { target: page.locator(p) } : locatePoint(page, p)));
  const { target, position } = nodes[0];
  await target[touch ? 'tap' : 'click']({ position, trial: true });
  const points = await Promise.all(nodes.map(({ target, position }) => target.evaluate((el, pos) => {
    const box = el.getBoundingClientRect();
    return {
      x: box.left + (pos ? el.clientLeft + pos.x : box.width / 2),
      y: box.top + (pos ? el.clientTop + pos.y : box.height / 2),
    };
  }, position)));
  const viewport = page.viewportSize();
  if (points.some(p => !(p.x >= 0 && p.x < viewport.width && p.y >= 0 && p.y < viewport.height))) {
    throw new Error('Gesture leaves the viewport. Pick a visible route.');
  }
  // Chromium exposes continuous finger contact through CDP. Playwright's tap has no duration.
  const session = touch ? await page.context().newCDPSession(page) : null;
  const send = (type, p) => session.send('Input.dispatchTouchEvent', { type, touchPoints: p ? [p] : [] });
  try {
    if (touch) await send('touchStart', points[0]);
    else {
      await page.mouse.move(points[0].x, points[0].y);
      await page.mouse.down();
    }
    const start = performance.now();
    if (points.length === 1) await page.waitForTimeout(ms);
    const segment = ms / Math.max(1, points.length - 1);
    const count = Math.ceil(segment / 33);
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1], b = points[i];
      for (let j = 1; j <= count; j++) {
        const t = j / count;
        const due = start + (i - 1 + t) * segment;
        const wait = due - performance.now();
        if (wait > 0) await page.waitForTimeout(wait); // timed motion, not a readiness check
        const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t;
        if (touch) await send('touchMove', { x, y });
        else await page.mouse.move(x, y);
      }
    }
    if (touch) await send('touchEnd');
    else await page.mouse.up();
  } finally {
    await session?.detach();
  }
}

async function perform(page, step, out, hasTouch) {
  const [[op, arg]] = Object.entries(step);
  switch (op) {
    case 'reload':
      await page.reload({ waitUntil: 'domcontentloaded' });
      return;
    case 'hold':
      return page.keyboard.press(arg[0], { delay: arg[1] });
    case 'holdTouch':
      return gesture(page, [arg.slice(0, 3)], arg[3], true);
    case 'drag':
      return gesture(page, arg.path, arg.ms, hasTouch);
    case 'down': case 'up': case 'press':
      return page.keyboard[op](arg);
    case 'visible':
      return page.locator(arg).waitFor({ state: 'visible' });
    case 'click': case 'tap': {
      if (typeof arg === 'string') return page.locator(arg)[op]();
      const { target, position } = await locatePoint(page, arg);
      return target[op]({ position });
    }
    case 'expectText': {
      const [selector, expected] = arg;
      const target = page.locator(selector);
      await target.waitFor({ state: 'visible' });
      await page.waitForFunction(([selector, expected]) => {
        const el = document.querySelector(selector);
        return el && el.getClientRects().length && getComputedStyle(el).visibility === 'visible'
          && (el.innerText ?? el.textContent)?.trim() === expected;
      }, [selector, expected]);
      return;
    }
    case 'expectState':
      await page.waitForFunction(expected => {
        if (typeof window.render_game_to_text !== 'function') return false;
        const state = JSON.parse(window.render_game_to_text());
        return Object.entries(expected).every(([k, v]) => Object.hasOwn(state, k) && state[k] === v);
      }, arg);
      return;
    case 'capture':
      await page.screenshot({ path: join(out, arg + '.png'), fullPage: false });
  }
}

async function run({ chromium, url, artifact, plan, out, channel, timeout, video }) {
  const { steps, viewport, hasTouch } = plan;
  const report = { schema: 'web-game-playtest/1', runId: randomUUID(), viewport, hasTouch,
    target: artifact ? artifact.name : url.origin + url.pathname,
    sha256: artifact?.sha256, plan: 'plan.json', channel: channel || 'chromium',
    completed: 0, captures: [], errors: [] };
  let browser, page;
  try {
    // A cold browser can take longer to start than any one step in the game.
    browser = await chromium.launch({ channel });
    report.browserVersion = browser.version();
    page = await browser.newPage({
      viewport, hasTouch, isMobile: hasTouch, acceptDownloads: false, offline: !!artifact,
      recordVideo: video ? { dir: out } : undefined,
    });
    page.setDefaultTimeout(timeout);
    if (artifact) {
      // Offline mode blocks HTTP, but the browser can still load files next to the HTML.
      page.context().on('request', request => {
        const resource = new URL(request.url());
        if (resource.protocol === 'file:' && resource.pathname !== url.pathname) {
          report.errors.push('Standalone game requested another file: ' + basename(resource.pathname));
        }
      });
    }
    page.on('pageerror', err => report.errors.push('Page error: ' + err.message));
    page.on('console', msg => {
      if (msg.type() === 'error') report.errors.push('Console: ' + msg.text());
    });
    page.on('response', res => {
      if (res.status() >= 400) report.errors.push(res.status() + ' ' + new URL(res.url()).pathname);
    });
    page.on('requestfailed', req => report.errors.push(
      new URL(req.url()).pathname + ' ' + req.failure()?.errorText));
    await page.goto(url.href, { waitUntil: 'domcontentloaded' });
    for (const step of steps) {
      await perform(page, step, out, hasTouch);
      report.completed++;
      if (step.capture) report.captures.push(step.capture + '.png');
    }
    if (artifact && await fingerprint(url) !== artifact.sha256) {
      report.errors.push('The HTML file changed during play. Run again on the final file.');
    }
  } catch (err) {
    report.errors.push(err.message);
    if (page && !page.isClosed()) {
      report.failedStep = steps[report.completed];
      await page.screenshot({ path: join(out, '_failure.png'), timeout: 2000 }).catch(() => {});
    }
  } finally {
    if (video && page) {
      try {
        const film = page.video();
        await page.context().close(); // wait for all frames to be flushed
        const path = await film.path();
        if (!(await lstat(path)).size) throw new Error('empty recording');
        await rename(path, join(out, 'replay.webm'));
        report.video = 'replay.webm';
      } catch (err) {
        report.errors.push('Video: ' + err.message);
      }
    }
    await browser?.close();
  }
  report.passed = !report.errors.length;
  const json = JSON.stringify(report, null, 2);
  await writeFile(join(out, 'report.json'), json + '\n', { flag: 'wx' });
  console.log(json);
  return report.passed ? 0 : 1;
}

async function fingerprint(url) {
  return createHash('sha256').update(await readFile(url)).digest('hex');
}

function localChromium() {
  const fromProject = createRequire(resolve('playtest.cjs'));
  for (const dependency of ['playwright', '@playwright/test']) {
    try {
      fromProject.resolve(dependency);
    } catch (error) {
      if (error.code === 'MODULE_NOT_FOUND') continue;
      throw error;
    }
    // Keep load errors from a broken installation visible.
    return fromProject(dependency).chromium;
  }
  throw new Error('Playwright was not found from ' + process.cwd() + '. Run this script from a trusted ' +
    'folder with playwright or @playwright/test installed. Pass absolute paths to the game, plan and output. ' +
    'You can also use a browser tool to run the same checks.');
}

async function setup() {
  const { values, positionals } = parseArgs({ allowPositionals: true, options: {
    file: { type: 'boolean' }, help: { type: 'boolean', short: 'h' }, plan: { type: 'string' }, out: { type: 'string' },
    channel: { type: 'string' }, 'timeout-ms': { type: 'string', default: '10000' }, video: { type: 'boolean' },
  } });
  if (values.help) { console.log(help); return; }
  const timeout = Number(values['timeout-ms']);
  if (positionals.length !== 1 || !values.plan || !values.out ||
      ![undefined, 'chrome', 'msedge'].includes(values.channel) ||
      !Number.isSafeInteger(timeout) || timeout <= 0 || timeout > 300000) throw new Error(help);
  let url, artifact;
  if (values.file) {
    const path = resolve(positionals[0]);
    if (/^[\\/]{2}/.test(path) || !/\.html?$/i.test(path) || !(await lstat(path)).isFile()) {
      throw new Error('Use --file with a local HTML file');
    }
    url = pathToFileURL(path);
    artifact = { name: basename(path), sha256: await fingerprint(url) };
  } else {
    url = new URL(positionals[0]);
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password ||
        !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
      throw new Error('Use an HTTP(S) loopback URL without credentials, or --file with a path');
    }
  }
  // Windows PowerShell writes a BOM for Set-Content -Encoding utf8.
  const source = (await readFile(values.plan, 'utf8')).replace(/^\uFEFF/, '');
  const plan = checkPlan(JSON.parse(source));
  const chromium = localChromium();
  await mkdir(values.out); // refuse existing paths, including symlinks
  await writeFile(join(values.out, 'plan.json'), source, { flag: 'wx' });
  return { chromium, url, artifact, plan, out: values.out, channel: values.channel, timeout, video: values.video };
}

try {
  const options = await setup();
  if (options) process.exitCode = await run(options);
} catch (err) {
  console.error(err.message);
  process.exitCode = 2;
}
