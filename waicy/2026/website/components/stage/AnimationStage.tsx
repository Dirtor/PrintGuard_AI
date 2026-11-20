'use client'
import { useLanguage } from '@/lib/i18n'

import { useEffect, useRef, useState } from 'react'
import type { StagePhase } from '@/lib/stage-types'

type Props = {
  phase: StagePhase
  onPrinterClick: () => void
  onIngested: () => void
  onOutcomeFinished: () => void
  onSceneCleared: () => void
  onPaperLanded: () => void
  onReportClick: () => void
}

export function AnimationStage(props: Props) {
  const { t } = useLanguage()
  const { phase } = props
  const video = useRef<HTMLVideoElement>(null)
  const completed = useRef(false)
  const outcome = useRef('success')
  const [playBlocked, setPlayBlocked] = useState(false)
  const [mediaError, setMediaError] = useState(false)
  const [buffering, setBuffering] = useState(false)
  if (phase === 'successParrot') outcome.current = 'success'
  if (phase === 'failYarn') outcome.current = 'failure'
  const source = phase === 'ingesting' ? 'ingest' : phase === 'failYarn' ? 'failure'
    : phase === 'paperFalling' ? 'report' : phase === 'clearing' ? outcome.current : 'success'
  const animated = ['ingesting', 'printing', 'successParrot', 'failYarn', 'clearing', 'paperFalling'].includes(phase)
  const paper = phase === 'paperReady' || phase === 'reportOut'
  const finish = () => {
    if (completed.current) return
    completed.current = true
    if (phase === 'ingesting') props.onIngested()
    else if (phase === 'successParrot' || phase === 'failYarn') props.onOutcomeFinished()
    else if (phase === 'paperFalling') props.onPaperLanded()
  }
  const play = () => {
    setPlayBlocked(false)
    void video.current?.play().catch(() => setPlayBlocked(true))
  }
  useEffect(() => {
    completed.current = false
    setPlayBlocked(false); setMediaError(false); setBuffering(false)
    if (phase === 'clearing') {
      const timer = window.setTimeout(props.onSceneCleared, 750)
      return () => window.clearTimeout(timer)
    }
    // Success continues the same video element after the analysis waiting loop.
    if (phase === 'successParrot' && video.current) {
      if (video.current.currentTime < 5.4) video.current.currentTime = 5.4
      play()
    }
    // Phase callbacks intentionally capture this phase and its completion guard.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase])

  return (
    <div className="pg-animation-stage" aria-label={t("打印预测动画舞台")} aria-busy={['uploading', 'printing'].includes(phase)}>
      {animated ? (
        <video key={source} ref={video} src={`/animations/${source}.mp4?v=${source === 'ingest' ? 'upper-right-20261115' : 'continuous-1'}`}
          muted playsInline autoPlay preload="auto" onWaiting={() => setBuffering(true)} onPlaying={() => setBuffering(false)} className={`pg-stage-media ${phase === 'clearing' ? 'pg-scene-clear' : ''}`}
          poster={phase === 'ingesting' || phase === 'printing' ? '/animations/printer-idle.jpg?v=continuous-2' : undefined}
          onLoadedMetadata={() => {
            if (video.current && (phase === 'successParrot' || phase === 'failYarn')) video.current.currentTime = 5.4
            play()
          }}
          onTimeUpdate={() => {
            if (phase === 'printing' && video.current && video.current.currentTime >= 5.4) video.current.currentTime = 2.1
          }}
          onEnded={() => {
            if (phase === 'printing' && video.current) { video.current.currentTime = 2.1; play() }
            else finish()
          }} onError={() => { setMediaError(true); setBuffering(false) }} />
      ) : phase !== 'clearing' ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={`/animations/${paper ? 'report-ready' : 'printer-idle'}.jpg?v=continuous-2`}
          alt={paper ? t("已落下的分析报告") : t("灰白机身与深绿色饰条的打印机")} className="pg-stage-media" />
      ) : null}
      {!animated && !paper && phase !== 'uploading' && (
        <button type="button" onClick={props.onPrinterClick}
          aria-label={phase === 'uploaded' ? t("选择打印机机型") : t("上传模型文件")}
          className="pg-printer-target" />
      )}
      {paper && (
        <button type="button" onClick={props.onReportClick} aria-label={t("点击报纸查看分析报告")} className="pg-paper-target">
          <span className="pg-paper-label">{t("点击报纸，查看分析报告")}</span>
        </button>
      )}
      {buffering && !mediaError && phase !== 'clearing' && <p role="status" className="absolute bottom-24 inset-x-0 text-center text-sm text-[#344751]">{t("动画加载中…")}</p>}
      {(playBlocked || mediaError) && phase !== 'clearing' && (
        <div className="absolute bottom-24 left-1/2 flex -translate-x-1/2 gap-3">
          <button type="button" onClick={() => {
            if (mediaError) { setMediaError(false); video.current?.load() }
            play()
          }} className="rounded-xl bg-white/95 px-5 py-3 text-sm shadow">
            {mediaError ? t("重试播放动画") : t("点击继续播放动画")}
          </button>
          {mediaError && phase !== 'printing' && <button type="button" onClick={finish} className="rounded-xl bg-white/95 px-4 py-3 text-sm shadow">{t("跳过本段")}</button>}
        </div>
      )}
    </div>
  )
}
