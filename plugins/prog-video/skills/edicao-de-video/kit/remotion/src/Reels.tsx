import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Inter';
import montagem from '../../../planning/montagem.json';

// Composição genérica de um Reels 9:16 montado a partir de planning/montagem.json
// (gerado por montar_timeline.py). Tudo que muda de vídeo para vídeo vem do JSON:
// nenhum nome, data ou arquivo fixo aqui. Ajuste cores e posições ao estilo do projeto.

const {fontFamily} = loadFont('normal', {weights: ['500', '600', '700', '800'], subsets: ['latin', 'latin-ext']});

type Legenda = {t: string; from: number; to: number};
type PrintCfg = {
  largura: number;                 // largura original do PNG, em pixels
  faixas: [number, number][];      // faixas horizontais (y inicial, y final) em pixels do PNG, de cima para baixo
  aparece?: number[];              // quadro (relativo ao plano) em que cada faixa aparece; padrão: escalonado
  minha?: number;                  // índice da faixa que é "a sua" mensagem (entra pela direita, mola mais viva)
  kicker?: string;                 // texto pequeno acima do print (ex.: data e hora)
};
type Clip = {
  id: string; tipo: 'video' | 'foto' | 'print' | 'fecho' | string; from: number; dur: number;
  src?: string; startFrom?: number; rate?: number;
  rotulo?: string | null; rotuloDe?: number; legendas?: Legenda[];
  kb?: 'in' | 'out' | 'up';        // movimento lento da foto: aproximar, afastar ou subir
  horizontal?: boolean;            // foto deitada: fundo desfocado + foto inteira no centro
  escura?: boolean;                // foto escura: levanta as sombras
  print?: PrintCfg;
  texto?: string;                  // fecho: texto principal (ex.: "✓ 21/10")
  subtitulo?: string;              // fecho: frase menor embaixo
};

const FUNDO = '#0E0F11';
const ACENTO = '#F2C14E';
const SOMBRA = '0 2px 14px rgba(0,0,0,0.55), 0 1px 3px rgba(0,0,0,0.6)';

