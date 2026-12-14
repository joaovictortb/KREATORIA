// <Film>: the whole video as one component. ONE continuous 3D canvas, the active shot's world is swapped on every cut,
// the camera is driven by the shot's rig each frame, the grade/overlays/captions are drawn on top. Pure function of the frame.
import { useLayoutEffect } from 'react';
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import type { Compiled, CompiledShot, Look } from '../core/types';
import { clamp, seg } from '../core/math';
import { shotAt } from '../core/timing';
import { ENVS, FX, PROPS, SCENES } from '../core/registry';
import { evalCamera, resolveTarget, CamState } from './rigs';
import { Placed } from './Placed';
import { Figure } from '../characters/Figure';
import { Captions } from '../ui/Captions';
import { UiItem } from '../ui/Overlays';
import { loadFonts } from '../ui/fonts';
import '../index-registry';

function CameraRig({ cam }: { cam: CamState }) {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const gl = useThree((s) => s.gl);
  useLayoutEffect(() => {
    camera.position.set(...cam.pos); camera.up.set(0, 1, 0); camera.lookAt(new THREE.Vector3(...cam.look));
    if (cam.roll) camera.rotateZ(cam.roll);
    camera.fov = cam.fov; camera.near = 0.1; camera.far = 400; camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  });
  return null;
}

function Lights({ look, quality }: { look: Look; quality: string }) {
  const sh = quality !== 'draft', res = quality === 'high' ? 2048 : 1024;
  const gl = useThree((s) => s.gl);
  useLayoutEffect(() => { gl.toneMappingExposure = look.exposure; }, [gl, look.exposure]);
  return (
    <>
      <ambientLight color={look.ambient.color} intensity={look.ambient.intensity} />
      <hemisphereLight args={[look.hemi.sky, look.hemi.ground, look.hemi.intensity]} />
      <directionalLight color={look.key.color} intensity={look.key.intensity} position={look.key.dir} castShadow={sh} shadow-mapSize={[res, res]} shadow-camera-left={-9} shadow-camera-right={9} shadow-camera-top={9} shadow-camera-bottom={-9} shadow-camera-near={0.5} shadow-camera-far={40} shadow-bias={-0.0004} shadow-normalBias={0.04} />
      <directionalLight color={look.rim.color} intensity={look.rim.intensity} position={look.rim.dir} />
      <directionalLight color={look.fill.color} intensity={look.fill.intensity} position={look.fill.dir} />
    </>
  );
}

function ShotScene({ shot, t, quality }: { shot: CompiledShot; t: number; quality: string }) {
  const look = shot._look, ts = shot.timeScale ?? 1, tt = t * ts;
  const envSpec = shot.env || { type: 'studio' };
  const Env = ENVS[envSpec.type]; if (!Env) throw new Error(`shot ${shot.id}: unknown env "${envSpec.type}". Use: ${Object.keys(ENVS).join(', ')}`);
  const Custom = shot.custom ? SCENES[shot.custom] : null; if (shot.custom && !Custom) throw new Error(`shot ${shot.id}: unknown custom scene "${shot.custom}"`);
  const cam = evalCamera(shot, t);
  return (
    <>
      <CameraRig cam={cam} />
      <color attach="background" args={[look.sky[1]]} />
      {look.fog && <fog attach="fog" args={[look.fog.color, look.fog.near, look.fog.far]} />}
      <Lights look={look} quality={quality} />
      <Env e={envSpec} t={tt} look={look} />
      {(shot.props || []).map((p: any, i) => {
        const C = PROPS[p.type]; if (!C) throw new Error(`shot ${shot.id}: unknown prop "${p.type}". Use: ${Object.keys(PROPS).join(', ')}`);
        return <Placed key={'p' + i} el={p} t={t} dur={shot.dur} ts={ts}>{(ttt) => <C p={p} t={ttt} dur={shot.dur} look={look} />}</Placed>;
      })}
      {(shot.cast || []).map((c: any, i) => (
        <Placed key={'c' + i} el={c} t={t} dur={shot.dur} ts={ts}>{(ttt, xf) => {
          let aim: [number, number] | undefined;
          if (c.lookAt) { const w = c.lookAt === 'camera' ? cam.pos : resolveTarget(shot, c.lookAt, t); if (w) { const dx = w[0] - xf.pos[0], dz = w[2] - xf.pos[2], dy = w[1] - (xf.pos[1] + 1.55); let yaw = Math.atan2(dx, dz) - xf.rot[1]; yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw)); aim = [yaw, Math.atan2(dy, Math.hypot(dx, dz))]; } }
          return <Figure spec={{ ...c, mood: xf.mood ?? c.mood, pose: xf.pose ?? c.pose ?? 'idle' }} t={ttt} look={look} aim={aim} />;
        }}</Placed>
      ))}
      {(shot.fx || []).map((f: any, i) => {
        const C = FX[f.type]; if (!C) throw new Error(`shot ${shot.id}: unknown fx "${f.type}". Use: ${Object.keys(FX).join(', ')}`);
        return <Placed key={'f' + i} el={f} t={t} dur={shot.dur} ts={ts}>{(ttt) => <C f={f} t={ttt} dur={shot.dur} look={look} />}</Placed>;
      })}
      {Custom && <Custom t={tt} dur={shot.dur} look={look} data={shot.customProps || {}} />}
    </>
  );
}

