'use client'

import { Canvas } from '@react-three/fiber'
import { ContactShadows, Environment } from '@react-three/drei'
import { CameraRig } from './CameraRig'
import { PrinterModel } from './PrinterModel'
import { StageProps } from './StageProps'
import type { PrinterDef } from '@/lib/printers'
import type { CameraMode, StagePhase } from '@/lib/stage-types'

type Props = {
  phase: StagePhase
  cameraMode: CameraMode
  printer: PrinterDef | null
  reducedMotion?: boolean
  onPrinterClick: () => void
  onYarnClick: () => void
  onEmptyClick: () => void
}

export function PrinterStageCanvas({
  phase,
  cameraMode,
  printer,
  reducedMotion,
  onPrinterClick,
  onYarnClick,
  onEmptyClick,
}: Props) {
  const printing = phase === 'printing' || phase === 'ingesting'

  return (
    <Canvas
      shadows
      dpr={[1, 1.75]}
      camera={{ position: [0, 1.15, 3.15], fov: 38, near: 0.1, far: 40 }}
      gl={{ antialias: true, alpha: true }}
      style={{ width: '100%', height: '100%', background: 'transparent' }}
      onPointerMissed={() => {
        if (phase === 'successParrot') onEmptyClick()
      }}
    >
      <color attach="background" args={['#e8eef2']} />
      <fog attach="fog" args={['#e8eef2', 6, 14]} />
      <ambientLight intensity={0.55} />
      <hemisphereLight args={['#f2f6f8', '#a8b8c4', 0.55]} />
      <directionalLight
        castShadow
        position={[3.5, 5, 2]}
        intensity={1.05}
        shadow-mapSize={[1024, 1024]}
      />
      <Environment preset="warehouse" environmentIntensity={0.3} />

      <CameraRig mode={cameraMode} printer={printer} reducedMotion={reducedMotion} />

      <group position={[0, -0.15, 0]}>
        <PrinterModel
          printer={printer}
          selected={phase === 'selectPrinterUI' || phase === 'drawerOpen'}
          printing={printing}
          onPrinterClick={onPrinterClick}
        />
        <StageProps
          phase={phase}
          onYarnClick={onYarnClick}
          onEmptyClick={onEmptyClick}
          reducedMotion={reducedMotion}
        />
      </group>

      <ContactShadows position={[0, -0.14, 0]} opacity={0.35} scale={8} blur={2.5} far={3} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.15, 0]} receiveShadow>
        <circleGeometry args={[3.2, 64]} />
        <meshStandardMaterial color="#d4dde6" roughness={0.95} metalness={0} />
      </mesh>
    </Canvas>
  )
}
