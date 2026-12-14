import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import voices from '../public/voices.json';

export const FPS = 30;
type Voice = {scene: number; file: string; start: number; dur: number; text: string};
const V = voices as Voice[];
// quem fala cada linha (mesma ordem de scripts/voices.py)
const SPEAKER = ['B', 'L', 'L', 'B', 'L', 'L', 'B', 'P', 'L', 'B'];

const sceneDur = (n: number) => {
  const end = Math.max(0, ...V.filter((v) => v.scene === n).map((v) => v.start + v.dur));
  return Math.max(8, Math.ceil((end + 0.5) * 2) / 2);
};
export const scenes3D = [1, 2, 3, 4, 5].map((n) => ({n, frames: Math.round(sceneDur(n) * FPS)}));
export const totalFrames3D = scenes3D.reduce((a, s) => a + s.frames, 0);

// ---------- helpers ----------
const speaking = (who: string, scene: number, t: number) =>
  V.some((v, i) => v.scene === scene && SPEAKER[i] === who && t >= v.start && t <= v.start + v.dur);

const Box: React.FC<{p?: [number, number, number]; s: [number, number, number]; c: string; e?: string}> = ({p = [0, 0, 0], s, c, e}) => (
  <mesh position={p} castShadow>
    <boxGeometry args={s} />
    <meshStandardMaterial color={c} emissive={e ?? '#000'} emissiveIntensity={e ? 1 : 0} roughness={0.7} />
  </mesh>
);
const Ball: React.FC<{p?: [number, number, number]; r: number; c: string; e?: string}> = ({p = [0, 0, 0], r, c, e}) => (
  <mesh position={p} castShadow>
    <sphereGeometry args={[r, 24, 24]} />
    <meshStandardMaterial color={c} emissive={e ?? '#000'} emissiveIntensity={e ? 1 : 0} roughness={0.6} />
  </mesh>
);

type CharProps = {
  skin: string; hair: string; shirt: string; pants: string;
  hairStyle: 'short' | 'long' | 'bun'; scale?: number;
  talk: boolean; t: number; santaHat?: boolean;
  armL?: number; armR?: number; // ângulos (rad) dos braços; 0 = pra baixo
  look?: number; // rotação da cabeça (rad)
  holdR?: React.ReactNode;
};

