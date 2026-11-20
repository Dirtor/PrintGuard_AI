'use client'

import { useEffect, useRef } from 'react'
import { useThree } from '@react-three/fiber'
import gsap from 'gsap'
import type { CameraMode } from '@/lib/stage-types'
import type { PrinterDef } from '@/lib/printers'

const IDLE_POS: [number, number, number] = [0, 1.15, 3.15]
const IDLE_TARGET: [number, number, number] = [0, 0.45, 0]

type Props = {
  mode: CameraMode
  printer: PrinterDef | null
  reducedMotion?: boolean
}

export function CameraRig({ mode, printer, reducedMotion }: Props) {
  const { camera } = useThree()
  const target = useRef({ x: IDLE_TARGET[0], y: IDLE_TARGET[1], z: IDLE_TARGET[2] })
  const tweenRef = useRef<gsap.core.Tween | null>(null)

  useEffect(() => {
    const drawer = printer?.drawerOffset ?? [0.55, 0.35, 0.35]
    const approachPos: [number, number, number] = [drawer[0] + 0.9, drawer[1] + 0.35, drawer[2] + 1.6]
    const approachTarget: [number, number, number] = [drawer[0], drawer[1], drawer[2]]
    const detailPos: [number, number, number] = [drawer[0] + 0.05, drawer[1] + 1.35, drawer[2] + 0.15]
    const detailTarget: [number, number, number] = [drawer[0], drawer[1] + 0.05, drawer[2]]

    tweenRef.current?.kill()

    if (mode === 'idle') {
      if (reducedMotion) {
        camera.position.set(...IDLE_POS)
        target.current = { x: IDLE_TARGET[0], y: IDLE_TARGET[1], z: IDLE_TARGET[2] }
        camera.lookAt(IDLE_TARGET[0], IDLE_TARGET[1], IDLE_TARGET[2])
        return
      }
      tweenRef.current = gsap.to(camera.position, {
        x: IDLE_POS[0],
        y: IDLE_POS[1],
        z: IDLE_POS[2],
        duration: 1.0,
        ease: 'power2.inOut',
        onUpdate: () => camera.lookAt(target.current.x, target.current.y, target.current.z),
      })
      gsap.to(target.current, {
        x: IDLE_TARGET[0],
        y: IDLE_TARGET[1],
        z: IDLE_TARGET[2],
        duration: 1.0,
        ease: 'power2.inOut',
      })
      return
    }

    // Drawer: front mid-shot → tight top-down
    if (reducedMotion) {
      camera.position.set(...detailPos)
      target.current = { x: detailTarget[0], y: detailTarget[1], z: detailTarget[2] }
      camera.lookAt(...detailTarget)
      return
    }

    camera.position.set(...approachPos)
    target.current = { x: approachTarget[0], y: approachTarget[1], z: approachTarget[2] }
    camera.lookAt(...approachTarget)

    const tl = gsap.timeline()
    tl.to(camera.position, {
      x: detailPos[0],
      y: detailPos[1],
      z: detailPos[2],
      duration: 1.15,
      ease: 'power2.inOut',
      onUpdate: () => camera.lookAt(target.current.x, target.current.y, target.current.z),
    })
    tl.to(
      target.current,
      {
        x: detailTarget[0],
        y: detailTarget[1],
        z: detailTarget[2],
        duration: 1.15,
        ease: 'power2.inOut',
      },
      0
    )
    tweenRef.current = tl as unknown as gsap.core.Tween

    return () => {
      tl.kill()
    }
  }, [mode, printer, camera, reducedMotion])

  return null
}
