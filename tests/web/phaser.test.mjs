// Run the code blocks themselves in Phaser, including assertions in the Verify sections.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { chromium } from 'playwright';

const require = createRequire(import.meta.url);
function examples(skill) {
  const file = new URL('../../skills/web-engines/' + skill + '/SKILL.md', import.meta.url);
  const source = readFileSync(file, 'utf8').replaceAll('\r\n', '\n');
  return heading => source.split(heading)[1].split('```js\n')[1].split('```')[0];
}
const core = examples('phaser-core');
const arcade = examples('phaser-arcade-physics');
const run = (page, source) => new Function('page', 'return (async () => {' + source + '})()')(page);

async function boot(t, source) {
  const browser = await chromium.launch({ channel: process.env.PLAYTEST_CHANNEL });
  t.after(() => browser.close());
  const page = await browser.newPage();
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', err => errors.push(err.message));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  await page.setContent('<div id="game"></div>');
  await page.addScriptTag({ path: require.resolve('phaser') });
  await page.addScriptTag({ content: source });
  await page.waitForFunction(() => window.game?.scene.isActive('play'));
  return { page, errors };
}

test('score syncs before first interaction and after restarting the HUD and the game', async t => {
  const play = core('### 2. A scene').replace(/^import .*$/gm, '').replace('export default ', '');
  const { page, errors } = await boot(t, `
    function createRun() { return { score: 7, playerX: 90 }; }
    function stepRun(state, { dir }, dt) { state.playerX += dir * dt * 120; }
    ${play}
    // Skip network loading in this fixture.
    PlayScene.prototype.preload = function () { if (!this.textures.exists('player')) this.textures.createCanvas('player', 16, 16); };
    class HudScene extends Phaser.Scene {
      constructor() { super('hud'); }
      ${core('### 3. Cross-scene')}
    }
    window.game = new Phaser.Game({ type: Phaser.CANVAS, width: 320, height: 180,
      audio: { noAudio: true }, scene: [PlayScene, HudScene] });
  `);
  await run(page, core('## Verify'));
  const score = () => page.evaluate(() => game.scene.getScene('hud').scoreText.text);
  assert.equal(await score(), 'Score: 7');
  for (let i = 0; i < 2; i++) {
    await page.evaluate(() => { game.scene.getScene('play').run.score++; });
    await page.waitForFunction(() => game.scene.getScene('hud').scoreText.text === 'Score: 8');
    await page.evaluate(() => {
      const hud = game.scene.getScene('hud');
      window.previous = hud.scoreText;
      hud.scene.restart();
    });
    await page.waitForFunction(() => game.scene.getScene('hud').scoreText !== window.previous);
    assert.equal(await score(), 'Score: 8');
    assert.equal(await page.evaluate(() => game.registry.events.listenerCount('changedata-score')), 1);
    await page.evaluate(() => { game.scene.getScene('play').scene.restart(); });
    await page.waitForFunction(() => game.scene.getScene('hud').scoreText.text === 'Score: 7');
  }
  assert.deepEqual(errors, []);
});

test('one takeoff per press, including holding the key through landing', async t => {
  const { page, errors } = await boot(t, `
    class PlayScene extends Phaser.Scene {
      constructor() { super('play'); }
      preload() {
        for (const [key,w,h] of [['ground',800,32],['player',32,40]]) {
          this.textures.createCanvas(key,w,h);
        }
        this.jumps = 0;
        this.events.on('postupdate', () => {
          const rising = this.player.body.velocity.y < 0;
          if (rising && !this.rising) this.jumps++;
          this.rising = rising;
        });
      }
      ${arcade('### 3. Platformer')}
    }
    ${arcade('### 1. Enable')}
    window.game = new Phaser.Game({ ...config, type: Phaser.CANVAS, audio: { noAudio: true } });
  `);
  await run(page, arcade('## Verify'));
  assert.equal(await page.evaluate(() => game.scene.getScene('play').jumps), 1);
  assert.deepEqual(errors, []);
});
