"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { FrameShell } from "@/components/frame-shell";
import { WidgetSurface } from "@/components/widget-surface";
import {
  ImageAsset,
  deleteRecycleImage,
  restoreRecycleToDock,
  studioRecycle,
  toMediaUrl,
} from "@/lib/api";

export default function StudioRecyclePage() {
  const [items, setItems] = useState<ImageAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = async () => {
    setLoading(true);
    setError("");
    try {
      setItems(await studioRecycle());
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <main className="mac-shell">
      <WidgetSurface variant="elevated" className="p-5 md:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link href="/studio" className="text-xs text-slate-500 hover:text-slate-700">
              返回后台制作
            </Link>
            <h1 className="mt-1 text-2xl font-semibold text-slate-900">回收站</h1>
            <p className="mt-1 text-sm text-slate-600">从前台毛毡板移除的照片会出现在这里。</p>
          </div>
          <Link href="/" className="surface-muted min-h-11 px-3 py-2 text-sm">
            去前台贴图
          </Link>
        </div>

        {loading ? <p className="mt-3 text-sm text-slate-500">加载中...</p> : null}
        {error ? <p className="mt-3 text-sm text-rose-600">{error}</p> : null}

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <article key={item.id} className="surface-muted p-3">
              <FrameShell frameStyle={item.frameStyle} className="h-48 w-full overflow-hidden">
                <img
                  src={toMediaUrl(item.renderedUrlLocal || item.originalUrlLocal)}
                  alt={item.aiCategory}
                  className="h-full w-full object-cover"
                />
              </FrameShell>
              <div className="mt-2 text-xs text-slate-500">#{item.id.slice(0, 8)}</div>
              <div className="mt-2 grid grid-cols-2 gap-2">
                <button
                  type="button"
                  className="surface-muted min-h-11 px-2 py-2 text-xs"
                  onClick={async () => {
                    try {
                      await restoreRecycleToDock(item.id);
                      await refresh();
                    } catch (err) {
                      setError(err instanceof Error ? err.message : "恢复失败");
                    }
                  }}
                >
                  恢复到 Dock
                </button>
                <button
                  type="button"
                  className="surface-muted min-h-11 px-2 py-2 text-xs"
                  onClick={async () => {
                    try {
                      await deleteRecycleImage(item.id);
                      await refresh();
                    } catch (err) {
                      setError(err instanceof Error ? err.message : "删除失败");
                    }
                  }}
                >
                  永久删除
                </button>
              </div>
            </article>
          ))}
        </div>
      </WidgetSurface>
    </main>
  );
}
