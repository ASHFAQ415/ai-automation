import { useEffect, useRef } from 'react';
import { useAnimations, useGLTF } from '@react-three/drei';
import type { Group, Mesh } from 'three';

export type LuffyExpression =
  | 'Neutral'
  | 'Smile'
  | 'Laugh'
  | 'Angry'
  | 'Surprised'
  | 'Eyes_Closed'
  | 'Determined'
  | 'Mouth_Open'
  | 'Blink';

interface LuffyModelProps {
  animationName: string;
  expression: LuffyExpression;
  expressionIntensity?: number;
}

export function LuffyModel({
  animationName,
  expression,
  expressionIntensity = 1,
}: LuffyModelProps) {
  const groupRef = useRef<Group>(null);
  const { scene, animations } = useGLTF('/models/Luffy_Animated.glb');
  const { actions } = useAnimations(animations, groupRef);

  // Crossfade AnimationMixer clip via Drei's useAnimations
  useEffect(() => {
    const action = actions[animationName] ?? actions['Idle'];
    if (!action) return;

    action.reset().fadeIn(0.2).play();
    return () => {
      action.fadeOut(0.2);
    };
  }, [actions, animationName]);

  // Apply facial morph targets on skinned mesh
  useEffect(() => {
    scene.traverse((obj) => {
      const mesh = obj as Mesh;
      if (!mesh.isMesh || !mesh.morphTargetDictionary || !mesh.morphTargetInfluences) {
        return;
      }
      mesh.morphTargetInfluences.fill(0);
      if (expression !== 'Neutral') {
        const idx = mesh.morphTargetDictionary[expression];
        if (typeof idx === 'number') {
          mesh.morphTargetInfluences[idx] = expressionIntensity;
        }
      }
    });
  }, [scene, expression, expressionIntensity]);

  return (
    <group ref={groupRef} dispose={null}>
      <primitive object={scene} />
    </group>
  );
}

useGLTF.preload('/models/Luffy_Animated.glb');