const Character: React.FC<CharProps & {position: [number, number, number]; rotY?: number}> = (p) => {
  const bob = Math.sin(p.t * 2.2) * 0.02;
  const mouth = p.talk ? 0.35 + Math.abs(Math.sin(p.t * 16)) * 0.9 : 0.25;
  const blink = Math.sin(p.t * 1.7 + 1) > 0.97 ? 0.1 : 1;
  const talkNod = p.talk ? Math.sin(p.t * 9) * 0.04 : 0;
  return (
    <group position={p.position} rotation={[0, p.rotY ?? 0, 0]} scale={p.scale ?? 1}>
      <group position={[0, bob, 0]}>
        {/* pernas */}
        <Box p={[-0.14, 0.4, 0]} s={[0.2, 0.8, 0.22]} c={p.pants} />
        <Box p={[0.14, 0.4, 0]} s={[0.2, 0.8, 0.22]} c={p.pants} />
        <Box p={[-0.14, 0.04, 0.05]} s={[0.22, 0.1, 0.3]} c="#222" />
        <Box p={[0.14, 0.04, 0.05]} s={[0.22, 0.1, 0.3]} c="#222" />
        {/* tronco */}
        <mesh position={[0, 1.13, 0]} castShadow scale={[1, 1, 0.6]}><capsuleGeometry args={[0.3, 0.2, 8, 20]} /><meshStandardMaterial color={p.shirt} roughness={0.7} /></mesh>
        <Box p={[0, 0.82, 0]} s={[0.6, 0.06, 0.34]} c="#3b2a1a" />
        <Box p={[0, 0.82, 0.175]} s={[0.1, 0.07, 0.01]} c="#ffc300" />
        <mesh position={[0, 1.5, 0]}><cylinderGeometry args={[0.12, 0.14, 0.14, 16]} /><meshStandardMaterial color={p.skin} /></mesh>
        {/* braços (pivô no ombro) */}
        <group position={[-0.4, 1.4, 0]} rotation={[0, 0, p.armL ?? 0.1]}>
          <Box p={[0, -0.3, 0]} s={[0.17, 0.62, 0.17]} c={p.shirt} />
          <Ball p={[0, -0.66, 0]} r={0.1} c={p.skin} />
        </group>
        <group position={[0.4, 1.4, 0]} rotation={[0, 0, -(p.armR ?? 0.1)]}>
          <Box p={[0, -0.3, 0]} s={[0.17, 0.62, 0.17]} c={p.shirt} />
          <Ball p={[0, -0.66, 0]} r={0.1} c={p.skin} />
          {p.holdR ? <group position={[0, -0.7, 0.1]}>{p.holdR}</group> : null}
        </group>
        {/* cabeça */}
        <group position={[0, 1.78, 0]} rotation={[talkNod, p.look ?? 0, 0]}>
          <Ball r={0.36} c={p.skin} />
          {/* olhos */}
          {[-1, 1].map((sx) => (
            <group key={sx} position={[sx * 0.14, 0.05, 0.28]}>
              <mesh scale={[1, blink, 0.5]}><sphereGeometry args={[0.09, 16, 16]} /><meshStandardMaterial color="#fff" /></mesh>
              <mesh position={[0, 0, 0.04]} scale={[1, blink, 0.5]}><sphereGeometry args={[0.055, 16, 16]} /><meshStandardMaterial color="#2b1a10" /></mesh>
              <mesh position={[0.02, 0.02, 0.07]}><sphereGeometry args={[0.014, 8, 8]} /><meshStandardMaterial color="#fff" emissive="#fff" emissiveIntensity={1} /></mesh>
              <mesh position={[0, 0.12, 0.04]} rotation={[0, 0, sx * (p.talk ? -0.15 : 0.1)]}><boxGeometry args={[0.13, 0.025, 0.02]} /><meshStandardMaterial color={p.hair} /></mesh>
            </group>
          ))}
          {/* nariz e orelhas */}
          <Ball p={[0, -0.04, 0.35]} r={0.045} c={p.skin} />
          <Ball p={[-0.36, 0, 0]} r={0.07} c={p.skin} />
          <Ball p={[0.36, 0, 0]} r={0.07} c={p.skin} />
          {/* bochechas */}
          <Ball p={[-0.22, -0.1, 0.25]} r={0.05} c="#f3a0a0" />
          <Ball p={[0.22, -0.1, 0.25]} r={0.05} c="#f3a0a0" />
          {/* boca */}
          <mesh position={[0, -0.15, 0.33]} scale={[1, mouth, 1]}>
            <sphereGeometry args={[0.07, 12, 12]} />
            <meshStandardMaterial color="#7a1f2b" />
          </mesh>
          {/* cabelo */}
          {p.hairStyle === 'short' && (
            <>
              <Ball p={[0, 0.12, -0.04]} r={0.38} c={p.hair} />
              <Ball p={[0, 0.0, -0.1]} r={0.38} c={p.hair} />
            </>
          )}
          {p.hairStyle === 'long' && (
            <>
              <Ball p={[0, 0.1, -0.05]} r={0.39} c={p.hair} />
              <Box p={[0, -0.35, -0.2]} s={[0.78, 0.9, 0.22]} c={p.hair} />
            </>
          )}
          {p.hairStyle === 'bun' && (
            <>
              <Ball p={[0, 0.1, -0.05]} r={0.38} c={p.hair} />
              <Ball p={[0, 0.5, -0.1]} r={0.17} c={p.hair} />
            </>
          )}
          {p.santaHat && (
            <group position={[0, 0.3, 0]} rotation={[-0.2, 0, 0.25]}>
              <mesh position={[0, 0.2, 0]}><coneGeometry args={[0.33, 0.6, 20]} /><meshStandardMaterial color="#d62828" /></mesh>
              <Ball p={[0, 0.5, 0]} r={0.09} c="#fff" />
              <mesh position={[0, 0, 0]}><torusGeometry args={[0.33, 0.07, 10, 24]} /><meshStandardMaterial color="#fff" /></mesh>
            </group>
          )}
        </group>
      </group>
    </group>
  );
};

const Lucas = (p: {position: [number, number, number]; t: number; talk: boolean; rotY?: number} & Partial<CharProps>) => (
  <Character skin="#e8b48a" hair="#4a2c17" shirt="#2a9d8f" pants="#264653" hairStyle="short" scale={0.82} {...p} />
);
const Bia = (p: {position: [number, number, number]; t: number; talk: boolean; rotY?: number} & Partial<CharProps>) => (
  <Character skin="#e8b48a" hair="#2b1a10" shirt="#9b5de5" pants="#5a3d8a" hairStyle="bun" scale={0.95} {...p} />
);
const Prima = (p: {position: [number, number, number]; t: number; talk: boolean; rotY?: number} & Partial<CharProps>) => (
  <Character skin="#c68d63" hair="#1c1c1c" shirt="#f4a261" pants="#335c67" hairStyle="long" scale={1.0} {...p} />
);

