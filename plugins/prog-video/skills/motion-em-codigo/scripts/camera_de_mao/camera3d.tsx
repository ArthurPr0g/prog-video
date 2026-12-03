// Câmera "de mão" em código (v9, 18/11/2026; referência: vídeo de celular gravado na mão).
// A tela do notebook é um plano 3D (CSS 3D com perspectiva) com a interface real dentro; a câmera gira, inclina,
// desliza e se aproxima em gestos longos de jerk mínimo (partida e freada lisas, sem quique), com deriva lenta de mão estabilizada (suave e profissional > realismo do tremor), profundidade de campo
// (faixa de foco na barrinha com transição gradual e "respiração"), borrão de movimento de verdade (média de vários
// instantes por quadro quando a câmera anda rápido), reflexo do escritório no vidro, brilho e vinheta.
// Fundo: 'escritorio' (opção 2a: notebook numa sala clara bem desfocada) ou 'grafite' (2b: tela flutuando no escuro).
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {clamp, FPS} from './lib';

export type Ajustes = {
  fundo: 'escritorio' | 'grafite';
  amplitude: number; // multiplica giro, deslize e aproximação (1 = como desenhado)
  tremor: number;    // multiplica a deriva de mão estabilizada (1 = quase imperceptível, como gimbal; 0 = sem)
  desfoque: number;  // multiplica a profundidade de campo (0 = tudo nítido)
  borrao: number;    // multiplica o borrão de movimento (0 = sem)
  grao: number;      // granulação (0 = sem)
  focoMeia: number;  // meia altura da faixa nítida em px (perto da barrinha), antes da respiração
  focoY: number;     // desloca o centro do foco para baixo da barrinha (px; ex.: avisos que descem dela)
};
export const AJUSTES_PADRAO: Ajustes = {fundo: 'escritorio', amplitude: 1, tremor: 1, desfoque: 1, borrao: 1, grao: 1, focoMeia: 95, focoY: 0};

// pose: onde a barrinha aparece no quadro (ax, ay), giro (roll), inclinação da tela (pitch: quanto o topo "foge"),
// guinada (yaw), aproximação (esc) e foco extra (0 = no foco; >0 = câmera "caçando" foco)
export type Pose = {ax: number; ay: number; roll: number; pitch: number; yaw: number; esc: number; caca: number};
// [quadro em que o gesto TERMINA, pose alvo, duração do gesto em quadros (padrão: 1,3 x o intervalo desde a chave
// anterior, para o gesto seguinte começar antes do anterior parar: a câmera nunca "estaciona" entre chaves)]
export type Chave = [number, Partial<Pose>] | [number, Partial<Pose>, number];

const BASE: Pose = {ax: 540, ay: 700, roll: 0, pitch: 52, yaw: 0, esc: 1, caca: 0};

