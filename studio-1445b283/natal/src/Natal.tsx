import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import voices from '../public/voices.json';

export const FPS = 30;

type Voice = {scene: number; file: string; start: number; dur: number; text: string};
const V = voices as Voice[];

// duração de cada cena: 8s, ou mais se a última fala passar disso
const sceneDur = (n: number) => {
  const end = Math.max(0, ...V.filter((v) => v.scene === n).map((v) => v.start + v.dur));
  return Math.max(8, Math.ceil((end + 0.5) * 2) / 2);
};

export const scenes = [1, 2, 3, 4, 5].map((n) => ({n, frames: Math.round(sceneDur(n) * FPS)}));
export const totalFrames = scenes.reduce((a, s) => a + s.frames, 0);

// cada cena: duas imagens (a, b) com zoom lento; direção alterna
const Scene: React.FC<{n: number; frames: number}> = ({n, frames}) => {
  const frame = useCurrentFrame();
  const half = Math.round(frames * 0.5);
  const showB = frame >= half;
  const local = showB ? frame - half : frame;
  const len = showB ? frames - half : half;
  const dir = (n + (showB ? 1 : 0)) % 2 === 0 ? -1 : 1;
  const scale = interpolate(local, [0, len], dir > 0 ? [1.05, 1.2] : [1.2, 1.05]);
  const x = interpolate(local, [0, len], [dir * -20, dir * 20]);
  const img = `img/${n}${showB ? 'b' : 'a'}.jpg`;
  const fade = interpolate(local, [0, 6], [showB ? 0.4 : 1, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img
        src={staticFile(img)}
        style={{width: '100%', height: '100%', objectFit: 'cover', transform: `translateX(${x}px) scale(${scale})`, opacity: fade}}
      />
      {V.filter((v) => v.scene === n).map((v) => (
        <Sequence key={v.file} from={Math.round(v.start * FPS)}>
          <Audio src={staticFile(v.file)} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

// Cena 5: tela final nos últimos 3s
const Outro: React.FC<{frames: number}> = ({frames}) => {
  const frame = useCurrentFrame();
  const start = frames - 3 * FPS;
  const o = interpolate(frame, [start, start + 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: 'Arial, sans-serif', textAlign: 'center'}}>
      <div style={{position: 'absolute', top: 120, width: '100%', fontSize: 72, fontWeight: 900, color: '#fff', textShadow: '0 4px 20px #000'}}>
        NERDÃO DAS OFERTAS
      </div>
      <div style={{position: 'absolute', bottom: 160, width: '100%', color: '#fff', textShadow: '0 4px 20px #000'}}>
        <div style={{fontSize: 56, fontWeight: 800}}>Ainda falta alguém na sua lista? 🎁</div>
        <div style={{fontSize: 44, marginTop: 20}}>Nerdão das Ofertas · Link na bio</div>
      </div>
    </AbsoluteFill>
  );
};

export const Natal: React.FC = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {scenes.map((s) => {
        const el = (
          <Sequence key={s.n} from={from} durationInFrames={s.frames}>
            <Scene n={s.n} frames={s.frames} />
            {s.n === 5 ? <Outro frames={s.frames} /> : null}
          </Sequence>
        );
        from += s.frames;
        return el;
      })}
    </AbsoluteFill>
  );
};
