import React from 'react';
import {AbsoluteFill, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as mono} from '@remotion/google-fonts/JetBrainsMono';

const {fontFamily: SANS} = inter('normal', {weights: ['400', '500', '600', '700', '800'], subsets: ['latin', 'latin-ext']});
const {fontFamily: MONO} = mono('normal', {weights: ['400', '500'], subsets: ['latin']});

export const FPS = 30;
export const DUR = 330;
export const W = 1280;
export const H = 720;
const BEAT = 15; // 120 BPM a 30 fps

const COR = {
  acento: '#ff6f91',
  ok: '#8fd06a',
  texto: '#f5f3f0',
  suave: 'rgba(245,243,240,0.62)',
  fraco: 'rgba(245,243,240,0.28)',
  linha: 'rgba(255,255,255,0.10)',
  vidro: 'rgba(18,18,24,0.55)',
};

// mola sem passar do alvo (amortecimento crítico)
const mola = (t: number, w = 20) => (t <= 0 ? 0 : 1 - (1 + w * t) * Math.exp(-w * t));
const entra = (f: number, ini: number, w = 22) => mola((f - ini) / FPS, w);
// saída com aceleração exponencial (0 -> 1 em d quadros)
const sai = (f: number, ini: number, d = 7) => {
  const p = Math.min(1, Math.max(0, (f - ini) / d));
  return p === 0 ? 0 : Math.pow(2, 10 * p - 10);
};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// ---------- edição (o que toca no celular) ----------
type Corte = {de: number; ate: number; src: string; thumb: string; desde: number; nome: string; dur: string};
const CORTES: Corte[] = [
  {de: 0, ate: 60, src: 'eiffel.mp4', thumb: 'eiffel.jpg', desde: 0, nome: 'IMG_2041.MOV', dur: '0:15'},
  {de: 60, ate: 90, src: 'onda.mp4', thumb: 'onda.jpg', desde: 0, nome: 'IMG_2058.MOV', dur: '0:18'},
  {de: 90, ate: 120, src: 'remanso.mp4', thumb: 'remanso.jpg', desde: 0, nome: 'IMG_2077.MOV', dur: '0:11'},
  {de: 120, ate: 165, src: 'cachoeira.mp4', thumb: 'cachoeira.jpg', desde: 0, nome: 'IMG_2093.MOV', dur: '0:32'},
  {de: 165, ate: 225, src: 'remanso_cor.mp4', thumb: 'remanso.jpg', desde: 30, nome: '', dur: ''},
  {de: 225, ate: 330, src: 'eiffel2.mp4', thumb: 'eiffel2.jpg', desde: 0, nome: 'IMG_2104.MOV', dur: '0:09'},
];
const BRUTOS = [0, 1, 2, 3, 5];

// cenas (todas começam numa batida)
const CENAS = [0, 60, 120, 165, 225, 270];

// ---------- geometria ----------
const CEL = {x: 838, y: 50, w: 266, h: 473, r: 34};
const TL = {x0: 176, x1: 1184, y: 566};
const xTempo = (f: number) => TL.x0 + (f / DUR) * (TL.x1 - TL.x0);

// ---------- peças ----------
const Clipes: React.FC<{camada: 'fundo' | 'tela'}> = ({camada}) => (
  <>
    {CORTES.map((c) => (
      <Sequence key={c.src + c.de} from={c.de} durationInFrames={c.ate - c.de} layout="none">
        <OffthreadVideo
          src={staticFile(c.src)}
          startFrom={c.desde}
          muted
          style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}}
        />
        {c.src === 'remanso_cor.mp4' && camada === 'tela' ? <Cortina /> : null}
      </Sequence>
    ))}
  </>
);

