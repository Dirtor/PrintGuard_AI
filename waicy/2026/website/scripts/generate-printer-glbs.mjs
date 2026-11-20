/**
 * Generate brand-distinct stylized FDM printer GLBs (no external assets).
 * Run: node scripts/generate-printer-glbs.mjs
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { Blob } from 'node:buffer'
import * as THREE from 'three'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'

// GLTFExporter expects browser FileReader/Blob
globalThis.Blob = Blob
globalThis.FileReader = class FileReader {
  result = null
  onloadend = null
  onerror = null
  readAsArrayBuffer(blob) {
    Promise.resolve(blob.arrayBuffer())
      .then((buf) => {
        this.result = buf
        this.onloadend?.({ target: this })
      })
      .catch((err) => this.onerror?.(err))
  }
  readAsDataURL(blob) {
    Promise.resolve(blob.arrayBuffer())
      .then((buf) => {
        this.result = `data:application/octet-stream;base64,${Buffer.from(buf).toString('base64')}`
        this.onloadend?.({ target: this })
      })
      .catch((err) => this.onerror?.(err))
  }
}

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const OUT = path.join(__dirname, '../public/models/printers')

function box(w, h, d, color, x = 0, y = 0, z = 0, metalness = 0.25, roughness = 0.55) {
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, d),
    new THREE.MeshStandardMaterial({ color, metalness, roughness })
  )
  mesh.position.set(x, y, z)
  mesh.castShadow = true
  mesh.receiveShadow = true
  return mesh
}

function cyl(rTop, rBot, h, color, x, y, z, rx = 0, ry = 0, rz = 0) {
  const mesh = new THREE.Mesh(
    new THREE.CylinderGeometry(rTop, rBot, h, 24),
    new THREE.MeshStandardMaterial({ color, metalness: 0.2, roughness: 0.6 })
  )
  mesh.position.set(x, y, z)
  mesh.rotation.set(rx, ry, rz)
  return mesh
}

/** Open-bed CoreXY-ish — Bambu Lab A1 vibe (white + teal accent) */
function buildBambuA1() {
  const g = new THREE.Group()
  g.name = 'bambu-a1'
  const white = 0xf2f4f6
  const teal = 0x00ae42
  const dark = 0x2c333a
  const bed = 0xd8dde2
  g.add(box(1.15, 0.1, 1.05, white, 0, 0.05, 0, 0.1, 0.7))
  g.add(box(0.95, 0.05, 0.18, dark, 0, 0.12, -0.42))
  ;[-0.48, 0.48].forEach((x) => g.add(box(0.07, 0.95, 0.07, dark, x, 0.55, -0.38, 0.4, 0.4)))
  g.add(box(1.05, 0.07, 0.08, dark, 0, 1.02, -0.38, 0.4, 0.4))
  g.add(box(0.95, 0.05, 0.06, teal, 0, 0.78, 0.02, 0.3, 0.45))
  g.add(box(0.16, 0.22, 0.16, white, 0.12, 0.62, 0.08, 0.15, 0.5))
  g.add(box(0.04, 0.08, 0.04, teal, 0.12, 0.48, 0.08))
  g.add(box(0.78, 0.035, 0.78, bed, 0, 0.18, 0.08, 0.05, 0.75))
  g.add(cyl(0.11, 0.11, 0.07, white, -0.58, 0.95, -0.15, 0, 0, Math.PI / 2))
  g.add(box(0.28, 0.12, 0.22, dark, 0.55, 0.2, 0.35))
  g.add(box(0.02, 0.04, 0.1, teal, 0.7, 0.2, 0.35))
  return g
}

/** Classic Prusa-style open frame — orange accents */
function buildPrusaMk4() {
  const g = new THREE.Group()
  g.name = 'prusa-mk4'
  const orange = 0xe87722
  const black = 0x1a1a1a
  const alum = 0x9aa3ab
  g.add(box(1.05, 0.08, 0.95, black, 0, 0.04, 0))
  ;[-0.42, 0.42].forEach((x) => {
    g.add(box(0.06, 1.05, 0.06, alum, x, 0.58, -0.32, 0.55, 0.35))
  })
  g.add(box(0.92, 0.06, 0.06, alum, 0, 1.1, -0.32, 0.55, 0.35))
  g.add(box(0.06, 0.06, 0.7, alum, -0.42, 0.35, 0.05, 0.55, 0.35))
  g.add(box(0.06, 0.06, 0.7, alum, 0.42, 0.35, 0.05, 0.55, 0.35))
  g.add(box(0.85, 0.05, 0.05, orange, 0, 0.85, 0.05))
  g.add(box(0.14, 0.2, 0.14, black, -0.05, 0.72, 0.1))
  g.add(box(0.03, 0.06, 0.03, orange, -0.05, 0.6, 0.1))
  g.add(box(0.7, 0.03, 0.7, 0xc5ccd2, 0, 0.22, 0.08, 0.1, 0.7))
  g.add(box(0.22, 0.28, 0.18, black, 0.55, 0.22, -0.2))
  g.add(box(0.18, 0.04, 0.02, orange, 0.55, 0.3, -0.1))
  g.add(cyl(0.1, 0.1, 0.08, orange, -0.55, 1.05, -0.1, 0, 0, Math.PI / 2))
  return g
}

