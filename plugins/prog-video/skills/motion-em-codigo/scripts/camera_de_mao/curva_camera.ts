// QA de suavidade da câmera "de mão" medida NA FONTE: a pose de cada quadro (poseEm) das cenas do filme e do teste.
// O fluxo óptico do vídeo final mistura a câmera com o que se mexe na tela (títulos subindo, água, animações), então
// aqui medimos a câmera sozinha: velocidade, aceleração e "jitter" (diferença de aceleração entre quadros vizinhos).
// Uso: node qa/curva_camera.mjs (gerado pelo esbuild a partir deste arquivo; ver qa/curva_camera.ps1)
import {AJUSTES_PADRAO, Ajustes, Chave, poseEm} from '../remotion/src/camera3d';
import {AJ_ANIMACOES, AJ_AVISOS, AJ_GANCHO, CAM_ANIMACOES, CAM_AVISOS, CAM_GANCHO} from '../remotion/src/cameras';
import {CHAVES_TESTE} from '../remotion/src/TesteCamera';

const FPS = 60, W = 1080;
function medir(nome: string, ch: Chave[], aj: Partial<Ajustes>, ini: number, fim: number) {
  const A = {...AJUSTES_PADRAO, ...aj};
  const p = [] as ReturnType<typeof poseEm>[];
  for (let f = ini; f <= fim; f++) p.push(poseEm(ch, f, A));
  // por quadro -> por segundo
  const d1 = (k: (q: (typeof p)[0]) => number) => p.slice(1).map((q, i) => (k(q) - k(p[i])) * FPS);
  const vx = d1((q) => q.ax / W * 100), vy = d1((q) => q.ay / W * 100), vr = d1((q) => q.roll), ve = d1((q) => Math.log(q.esc) * 100);
  const d2 = (v: number[]) => v.slice(1).map((x, i) => (x - v[i]) * FPS);
  const ax = d2(vx), ay = d2(vy), ar = d2(vr);
  const acLin = ax.map((x, i) => Math.hypot(x, ay[i]));
  const jit = (a: number[]) => d2(a).map(Math.abs); // variação da aceleração (jerk) por segundo
  const p95 = (a: number[]) => [...a].sort((x, y) => x - y)[Math.floor(a.length * 0.95)];
  const max = (a: number[]) => Math.max(...a.map(Math.abs));
  const r = (x: number, n = 1) => Number(x.toFixed(n));
  return {
    nome, quadros: p.length,
    giro_min_max_graus: [r(Math.min(...p.map((q) => q.roll))), r(Math.max(...p.map((q) => q.roll)))],
    giro_max_graus_s: r(max(vr)), deslize_max_pct_larg_s: r(max(vx.map((x, i) => Math.hypot(x, vy[i])))), aproximacao_max_pct_s: r(max(ve)),
    acel_linear_max_pct_larg_s2: r(max(acLin)), acel_angular_max_graus_s2: r(max(ar)),
    jerk_linear_p95: r(p95(jit(acLin))), jerk_angular_p95: r(p95(jit(ar))), jerk_angular_max: r(max(jit(ar))),
  };
}
const B = (n: number) => n * 30;
const res = [
  medir('teste-v2 (9 s)', CHAVES_TESTE, {}, 0, 539),
  medir('filme: gancho 0-6 s', CAM_GANCHO, AJ_GANCHO, 0, B(12) - 1),
  medir('filme: avisos 27-30 s', CAM_AVISOS, AJ_AVISOS, B(54) - 14, B(60) + 16),
  medir('filme: animações 34-40 s', CAM_ANIMACOES, AJ_ANIMACOES, B(68), B(80) - 1),
];
console.log(JSON.stringify(res, null, 1));