const GRAIN = `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='320' height='320'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 1.2 -0.1'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")`;

export const Film: React.FC<{ compiled: Compiled; audio?: string | null }> = ({ compiled, audio }) => {
  loadFonts();
  const frame = useCurrentFrame(), { fps, width, height } = useVideoConfig();
  const t = frame / fps, shot = shotAt(compiled, t), lt = t - shot.start, look = shot._look;
  const meta = compiled.storyboard.meta, quality = meta.quality || 'standard';
  const g = { ...look.grade, ...(shot.grade || {}) };
  const idx = compiled.shots.indexOf(shot);
  // transitions
  const tr = shot.transition || 'dip'; let dip = 0, flash = 0;
  if (idx > 0 && tr === 'dip') dip = 0.55 * (1 - seg(lt, 0, 0.16));
  if (idx > 0 && tr === 'fade') dip = 1 * (1 - seg(lt, 0, 0.5));
  if (idx > 0 && tr === 'flash') flash = 0.9 * (1 - seg(lt, 0, 0.22));
  for (const f of (shot.flash as any as number[]) || []) flash = Math.max(flash, 0.85 * (1 - seg(lt, f, f + 0.25)) * (lt >= f ? 1 : 0));
  const fi = meta.fadeIn ?? 0.5, fo = meta.fadeOut ?? 0.9;
  const fade = 1 - Math.min(clamp(t / fi), clamp((compiled.duration - t) / fo));
  const filter = `saturate(${g.saturate * (1 - g.desat)}) contrast(${g.contrast}) brightness(${g.brightness})${g.hue ? ` hue-rotate(${g.hue}deg)` : ''}`;
  const caps = meta.captions === false ? null : meta.captions || {};
  return (
    <AbsoluteFill style={{ background: '#000' }}>
      <AbsoluteFill style={{ filter }}>
        <ThreeCanvas width={width} height={height} shadows={quality !== 'draft'} dpr={1}
          gl={{ antialias: quality !== 'draft', toneMapping: THREE.ACESFilmicToneMapping, preserveDrawingBuffer: true }}
          camera={{ fov: 40, position: [0, 1.6, 6], near: 0.1, far: 400 }}>
          <ShotScene key={shot.id} shot={shot} t={lt} quality={quality} />
        </ThreeCanvas>
      </AbsoluteFill>
      {g.tint && <AbsoluteFill style={{ background: g.tint, opacity: g.tintAlpha, mixBlendMode: 'soft-light' }} />}
      {g.vignette > 0 && <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 45%, rgba(2,2,8,${g.vignette}) 100%)` }} />}
      {g.grain > 0 && <AbsoluteFill style={{ backgroundImage: GRAIN, backgroundSize: '320px', opacity: Math.min(1, g.grain * 7), mixBlendMode: 'overlay', backgroundPosition: `${(frame * 97) % 320}px ${(frame * 53) % 320}px` }} />}
      {(shot.ui || []).map((u, i) => <UiItem key={shot.id + i} u={u} lt={lt} dur={shot.dur} look={look} />)}
      {caps && shot.caption !== false && <Captions compiled={compiled} t={t} look={look} size={Math.round(height * 0.042)} position={caps.position} style={caps.style} />}
      {flash > 0 && <AbsoluteFill style={{ background: '#fff', opacity: flash }} />}
      {dip > 0 && <AbsoluteFill style={{ background: '#000', opacity: dip }} />}
      {fade > 0 && <AbsoluteFill style={{ background: '#000', opacity: fade }} />}
      {audio && <Audio src={staticFile(audio)} />}
    </AbsoluteFill>
  );
};
