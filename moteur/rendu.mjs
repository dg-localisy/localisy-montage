// Rendu Remotion : node rendu.mjs props.json (images|video) sortie
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const [, , propsPath, mode, sortie] = process.argv;
const props = JSON.parse(fs.readFileSync(propsPath, 'utf8'));
const dir = path.dirname(fileURLToPath(import.meta.url));   // gere les espaces dans les chemins

// Navigateur : celui de l'environnement (le telechargement de Remotion est bloque ici).
// MODE=chrome-for-testing -> bascule sur Chrome for Testing si le headless-shell plante.
const modeChrome = process.env.MODE_CHROME === 'chrome-for-testing' ? 'chrome-for-testing' : 'headless-shell';
// Sur le Mac (pas de /opt/pw-browsers) : Remotion utilise son propre navigateur (telecharge une fois).
const cheminEnv = modeChrome === 'chrome-for-testing' ? '/opt/pw-browsers/chromium' : '/opt/pw-browsers/chromium_headless_shell';
const browserExecutable = process.env.NAVIGATEUR || (fs.existsSync(cheminEnv) ? cheminEnv : null);
const chromiumOptions = {gl: process.platform === 'darwin' ? 'angle' : 'swangle', disableWebSecurity: false};

const serveUrl = await bundle({entryPoint: path.join(dir, 'src/index.ts'), publicDir: path.join(dir, 'public')});
const commun = {serveUrl, inputProps: props, browserExecutable, chromiumOptions, chromeMode: modeChrome, logLevel: 'warn'};
const composition = await selectComposition({...commun, id: 'Video'});

if (mode === 'images') {
  fs.mkdirSync(sortie, {recursive: true});
  for (const a of props.apercus) {
    const frame = Math.min(composition.durationInFrames - 1, Math.round(a.temps * props.fps));
    const out = path.join(sortie, `${a.nom}.png`);
    await renderStill({...commun, composition, frame, output: out, imageFormat: 'png', scale: 0.5});
    console.log('image', out);
  }
} else {
  let last = -1;
  await renderMedia({
    ...commun, composition, codec: 'h264', crf: 18, audioCodec: 'aac', outputLocation: sortie,
    concurrency: Number(process.env.CONCURRENCE || 4),
    onProgress: ({progress}) => { const p = Math.floor(progress * 10); if (p !== last) { last = p; console.log(`rendu ${p * 10} %`); } },
  });
  console.log('video', sortie);
}