/** Enclosed CoreXY — Creality K1 vibe (black enclosure + accent) */
function buildCrealityK1() {
  const g = new THREE.Group()
  g.name = 'creality-k1'
  const black = 0x1e2226
  const accent = 0xd4a017
  const glass = 0x6a7a88
  g.add(box(1.05, 1.15, 1.0, black, 0, 0.58, 0, 0.15, 0.65))
  // front glass window
  const pane = box(0.72, 0.7, 0.02, glass, 0, 0.62, 0.51, 0.05, 0.25)
  pane.material.transparent = true
  pane.material.opacity = 0.45
  g.add(pane)
  g.add(box(0.75, 0.04, 0.75, 0xb8c0c8, 0, 0.2, 0, 0.1, 0.7))
  g.add(box(0.12, 0.12, 0.12, accent, 0.1, 0.55, 0))
  g.add(box(0.35, 0.08, 0.12, black, 0, 1.2, 0.35))
  g.add(box(0.2, 0.03, 0.08, accent, 0, 1.2, 0.42))
  g.add(cyl(0.1, 0.1, 0.08, 0xeeeeee, -0.55, 1.15, -0.15, 0, 0, Math.PI / 2))
  g.add(box(0.24, 0.22, 0.5, 0x2a3036, 0.62, 0.35, 0.05))
  g.add(box(0.02, 0.05, 0.12, accent, 0.75, 0.35, 0.05))
  return g
}

/** Generic open FDM */
function buildGeneric() {
  const g = new THREE.Group()
  g.name = 'generic-fdm'
  const blue = 0x7a9ab0
  const frame = 0x5c7384
  const body = 0x8fa4b3
  g.add(box(1.1, 0.12, 1.0, body, 0, 0.06, 0))
  ;[-0.45, 0.45].forEach((x) => g.add(box(0.08, 0.9, 0.08, frame, x, 0.55, -0.35, 0.45, 0.4)))
  g.add(box(1.0, 0.08, 0.1, frame, 0, 1.0, -0.35))
  g.add(box(0.9, 0.06, 0.08, blue, 0, 0.72, 0))
  g.add(box(0.14, 0.22, 0.14, 0x9eb4c2, 0.1, 0.58, 0.05))
  g.add(box(0.72, 0.04, 0.72, 0xc5d0d8, 0, 0.18, 0.05, 0.05, 0.75))
  g.add(box(0.22, 0.28, 0.55, 0x9aafbd, 0.62, 0.28, 0.1))
  g.add(cyl(0.12, 0.12, 0.08, 0xa8b8c4, -0.55, 0.95, -0.2, 0, 0, Math.PI / 2))
  return g
}

function normalize(group) {
  const box3 = new THREE.Box3().setFromObject(group)
  const size = new THREE.Vector3()
  box3.getSize(size)
  const center = new THREE.Vector3()
  box3.getCenter(center)
  group.position.sub(center)
  group.position.y += size.y / 2
  const scale = 1.0 / Math.max(size.y, 0.001)
  group.scale.setScalar(scale)
  group.updateMatrixWorld(true)
  return group
}

function exportGlb(group) {
  return new Promise((resolve, reject) => {
    const exporter = new GLTFExporter()
    exporter.parse(
      group,
      (result) => {
        if (result instanceof ArrayBuffer) resolve(Buffer.from(result))
        else reject(new Error('Expected binary GLB'))
      },
      (err) => reject(err),
      { binary: true }
    )
  })
}

// prusa-mk4.glb is produced separately from PrusaSlicer gantry STL (see README).
const builders = {
  'bambu-a1.glb': buildBambuA1,
  'creality-k1.glb': buildCrealityK1,
  'generic-fdm.glb': buildGeneric,
}

if (process.env.INCLUDE_STYLIZED_PRUSA === '1') {
  builders['prusa-mk4.glb'] = buildPrusaMk4
}

fs.mkdirSync(OUT, { recursive: true })

for (const [filename, build] of Object.entries(builders)) {
  const group = normalize(build())
  const buf = await exportGlb(group)
  const dest = path.join(OUT, filename)
  fs.writeFileSync(dest, buf)
  console.log('wrote', dest, `(${buf.length} bytes)`)
}