// ---------- Rótulo de data · hora · lugar (dados reais dos metadados) ----------
const Rotulo: React.FC<{texto: string; dur: number}> = ({texto, dur}) => {
  const f = useCurrentFrame();
  const {height} = useVideoConfig();
  const fim = Math.min(dur, 57);
  const entra = interpolate(f, [0, 9], [0, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const sai = interpolate(f, [fim - 7, fim], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const o = Math.min(entra, sai);
  return (
    <div style={{position: 'absolute', left: 72, top: height * 0.156, opacity: o, transform: `translateY(${(1 - entra) * 10}px)`,
      display: 'flex', alignItems: 'center', gap: 16}}>
      <div style={{width: 30 * entra, height: 3, background: ACENTO, borderRadius: 2}} />
      <div style={{fontFamily, fontWeight: 600, fontSize: 31, letterSpacing: '0.04em', color: 'white',
        textShadow: SOMBRA, fontVariantNumeric: 'tabular-nums'}}>{texto}</div>
    </div>
  );
};

// ---------- Legenda das falas reais (acima da área de botões do Instagram) ----------
const Fala: React.FC<{l: Legenda}> = ({l}) => {
  const f = useCurrentFrame();
  const {height} = useVideoConfig();
  const d = l.to - l.from;
  const o = Math.min(interpolate(f, [0, 4], [0, 1], {extrapolateRight: 'clamp'}),
    interpolate(f, [d - 4, d], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  return (
    <div style={{position: 'absolute', left: 90, right: 150, top: height * 0.661, display: 'flex', justifyContent: 'center',
      opacity: o, transform: `translateY(${(1 - o) * 6}px)`}}>
      <div style={{fontFamily, fontWeight: 700, fontSize: 48, lineHeight: 1.22, color: 'white', textAlign: 'center',
        textShadow: '0 1px 4px rgba(0,0,0,0.5)', background: 'rgba(10,10,12,0.52)', padding: '14px 26px',
        borderRadius: 18, backdropFilter: 'blur(6px)'}}>{l.t}</div>
    </div>
  );
};

const Legendas: React.FC<{c: Clip}> = ({c}) => (
  <>
    {c.rotulo ? (
      <Sequence from={c.rotuloDe ?? 0} layout="none">
        <Rotulo texto={c.rotulo} dur={c.dur - (c.rotuloDe ?? 0)} />
      </Sequence>
    ) : null}
    {(c.legendas ?? []).map((l, i) => (
      <Sequence key={i} from={l.from} durationInFrames={Math.max(1, l.to - l.from)} layout="none">
        <Fala l={l} />
      </Sequence>
    ))}
  </>
);

// ---------- Plano de vídeo ----------
const Plano: React.FC<{c: Clip}> = ({c}) => (
  <AbsoluteFill style={{background: 'black'}}>
    <OffthreadVideo src={staticFile(c.src!)} startFrom={c.startFrom} playbackRate={c.rate ?? 1} muted
      style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    <Legendas c={c} />
  </AbsoluteFill>
);

// ---------- Foto com movimento lento (Ken Burns) ----------
const Foto: React.FC<{c: Clip}> = ({c}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const p = interpolate(f, [0, c.dur], [0, 1], {easing: Easing.inOut(Easing.quad)});
  if (!c.horizontal) {
    const kb = c.kb ?? 'in';
    const transform = kb === 'out' ? `scale(${1.09 - 0.08 * p})`
      : kb === 'up' ? `scale(1.14) translateY(${5 - 10 * p}%)`
      : `scale(${1 + 0.07 * p})`;
    return (
      <AbsoluteFill style={{overflow: 'hidden', background: 'black'}}>
        <Img src={staticFile(c.src!)} style={{width: '100%', height: '100%', objectFit: 'cover', transform,
          filter: c.escura ? 'brightness(1.12) contrast(0.9) saturate(1.03)' : 'contrast(1.03) saturate(1.04)'}} />
        <Legendas c={c} />
      </AbsoluteFill>
    );
  }
  // Foto deitada: fundo da própria foto desfocado + foto inteira no centro, sem cortar ninguém
  const larg = width - 30;
  const alt = larg * 2 / 3;
  const s = 1 + 0.036 * p;
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: FUNDO}}>
      <Img src={staticFile(c.src!)} style={{position: 'absolute', width: '100%', height: '100%', objectFit: 'cover',
        filter: 'blur(38px) brightness(0.85) saturate(0.95)', transform: 'scale(1.25)'}} />
      <div style={{position: 'absolute', left: 15, top: height * 0.448 - alt / 2, width: larg, height: alt, borderRadius: 14,
        overflow: 'hidden', transform: `scale(${s})`, boxShadow: '0 30px 80px rgba(0,0,0,0.45)'}}>
        <Img src={staticFile(c.src!)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </div>
      <Legendas c={c} />
    </AbsoluteFill>
  );
};

// ---------- Print de conversa: mensagens aparecendo uma a uma ----------
// O PNG é cortado em faixas horizontais (cabeçalho, cada mensagem...). Cada faixa entra com mola.
const LARG_PRINT = 1040;

const Faixa: React.FC<{src: string; cfg: PrintCfg; i: number; aparece: number; opac?: number}> = ({src, cfg, i, aparece, opac = 1}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const esc = LARG_PRINT / cfg.largura;
  const minha = i === cfg.minha;
  const sp = spring({frame: f - aparece, fps, config: minha ? {damping: 11, stiffness: 210, mass: 0.6}
    : {damping: 16, stiffness: 170, mass: 0.7}});
  const [a, b] = cfg.faixas[i];
  const mov = minha ? `translateX(${(1 - sp) * 60}px) scale(${0.94 + 0.06 * sp})`
    : `translateY(${(1 - sp) * 18}px) scale(${0.985 + 0.015 * sp})`;
  return (
    <div style={{position: 'absolute', left: 0, top: a * esc, width: LARG_PRINT, height: (b - a) * esc, overflow: 'hidden',
      opacity: Math.min(1, sp) * opac, transform: mov, transformOrigin: minha ? '90% 50%' : '10% 50%'}}>
      <Img src={staticFile(src)} style={{position: 'absolute', left: 0, top: -a * esc, width: LARG_PRINT}} />
    </div>
  );
};

const Print: React.FC<{c: Clip}> = ({c}) => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const cfg = c.print!;
  const esc = LARG_PRINT / cfg.largura;
  const altPrint = cfg.faixas[cfg.faixas.length - 1][1] * esc;
  const topo = Math.max(120, (height - altPrint) / 2 - 140);
  const aparece = cfg.aparece ?? cfg.faixas.map((_, i) => i * 16);
  const ultima = aparece[aparece.length - 1];
  // deriva lenta contínua (tela nunca parada) + empurrão em direção à última mensagem quando ela chega
  const deriva = interpolate(f, [0, Math.max(1, ultima)], [1, 1.04], {extrapolateRight: 'clamp'});
  const empurra = interpolate(f, [ultima + 4, c.dur], [1, 1.16], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic)});
  const [ya, yb] = cfg.faixas[cfg.faixas.length - 1];
  const origemY = topo + ((ya + yb) / 2) * esc;
  const kickerO = interpolate(f, [0, 8], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: FUNDO}}>
      <AbsoluteFill style={{transform: `scale(${deriva * empurra})`, transformOrigin: `72% ${origemY}px`}}>
        {cfg.kicker ? (
          <div style={{position: 'absolute', top: topo - 90, left: 0, right: 0, textAlign: 'center', opacity: kickerO,
            fontFamily, fontWeight: 600, fontSize: 30, letterSpacing: '0.08em', color: 'rgba(255,255,255,0.75)',
            fontVariantNumeric: 'tabular-nums'}}>{cfg.kicker}</div>
        ) : null}
        <div style={{position: 'absolute', left: (width - LARG_PRINT) / 2, top: topo, width: LARG_PRINT, height: altPrint,
          borderRadius: 26, overflow: 'hidden', boxShadow: '0 40px 90px rgba(0,0,0,0.6)'}}>
          {cfg.faixas.map((_, i) => <Faixa key={i} src={c.src!} cfg={cfg} i={i} aparece={aparece[i] ?? 0} />)}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- Fecho: texto final (com ou sem o print de fundo) e fade para o preto ----------
