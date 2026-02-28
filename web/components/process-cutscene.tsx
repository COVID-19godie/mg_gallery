"use client";

import { motion } from "framer-motion";
import { useEffect, useMemo, useRef, useState } from "react";

import { DevelopPipeline, MediumType, toMediaUrl } from "@/lib/api";

interface StageSpec {
  label: string;
  durationMs: number;
}

const POLAROID_SCRIPT: StageSpec[] = [
  { label: "白片上相", durationMs: 350 },
  { label: "潜影浮现", durationMs: 550 },
  { label: "对比定型", durationMs: 450 },
];

const FILM_SCRIPT: StageSpec[] = [
  { label: "负片出现", durationMs: 550 },
  { label: "显影液扩散", durationMs: 800 },
  { label: "扫描成正片", durationMs: 750 },
  { label: "成片定格", durationMs: 550 },
];

interface Props {
  open: boolean;
  mediumType: MediumType;
  pipeline?: DevelopPipeline;
  progressText: string;
  batchProgress?: number;
  previewUrl?: string;
  negativePreviewUrl?: string;
  canSkip?: boolean;
  onSkip?: () => void;
}

export function ProcessCutscene({
  open,
  mediumType,
  pipeline,
  progressText,
  batchProgress,
  previewUrl,
  negativePreviewUrl,
  canSkip = true,
  onSkip,
}: Props) {
  const [stageIndex, setStageIndex] = useState(0);
  const timersRef = useRef<number[]>([]);

  const script = useMemo(
    () =>
      pipeline === "film_negative_scan" || mediumType === "film"
        ? FILM_SCRIPT
        : POLAROID_SCRIPT,
    [pipeline, mediumType],
  );

  useEffect(() => {
    if (!open) {
      setStageIndex(0);
      return;
    }

    timersRef.current.forEach((timer) => window.clearTimeout(timer));
    timersRef.current = [];

    let elapsed = 0;
    for (let i = 1; i < script.length; i += 1) {
      elapsed += script[i - 1].durationMs;
      const timer = window.setTimeout(() => setStageIndex(i), elapsed);
      timersRef.current.push(timer);
    }

    return () => {
      timersRef.current.forEach((timer) => window.clearTimeout(timer));
      timersRef.current = [];
    };
  }, [open, script]);

  if (!open) return null;

  const activeStage = script[Math.min(stageIndex, script.length - 1)];
  const localProgress = (stageIndex + 1) / script.length;
  const filmStageUrl = toMediaUrl(stageIndex <= 2 ? negativePreviewUrl || previewUrl || "" : previewUrl || "");
  const polaroidStageUrl = toMediaUrl(previewUrl || "");
  const mergedProgress =
    typeof batchProgress === "number"
      ? Math.max(localProgress, Math.min(1, Math.max(0, batchProgress)))
      : localProgress;

  return (
    <div className="cutscene-overlay">
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="cutscene-card"
      >
        <p className="text-xs uppercase tracking-[0.18em] text-slate-500">
          {mediumType === "polaroid" ? "拍立得显影" : "胶片负片扫描"}
        </p>

        <div className={`process-stage process-stage--${mediumType}`}>
          {mediumType === "film" ? (
            <>
              {filmStageUrl ? (
                <img src={filmStageUrl} alt="film stage" className="process-stage__image" />
              ) : (
                <div className="process-stage__placeholder">负片显影中...</div>
              )}
              <span className={`process-stage__scan process-stage__scan--${stageIndex}`} aria-hidden />
            </>
          ) : (
            <>
              {polaroidStageUrl ? (
                <img src={polaroidStageUrl} alt="polaroid stage" className="process-stage__image" />
              ) : (
                <div className="process-stage__placeholder">拍立得显影中...</div>
              )}
              <span className={`process-stage__veil process-stage__veil--${stageIndex}`} aria-hidden />
            </>
          )}
        </div>

        <p className="mt-3 text-sm font-medium text-slate-800">{activeStage.label}</p>
        <p className="mt-1 text-xs text-slate-600">{progressText}</p>

        <div className="mt-3 h-2 rounded-full bg-white/50">
          <motion.div
            className="h-full rounded-full bg-slate-800/75"
            initial={{ width: "8%" }}
            animate={{ width: `${Math.round(mergedProgress * 100)}%` }}
            transition={{ duration: 0.28, ease: "easeOut" }}
          />
        </div>

        {canSkip ? (
          <button type="button" className="surface-muted mt-4 min-h-11 px-3 py-2 text-sm" onClick={onSkip}>
            跳过动画（保留处理）
          </button>
        ) : null}
      </motion.div>
    </div>
  );
}
