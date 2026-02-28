"use client";

import { useMemo } from "react";

import { ImageAsset, toMediaUrl } from "@/lib/api";

interface Props {
  item?: ImageAsset;
}

export function NegativeStagePreview({ item }: Props) {
  const positiveUrl = useMemo(() => {
    if (!item) return "";
    return toMediaUrl(item.renderedUrlLocal || item.originalUrlLocal);
  }, [item]);

  const negativeUrl = useMemo(() => {
    if (!item) return "";
    return toMediaUrl(item.negativeUrlLocal || item.originalUrlLocal);
  }, [item]);

  if (!item) {
    return (
      <div className="negative-preview empty">
        <p className="text-sm text-slate-500">这里会显示最近一张成片的显影流程预览。</p>
      </div>
    );
  }

  if (item.medium === "film") {
    return (
      <div className="negative-preview">
        <div className="negative-preview__panel negative-preview__negative">
          <p className="negative-preview__label">负片阶段</p>
          {negativeUrl ? (
            <img src={negativeUrl} alt="negative" className="h-full w-full object-cover" />
          ) : (
            <div className="process-stage__placeholder">负片生成中...</div>
          )}
          <span className="negative-preview__scanline" aria-hidden />
        </div>
        <div className="negative-preview__panel">
          <p className="negative-preview__label">扫描正片</p>
          {positiveUrl ? (
            <img src={positiveUrl} alt="positive" className="h-full w-full object-cover" />
          ) : (
            <div className="process-stage__placeholder">扫描中...</div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="negative-preview">
      <div className="negative-preview__panel polaroid-reveal">
        <p className="negative-preview__label">拍立得显影</p>
        {positiveUrl ? (
          <img src={positiveUrl} alt="polaroid" className="h-full w-full object-cover" />
        ) : (
          <div className="process-stage__placeholder">显影中...</div>
        )}
        <span className="polaroid-reveal__veil" aria-hidden />
      </div>
    </div>
  );
}
