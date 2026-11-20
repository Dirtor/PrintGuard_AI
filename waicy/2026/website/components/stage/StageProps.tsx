'use client'

import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { StagePhase } from '@/lib/stage-types'

type Props = {
  phase: StagePhase
  onYarnClick?: () => void
  onEmptyClick?: () => void
  reducedMotion?: boolean
}

function BlueprintSheet({ active }: { active: boolean }) {
  const ref = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    if (!ref.current || !active) return
    const t = Math.min(1, (clock.elapsedTime % 2.4) / 1.6)
    ref.current.position.set(0, 1.4 - t * 0.9, 1.8 - t * 1.6)
    ref.current.rotation.set(-0.4 + t * 0.3, t * 0.4, 0.15)
    ref.current.scale.setScalar(1 - t * 0.55)
  })
  if (!active) return null
  return (
    <group ref={ref}>
      <mesh>
        <planeGeometry args={[0.55, 0.7]} />
        <meshStandardMaterial color="#e8eef2" transparent opacity={0.92} side={THREE.DoubleSide} />
      </mesh>
      {[0, 1, 2, 3].map((i) => (
        <mesh key={i} position={[0, 0.2 - i * 0.12, 0.01]}>
          <planeGeometry args={[0.4 - i * 0.04, 0.015]} />
          <meshBasicMaterial color="#7a9ab0" />
        </mesh>
      ))}
    </group>
  )
}

function YarnBall({ visible, onClick }: { visible: boolean; onClick?: () => void }) {
  const ref = useRef<THREE.Group>(null)
  const strands = useMemo(() => {
    return Array.from({ length: 18 }, (_, i) => ({
      rot: [(i * 37) % 180, (i * 53) % 180, (i * 19) % 180] as [number, number, number],
      scale: 0.7 + (i % 5) * 0.08,
    }))
  }, [])

  useFrame(({ clock }) => {
    if (!ref.current || !visible) return
    ref.current.rotation.y = clock.elapsedTime * 0.4
    ref.current.position.y = 0.35 + Math.sin(clock.elapsedTime * 2) * 0.03
  })

  if (!visible) return null

  return (
    <group
      ref={ref}
      position={[0.15, 0.35, 0.55]}
      onClick={(e) => {
        e.stopPropagation()
        onClick?.()
      }}
    >
      <mesh castShadow>
        <sphereGeometry args={[0.22, 24, 24]} />
        <meshStandardMaterial color="#c4a4a0" roughness={0.95} metalness={0} />
      </mesh>
      {strands.map((s, i) => (
        <mesh key={i} rotation={s.rot.map((d) => (d * Math.PI) / 180) as [number, number, number]} scale={s.scale}>
          <torusGeometry args={[0.18, 0.018, 8, 24]} />
          <meshStandardMaterial color={i % 2 ? '#b08989' : '#d4b8b4'} roughness={1} />
        </mesh>
      ))}
    </group>
  )
}

function ParrotModel({ visible }: { visible: boolean }) {
  const ref = useRef<THREE.Group>(null)
  useFrame(({ clock }) => {
    if (!ref.current || !visible) return
    ref.current.rotation.y = Math.sin(clock.elapsedTime) * 0.25
    ref.current.position.y = 0.42 + Math.sin(clock.elapsedTime * 2.2) * 0.04
  })
  if (!visible) return null
  return (
    <group ref={ref} position={[0, 0.42, 0.5]}>
      <mesh castShadow position={[0, 0.08, 0]}>
        <sphereGeometry args={[0.14, 20, 20]} />
        <meshStandardMaterial color="#7a9ab0" roughness={0.55} />
      </mesh>
      <mesh castShadow position={[0.12, 0.12, 0.06]} rotation={[0, 0, -0.4]}>
        <coneGeometry args={[0.04, 0.12, 8]} />
        <meshStandardMaterial color="#c4a070" roughness={0.5} />
      </mesh>
      <mesh castShadow position={[-0.02, 0.02, -0.12]} rotation={[0.4, 0, 0.3]}>
        <boxGeometry args={[0.06, 0.2, 0.14]} />
        <meshStandardMaterial color="#5c7a8c" roughness={0.6} />
      </mesh>
      <mesh position={[0.06, 0.14, 0.1]}>
        <sphereGeometry args={[0.025, 12, 12]} />
        <meshStandardMaterial color="#2a3340" />
      </mesh>
    </group>
  )
}

function ConfettiBurst({ active, reducedMotion }: { active: boolean; reducedMotion?: boolean }) {
  const points = useMemo(() => {
    const arr: { p: THREE.Vector3; v: THREE.Vector3; c: string }[] = []
    const colors = ['#7a9ab0', '#a8c0ce', '#d4dde6', '#8a9a8a', '#c4b8a8']
    for (let i = 0; i < 48; i++) {
      arr.push({
        p: new THREE.Vector3((Math.random() - 0.5) * 0.2, 0.8, 0.4),
        v: new THREE.Vector3((Math.random() - 0.5) * 1.2, Math.random() * 1.5 + 0.4, (Math.random() - 0.5) * 1.2),
        c: colors[i % colors.length],
      })
    }
    return arr
  }, [])
  const group = useRef<THREE.Group>(null)
  const t0 = useRef<number | null>(null)

  useFrame(({ clock }) => {
    if (!active || reducedMotion || !group.current) return
    if (t0.current === null) t0.current = clock.elapsedTime
    const t = clock.elapsedTime - t0.current
    group.current.children.forEach((child, i) => {
      const item = points[i]
      if (!item) return
      child.position.set(
        item.p.x + item.v.x * t,
        item.p.y + item.v.y * t - 0.9 * t * t,
        item.p.z + item.v.z * t
      )
      child.rotation.x = t * 4 + i
      child.rotation.z = t * 3
    })
  })

  if (!active || reducedMotion) return null

  return (
    <group ref={group}>
      {points.map((item, i) => (
        <mesh key={i} position={item.p.toArray()}>
          <planeGeometry args={[0.05, 0.08]} />
          <meshBasicMaterial color={item.c} side={THREE.DoubleSide} />
        </mesh>
      ))}
    </group>
  )
}

export function StageProps({ phase, onYarnClick, onEmptyClick, reducedMotion }: Props) {
  return (
    <group
      onClick={() => {
        if (phase === 'successParrot') onEmptyClick?.()
      }}
    >
      <BlueprintSheet active={phase === 'ingesting'} />
      <YarnBall visible={phase === 'failYarn'} onClick={onYarnClick} />
      <ParrotModel visible={phase === 'successParrot'} />
      <ConfettiBurst active={phase === 'successParrot'} reducedMotion={reducedMotion} />
      {/* invisible click plane for success empty-click */}
      {phase === 'successParrot' && (
        <mesh position={[0, 0.8, 1.2]} visible={false} onClick={() => onEmptyClick?.()}>
          <planeGeometry args={[6, 4]} />
          <meshBasicMaterial />
        </mesh>
      )}
    </group>
  )
}
