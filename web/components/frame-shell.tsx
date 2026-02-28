"use client";

import clsx from "clsx";
import type { CSSProperties, PropsWithChildren } from "react";

import { FrameStyle } from "@/lib/api";
import { FRAME_RECIPES } from "@/lib/ui-theme";

export interface WidgetMediaCardProps extends PropsWithChildren {
  frameStyle: FrameStyle;
  interactive?: boolean;
  className?: string;
}

function styleVars(frameStyle: FrameStyle): CSSProperties {
  const recipe = FRAME_RECIPES[frameStyle];
  return {
    ["--frame-top" as string]: `${recipe.borderTop * 100}%`,
    ["--frame-bottom" as string]: `${recipe.borderBottom * 100}%`,
    ["--frame-side" as string]: `${recipe.borderSide * 100}%`,
    ["--frame-texture" as string]: String(recipe.textureStrength),
  };
}

export function FrameShell({ frameStyle, interactive = false, className, children }: WidgetMediaCardProps) {
  return (
    <div
      className={clsx(
        "frame-shell",
        frameStyle === "none" && "frame-shell--none",
        frameStyle === "polaroid" && "frame-shell--polaroid",
        frameStyle === "kodak_film" && "frame-shell--kodak",
        frameStyle === "oil_paint" && "frame-shell--oil",
        interactive && "frame-shell--interactive",
        className,
      )}
      style={styleVars(frameStyle)}
      data-frame-style={frameStyle}
    >
      <div className="frame-shell__media">{children}</div>
    </div>
  );
}