// ---------- props ----------
const Mug = ({position}: {position: [number, number, number]}) => (
  <group position={position}>
    <mesh position={[0, 0.1, 0]} castShadow><cylinderGeometry args={[0.1, 0.1, 0.2, 20]} /><meshStandardMaterial color="#e63946" /></mesh>
    <mesh position={[0.12, 0.1, 0]} rotation={[0, 0, Math.PI / 2]}><torusGeometry args={[0.05, 0.015, 8, 16]} /><meshStandardMaterial color="#e63946" /></mesh>
  </group>
);
const Flashlight = ({position, rot = 0}: {position: [number, number, number]; rot?: number}) => (
  <group position={position} rotation={[0, rot, Math.PI / 2]}>
    <mesh castShadow><cylinderGeometry args={[0.04, 0.04, 0.28, 16]} /><meshStandardMaterial color="#222" metalness={0.4} /></mesh>
    <mesh position={[0, 0.16, 0]}><cylinderGeometry args={[0.07, 0.05, 0.06, 16]} /><meshStandardMaterial color="#ffd166" emissive="#ffd166" emissiveIntensity={0.8} /></mesh>
  </group>
);
const PurpleCase = ({position, glow}: {position: [number, number, number]; glow?: boolean}) => (
  <group position={position}>
    <Box p={[0, 0.06, 0]} s={[0.4, 0.12, 0.14]} c="#9b5de5" e={glow ? '#6d28d9' : undefined} />
    <Box p={[0, 0.125, 0]} s={[0.38, 0.015, 0.02]} c="#ddd" />
  </group>
);
const Coin = ({position}: {position: [number, number, number]}) => (
  <mesh position={position} rotation={[Math.PI / 2, 0, 0]} castShadow>
    <cylinderGeometry args={[0.06, 0.06, 0.012, 20]} />
    <meshStandardMaterial color="#ffc300" metalness={0.8} roughness={0.25} />
  </mesh>
);
const Gift = ({position, c, s = 0.3}: {position: [number, number, number]; c: string; s?: number}) => (
  <group position={position}>
    <Box p={[0, s / 2, 0]} s={[s, s, s]} c={c} />
    <Box p={[0, s / 2, 0]} s={[s * 1.02, s * 1.02, s * 0.14]} c="#fff" />
    <Box p={[0, s / 2, 0]} s={[s * 0.14, s * 1.02, s * 1.02]} c="#fff" />
  </group>
);

const Tree: React.FC<{position: [number, number, number]; t: number; lights: boolean}> = ({position, t, lights}) => {
  const cols = ['#ff595e', '#ffca3a', '#8ac926', '#1982c4', '#ff9ff3'];
  const bulbs = Array.from({length: 22}, (_, i) => {
    const y = 0.5 + (i / 22) * 1.9;
    const r = (1 - (y - 0.4) / 2.2) * 0.75;
    const a = i * 2.4;
    return {x: Math.cos(a) * r, y, z: Math.sin(a) * r, c: cols[i % 5], i};
  });
  return (
    <group position={position}>
      <mesh position={[0, 0.2, 0]}><cylinderGeometry args={[0.15, 0.2, 0.4, 12]} /><meshStandardMaterial color="#6b4423" /></mesh>
      {[0, 1, 2].map((i) => (
        <mesh key={i} position={[0, 0.7 + i * 0.7, 0]} castShadow>
          <coneGeometry args={[1.0 - i * 0.28, 1.2, 20]} />
          <meshStandardMaterial color="#1f7a3a" roughness={0.9} />
        </mesh>
      ))}
      <mesh position={[0, 2.65, 0]}><octahedronGeometry args={[0.15]} /><meshStandardMaterial color="#ffd60a" emissive="#ffd60a" emissiveIntensity={1.2} /></mesh>
      {bulbs.map((b) => {
        const on = lights ? 0.6 + 0.4 * Math.sin(t * 4 + b.i) : 0;
        return (
          <mesh key={b.i} position={[b.x, b.y, b.z]}>
            <sphereGeometry args={[0.055, 8, 8]} />
            <meshStandardMaterial color={b.c} emissive={b.c} emissiveIntensity={lights ? on * 2.2 : 0.1} />
          </mesh>
        );
      })}
    </group>
  );
};

