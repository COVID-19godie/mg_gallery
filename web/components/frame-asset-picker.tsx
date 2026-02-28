"use client";

import clsx from "clsx";

import { FrameStyle } from "@/lib/api";

const OPTIONS: Array<{
  value: FrameStyle;
  label: string;
  asset: string;
  note: string;
}> = [
  {
    value: "none",
    label: "无相框",
    asset: "/assets/frames/frame-none.svg",
    note: "保留原始成像边缘",
  },
  {
    value: "polaroid",
    label: "拍立得框",
    asset: "/assets/frames/polaroid-mask.svg",
    note: "下边留白更宽",
  },
  {
    value: "kodak_film",
    label: "胶片框",
    asset: "/assets/frames/film-strip-mask.svg",
    note: "带孔洞边条",
  },
  {
    value: "oil_paint",
    label: "油画框",
    asset: "/assets/frames/oil-frame.svg",
    note: "厚边框纹理感",
  },
];

interface Props {
  value: FrameStyle;
  onChange: (next: FrameStyle) => void;
}

export function FrameAssetPicker({ value, onChange }: Props) {
  return (
    <div className="frame-asset-grid" role="radiogroup" aria-label="相框选择">
      {OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={value === option.value}
          className={clsx("frame-asset-card", value === option.value && "is-active")}
          onClick={() => onChange(option.value)}
        >
          <span className="frame-asset-card__icon" style={{ backgroundImage: `url(${option.asset})` }} />
          <span className="frame-asset-card__meta">
            <span className="frame-asset-card__title">{option.label}</span>
            <span className="frame-asset-card__note">{option.note}</span>
          </span>
        </button>
      ))}
    </div>
  );
}