// cortina antes/depois (dentro da Sequence: frame local)
const Cortina: React.FC = () => {
  const f = useCurrentFrame();
  // a divisória varre da direita para a esquerda e volta até o meio
  const a = mola((f - 4) / FPS, 7);
  const b = mola((f - 30) / FPS, 9);
  const pos = 1 - a * 0.82 + b * 0.32; // fração da largura onde fica a divisória
  const rot = interpolate(f, [0, 8, 50, 58], [0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', inset: 0, clipPath: `inset(0 ${(1 - pos) * 100}% 0 0)`}}>
        <OffthreadVideo
          src={staticFile('remanso.mp4')}
          startFrom={30}
          muted
          style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}}
        />
      </div>
      <div
        style={{
          position: 'absolute', top: 0, bottom: 0, left: `${pos * 100}%`, width: 2, marginLeft: -1,
          background: '#fff', boxShadow: '0 0 0 1px rgba(0,0,0,.15)', opacity: rot,
        }}
      />
      <div
        style={{
          position: 'absolute', top: '50%', left: `${pos * 100}%`, width: 30, height: 30, marginLeft: -15, marginTop: -15,
          borderRadius: 15, background: '#fff', opacity: rot, display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontFamily: SANS, fontSize: 13, fontWeight: 700, color: '#111', letterSpacing: -1,
        }}
      >
        ‹ ›
      </div>
      {(['ANTES', 'DEPOIS'] as const).map((t, i) => (
        <div
          key={t}
          style={{
            position: 'absolute', top: 64, [i ? 'right' : 'left']: 14, padding: '4px 8px', borderRadius: 6,
            background: 'rgba(0,0,0,.45)', color: '#fff', fontFamily: SANS, fontWeight: 700, fontSize: 10, letterSpacing: 1.4,
            opacity: rot,
          }}
        >
          {t}
        </div>
      ))}
    </AbsoluteFill>
  );
};

const Fundo: React.FC = () => (
  <AbsoluteFill style={{background: '#0c0b10'}}>
    <AbsoluteFill style={{transform: 'scale(1.25)', filter: 'blur(48px) saturate(1.35) brightness(0.42)'}}>
      <Clipes camada="fundo" />
    </AbsoluteFill>
    <AbsoluteFill
      style={{background: 'radial-gradient(120% 90% at 70% 35%, rgba(12,11,16,0.15) 0%, rgba(12,11,16,0.72) 60%, rgba(12,11,16,0.94) 100%)'}}
    />
  </AbsoluteFill>
);

// legenda por palavra (no celular)
const PALAVRAS = [
  {t: 124, p: 'olha'},
  {t: 133, p: 'o tamanho'},
  {t: 144, p: 'dessa'},
  {t: 151, p: 'cachoeira'},
];

const Celular: React.FC = () => {
  const f = useCurrentFrame();
  // soco leve em cada corte
  const ultimo = [...CORTES].reverse().find((c) => f >= c.de)!;
  const soco = ultimo.de === 0 ? 0 : Math.exp(-(f - ultimo.de) / 4) * 0.035;
  const pal = [...PALAVRAS].reverse().find((w) => f >= w.t && f < 162);
  const palP = pal ? entra(f, pal.t, 34) : 0;
  return (
    <div
      style={{
        position: 'absolute', left: CEL.x, top: CEL.y, width: CEL.w, height: CEL.h, borderRadius: CEL.r,
        overflow: 'hidden', background: '#000',
        boxShadow: '0 30px 80px rgba(0,0,0,.55), 0 0 0 1px rgba(255,255,255,.16), inset 0 0 0 1px rgba(255,255,255,.06)',
      }}
    >
      <AbsoluteFill style={{transform: `scale(${1.02 + soco})`}}>
        <Clipes camada="tela" />
      </AbsoluteFill>
      {/* moldura discreta de Reels, sem marca */}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,.35) 0%, rgba(0,0,0,0) 18%, rgba(0,0,0,0) 70%, rgba(0,0,0,.45) 100%)'}} />
      <div style={{position: 'absolute', top: 12, left: '50%', width: 74, height: 22, marginLeft: -37, borderRadius: 11, background: '#000'}} />
      <div style={{position: 'absolute', bottom: 18, left: 16, right: 56, display: 'flex', alignItems: 'center', gap: 8}}>
        <div style={{width: 24, height: 24, borderRadius: 12, background: 'linear-gradient(135deg,#ff6f91,#ffb36b)'}} />
        <div style={{height: 7, width: 84, borderRadius: 4, background: 'rgba(255,255,255,.75)'}} />
      </div>
      <div style={{position: 'absolute', right: 14, bottom: 22, display: 'flex', flexDirection: 'column', gap: 14}}>
        {[0, 1, 2].map((i) => (
          <div key={i} style={{width: 22, height: 22, borderRadius: 11, border: '2px solid rgba(255,255,255,.8)'}} />
        ))}
      </div>
      {/* progresso do Reels */}
      <div style={{position: 'absolute', left: 0, bottom: 0, height: 3, width: `${(f / DUR) * 100}%`, background: '#fff'}} />
      {pal ? (
        <div
          style={{
            position: 'absolute', left: 0, right: 0, top: 300, display: 'flex', justifyContent: 'center',
          }}
        >
          <div
            style={{
              fontFamily: SANS, fontWeight: 800, fontSize: 26, color: '#1a0b10', letterSpacing: -0.5, background: COR.acento,
              padding: '2px 10px 4px', borderRadius: 8, boxShadow: '0 6px 18px rgba(0,0,0,.35)', transform: `translateY(${(1 - palP) * 10}px) scale(${0.86 + palP * 0.14})`,
              opacity: palP, textTransform: 'lowercase',
            }}
          >
            {pal.p}
          </div>
        </div>
      ) : null}
    </div>
  );
};

