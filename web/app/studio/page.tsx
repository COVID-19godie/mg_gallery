"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { FrameAssetPicker } from "@/components/frame-asset-picker";
import { FrameCutscene } from "@/components/frame-cutscene";
import { FrameShell } from "@/components/frame-shell";
import { NegativeStagePreview } from "@/components/negative-stage-preview";
import { ProcessCutscene } from "@/components/process-cutscene";
import { StudioTimeline } from "@/components/studio-timeline";
import { WidgetSurface } from "@/components/widget-surface";
import {
  Album,
  FrameStyle,
  ImageAsset,
  MediumType,
  ProcessBatch,
  RollType,
  homeBoards,
  studioBatchFrame,
  studioLibrary,
  studioProcessBatch,
  studioReprocess,
  studioSetFrame,
  studioUpload,
  toMediaUrl,
} from "@/lib/api";

const ROLL_OPTIONS: Array<{ value: RollType; label: string }> = [
  { value: "135_36", label: "135-36" },
  { value: "135_24", label: "135-24" },
  { value: "120_645", label: "120 6x4.5 (16)" },
  { value: "120_66", label: "120 6x6 (12)" },
  { value: "120_67", label: "120 6x7 (10)" },
  { value: "120_69", label: "120 6x9 (8)" },
];

function toggleSet(prev: Set<string>, id: string): Set<string> {
  const next = new Set(prev);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  return next;
}