// curva de jerk mínimo (quíntica): velocidade E aceleração começam e terminam em zero -> sem tranco na partida nem
// na freada (easeInOutCubic tem salto de aceleração no meio; Catmull-Rom tem salto de aceleração em cada chave)
export const jerkMin = (x: number) => {
  const t = clamp(x, 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
};

// cada chave vira um gesto (delta da propriedade) com curva de jerk mínimo; gestos sobrepostos somam e continuam
// lisos (soma de curvas C2 é C2). Propriedade ausente na chave = continua o valor anterior.
function trilho(ch: Chave[], f: number, k: keyof Pose): number {
  let prev = (ch[0][1][k] ?? BASE[k]) as number;
  let v = prev;
  for (let i = 1; i < ch.length; i++) {
    const [q, p, d] = ch[i];
    const alvo = (p[k] ?? prev) as number;
    const dur = d ?? Math.max(1, (q - ch[i - 1][0]) * 1.3);
    v += (alvo - prev) * jerkMin((f - (q - dur)) / dur);
    prev = alvo;
  }
  return v;
}

// deriva de mão estabilizada (gimbal/steadicam): só frequências baixas (0,2 a 0,6 Hz), amplitude mínima, nenhuma
// componente quadro a quadro. Senos com frequências incomensuráveis e fase pela semente: nunca repete visivelmente.
function deriva(t: number, s: number) {
  const f = [0.21, 0.34, 0.57];
  const a = [1, 0.55, 0.25];
  let v = 0;
  for (let i = 0; i < f.length; i++) v += a[i] * Math.sin(2 * Math.PI * f[i] * t + s * (i * 1.7 + 0.9) + i * i);
  return v / 1.8; // pico ~1
}

export function poseEm(ch: Chave[], f: number, aj: Ajustes): Pose {
  const g = (k: keyof Pose) => trilho(ch, f, k);
  const t = f / FPS;
  const A = aj.amplitude, T = aj.tremor;
  const p: Pose = {
    ax: BASE.ax + (g('ax') - BASE.ax) * A, ay: BASE.ay + (g('ay') - BASE.ay) * A, roll: g('roll') * A,
    pitch: g('pitch'), yaw: g('yaw') * A, esc: 1 + (g('esc') - 1) * A, caca: g('caca'),
  };
  // tremor = 1: translação até ~0,3 % do quadro (3 px) e giro até ~0,25°
  p.ax += T * 3.2 * deriva(t, 1);
  p.ay += T * 3.6 * deriva(t, 2);
  p.roll += T * 0.25 * deriva(t, 3);
  p.pitch += T * 0.2 * deriva(t, 4);
  p.yaw += T * 0.15 * deriva(t, 5);
  return p;
}
// velocidade aparente da câmera (px por quadro, aproximada) para decidir quantos instantes misturar no borrão
function velocidade(ch: Chave[], f: number, aj: Ajustes) {
  const a = poseEm(ch, f - 0.5, aj), b = poseEm(ch, f + 0.5, aj);
  return Math.hypot(b.ax - a.ax, b.ay - a.ay) + Math.abs(b.roll - a.roll) * 14 + Math.abs(b.esc - a.esc) * 900 + Math.abs(b.yaw - a.yaw) * 10;
}

// ------------------------------------------------------------------ notebook (tampa com a tela)
export const S = 3;
export const ESCALA = 1.75; // tamanho do notebook no quadro (a barrinha fica com ~500 px na distância de foco)               // px do plano por px CSS da tela da Lia
export const TELA = {w: 640, h: 560}; // px CSS da tela visível
const BORDA = {topo: 34, lado: 18}; // px CSS da moldura (a de cima tem a webcam)

const Notebook: React.FC<{conteudo: React.ReactNode; pose: Pose; aj: Ajustes}> = ({conteudo, pose, aj}) => {
  const lw = (TELA.w + BORDA.lado * 2) * S, lh = (TELA.h + BORDA.topo) * S;
  const ox = lw / 2, oy = BORDA.topo * S; // a âncora (topo central da tela) fica na origem do giro
  return (
    <div style={{position: 'absolute', left: -ox, top: -oy, width: lw, height: lh}}>
      {/* tampa: plástico preto fosco com borda de alumínio escovado (luz vindo de cima, da janela e do teto) */}
      <div style={{position: 'absolute', inset: 0, borderRadius: `${22 * S}px ${22 * S}px 0 0`,
        background: 'linear-gradient(180deg, #2c2e33 0%, #121316 3%, #0b0c0e 40%)',
        boxShadow: `0 0 0 ${1.2 * S}px #6b6f76, 0 0 0 ${2.2 * S}px #2a2c30, 0 ${-3 * S}px ${10 * S}px rgba(255,255,255,0.25)`}} />
      {/* brilho da aresta de cima (o alumínio pega a luz do teto) */}
      <div style={{position: 'absolute', left: 30 * S, right: 30 * S, top: -1.2 * S, height: 1.6 * S, borderRadius: S,
        background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.75) 30%, rgba(255,255,255,0.35) 70%, transparent)'}} />
      {/* webcam: lente escura com anel e um reflexo */}
      <div style={{position: 'absolute', left: ox - 4.5 * S, top: (BORDA.topo / 2 - 4.5) * S, width: 9 * S, height: 9 * S, borderRadius: '50%',
        background: 'radial-gradient(circle at 38% 35%, #5a6a8a 0 8%, #0a0b10 30%, #020203 70%)', boxShadow: `0 0 0 ${1.3 * S}px #1d1f24, inset 0 0 ${2 * S}px rgba(0,0,0,0.9)`}} />
      <div style={{position: 'absolute', left: ox + 12 * S, top: (BORDA.topo / 2 - 1) * S, width: 2 * S, height: 2 * S, borderRadius: '50%', background: '#1c2a1c'}} />
      {/* tela: a interface real (em px CSS da Lia, escala S) */}
      <div style={{position: 'absolute', left: BORDA.lado * S, top: oy, width: TELA.w * S, height: TELA.h * S, overflow: 'hidden', background: '#111215'}}>
        <div style={{position: 'absolute', left: (TELA.w / 2) * S, top: 0, width: 0, height: 0, transform: `scale(${S})`, transformOrigin: '0 0'}}>{conteudo}</div>
        {/* vidro: reflexo do escritório (anda ao contrário da câmera) e uma faixa de luz do teto */}
        <Img src={staticFile('cenario/escritorio_reflexo.png')} style={{position: 'absolute', left: -200 - pose.yaw * 30 - (pose.ax - 540) * 0.6, top: -300 + pose.roll * 8,
          width: TELA.w * S + 400, height: TELA.h * S + 600, opacity: aj.fundo === 'escritorio' ? 0.09 : 0.05, mixBlendMode: 'screen'}} />
        <div style={{position: 'absolute', inset: 0, mixBlendMode: 'screen',
          background: `linear-gradient(${172 + pose.roll * 0.6}deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0.02) 18%, transparent 30%, transparent 62%, rgba(255,255,255,0.035) 74%, transparent 86%)`}} />
      </div>
    </div>
  );
};

// a cena vista por UMA pose: fundo + notebook em perspectiva (a barrinha fica presa em ax, ay)
const Vista: React.FC<{pose: Pose; conteudo: React.ReactNode; aj: Ajustes; fundoVisivel: boolean}> = ({pose, conteudo, aj, fundoVisivel}) => {
  const persp = 1150 / pose.esc;
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      {fundoVisivel ? <Fundo pose={pose} aj={aj} /> : null}
      <AbsoluteFill style={{perspective: `${persp}px`, perspectiveOrigin: `${pose.ax}px ${pose.ay}px`}}>
        <div style={{position: 'absolute', left: pose.ax, top: pose.ay, width: 0, height: 0, transformStyle: 'preserve-3d',
          transform: `rotateZ(${pose.roll}deg) rotateX(${pose.pitch}deg) rotateY(${pose.yaw}deg) scale(${pose.esc * ESCALA})`}}>
          <Notebook conteudo={conteudo} pose={pose} aj={aj} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Fundo: React.FC<{pose: Pose; aj: Ajustes}> = ({pose, aj}) => {
  if (aj.fundo === 'grafite') {
    // grafite do filme (#050608 nas bordas, para emendar sem degrau nas cenas 2D) com duas luzes muito desfocadas ao
    // fundo (pérola e esmeralda, as cores da marca) que andam com paralaxe: dá profundidade sem virar "cenário"
    const px = -(pose.ax - 540) * 0.18 - pose.yaw * 5, py = -(pose.ay - 700) * 0.15;
    return (
      <AbsoluteFill style={{background: 'radial-gradient(120% 80% at 50% 30%, #25262b 0%, #121316 45%, #050608 100%)'}}>
        <AbsoluteFill style={{transform: `translate(${px}px, ${py}px) rotate(${pose.roll * 0.6}deg)`, transformOrigin: '540px 700px'}}>
          <div style={{position: 'absolute', left: -120, top: 120, width: 760, height: 520, borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(232,230,255,0.10), rgba(232,230,255,0))'}} />
          <div style={{position: 'absolute', left: 620, top: 40, width: 640, height: 460, borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(0,214,112,0.07), rgba(0,214,112,0))'}} />
        </AbsoluteFill>
      </AbsoluteFill>
    );
  }
  // a sala fica longe: anda pouco (paralaxe) e gira junto com a câmera
  const w = 1800, h = 2400;
  return (
    <AbsoluteFill>
      <Img src={staticFile('cenario/escritorio.png')} style={{position: 'absolute', left: 540 - w / 2 - (pose.ax - 540) * 0.25 - pose.yaw * 6, top: 700 - h * 0.62 - (pose.ay - 700) * 0.2,
        width: w, height: h, transform: `rotate(${pose.roll}deg) scale(${1.05 + (pose.esc - 1) * 0.15})`, transformOrigin: `${w / 2}px ${h * 0.62}px`}} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ câmera completa: foco, borrão, brilho, vinheta, grão
export const CameraDeMao: React.FC<{f: number; chaves: Chave[]; conteudo: React.ReactNode; aj?: Partial<Ajustes>}> = ({f, chaves, conteudo, aj: ajParcial}) => {
  const aj = {...AJUSTES_PADRAO, ...ajParcial};
  const vel = velocidade(chaves, f, aj);
  // borrão de movimento: obturador de 180° (meio quadro); mais instantes quanto mais rápido
  const n = aj.borrao <= 0 ? 1 : Math.max(1, Math.min(10, Math.round(vel * aj.borrao / 3)));
  const instantes = Array.from({length: n}, (_, i) => (n === 1 ? f : f + (i / (n - 1) - 0.5) * 0.5));
  const pose0 = poseEm(chaves, f, aj);
  // profundidade de campo: faixa nítida em volta da barrinha, inclinada com o giro; respira devagar e "caça" foco
  const resp = 0.5 + 0.5 * Math.sin((f / FPS) * 2 * Math.PI * 0.21);
  const blur = aj.desfoque * (7 + 2.5 * resp + 14 * pose0.caca);
  const meia = (aj.focoMeia + 40 * (1 - resp)) * pose0.esc * (1 - Math.min(0.6, pose0.caca)); // meia altura da faixa nítida (px)
  const transicao = 260 * pose0.esc;
  // gradiente ao longo do "vertical" da câmera (de cima para baixo, girando com ela): a tela inclinada (pitch) fica
  // nítida numa faixa horizontal em volta da barrinha. (Até o teste v2 era roll + 90, uma faixa VERTICAL: corrigido.)
  const ang = pose0.roll + 180;
  const W = 1080, H = 1920;
  const rad = (ang * Math.PI) / 180;
  const L = Math.abs(W * Math.sin(rad)) + Math.abs(H * Math.cos(rad));
  const proj = (pose0.ax - W / 2) * Math.sin(rad) - (pose0.ay - H / 2) * Math.cos(rad) + L / 2 + aj.focoY * pose0.esc;
  const pct = (px: number) => `${(clamp((proj + px) / L, 0, 1) * 100).toFixed(2)}%`;
  const masc = `linear-gradient(${ang}deg, #000 0%, #000 ${pct(-meia - transicao)}, rgba(0,0,0,0.35) ${pct(-meia - transicao * 0.35)}, transparent ${pct(-meia)}, transparent ${pct(meia)}, rgba(0,0,0,0.35) ${pct(meia + transicao * 0.35)}, #000 ${pct(meia + transicao)}, #000 100%)`;
  const camadas = instantes.map((fi, i) => {
    const p = poseEm(chaves, fi, aj);
    return (
      <AbsoluteFill key={i} style={{opacity: 1 / (i + 1)}}>
        <Vista pose={p} conteudo={conteudo} aj={aj} fundoVisivel />
        {blur > 0.3 ? (
          <AbsoluteFill style={{filter: `blur(${blur.toFixed(2)}px)`, WebkitMaskImage: masc, maskImage: masc}}>
            <Vista pose={p} conteudo={conteudo} aj={aj} fundoVisivel={false} />
          </AbsoluteFill>
        ) : null}
      </AbsoluteFill>
    );
  });
  const grao = `cenario/grao${Math.floor(f) % 4}.png`;
  const gx = ((Math.floor(f) * 137) % 512), gy = ((Math.floor(f) * 251) % 512);
  return (
    <AbsoluteFill style={{background: '#0b0b0d', overflow: 'hidden'}}>
      {camadas}
      {/* brilho (halação) das partes claras, como a lente do celular faz com o vermelho e o verde */}
      <AbsoluteFill style={{filter: 'blur(22px) brightness(1.25) saturate(1.3)', opacity: 0.16, mixBlendMode: 'screen'}}>
        <Vista pose={pose0} conteudo={conteudo} aj={aj} fundoVisivel={false} />
      </AbsoluteFill>
      {/* vinheta leve */}
      <AbsoluteFill style={{background: 'radial-gradient(115% 85% at 50% 42%, transparent 55%, rgba(0,0,0,0.28) 100%)'}} />
      {aj.grao > 0 ? (
        <AbsoluteFill style={{backgroundImage: `url(${staticFile(grao)})`, backgroundPosition: `${gx}px ${gy}px`, opacity: 0.05 * aj.grao, mixBlendMode: 'overlay'}} />
      ) : null}
    </AbsoluteFill>
  );
};