// ---------- linha do tempo ----------
const ruido = (i: number) => {
  const s = Math.sin(i * 12.9898 + 78.233) * 43758.5453;
  return s - Math.floor(s);
};

const Linha: React.FC = () => {
  const f = useCurrentFrame();
  const px = xTempo(f);
  const nBarras = 252;
  const largura = TL.x1 - TL.x0;
  const rotulo = (t: string, y: number) => (
    <div style={{position: 'absolute', left: 96, top: y, fontFamily: SANS, fontSize: 11, fontWeight: 600, color: COR.suave, letterSpacing: 0.4}}>
      {t}
    </div>
  );
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <div
        style={{
          position: 'absolute', left: 80, right: 80, top: TL.y - 16, height: 136, borderRadius: 16,
          background: COR.vidro, boxShadow: `inset 0 0 0 1px ${COR.linha}`, backdropFilter: 'blur(8px)',
        }}
      />
      {rotulo('Vídeo', TL.y + 10)}
      {rotulo('Legenda', TL.y + 49)}
      {rotulo('Música', TL.y + 80)}
      {/* trilha de vídeo: vaga tracejada até os blocos pousarem */}
      <div style={{position: 'absolute', left: TL.x0, width: largura, top: TL.y, height: 36, borderRadius: 7, border: `1px dashed ${COR.fraco}`, opacity: interpolate(f, [40, 60], [1, 0], clamp)}} />
      {CORTES.map((c, i) => {
        const bruto = BRUTOS.indexOf(i);
        // o 5º corte (cor) aparece junto com o 3º, ele é o mesmo plano tratado
        const pouso = bruto >= 0 ? 42 + bruto * 4 : 42 + 2 * 4;
        const p = entra(f, pouso - 2, 30);
        if (p <= 0.001) return null;
        const passou = f >= c.de;
        const flash = passou ? Math.exp(-(f - c.de) / 5) : 0;
        return (
          <div
            key={i}
            style={{
              position: 'absolute', left: xTempo(c.de) + 1, width: xTempo(c.ate) - xTempo(c.de) - 2, top: TL.y, height: 36,
              borderRadius: 7, overflow: 'hidden', opacity: p,
              transform: `scaleY(${0.6 + p * 0.4})`,
              backgroundImage: `url(${staticFile(c.thumb)})`, backgroundSize: 'auto 100%', backgroundRepeat: 'repeat-x',
              boxShadow: `inset 0 0 0 1.5px rgba(255,255,255,${0.18 + flash * 0.8})`,
              filter: i === 4 ? 'saturate(1.5) contrast(1.08)' : undefined,
            }}
          />
        );
      })}
      {/* legenda: uma pílula por palavra */}
      {PALAVRAS.map((w, i) => {
        const p = entra(f, 112 + i * 2, 20);
        const ate = i < PALAVRAS.length - 1 ? PALAVRAS[i + 1].t : 162;
        const ativa = f >= w.t && f < ate;
        return (
          <div
            key={w.p}
            style={{
              position: 'absolute', left: xTempo(w.t), width: xTempo(ate) - xTempo(w.t) - 2, top: TL.y + 47, height: 16, borderRadius: 4,
              background: ativa ? COR.acento : 'rgba(255,111,145,.28)', opacity: p, transform: `scaleX(${p})`, transformOrigin: 'left',
              fontFamily: SANS, fontSize: 9, fontWeight: 700, color: ativa ? '#1a0b10' : '#fff', lineHeight: '16px', paddingLeft: 4,
              overflow: 'hidden', whiteSpace: 'nowrap',
            }}
          >
            {w.p}
          </div>
        );
      })}
      {/* música: forma de onda com acento nas batidas */}
      {Array.from({length: nBarras}).map((_, i) => {
        const fr = (i / nBarras) * DUR;
        const dBatida = (fr % BEAT) / BEAT;
        const env = 0.28 + 0.72 * Math.exp(-dBatida * 5);
        const h = 4 + 22 * env * (0.55 + 0.45 * ruido(i));
        const tocado = fr <= f;
        return (
          <div
            key={i}
            style={{
              position: 'absolute', left: TL.x0 + (i / nBarras) * largura, width: 2, top: TL.y + 96 - h / 2, height: h, borderRadius: 1,
              background: tocado ? 'rgba(255,255,255,.85)' : 'rgba(255,255,255,.22)',
            }}
          />
        );
      })}
      {/* marcas de batida */}
      {Array.from({length: DUR / BEAT + 1}).map((_, b) => {
        const fb = b * BEAT;
        const pulso = f >= fb ? Math.exp(-(f - fb) / 4) : 0;
        const corte = CORTES.some((c) => c.de === fb && fb > 0);
        return (
          <div
            key={b}
            style={{
              position: 'absolute', left: xTempo(fb) - (corte ? 3 : 2), top: TL.y + 112, width: corte ? 6 : 4, height: corte ? 6 : 4,
              borderRadius: 3, background: corte ? COR.acento : 'rgba(255,255,255,.35)', transform: `scale(${1 + pulso * 1.2})`,
            }}
          />
        );
      })}
      {/* cursor */}
      <div style={{position: 'absolute', left: px - 1, top: TL.y - 10, width: 2, height: 128, background: COR.acento, borderRadius: 1}} />
      <div style={{position: 'absolute', left: px - 6, top: TL.y - 14, width: 12, height: 12, borderRadius: 3, background: COR.acento, transform: 'rotate(45deg)'}} />
      <div
        style={{
          position: 'absolute', right: 96, top: TL.y - 40, fontFamily: MONO, fontSize: 12, color: COR.suave,
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        {`00:${String(Math.floor(f / FPS)).padStart(2, '0')}:${String(f % FPS).padStart(2, '0')}  ·  120 BPM  ·  9:16`}
      </div>
    </div>
  );
};

// ---------- textos das cenas ----------
const Titulo: React.FC<{linhas: string[]; ini: number; fim: number; tam?: number; top?: number}> = ({linhas, ini, fim, tam = 46, top = 150}) => {
  const f = useCurrentFrame();
  const out = sai(f, fim - 7, 7);
  let k = 0;
  return (
    <div style={{position: 'absolute', left: 96, top, width: 640}}>
      {linhas.map((l, li) => (
        <div key={li} style={{overflow: 'hidden', paddingBottom: 6, marginBottom: -6}}>
          <div style={{display: 'flex', flexWrap: 'wrap', columnGap: tam * 0.26}}>
            {l.split(' ').map((w, wi) => {
              const p = entra(f, ini + 2 * k++, 24);
              return (
                <span
                  key={wi}
                  style={{
                    display: 'inline-block', fontFamily: SANS, fontWeight: 800, fontSize: tam, lineHeight: 1.08, letterSpacing: -tam * 0.035,
                    color: COR.texto, transform: `translateY(${(1 - p) * 105 - out * 110}%)`,
                  }}
                >
                  {w}
                </span>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
};

const Rotulo: React.FC<{n: string; t: string; ini: number; fim: number}> = ({n, t, ini, fim}) => {
  const f = useCurrentFrame();
  const p = entra(f, ini, 22);
  const out = sai(f, fim - 7, 7);
  return (
    <div
      style={{
        position: 'absolute', left: 96, top: 112, display: 'flex', alignItems: 'center', gap: 10,
        opacity: p * (1 - out), transform: `translateX(${(1 - p) * -16}px)`,
      }}
    >
      <div style={{fontFamily: MONO, fontSize: 12, color: COR.acento}}>{n}</div>
      <div style={{width: 18 * p, height: 1, background: COR.acento}} />
      <div style={{fontFamily: SANS, fontSize: 12, fontWeight: 700, letterSpacing: 2.2, color: COR.suave}}>{t}</div>
    </div>
  );
};

const Apoio: React.FC<{texto: string; ini: number; fim: number; top: number}> = ({texto, ini, fim, top}) => {
  const f = useCurrentFrame();
  const p = entra(f, ini, 20);
  const out = sai(f, fim - 7, 7);
  return (
    <div
      style={{
        position: 'absolute', left: 96, top, width: 560, fontFamily: SANS, fontSize: 18, lineHeight: 1.45, fontWeight: 500,
        color: COR.suave, opacity: p * (1 - out), transform: `translateY(${(1 - p) * 12}px)`,
      }}
    >
      {texto}
    </div>
  );
};

// cena 1: filmagens brutas que voam para a linha do tempo
const Brutos: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <>
      {BRUTOS.map((ci, k) => {
        const c = CORTES[ci];
        const pIn = entra(f, -20 + k * 2, 18);
        const voo = Math.min(1, Math.max(0, (f - (32 + k * 4)) / 10));
        const e = voo * voo * voo; // acelera para dentro do bloco
        const x0 = 96 + k * 104;
        const y0 = 330;
        const rot = [-4, 2.5, -1.5, 3, -2.5][k];
        // destino: começo do bloco na trilha
        const xd = xTempo(c.de);
        const yd = TL.y;
        const x = x0 + (xd - x0) * e;
        const y = y0 + (yd - y0) * e + Math.sin(e * Math.PI) * -40;
        const s = 1 - e * 0.65;
        if (voo >= 1) return null;
        return (
          <div key={ci} style={{position: 'absolute', left: x, top: y, transform: `rotate(${rot * (1 - e)}deg) scale(${s * (0.92 + pIn * 0.08)})`, transformOrigin: 'top left', opacity: pIn}}>
            <div style={{width: 88, height: 156, borderRadius: 10, overflow: 'hidden', boxShadow: '0 12px 30px rgba(0,0,0,.45), 0 0 0 1px rgba(255,255,255,.14)'}}>
              <Img src={staticFile(c.thumb)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'saturate(.75) brightness(.92)'}} />
            </div>
            <div style={{marginTop: 8, fontFamily: MONO, fontSize: 10, color: COR.suave, opacity: 1 - e}}>{c.nome}</div>
            <div style={{fontFamily: MONO, fontSize: 10, color: COR.fraco, opacity: 1 - e}}>{c.dur}</div>
          </div>
        );
      })}
    </>
  );
};

// cena 2: batidas
const Batidas: React.FC = () => {
  const f = useCurrentFrame();
  const p = entra(f, 66, 20);
  const out = sai(f, 113, 7);
  return (
    <div style={{position: 'absolute', left: 96, top: 330, opacity: p * (1 - out), display: 'flex', alignItems: 'center', gap: 26}}>
      <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 64, color: COR.texto, letterSpacing: -2, fontVariantNumeric: 'tabular-nums'}}>
        120<span style={{fontSize: 18, fontWeight: 700, color: COR.suave, letterSpacing: 1.5, marginLeft: 8}}>BPM</span>
      </div>
      <div style={{display: 'flex', gap: 10}}>
        {[0, 1, 2, 3].map((i) => {
          const b = Math.floor(f / BEAT);
          const ativo = b % 4 === i;
          const pulso = ativo ? Math.exp(-(f % BEAT) / 5) : 0;
          return (
            <div
              key={i}
              style={{
                width: 18, height: 18, borderRadius: 9, background: ativo ? (i === 0 ? COR.acento : '#fff') : 'rgba(255,255,255,.16)',
                transform: `scale(${1 + pulso * 0.45})`,
              }}
            />
          );
        })}
      </div>
    </div>
  );
};

// cena 3: transcrição com tempo de cada palavra
const Transcricao: React.FC = () => {
  const f = useCurrentFrame();
  const out = sai(f, 158, 7);
  return (
    <div style={{position: 'absolute', left: 96, top: 318, opacity: 1 - out, display: 'flex', flexDirection: 'column', gap: 9}}>
      {PALAVRAS.map((w, i) => {
        const p = entra(f, 126 + i * 3, 22);
        const ativa = f >= w.t;
        return (
          <div key={w.p} style={{display: 'flex', gap: 18, alignItems: 'baseline', opacity: p, transform: `translateX(${(1 - p) * -14}px)`}}>
            <span style={{fontFamily: MONO, fontSize: 13, color: ativa ? COR.acento : COR.fraco, width: 86, fontVariantNumeric: 'tabular-nums'}}>
              {`00:0${Math.floor(w.t / FPS)}.${String(Math.round(((w.t % FPS) / FPS) * 1000)).padStart(3, '0')}`}
            </span>
            <span style={{fontFamily: SANS, fontSize: 20, fontWeight: 700, color: ativa ? COR.texto : COR.fraco}}>{w.p}</span>
          </div>
        );
      })}
    </div>
  );
};

// cena 5: conferência
const ITENS = ['Exposição e nitidez', 'Cor igual entre os cortes', 'Ritmo na batida', 'Legendas legíveis', 'Áudio −14 LUFS · −1 dBTP'];
const Conferencia: React.FC = () => {
  const f = useCurrentFrame();
  if (f < 225) return null;
  const out = sai(f, 263, 7);
  const medidor = mola((f - 236) / FPS, 7);
  const lufs = -38 + 24 * medidor;
  return (
    <div style={{position: 'absolute', left: 96, top: 292, opacity: 1 - out, width: 560}}>
      <div style={{display: 'flex', flexDirection: 'column', gap: 10}}>
        {ITENS.map((t, i) => {
          const p = entra(f, 229 + i * 4, 26);
          const ok = entra(f, 233 + i * 4, 30);
          return (
            <div key={t} style={{display: 'flex', alignItems: 'center', gap: 12, opacity: p, transform: `translateY(${(1 - p) * 10}px)`}}>
              <div
                style={{
                  width: 22, height: 22, borderRadius: 11, background: `rgba(143,208,106,${0.12 + ok * 0.88})`, display: 'flex',
                  alignItems: 'center', justifyContent: 'center', transform: `scale(${0.7 + ok * 0.3})`,
                }}
              >
                <svg width="12" height="12" viewBox="0 0 12 12">
                  <path d="M2.2 6.3 L5 9 L9.8 3.4" stroke="#10200a" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="12" strokeDashoffset={12 * (1 - ok)} />
                </svg>
              </div>
              <div style={{fontFamily: SANS, fontSize: 17, fontWeight: 600, color: COR.texto}}>{t}</div>
            </div>
          );
        })}
      </div>
      <div style={{marginTop: 20, display: 'flex', alignItems: 'center', gap: 14, opacity: entra(f, 234, 22)}}>
        <div style={{position: 'relative', width: 300, height: 8, borderRadius: 4, background: 'rgba(255,255,255,.12)', overflow: 'hidden'}}>
          <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${((lufs + 40) / 34) * 100}%`, borderRadius: 4, background: `linear-gradient(90deg, ${COR.ok}, ${COR.ok} 70%, #ffd166)`}} />
        </div>
        <div style={{fontFamily: MONO, fontSize: 14, color: COR.texto, fontVariantNumeric: 'tabular-nums', width: 120}}>{`${lufs.toFixed(1).replace('-', '−')} LUFS`}</div>
      </div>
    </div>
  );
};

// cena 6: cartão final
const Final: React.FC = () => {
  const f = useCurrentFrame();
  const p1 = entra(f, 272, 18);
  const p2 = entra(f, 282, 18);
  const p3 = entra(f, 290, 18);
  return (
    <>
      <div style={{position: 'absolute', left: 96, top: 150, display: 'flex', alignItems: 'center', gap: 16, overflow: 'hidden', paddingBottom: 8}}>
        <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 72, letterSpacing: -3, color: COR.texto, transform: `translateY(${(1 - p1) * 110}%)`}}>
          Prog Video
        </div>
      </div>
      <div style={{position: 'absolute', left: 98, top: 248, width: 560, fontFamily: SANS, fontSize: 22, lineHeight: 1.4, fontWeight: 500, color: COR.suave, opacity: p2, transform: `translateY(${(1 - p2) * 14}px)`}}>
        Do bruto ao Reels pronto, dentro do Claude Code.
      </div>
      <div
        style={{
          position: 'absolute', left: 96, top: 330, padding: '14px 18px', borderRadius: 12, background: 'rgba(255,255,255,.07)',
          boxShadow: `inset 0 0 0 1px ${COR.linha}`, opacity: p3, transform: `translateY(${(1 - p3) * 14}px)`, display: 'flex', alignItems: 'center', gap: 12,
        }}
      >
        <span style={{fontFamily: MONO, fontSize: 15, color: COR.acento}}>›</span>
        <span style={{fontFamily: MONO, fontSize: 15, color: COR.texto}}>
          Instale esse plugin: <span style={{color: COR.suave}}>github.com/ArthurPr0g/prog-video</span>
        </span>
      </div>
    </>
  );
};

export const Previa: React.FC = () => {
  const f = useCurrentFrame();
  // câmera: empurrão lento e contínuo
  const cam = 1 + (f / DUR) * 0.025;
  return (
    <AbsoluteFill style={{background: '#0c0b10', overflow: 'hidden'}}>
      <Fundo />
      <AbsoluteFill style={{transform: `scale(${cam})`, transformOrigin: '60% 45%'}}>
        <Linha />
        <Celular />

        <Rotulo n="01" t="FILMAGENS BRUTAS" ini={-20} fim={CENAS[1]} />
        <Titulo linhas={['Você manda', 'as filmagens.']} ini={-30} fim={CENAS[1]} />
        <Brutos />

        <Rotulo n="02" t="RITMO" ini={CENAS[1]} fim={CENAS[2]} />
        <Titulo linhas={['Cortes que caem', 'na batida.']} ini={CENAS[1] + 1} fim={CENAS[2]} />
        <Batidas />

        <Rotulo n="03" t="LEGENDAS" ini={CENAS[2]} fim={CENAS[3]} />
        <Titulo linhas={['Legenda no tempo', 'de cada palavra.']} ini={CENAS[2] + 1} fim={CENAS[3]} />
        <Transcricao />

        <Rotulo n="04" t="COR" ini={CENAS[3]} fim={CENAS[4]} />
        <Titulo linhas={['Cor e luz', 'de estúdio.']} ini={CENAS[3] + 1} fim={CENAS[4]} />
        <Apoio texto="Exposição, contraste e cor tratados e iguais em todos os cortes." ini={CENAS[3] + 8} fim={CENAS[4]} top={290} />

        <Rotulo n="05" t="CONFERÊNCIA" ini={CENAS[4]} fim={CENAS[5]} />
        <Titulo linhas={['Conferido antes', 'de postar.']} ini={CENAS[4] + 1} fim={CENAS[5]} />
        <Conferencia />

        <Final />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