const Fecho: React.FC<{c: Clip}> = ({c}) => {
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const entra = spring({frame: f, fps, config: {damping: 18, stiffness: 140}});
  const titulo = spring({frame: f - 18, fps, config: {damping: 12, stiffness: 180}});
  const sub = interpolate(f, [36, 50], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic)});
  const preto = interpolate(f, [c.dur - 16, c.dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const cfg = c.print;
  const esc = cfg ? LARG_PRINT / cfg.largura : 1;
  const altPrint = cfg ? cfg.faixas[cfg.faixas.length - 1][1] * esc : 0;
  const topo = cfg ? Math.max(120, (height - altPrint) / 2 - 140) : height * 0.4;
  const destaque = interpolate(f, [14, 24], [1, 0.28], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: FUNDO}}>
      <AbsoluteFill style={{opacity: entra, transform: `scale(${(0.97 + 0.03 * entra) * interpolate(f, [0, c.dur], [1, 1.035])})`}}>
        {cfg && c.src ? (
          <div style={{position: 'absolute', left: (width - LARG_PRINT) / 2, top: topo, width: LARG_PRINT, height: altPrint,
            borderRadius: 26, overflow: 'hidden', boxShadow: '0 40px 90px rgba(0,0,0,0.6)'}}>
            {/* a mensagem "minha" fica acesa; o resto apaga para dar destaque */}
            {cfg.faixas.map((_, i) => (
              <Faixa key={i} src={c.src!} cfg={cfg} i={i} aparece={-20}
                opac={cfg.minha === undefined || i === cfg.minha ? 1 : destaque} />
            ))}
          </div>
        ) : null}
        {c.texto ? (
          <div style={{position: 'absolute', top: topo + altPrint + 70, left: 0, right: 0, textAlign: 'center',
            fontFamily, fontWeight: 800, fontSize: 64, color: 'white', letterSpacing: '0.02em', opacity: titulo,
            transform: `translateY(${(1 - titulo) * 14}px)`, fontVariantNumeric: 'tabular-nums'}}>{c.texto}</div>
        ) : null}
        {c.subtitulo ? (
          <div style={{position: 'absolute', top: topo + altPrint + 175, left: 0, right: 0, textAlign: 'center',
            fontFamily, fontWeight: 600, fontSize: 46, letterSpacing: '0.01em', color: 'rgba(255,255,255,0.88)',
            opacity: sub, transform: `translateY(${(1 - sub) * 12}px)`}}>{c.subtitulo}</div>
        ) : null}
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'black', opacity: preto}} />
    </AbsoluteFill>
  );
};

export const Reels: React.FC = () => {
  const clips = montagem.clips as unknown as Clip[];
  return (
    <AbsoluteFill style={{background: 'black'}}>
      {clips.map((c) => (
        <Sequence key={c.id} from={c.from} durationInFrames={c.dur}>
          {c.tipo === 'video' ? <Plano c={c} /> : null}
          {c.tipo === 'foto' ? <Foto c={c} /> : null}
          {c.tipo === 'print' ? <Print c={c} /> : null}
          {c.tipo === 'fecho' ? <Fecho c={c} /> : null}
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