const Room: React.FC<{night: boolean}> = ({night}) => (
  <group>
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow position={[0, 0, 0]}>
      <planeGeometry args={[14, 14]} />
      <meshStandardMaterial color="#b98a5e" roughness={0.8} />
    </mesh>
    <Box p={[0, 3.5, -3]} s={[14, 7.4, 0.1]} c={night ? '#3d3a67' : '#e9d8b8'} />
    {/* janela */}
    <Box p={[-2.2, 2.0, -2.93]} s={[1.6, 1.5, 0.05]} c={night ? '#0b1033' : '#ffb26b'} e={night ? '#0b1033' : '#ff9b4a'} />
    <Box p={[-2.2, 2.0, -2.9]} s={[0.05, 1.5, 0.04]} c="#fff" />
    <Box p={[-2.2, 2.0, -2.9]} s={[1.6, 0.05, 0.04]} c="#fff" />
    {night && [[-2.7, 2.4], [-1.9, 2.2], [-2.4, 1.6], [-1.7, 1.8]].map(([x, y], i) => (
      <Ball key={i} p={[x, y, -2.88]} r={0.025} c="#fff" e="#fff" />
    ))}
    <Box p={[0, 0.12, -2.93]} s={[14, 0.24, 0.06]} c={night ? '#2a2850' : '#a47148'} />
    <Box p={[1.2, 2.3, -2.93]} s={[0.9, 0.7, 0.05]} c="#6b4423" />
    <Box p={[1.2, 2.3, -2.9]} s={[0.78, 0.58, 0.03]} c={night ? '#4361ee' : '#90e0ef'} />
    <Box p={[2.5, 2.2, -2.93]} s={[0.6, 0.8, 0.05]} c="#6b4423" />
    <Box p={[2.5, 2.2, -2.9]} s={[0.48, 0.68, 0.03]} c="#f4a261" />
    {Array.from({length: 14}, (_, i) => {
      const gc = ['#ff595e', '#ffca3a', '#8ac926', '#1982c4'][i % 4];
      return <Ball key={i} p={[-5 + i * 0.75, 3.55 - Math.sin((i / 13) * Math.PI) * 0.25, -2.85]} r={0.07} c={gc} e={night ? gc : undefined} />;
    })}
    {/* tapete */}
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0.4]}>
      <circleGeometry args={[2.2, 40]} />
      <meshStandardMaterial color="#c1121f" />
    </mesh>
    {/* mesa */}
    <Box p={[0, 0.7, -0.4]} s={[2.2, 0.08, 1.0]} c="#7f5539" />
    {[[-1, -0.8], [1, -0.8], [-1, 0], [1, 0]].map(([x, z], i) => (
      <Box key={i} p={[x, 0.33, z]} s={[0.08, 0.66, 0.08]} c="#7f5539" />
    ))}
  </group>
);

const Rig: React.FC<{cam: [number, number, number]; look: [number, number, number]; night: boolean; children: React.ReactNode}> = ({cam, look, night, children}) => (
  <>
    <color attach="background" args={[night ? '#14153a' : '#ffd8a8']} />
    <ambientLight intensity={night ? 0.9 : 0.9} />
    <directionalLight position={[3, 6, 4]} intensity={night ? 0.7 : 1.4} color={night ? '#9db4ff' : '#ffe0b0'} castShadow />
    {night && <pointLight position={[1.8, 2, 0.6]} intensity={14} color="#ffb703" distance={8} />}
    <PerspectiveCam cam={cam} look={look} />
    <Room night={night} />
    {children}
  </>
);

const PerspectiveCam: React.FC<{cam: [number, number, number]; look: [number, number, number]}> = ({cam, look}) => {
  const camera = useThree((st) => st.camera);
  (camera as any).fov = 54;
  camera.position.set(...cam);
  camera.lookAt(...look);
  camera.updateProjectionMatrix();
  return null;
};