export default function StudioPage() {
  const [boards, setBoards] = useState<Album[]>([]);
  const [boardId, setBoardId] = useState("");

  const [processingItems, setProcessingItems] = useState<ImageAsset[]>([]);
  const [readyItems, setReadyItems] = useState<ImageAsset[]>([]);

  const [selectedProcessing, setSelectedProcessing] = useState<Set<string>>(new Set());
  const [selectedReady, setSelectedReady] = useState<Set<string>>(new Set());

  const [mediumType, setMediumType] = useState<MediumType>("polaroid");
  const [rollType, setRollType] = useState<RollType>("135_36");
  const [frameStyle, setFrameStyle] = useState<FrameStyle>("none");
  const [filmPreset, setFilmPreset] = useState("kodak_gold_200");
  const [intensity, setIntensity] = useState(1);

  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [batchInfo, setBatchInfo] = useState<ProcessBatch | null>(null);

  const [cutsceneOpen, setCutsceneOpen] = useState(false);
  const [cutsceneText, setCutsceneText] = useState("准备显影...");
  const [cutscenePreview, setCutscenePreview] = useState("");
  const [cutsceneNegativePreview, setCutsceneNegativePreview] = useState("");

  const [frameCutsceneOpen, setFrameCutsceneOpen] = useState(false);
  const [frameCutsceneLabel, setFrameCutsceneLabel] = useState("相框处理中");
  const [frameCutsceneCount, setFrameCutsceneCount] = useState(0);

  const refresh = async () => {
    setLoading(true);
    setError("");
    try {
      const [boardList, processing, ready] = await Promise.all([
        homeBoards(),
        studioLibrary("processing"),
        studioLibrary("ready_in_dock"),
      ]);
      setBoards(boardList);
      if (!boardId && boardList.length > 0) {
        setBoardId(boardList[0].id);
      }
      setProcessingItems(processing);
      setReadyItems(ready);
      setSelectedProcessing(new Set());
      setSelectedReady(new Set());
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const processingTargetIds = useMemo(() => {
    if (selectedProcessing.size > 0) {
      return Array.from(selectedProcessing);
    }
    return processingItems.map((item) => item.id);
  }, [selectedProcessing, processingItems]);

  const readyTargetIds = useMemo(() => {
    if (selectedReady.size > 0) {
      return Array.from(selectedReady);
    }
    return readyItems.map((item) => item.id);
  }, [selectedReady, readyItems]);

  const failedItems = useMemo(
    () => processingItems.filter((item) => item.processStatus === "failed"),
    [processingItems],
  );

  const latestReady = readyItems[0];
  const batchStageText = batchInfo?.activeStage ?? (working ? "processing" : "queued");
  const batchProgressPercent =
    typeof batchInfo?.progress === "number" ? Math.round(batchInfo.progress * 100) : working ? 55 : 0;

  const activeStepId = useMemo(() => {
    if (cutsceneOpen) return "develop";
    if (working) return "develop";
    if (readyItems.length > 0 && selectedReady.size > 0) return "frame";
    if (readyItems.length > 0) return "dock";
    if (processingItems.length > 0) return "medium";
    return "upload";
  }, [cutsceneOpen, working, readyItems.length, selectedReady.size, processingItems.length]);

  const steps = useMemo(
    () => [
      {
        id: "upload",
        title: "Step 1 上传原图",
        hint: "把照片放进制作队列",
        active: activeStepId === "upload",
        done: processingItems.length + readyItems.length > 0,
      },
      {
        id: "medium",
        title: "Step 2 介质装载",
        hint: "选择拍立得或胶片卷模板",
        active: activeStepId === "medium",
        done: processingItems.length > 0 || readyItems.length > 0,
      },
      {
        id: "develop",
        title: "Step 3 显影流程",
        hint: "拍立得显影 / 胶片负片扫描",
        active: activeStepId === "develop",
        done: !!batchInfo && (batchInfo.status === "done" || batchInfo.status === "failed"),
      },
      {
        id: "frame",
        title: "Step 4 相框后处理",
        hint: "可选加框、换框、去框",
        active: activeStepId === "frame",
        done: readyItems.some((item) => item.frameStyle !== "none"),
      },
      {
        id: "dock",
        title: "Step 5 成片入 Dock",
        hint: "成片进入首页 Dock 待贴",
        active: activeStepId === "dock",
        done: readyItems.length > 0,
      },
    ],
    [activeStepId, processingItems.length, readyItems, batchInfo],
  );

  const onUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    try {
      await studioUpload(Array.from(files), boardId || undefined);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    }
  };

  const processSelected = async () => {
    if (processingTargetIds.length === 0) return;

    const firstItem = processingItems.find((item) => item.id === processingTargetIds[0]) ?? processingItems[0];
    setCutscenePreview(firstItem ? toMediaUrl(firstItem.originalUrlLocal) : "");
    setCutsceneNegativePreview(firstItem ? toMediaUrl(firstItem.negativeUrlLocal || firstItem.originalUrlLocal) : "");
    setCutsceneText(mediumType === "film" ? "负片显影与扫描中..." : "拍立得显影中...");
    setCutsceneOpen(true);
    setWorking(true);
    setError("");

    try {
      const batch = await studioProcessBatch({
        imageIds: processingTargetIds,
        mediumType,
        rollType: mediumType === "film" ? rollType : undefined,
        animationProfile: "cinematic_fast",
        defaultParams: {
          frameStyle,
          filmPreset,
          intensity,
        },
      });
      setBatchInfo(batch);
      setCutsceneText(batch.status === "failed" ? "部分失败，保留在队列可重做" : "显影完成，成片已入 Dock");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "制作失败");
    } finally {
      setWorking(false);
      window.setTimeout(() => setCutsceneOpen(false), 180);
    }
  };

  const retryFailed = async (imageId: string) => {
    setError("");
    try {
      await studioReprocess(imageId, {
        intensity,
        filmPreset,
      });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "重做失败");
    }
  };

  const applyBatchFrame = async () => {
    if (readyTargetIds.length === 0) return;
    setError("");
    setFrameCutsceneLabel("批量相框处理中");
    setFrameCutsceneCount(readyTargetIds.length);
    setFrameCutsceneOpen(true);
    try {
      await studioBatchFrame(readyTargetIds, frameStyle);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "批量相框失败");
    } finally {
      window.setTimeout(() => setFrameCutsceneOpen(false), 620);
    }
  };

  const applySingleFrame = async (image: ImageAsset, nextFrame: FrameStyle) => {
    setError("");
    setFrameCutsceneLabel("单张相框处理中");
    setFrameCutsceneCount(1);
    setFrameCutsceneOpen(true);
    try {
      await studioSetFrame(image.id, nextFrame);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "相框处理失败");
    } finally {
      window.setTimeout(() => setFrameCutsceneOpen(false), 620);
    }
  };

  return (
    <main className="mac-shell studio-shell">
      <ProcessCutscene
        open={cutsceneOpen}
        mediumType={mediumType}
        pipeline={mediumType === "film" ? "film_negative_scan" : "polaroid_reveal"}
        progressText={cutsceneText}
        batchProgress={batchInfo?.progress}
        previewUrl={cutscenePreview}
        negativePreviewUrl={cutsceneNegativePreview}
        onSkip={() => setCutsceneOpen(false)}
      />
      <FrameCutscene open={frameCutsceneOpen} label={frameCutsceneLabel} count={frameCutsceneCount} />

      <WidgetSurface variant="elevated" className="p-5 md:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link href="/" className="text-xs text-slate-500 hover:text-slate-700">
              返回前台贴图
            </Link>
            <h1 className="mt-1 text-2xl font-semibold text-slate-900">Studio 制作台</h1>
            <p className="mt-1 text-sm text-slate-600">
              上传后按流程制作：选择介质、执行显影、可选加框，完成后自动进入首页 Dock。
            </p>
          </div>
          <Link href="/studio/recycle" className="surface-muted min-h-11 px-3 py-2 text-sm">
            回收站
          </Link>
        </div>

        <div className="mt-4">
          <StudioTimeline steps={steps} />
        </div>

        {loading ? <p className="mt-3 text-sm text-slate-500">加载中...</p> : null}
        {error ? <p className="mt-3 text-sm text-rose-600">{error}</p> : null}

        <section className="studio-step mt-4" id="step-upload">
          <WidgetSurface variant="muted" className="p-4">
            <div className="studio-step__head">
              <h2 className="studio-step__title">Step 1 上传区</h2>
              <p className="studio-step__hint">把原图放入制作队列</p>
            </div>

            <div className="mt-3 grid gap-2 md:grid-cols-[1fr_auto]">
              <select
                value={boardId}
                onChange={(event) => setBoardId(event.target.value)}
                className="surface-muted min-h-11 px-3 py-2 text-sm"
              >
                {boards.map((board) => (
                  <option key={board.id} value={board.id}>
                    {board.name}
                  </option>
                ))}
              </select>
              <label className="surface-muted flex min-h-11 cursor-pointer items-center justify-center px-4 py-2 text-sm">
                选择照片上传
                <input
                  type="file"
                  accept="image/*"
                  multiple
                  className="hidden"
                  onChange={(event) => void onUpload(event.target.files)}
                />
              </label>
            </div>

            <div className="studio-pill-row mt-3">
              <span className="studio-pill">待制作 {processingItems.length}</span>
              <span className="studio-pill">已成片 {readyItems.length}</span>
              <span className="studio-pill">失败 {failedItems.length}</span>
            </div>

            <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {processingItems.slice(0, 9).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="studio-raw-card"
                  data-selected={selectedProcessing.has(item.id)}
                  onClick={() => setSelectedProcessing((prev) => toggleSet(prev, item.id))}
                >
                  <img src={toMediaUrl(item.originalUrlLocal)} alt="raw" className="h-24 w-full rounded object-cover" />
                  <span className="mt-1 block text-[11px] text-slate-600">
                    #{item.id.slice(0, 8)} {selectedProcessing.has(item.id) ? "· 已选" : ""}
                  </span>
                </button>
              ))}
            </div>
          </WidgetSurface>
        </section>

        <section className="studio-step mt-3" id="step-medium">
          <WidgetSurface variant="primary" className="p-4">
            <div className="studio-step__head">
              <h2 className="studio-step__title">Step 2 介质与卷模板</h2>
              <p className="studio-step__hint">先选择拍立得或胶片，再决定卷规格</p>
            </div>

            <div className="mt-3 grid gap-2 md:grid-cols-2">
              <div className="surface-muted flex min-h-11 items-center gap-2 px-2 py-2">
                <button
                  type="button"
                  className={`studio-segment ${mediumType === "polaroid" ? "is-active" : ""}`}
                  onClick={() => setMediumType("polaroid")}
                >
                  拍立得
                </button>
                <button
                  type="button"
                  className={`studio-segment ${mediumType === "film" ? "is-active" : ""}`}
                  onClick={() => setMediumType("film")}
                >
                  胶片
                </button>
              </div>

              {mediumType === "film" ? (
                <select
                  value={rollType}
                  onChange={(event) => setRollType(event.target.value as RollType)}
                  className="surface-muted min-h-11 px-3 py-2 text-sm"
                >
                  {ROLL_OPTIONS.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
              ) : (
                <div className="surface-muted flex min-h-11 items-center px-3 py-2 text-sm text-slate-600">
                  拍立得流程不需要卷模板
                </div>
              )}

              <input
                value={filmPreset}
                onChange={(event) => setFilmPreset(event.target.value)}
                disabled={mediumType !== "film"}
                placeholder="胶片预设，如 kodak_gold_200"
                className="surface-muted min-h-11 px-3 py-2 text-sm disabled:opacity-50"
              />

              <label className="surface-muted flex min-h-11 items-center gap-3 px-3 py-2 text-sm text-slate-600">
                强度 {intensity.toFixed(2)}
                <input
                  type="range"
                  min={0.1}
                  max={2}
                  step={0.05}
                  value={intensity}
                  onChange={(event) => setIntensity(Number(event.target.value))}
                  className="ios-slider w-full"
                />
              </label>
            </div>
          </WidgetSurface>
        </section>

        <section className="studio-step mt-3" id="step-develop">
          <WidgetSurface variant="muted" className="p-4">
            <div className="studio-step__head">
              <h2 className="studio-step__title">Step 3 显影舞台</h2>
              <p className="studio-step__hint">拍立得慢慢显影；胶片先出负片再扫描正片</p>
            </div>

            <div className="mt-3 grid gap-3 lg:grid-cols-[1.4fr_1fr]">
              <NegativeStagePreview item={latestReady} />

              <div className="surface-muted p-3">
                <p className="text-xs text-slate-500">批次状态</p>
                <p className="mt-1 text-sm text-slate-800">
                  {batchInfo || working ? `${batchStageText} · ${batchProgressPercent}%` : "尚未开始"}
                </p>
                <button
                  type="button"
                  className="surface-muted mt-3 min-h-11 w-full px-3 py-2 text-sm"
                  disabled={processingTargetIds.length === 0 || working}
                  onClick={() => void processSelected()}
                >
                  {working ? "处理中..." : `开始制作 (${processingTargetIds.length})`}
                </button>

                {failedItems.length > 0 ? (
                  <div className="mt-3 space-y-2">
                    <p className="text-xs text-rose-600">失败项可单独重做</p>
                    {failedItems.slice(0, 4).map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        className="surface-muted min-h-11 w-full px-3 py-2 text-left text-xs"
                        onClick={() => void retryFailed(item.id)}
                      >
                        重做 #{item.id.slice(0, 8)}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>
            </div>
          </WidgetSurface>
        </section>

        <section className="studio-step mt-3" id="step-frame">
          <WidgetSurface variant="primary" className="p-4">
            <div className="studio-step__head">
              <h2 className="studio-step__title">Step 4 相框工坊（可选）</h2>
              <p className="studio-step__hint">加框、换框、去框是独立后处理，默认无框</p>
            </div>

            <div className="mt-3 grid gap-3 lg:grid-cols-[1fr_auto]">
              <FrameAssetPicker value={frameStyle} onChange={setFrameStyle} />
              <button
                type="button"
                className="surface-muted min-h-11 px-4 py-2 text-sm"
                disabled={readyTargetIds.length === 0}
                onClick={() => void applyBatchFrame()}
              >
                批量应用相框 ({readyTargetIds.length})
              </button>
            </div>
          </WidgetSurface>
        </section>

        <section className="studio-step mt-3" id="step-dock">
          <WidgetSurface variant="muted" className="p-4">
            <div className="studio-step__head">
              <h2 className="studio-step__title">Step 5 成片托盘（入 Dock）</h2>
              <p className="studio-step__hint">点击多选后可批量套框；单张可直接换框</p>
            </div>

            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {readyItems.map((item) => (
                <article key={item.id} className="studio-ready-card" data-selected={selectedReady.has(item.id)}>
                  <button
                    type="button"
                    className="w-full text-left"
                    onClick={() => setSelectedReady((prev) => toggleSet(prev, item.id))}
                  >
                    <FrameShell frameStyle={item.frameStyle} className="h-40 w-full overflow-hidden">
                      <img
                        src={toMediaUrl(item.renderedUrlLocal || item.originalUrlLocal)}
                        alt={item.aiCategory}
                        className="h-full w-full object-cover"
                      />
                    </FrameShell>
                    <p className="mt-1 text-[11px] text-slate-600">
                      #{item.id.slice(0, 8)} · {item.medium === "film" ? "胶片" : "拍立得"}
                      {selectedReady.has(item.id) ? " · 已选" : ""}
                    </p>
                  </button>

                  <select
                    value={item.frameStyle}
                    onChange={(event) => void applySingleFrame(item, event.target.value as FrameStyle)}
                    className="surface-muted mt-2 min-h-11 w-full px-2 py-1 text-xs"
                  >
                    <option value="none">无相框</option>
                    <option value="polaroid">拍立得框</option>
                    <option value="kodak_film">胶片框</option>
                    <option value="oil_paint">油画框</option>
                  </select>
                </article>
              ))}
            </div>

            {readyItems.length === 0 ? (
              <p className="mt-3 text-sm text-slate-500">暂无成片，先完成显影流程。</p>
            ) : null}
          </WidgetSurface>
        </section>
      </WidgetSurface>
    </main>
  );
}
