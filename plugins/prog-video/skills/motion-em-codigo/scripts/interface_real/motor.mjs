// Motor de captura determinística a 60 fps das telas REAIS de um app HTML (Electron, pywebview, site), sem gravar a tela em tempo real.
//
// Como funciona (decisão de 17/11/2026, ver LEIA-ME.md):
// - Abre a página real do app num Chrome sem janela (playwright-core + Chrome instalado), com a ponte do Python
//   (window.pywebview.api) simulada e só DADOS DE EXEMPLO. Nada no app é alterado: o motor só lê os arquivos.
// - Relógio virtual: page.clock (Playwright) troca Date, performance.now, setTimeout/setInterval e
//   requestAnimationFrame por um relógio que só anda quando o motor manda (1/60 s por quadro).
// - Animações CSS e WAAPI (transições, @keyframes, el.animate) não seguem esse relógio; por isso, a cada quadro, o motor
//   pausa todas (document.getAnimations()) e põe cada uma no tempo virtual desde que nasceu.
// - Math.random vira um gerador com semente (mesmo resultado em toda execução).
// - Cada quadro sai em PNG com fundo transparente (omitBackground), no recorte pedido e na densidade pedida (dpr).
// Configuração por variável de ambiente: CAPTURA_UI (pasta com os .html do app, obrigatória), CHROME_PATH (opcional)
// e CAPTURA_PORTA (opcional). Ajuste o caminho do playwright-core abaixo para o seu projeto.
import { chromium } from '../remotion/node_modules/playwright-core/index.mjs';
import { mkdirSync, existsSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

// As páginas saem por um servidor local só de leitura (127.0.0.1): módulos ES (mapa.html importa o Mind Elixir) são
// bloqueados por CORS em file:// (lição de 17/11).
import http from 'node:http';
import { readFile } from 'node:fs/promises';
const PORTA = Number(process.env.CAPTURA_PORTA) || 47831; // CAPTURA_PORTA: outra porta para rodar capturas em paralelo
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const servidor = http.createServer(async (req, res) => {
  try {
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/^\/+/, '');
    const arq = path.resolve(UI_DIR(), rel);
    if (!arq.startsWith(path.resolve(UI_DIR()))) { res.writeHead(403).end(); return; }
    const dados = await readFile(arq);
    res.writeHead(200, { 'content-type': TIPOS[path.extname(arq).toLowerCase()] || 'application/octet-stream' }).end(dados);
  } catch { res.writeHead(404).end(); }
});
servidor.listen(PORTA, '127.0.0.1');
servidor.unref();
export const pagina = (arquivo, q = '') => `http://127.0.0.1:${PORTA}/${arquivo.split('/').map(encodeURIComponent).join('/')}${q}`;
const UI_DIR = () => UI;
const CHROME_PADRAO = { win32: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  darwin: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', linux: '/usr/bin/google-chrome' };
export const CHROME = process.env.CHROME_PATH || CHROME_PADRAO[process.platform] || CHROME_PADRAO.linux;
if (!process.env.CAPTURA_UI) {
  throw new Error('Defina CAPTURA_UI com a pasta dos .html do app (ex.: CAPTURA_UI=../app/ui node captura.mjs)');
}
export const UI = path.resolve(process.env.CAPTURA_UI).replace(/\\/g, '/');
export const FPS = 60;

// injetado ANTES dos scripts da página
function iniciarPagina({ semente, E, respostas }) {
  // aleatório com semente (mulberry32)
  let s = semente >>> 0;
  Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  window.__E = E;
  // respostas: { nome: "código JS de uma função (async) (...args) => valor" }
  const fixos = {};
  for (const [k, v] of Object.entries(respostas || {})) fixos[k] = (0, eval)(`(${v})`);
  if (!fixos.estado) fixos.estado = async () => JSON.parse(JSON.stringify(window.__E));
  window.pywebview = { api: new Proxy({}, { get: (_, k) => (k === 'then' ? undefined : fixos[k] || (async () => null)) }) };
  // controle das animações CSS/WAAPI pelo tempo virtual
  const nasc = new WeakMap();
  window.__animar = (agora, antes) => {
    for (const a of document.getAnimations()) {
      if (!nasc.has(a)) nasc.set(a, antes);
      try {
        a.pause();
        const dec = agora - nasc.get(a);
        const fim = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming().endTime : Infinity;
        if (Number.isFinite(fim) && dec >= fim) a.finish(); else a.currentTime = Math.max(0, dec);
      } catch { /* animação que já saiu do documento */ }
    }
  };
}

/**
 * @param {object} o
 * @param {string} o.nome         pasta de saída (captura/quadros/<nome>)
 * @param {string} o.url          página (file://) com parâmetros
 * @param {{width:number,height:number}} o.viewport  tamanho da página em px CSS
 * @param {number} o.dpr          densidade (3 = 3 px de imagem por px CSS)
 * @param {number} o.quadros      quantos quadros a 60 fps
 * @param {object} o.E            estado inicial que a página lê em api.estado()
 * @param {object} [o.respostas]  outras rotas da ponte simulada (código JS em texto)
 * @param {Array<{f:number, js:string}>} [o.acoes]  código rodado na página no início do quadro f
 * @param {number} [o.aquecer]    ms de relógio virtual antes do quadro 0 (a página carrega e se acomoda)
 * @param {string} [o.css]        CSS extra (só da captura: fundo transparente, etc.)
 * @param {number} [o.semente]
 * @param {{x:number,y:number,width:number,height:number}} [o.recorte]
 * @param {number} [o.de] [o.ate] quadros a gravar (para reprocessar só um trecho; o relógio anda igual)
 * @param {number} [o.passo]      grava só 1 a cada N quadros (catálogo/folha de contato; o relógio anda igual)
 */
export async function capturar(o) {
  // fileURLToPath: o pathname da URL vem com %20/%C3%A7 (lição de 17/11: criou uma pasta "1%20-%20Dev")
  const pastaReal = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'publico', 'quadros', o.nome);
  if (existsSync(pastaReal) && o.limpar !== false) rmSync(pastaReal, { recursive: true, force: true });
  mkdirSync(pastaReal, { recursive: true });
  const navegador = await chromium.launch({ executablePath: CHROME, headless: true, args: ['--font-render-hinting=none', '--force-color-profile=srgb', '--hide-scrollbars'] });
  const ctx = await navegador.newContext({ viewport: o.viewport, deviceScaleFactor: o.dpr, reducedMotion: 'no-preference', locale: 'pt-BR', timezoneId: 'America/Sao_Paulo' });
  const page = await ctx.newPage();
  const erros = [];
  page.on('pageerror', (e) => erros.push(String(e && e.message || e)));
  // LIÇÃO (17/11): clock.install sozinho deixa o tempo virtual correr junto com o real (cada print "comia" ~20 ms e a
  // água aprovada tocou 4x mais rápido). pauseAt congela; daí em diante só runFor anda.
  const T0 = new Date('2026-11-18T14:30:00-03:00').getTime();
  await page.clock.install({ time: T0 });
  await page.clock.pauseAt(T0 + 1000);
  await page.addInitScript(iniciarPagina, { semente: o.semente ?? 17, E: o.E || {}, respostas: o.respostas || {} });
  await page.goto(o.url);
  await page.addStyleTag({ content: 'html,body{background:transparent !important}' + (o.css || '') });
  if (o.antes) await page.evaluate(o.antes);
  let relogio = 0;
  const aquecer = o.aquecer ?? 2500;
  // aquece em passos de 1 quadro (rAF e timers rodam como de costume)
  for (let ms = 0; ms < aquecer; ms += 50) { await page.clock.runFor(50); relogio += 50; }
  await page.evaluate(([a, b]) => window.__animar(a, b), [relogio, relogio]);
  const de = o.de ?? 0, ate = o.ate ?? o.quadros;
  const t0 = relogio;
  let ultimo = 0;
  const medidas = {};
  const porQuadro = new Map();
  for (const a of o.acoes || []) { if (!porQuadro.has(a.f)) porQuadro.set(a.f, []); porQuadro.get(a.f).push(a.js); }
  for (let f = 0; f < o.quadros; f++) {
    for (const js of porQuadro.get(f) || []) await page.evaluate(js);
    const alvo = Math.round(((f + 1) * 1000) / FPS);
    const antes = t0 + ultimo;
    await page.clock.runFor(alvo - ultimo);
    ultimo = alvo;
    await page.evaluate(([a, b]) => window.__animar(a, b), [t0 + alvo, antes]);
    for (const m of (o.medir || []).filter((m) => m.f === f)) {
      medidas[m.nome] = await page.evaluate((sel) => { const el = document.querySelector(sel); if (!el) return null; const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }, m.sel);
    }
    if (f >= de && f < ate && (!o.passo || f % o.passo === 0)) {
      await page.screenshot({ path: path.join(pastaReal, `${String(f).padStart(4, '0')}.png`), omitBackground: true, clip: o.recorte, animations: 'allow', caret: 'hide' });
    }
    if (f % 60 === 0) process.stdout.write(`${o.nome}: ${f}/${o.quadros}\r`);
  }
  await navegador.close();
  if (Object.keys(medidas).length) writeFileSync(path.join(pastaReal, 'medidas.json'), JSON.stringify(medidas, null, 1));
  console.log(`${o.nome}: ${o.quadros} quadros em ${pastaReal}${erros.length ? `\n  erros da página: ${[...new Set(erros)].slice(0, 5).join(' | ')}` : ''}`);
  return { pasta: pastaReal, erros, total: readdirSync(pastaReal).length };
}