// ---------- cenas ----------
const SceneContent: React.FC<{n: number; frames: number}> = ({n, frames}) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const k = frame / frames; // 0..1
  const say = (w: string) => speaking(w, n, t);
  const wave = Math.sin(t * 10) * 0.3;

  if (n === 1) {
    const cam: [number, number, number] = [interpolate(k, [0, 1], [0.4, -0.2]), 1.6, interpolate(k, [0, 1], [6.2, 5.2])];
    return (
      <Rig cam={cam} look={[0.3, 1.2, 0]} night={false}>
        <Lucas position={[-0.3, 0, 0.5]} t={t} talk={say('L')} armR={1.2 + Math.sin(t * 8) * 0.08} armL={0.5} look={0.2} />
        <Box p={[-0.3, 0.76, -0.3]} s={[0.55, 0.02, 0.4]} c="#fff" />
        <Bia position={[1.0, 0, 0.0]} t={t} talk={say('B')} rotY={-0.5} armL={0.2} look={-0.1} />
        <Coin position={[0.6, 0.76, -0.3]} />
        <Coin position={[0.75, 0.76, -0.2]} />
        <Tree position={[-3.2, 0, -1.8]} t={t} lights={false} />
      </Rig>
    );
  }
  if (n === 2) {
    const cam: [number, number, number] = [interpolate(k, [0, 1], [-1.0, 1.0]), 1.5, 5.6];
    return (
      <Rig cam={cam} look={[0, 1.1, 0]} night={false}>
        <Lucas position={[-0.7, 0, 0.3]} t={t} talk={say('L')} armR={t < 3.4 ? 1.0 + wave * 0.3 : 0.3} armL={t > 5.5 ? 2.4 : 0.3} look={0.15} />
        <Bia position={[0.9, 0, 0.2]} t={t} talk={say('B')} rotY={-0.4} armR={t > 3.5 && t < 5.4 ? 2.0 : 0.15} armL={0.15} />
        <Mug position={[-0.5, 0.74, -0.4]} />
        <Flashlight position={[-0.1, 0.78, -0.4]} />
        <PurpleCase position={[0.5, 0.74, -0.4]} glow={t > 3.4 && t < 5.5} />
      </Rig>
    );
  }
  if (n === 3) {
    const cam: [number, number, number] = [0.2, interpolate(k, [0, 1], [1.4, 1.6]), interpolate(k, [0, 1], [6.4, 5.4])];
    return (
      <Rig cam={cam} look={[0, 1.2, 0]} night={false}>
        <Lucas position={[-0.5, 0, 0.5]} t={t} talk={say('L')} armR={t < 3 ? 2.6 : 0.4} armL={0.3} look={0.15}
          holdR={t < 3 ? <PurpleCase position={[0, 0.1, 0]} /> : null} />
        <Bia position={[1.0, 0, 0.3]} t={t} talk={say('B')} rotY={-0.5} armL={t > 4.4 ? 1.3 + wave * 0.2 : 0.2} />
        {[0, 1, 2, 3, 4].map((i) => (
          <Coin key={i} position={[-0.3 + i * 0.13, 0.76 + (i % 2) * 0.013, -0.35]} />
        ))}
        <PurpleCase position={[0.4, 0.74, -0.5]} />
      </Rig>
    );
  }
  if (n === 4) {
    const cam: [number, number, number] = [interpolate(k, [0, 1], [0.8, 0.2]), 1.5, 5.6];
    const off = interpolate(frame, [0, 20], [0, 1], {extrapolateRight: 'clamp'});
    return (
      <Rig cam={cam} look={[0.2, 1.2, 0]} night={false}>
        <Prima position={[-1.3, 0, 0.6]} t={t} talk={say('P')} rotY={0.5} armR={1.4} look={0.1} />
        <Lucas position={[0.3, 0, 0.6]} t={t} talk={say('L')} armR={t > 5 ? 2.0 : 0.4} armL={0.4} look={-0.3} />
        <Bia position={[1.6, 0, 0.3]} t={t} talk={false} rotY={-0.6} armL={t > 5.3 ? 1.0 : 0.15} />
        {/* notebook mostrando a loja */}
        <Box p={[-0.1, 0.78, -0.4]} s={[0.9, 0.03, 0.6]} c="#999" />
        <group position={[-0.1, 0.78, -0.7]} rotation={[-0.25, 0, 0]}>
          <Box p={[0, 0.3, 0]} s={[0.9, 0.6, 0.03]} c="#222" />
          <Box p={[0, 0.3, 0.02]} s={[0.82, 0.52, 0.01]} c="#ffd166" e="#ffb703" />
          <Box p={[0, 0.5, 0.03]} s={[0.7, 0.08, 0.01]} c="#d62828" />
          <Box p={[-0.2, 0.28, 0.03]} s={[0.2, 0.2, 0.01]} c="#9b5de5" e={t > 5 ? '#7c3aed' : undefined} />
          <Box p={[0.05, 0.28, 0.03]} s={[0.2, 0.2, 0.01]} c="#2a9d8f" />
          <Box p={[0.3, 0.28, 0.03]} s={[0.2, 0.2, 0.01]} c="#e63946" />
        </group>
        <Gift position={[off * 0 + 1.0, 0.74, -0.5]} c="#2a9d8f" s={0.2} />
      </Rig>
    );
  }
  // cena 5: noite de Natal
  const cam: [number, number, number] = [interpolate(k, [0, 1], [0.2, 0.8]), 1.5, interpolate(k, [0, 1], [7.4, 6.4])];
  return (
    <Rig cam={cam} look={[0.8, 1.3, 0]} night>
      <Tree position={[2.0, 0, -1.2]} t={t} lights />
      <Gift position={[1.2, 0, -0.2]} c="#e63946" />
      <Gift position={[1.6, 0, 0.1]} c="#2a9d8f" s={0.25} />
      <Gift position={[2.4, 0, 0.1]} c="#9b5de5" s={0.35} />
      <Gift position={[2.9, 0, -0.3]} c="#ffb703" s={0.28} />
      <Bia position={[-0.6, 0, 0.8]} t={t} talk={say('B')} rotY={0.4} armR={1.0 + wave * 0.1} armL={0.3} look={0.2}
        holdR={<PurpleCase position={[0, 0.1, 0]} glow />} />
      <Lucas position={[0.6, 0, 0.9]} t={t} talk={false} santaHat armR={0.3} armL={t > 3 ? 1.6 : 0.3} look={-0.3} />
    </Rig>
  );
};

