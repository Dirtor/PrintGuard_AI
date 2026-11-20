const fs = require('node:fs')
const vm = require('node:vm')
const path = require('node:path')
const assert = require('node:assert/strict')
// Load the installed compiler directly, avoiding runtime compile-cache locks.
const filename = path.resolve(__dirname, '../node_modules/typescript/lib/typescript.js')
const compiler = { exports: {} }
vm.runInNewContext(fs.readFileSync(filename, 'utf8'), {
  module: compiler, exports: compiler.exports, require, process, console, Buffer,
  setTimeout, clearTimeout, __filename: filename, __dirname: path.dirname(filename),
})
const ts = compiler.exports
const source = fs.readFileSync(path.resolve(__dirname, '../lib/stage-types.ts'), 'utf8')
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS } })
const loaded = { exports: {} }
vm.runInNewContext(compiled.outputText, { module: loaded, exports: loaded.exports })
const { successRateFromRisk, predictionOutcome, canAcceptFile, isDrawerLocked } = loaded.exports
for (const [risk, outcome] of [[0, 'successParrot'], [49, 'successParrot'], [50, 'successParrot'], [51, 'failYarn'], [100, 'failYarn']]) {
  assert.equal(predictionOutcome(risk), outcome)
  assert.equal(successRateFromRisk(risk), 100 - risk)
}
for (const bad of [NaN, Infinity, undefined, null, '50', -1, 101]) assert.throws(() => predictionOutcome(bad))
for (const phase of ['uploading', 'ingesting', 'printing', 'successParrot', 'failYarn', 'clearing', 'paperFalling']) {
  assert.equal(isDrawerLocked(phase), true)
  assert.equal(canAcceptFile(phase, true), false)
}
assert.equal(canAcceptFile('ready', true), true)
assert.equal(canAcceptFile('paperReady', true), true)
assert.equal(canAcceptFile('ready', false), false)
assert.equal(canAcceptFile('uploaded', true), true)
console.log('PASS: 50% boundary, invalid results, busy-state upload locks, and repeat predictions')

for (const file of ['app/page.tsx', 'components/stage/AnimationStage.tsx', 'components/stage/StageChrome.tsx', 'components/stage/ReportOverlay.tsx']) {
  const result = ts.transpileModule(fs.readFileSync(path.resolve(__dirname, '..', file), 'utf8'), { fileName: file, reportDiagnostics: true, compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.ESNext } })
  assert.equal((result.diagnostics || []).filter(d => d.category === ts.DiagnosticCategory.Error).length, 0, file)
}
console.log('PASS: modified page and animation components transpile')

// Exercise media completion callbacks without depending on real playback clocks.
const stageSource = fs.readFileSync(path.resolve(__dirname, '../components/stage/AnimationStage.tsx'), 'utf8')
const stageJs = ts.transpileModule(stageSource, { compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS } }).outputText
function mountStage(phase, reducedMotion = false) {
  const calls = { ingest: 0, outcome: 0, paper: 0, report: 0, cleared: 0 }
  const media = { currentTime: 0, play: () => Promise.resolve() }
  let ref = 0
  const effects = [], timers = []
  const mockedReact = {
    useRef: value => ({ current: ref++ === 0 ? media : value }),
    useState: value => [value, () => {}],
    useEffect: fn => effects.push(fn),
  }
  const jsx = (type, props) => ({ type, props })
  const module = { exports: {} }
  vm.runInNewContext(stageJs, {
    module, exports: module.exports,
    require: name => name === 'react' ? mockedReact : { jsx, jsxs: jsx },
    window: { setTimeout: fn => { timers.push(fn); return 1 }, clearTimeout: () => {} },
  })
  const tree = module.exports.AnimationStage({ phase, reducedMotion,
    onPrinterClick: () => {}, onIngested: () => calls.ingest++,
    onOutcomeFinished: () => calls.outcome++, onPaperLanded: () => calls.paper++,
    onReportClick: () => calls.report++, onSceneCleared: () => calls.cleared++,
  })
  effects.forEach(fn => fn())
  function find(node, type) {
    if (!node || typeof node !== 'object') return null
    if (node.type === type) return node
    return [node.props?.children].flat(Infinity).map(child => find(child, type)).find(Boolean)
  }
  return { calls, media, timers, find: type => find(tree, type) }
}
for (const [phase, callback] of [['ingesting', 'ingest'], ['successParrot', 'outcome'], ['failYarn', 'outcome'], ['paperFalling', 'paper']]) {
  const stage = mountStage(phase)
  stage.find('video').props.onEnded()
  stage.find('video').props.onEnded()
  assert.equal(stage.calls[callback], 1, phase + ' must advance exactly once')
  assert.equal(stage.calls.report, 0, 'media must not auto-open the report')
}
const waiting = mountStage('printing')
waiting.media.currentTime = 5.5
waiting.find('video').props.onTimeUpdate()
assert.equal(waiting.media.currentTime, 2.1)
assert.equal(waiting.calls.outcome, 0)
const landed = mountStage('paperReady')
assert.equal(landed.calls.report, 0)
landed.find('button').props.onClick()
assert.equal(landed.calls.report, 1)
const reduced = mountStage('paperFalling', true)
reduced.timers.forEach(fn => fn())
assert.equal(reduced.calls.paper, 1)
console.log('PASS: both outcome clips → falling paper → click-to-open, duplicate events, waiting loop, reduced motion')

const clearing = mountStage('clearing')
clearing.timers.forEach(fn => fn())
assert.equal(clearing.calls.cleared, 1)
assert.equal(clearing.calls.paper, 0, 'clearing must finish before report animation starts')
console.log('PASS: upload/clear locks, uploaded-file replacement, clear-scene transition')
