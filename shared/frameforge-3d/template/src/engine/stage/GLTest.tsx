// A tiny 3D composition used by `npm run doctor` to prove that this machine can render Three.js through Remotion.
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import '../r3f.d';

export const GLTest: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: '#101830' }}>
      <ThreeCanvas width={640} height={360} camera={{ position: [0, 0, 4], fov: 45 }}>
        <ambientLight intensity={0.8} /><directionalLight position={[3, 4, 5]} intensity={2} />
        <mesh rotation={[0.5, f * 0.05, 0]}><boxGeometry args={[1.4, 1.4, 1.4]} /><meshStandardMaterial color="#f2b33d" /></mesh>
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
