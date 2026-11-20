'use client'

import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

const BODY = '#8fa4b3'
const ACCENT = '#6d8596'
const FRAME = '#5c7384'

type Props = {
  selected?: boolean
  printing?: boolean
  onClick?: (e: THREE.Event) => void
}

export function ProceduralPrinter({ selected, printing, onClick }: Props) {
  const glowRef = useRef<THREE.MeshStandardMaterial>(null)
  const groupRef = useRef<THREE.Group>(null)

  const bedMat = useMemo(
    () => new THREE.MeshStandardMaterial({ color: '#c5d0d8', roughness: 0.55, metalness: 0.15 }),
    []
  )

  useFrame(({ clock }) => {
    if (glowRef.current) {
      const pulse = printing ? 0.35 + Math.sin(clock.elapsedTime * 6) * 0.25 : selected ? 0.12 : 0.04
      glowRef.current.emissiveIntensity = pulse
    }
    if (groupRef.current && !printing) {
      groupRef.current.position.y = Math.sin(clock.elapsedTime * 1.2) * 0.012
    }
  })

  return (
    <group ref={groupRef} onClick={onClick} dispose={null}>
      {/* Base */}
      <mesh position={[0, 0.06, 0]} castShadow receiveShadow>
        <boxGeometry args={[1.1, 0.12, 1.0]} />
        <meshStandardMaterial color={BODY} roughness={0.65} metalness={0.2} />
      </mesh>

      {/* Vertical pillars */}
      {([-0.45, 0.45] as const).map((x) => (
        <mesh key={x} position={[x, 0.55, -0.35]} castShadow>
          <boxGeometry args={[0.08, 0.9, 0.08]} />
          <meshStandardMaterial color={FRAME} roughness={0.5} metalness={0.35} />
        </mesh>
      ))}

      {/* Top beam */}
      <mesh position={[0, 1.0, -0.35]} castShadow>
        <boxGeometry args={[1.0, 0.08, 0.1]} />
        <meshStandardMaterial color={FRAME} roughness={0.5} metalness={0.35} />
      </mesh>

      {/* Gantry */}
      <mesh position={[0, 0.72, 0]} castShadow>
        <boxGeometry args={[0.9, 0.06, 0.08]} />
        <meshStandardMaterial color={ACCENT} roughness={0.45} metalness={0.4} />
      </mesh>

      {/* Print head */}
      <mesh position={[0.1, 0.58, 0.05]} castShadow>
        <boxGeometry args={[0.14, 0.22, 0.14]} />
        <meshStandardMaterial
          ref={glowRef}
          color="#9eb4c2"
          emissive="#7a9ab0"
          emissiveIntensity={0.05}
          roughness={0.4}
          metalness={0.3}
        />
      </mesh>

      {/* Bed */}
      <mesh position={[0, 0.18, 0.05]} receiveShadow>
        <boxGeometry args={[0.72, 0.04, 0.72]} />
        <primitive object={bedMat} attach="material" />
      </mesh>

      {/* Side drawer (right) */}
      <group position={[0.62, 0.28, 0.1]}>
        <mesh castShadow>
          <boxGeometry args={[0.22, 0.28, 0.55]} />
          <meshStandardMaterial color="#9aafbd" roughness={0.6} metalness={0.15} />
        </mesh>
        <mesh position={[0.12, 0, 0]}>
          <boxGeometry args={[0.02, 0.06, 0.18]} />
          <meshStandardMaterial color="#dfe7ec" roughness={0.4} metalness={0.1} />
        </mesh>
      </group>

      {/* Spool hint */}
      <mesh position={[-0.55, 0.95, -0.2]} rotation={[0, 0, Math.PI / 2]} castShadow>
        <cylinderGeometry args={[0.12, 0.12, 0.08, 24]} />
        <meshStandardMaterial color="#a8b8c4" roughness={0.7} metalness={0.1} />
      </mesh>
    </group>
  )
}
