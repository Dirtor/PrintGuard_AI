'use client'

import React, { Component, Suspense, useEffect, useMemo, useState, type ReactNode } from 'react'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { ProceduralPrinter } from './ProceduralPrinter'
import type { PrinterDef } from '@/lib/printers'

type Props = {
  printer: PrinterDef | null
  selected?: boolean
  printing?: boolean
  onPrinterClick?: () => void
}

function GlbPrinter({
  path,
  selected,
  printing,
  onClick,
}: {
  path: string
  selected?: boolean
  printing?: boolean
  onClick?: () => void
}) {
  const gltf = useGLTF(path)
  const scene = useMemo(() => {
    const cloned = gltf.scene.clone(true)
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh
        mesh.castShadow = true
        mesh.receiveShadow = true
      }
    })
    return cloned
  }, [gltf.scene])

  return (
    <group
      scale={selected ? 1.02 : 1}
      onClick={(e) => {
        e.stopPropagation()
        onClick?.()
      }}
    >
      <primitive object={scene} />
      {printing && (
        <pointLight position={[0.1, 0.7, 0.2]} intensity={0.8} color="#9eb8c8" distance={2} />
      )}
    </group>
  )
}

class LoadCatch extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (this.state.failed) return this.props.fallback
    return this.props.children
  }
}

function ResolvedPrinter({
  path,
  selected,
  printing,
  onClick,
}: {
  path: string
  selected?: boolean
  printing?: boolean
  onClick?: () => void
}) {
  const [available, setAvailable] = useState<boolean | null>(null)

  useEffect(() => {
    let cancelled = false
    fetch(path, { method: 'HEAD' })
      .then((res) => {
        if (!cancelled) setAvailable(res.ok)
      })
      .catch(() => {
        if (!cancelled) setAvailable(false)
      })
    return () => {
      cancelled = true
    }
  }, [path])

  const fallback = (
    <ProceduralPrinter
      selected={selected}
      printing={printing}
      onClick={(e) => {
        ;(e as { stopPropagation?: () => void }).stopPropagation?.()
        onClick?.()
      }}
    />
  )

  if (available === null || available === false) return fallback

  return (
    <LoadCatch fallback={fallback}>
      <Suspense fallback={fallback}>
        <GlbPrinter path={path} selected={selected} printing={printing} onClick={onClick} />
      </Suspense>
    </LoadCatch>
  )
}

export function PrinterModel({ printer, selected, printing, onPrinterClick }: Props) {
  if (!printer) {
    return (
      <ProceduralPrinter
        selected={selected}
        printing={printing}
        onClick={(e) => {
          ;(e as { stopPropagation?: () => void }).stopPropagation?.()
          onPrinterClick?.()
        }}
      />
    )
  }

  return (
    <ResolvedPrinter
      path={printer.glbPath}
      selected={selected}
      printing={printing}
      onClick={onPrinterClick}
    />
  )
}
