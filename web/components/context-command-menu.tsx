"use client";

import clsx from "clsx";

export interface ContextCommandItem {
  label: string;
  onSelect: () => void;
}

export interface ContextCommandMenuProps {
  items: ContextCommandItem[];
  x: number;
  y: number;
  className?: string;
}

export function ContextCommandMenu({ items, x, y, className }: ContextCommandMenuProps) {
  return (
    <div
      className={clsx("context-menu ios-widget-fadeup", className)}
      style={{ left: x, top: y }}
      role="menu"
      aria-label="管理菜单"
    >
      {items.map((item) => (
        <button key={item.label} type="button" role="menuitem" onClick={item.onSelect}>
          {item.label}
        </button>
      ))}
    </div>
  );
}