const Scene3D: React.FC<{n: number; frames: number}> = ({n, frames}) => (
  <AbsoluteFill>
    <ThreeCanvas width={1080} height={1920} shadows camera={{fov: 50, position: [0, 1.5, 5]}}>
      <SceneContent n={n} frames={frames} />
    </ThreeCanvas>
    {V.filter((v) => v.scene === n).map((v) => (
      <Sequence key={v.file} from={Math.round(v.start * FPS)}>
        <Audio src={staticFile(v.file)} />
      </Sequence>
    ))}
    {/* legendas */}
    <Subtitle n={n} />
  </AbsoluteFill>
);

const Subtitle: React.FC<{n: number}> = ({n}) => {
  const t = useCurrentFrame() / FPS;
  const line = V.find((v) => v.scene === n && t >= v.start && t <= v.start + v.dur + 0.2);
  if (!line) return null;
  return (
    <div style={{position: 'absolute', bottom: 330, width: '100%', textAlign: 'center', padding: '0 70px', boxSizing: 'border-box',
      fontFamily: 'Arial, sans-serif', fontWeight: 900, fontSize: 64, color: '#fff', textShadow: '0 4px 14px #000, 0 0 6px #000'}}>
      {line.text}
    </div>
  );
};

const Outro: React.FC<{frames: number}> = ({frames}) => {
  const frame = useCurrentFrame();
  const start = frames - 3 * FPS;
  const o = interpolate(frame, [start, start + 10], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: 'Arial, sans-serif', textAlign: 'center', background: 'rgba(0,0,0,0.45)'}}>
      <div style={{position: 'absolute', top: 220, width: '100%', fontSize: 70, fontWeight: 900, color: '#fff', textShadow: '0 4px 20px #000'}}>
        NERDÃO DAS OFERTAS
      </div>
      <div style={{position: 'absolute', bottom: 260, width: '100%', color: '#fff', textShadow: '0 4px 20px #000'}}>
        <div style={{fontSize: 58, fontWeight: 800}}>Ainda falta alguém na sua lista? 🎁</div>
        <div style={{fontSize: 44, marginTop: 20}}>Nerdão das Ofertas · Link na bio</div>
      </div>
    </AbsoluteFill>
  );
};

export const Natal3D: React.FC = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {scenes3D.map((s) => {
        const el = (
          <Sequence key={s.n} from={from} durationInFrames={s.frames}>
            <Scene3D n={s.n} frames={s.frames} />
            {s.n === 5 ? <Outro frames={s.frames} /> : null}
          </Sequence>
        );
        from += s.frames;
        return el;
      })}
    </AbsoluteFill>
  );
};
