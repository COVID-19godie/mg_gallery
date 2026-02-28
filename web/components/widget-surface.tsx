"use client";

import clsx from "clsx";
import type { HTMLAttributes, PropsWithChildren } from "react";

export interface WidgetSurfaceProps extends PropsWithChildren {
  variant?: "primary" | "muted" | "elevated";
  density?: "comfortable" | "compact";
  interactive?: boolean;
  className?: string;
}

export function WidgetSurface({
  variant = "primary",
  density = "comfortable",
  interactive = false,
  className,
  children,
  ...rest
}: WidgetSurfaceProps & Omit<HTMLAttributes<HTMLDivElement>, "children">) {
  return (
    <div
      className={clsx(
        "widget-surface",
        variant === "muted" && "widget-surface--muted",
        variant === "elevated" && "widget-surface--elevated",
        density === "compact" && "widget-surface--compact",
        interactive && "widget-surface--interactive",
        className,
      )}
      {...rest}
    >
      {children}
    </div>
  );
}
