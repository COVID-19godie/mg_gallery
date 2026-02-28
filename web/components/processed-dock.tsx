"use client";

import { ImageAsset, toMediaUrl } from "@/lib/api";
import { FrameShell } from "@/components/frame-shell";

interface Props {
  items: ImageAsset[];
}

export function ProcessedDock({ items }: Props) {
  return (
    <aside className="dock-wrap">
      <div className="dock-strip">
        {items.map((item) => (
          <div
            key={item.id}
            className="dock-item"
            draggable
            onDragStart={(event) => {
              event.dataTransfer.setData(
                "application/x-mg-dock-image",
                JSON.stringify({ imageId: item.id }),
              );
              event.dataTransfer.effectAllowed = "move";
            }}
            title="拖到毛毡板上贴图"
          >
            <FrameShell frameStyle={item.frameStyle} className="h-full w-full overflow-hidden">
              <img
                src={toMediaUrl(item.renderedUrlLocal || item.originalUrlLocal)}
                alt={item.aiCategory || "dock-item"}
                className="h-full w-full object-cover"
              />
            </FrameShell>
          </div>
        ))}
      </div>
    </aside>
  );
}
