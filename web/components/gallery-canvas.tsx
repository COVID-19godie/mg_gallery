"use client";

import clsx from "clsx";
import { motion } from "framer-motion";

import { FrameStyle, ImageAsset, toMediaUrl } from "@/lib/api";
import { FrameShell } from "@/components/frame-shell";

interface Props {
  theme: "pegboard" | "feltboard" | "bookshelf";
  images: ImageAsset[];
  onFrameChange: (imageId: string, frame: FrameStyle) => void;
}

const frameOptions = [
  { value: "none", label: "无相框" },
  { value: "kodak_film", label: "柯达胶片" },
  { value: "polaroid", label: "拍立得" },
  { value: "oil_paint", label: "油画框" },
] as const;

export function GalleryCanvas({ theme, images, onFrameChange }: Props) {
  return (
    <div
      className={clsx(
        "gallery-board relative min-h-[700px]",
        theme === "pegboard" && "theme-pegboard",
        theme === "feltboard" && "theme-feltboard",
        theme === "bookshelf" && "theme-bookshelf",
      )}
    >
      {images.map((image, index) => {
        const src = toMediaUrl(image.renderedUrlLocal || image.originalUrlLocal);
        return (
          <motion.div
            key={image.id}
            initial={{ opacity: 0, y: 24, rotate: image.layout.rotation * 1.4 }}
            animate={{ opacity: 1, y: 0, rotate: image.layout.rotation }}
            transition={{ delay: index * 0.02, duration: 0.36 }}
            className="group absolute"
            style={{
              left: `${image.layout.x}px`,
              top: `${image.layout.y}px`,
              width: `${image.layout.w}px`,
              height: `${image.layout.h}px`,
              zIndex: image.layout.z,
            }}
          >
            <FrameShell frameStyle={image.frameStyle} interactive className="h-full w-full">
              <img src={src} alt={image.aiCategory} className="h-full w-full object-cover" />
            </FrameShell>

            <div className="pointer-events-none absolute left-2 top-2 rounded-full border border-white/40 bg-white/60 px-2 py-0.5 text-[10px] text-slate-700 shadow-sm">
              {image.medium === "film" ? "胶片" : "拍立得"}
            </div>

            {image.medium === "film" && image.developStage !== "darkroom_done" ? (
              <div className="pointer-events-none absolute bottom-2 left-2 rounded-full border border-amber-600/20 bg-amber-100/65 px-2 py-0.5 text-[10px] text-amber-900">
                可送暗房
              </div>
            ) : null}

            <div className="absolute -bottom-11 left-0 hidden w-full gap-2 rounded-xl border border-white/40 bg-white/75 p-2 text-[11px] text-slate-700 backdrop-blur-xl group-hover:flex">
              <select
                value={image.frameStyle}
                onChange={(event) => onFrameChange(image.id, event.target.value as FrameStyle)}
                className="w-full rounded-lg border border-white/55 bg-white/80 px-2 py-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/60"
              >
                {frameOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}
