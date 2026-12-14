// Teaches TypeScript the <mesh>, <group>, <sprite>… JSX elements of React Three Fiber (v9, React 19).
import type { ThreeElements } from '@react-three/fiber';
declare module 'react' {
  namespace JSX {
    interface IntrinsicElements extends ThreeElements {}
  }
}
