"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import type { MouseEvent } from "react";

import { ContextCommandMenu } from "@/components/context-command-menu";
import { DarkroomCeremony } from "@/components/darkroom-ceremony";
import { FrameShell } from "@/components/frame-shell";
import { ProcessedDock } from "@/components/processed-dock";
import { WidgetSurface } from "@/components/widget-surface";
import {
  Album,
  ImageAsset,
  homeBoardDetail,
  homeBoards,
  homeDock,
  pasteToBoard,
  removeFromBoard,
  toMediaUrl,
  updatePlacement,
} from "@/lib/api";

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(value, max));
}

export default function HomePage() {
  const router = useRouter();
  const boardRef = useRef<HTMLDivElement | null>(null);

  const [boards, setBoards] = useState<Album[]>([]);
  const [boardId, setBoardId] = useState("");
  const [items, setItems] = useState<ImageAsset[]>([]);
  const [dockItems, setDockItems] = useState<ImageAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [placing, setPlacing] = useState(false);

  const [menuOpen, setMenuOpen] = useState(false);
  const [menuX, setMenuX] = useState(0);
  const [menuY, setMenuY] = useState(0);

  const [ceremonyVisible, setCeremonyVisible] = useState(false);
  const [ceremonyPreview, setCeremonyPreview] = useState("");

  const refreshBoards = async () => {
    const data = await homeBoards();
    setBoards(data);
    if (!data.length) {
      setBoardId("");
      return;
    }
    if (!boardId || !data.some((item) => item.id === boardId)) {
      setBoardId(data[0].id);
    }
  };

  const refreshBoardData = async (targetBoardId: string) => {
    if (!targetBoardId) return;
    const [detail, dock] = await Promise.all([
      homeBoardDetail(targetBoardId),
      homeDock(targetBoardId),
    ]);
    setItems(detail.items);
    setDockItems(dock);
  };

  const refresh = async (targetBoardId?: string) => {
    setLoading(true);
    setError("");
    try {
      await refreshBoards();
      const useBoardId = targetBoardId || boardId;
      if (useBoardId) {
        await refreshBoardData(useBoardId);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  useEffect(() => {
    if (!boardId) return;
    void refreshBoardData(boardId);
  }, [boardId]);

  useEffect(() => {
    const close = () => setMenuOpen(false);
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, []);

  const boardName = useMemo(
    () => boards.find((item) => item.id === boardId)?.name ?? "毛毡板",
    [boards, boardId],
  );

  const openContextMenu = (event: MouseEvent) => {
    event.preventDefault();
    setMenuX(event.clientX);
    setMenuY(event.clientY);
    setMenuOpen(true);
  };

  const dropToBoard = async (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (!boardId || !boardRef.current) return;

    const rect = boardRef.current.getBoundingClientRect();
    const x = clamp(event.clientX - rect.left - 120, 8, rect.width - 180);
    const y = clamp(event.clientY - rect.top - 120, 8, rect.height - 220);

    const dockRaw = event.dataTransfer.getData("application/x-mg-dock-image");
    const placedRaw = event.dataTransfer.getData("application/x-mg-board-image");

    setPlacing(true);
    setError("");
    try {
      if (dockRaw) {
        const parsed = JSON.parse(dockRaw) as { imageId: string };
        const pasted = await pasteToBoard(boardId, {
          imageId: parsed.imageId,
          x,
          y,
          rotation: (Math.random() - 0.5) * 8,
        });
        setCeremonyPreview(toMediaUrl(pasted.renderedUrlLocal || pasted.originalUrlLocal));
        setCeremonyVisible(true);
        setTimeout(() => setCeremonyVisible(false), 1200);
      } else if (placedRaw) {
        const parsed = JSON.parse(placedRaw) as { imageId: string };
        await updatePlacement(boardId, parsed.imageId, { x, y, rotation: 0 });
      }
      await refreshBoardData(boardId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "贴图失败");
    } finally {
      setPlacing(false);
    }
  };

  return (
    <main className="mac-shell" onContextMenu={openContextMenu}>
      <DarkroomCeremony previewUrl={ceremonyPreview} visible={ceremonyVisible} />

      <WidgetSurface variant="elevated" className="p-5 md:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Home Board</p>
            <h1 className="mt-1 text-3xl font-semibold text-slate-900">毛毡贴图台</h1>
            <p className="mt-2 text-sm text-slate-600">
              仅展示贴成功的照片，制作请在后台进行；将底部 Dock 照片拖到板上即可贴图。
            </p>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <label className="text-xs text-slate-500">当前板</label>
            <select
              value={boardId}
              onChange={(event) => setBoardId(event.target.value)}
              className="surface-muted min-h-11 px-3 py-2"
            >
              {boards.map((board) => (
                <option key={board.id} value={board.id}>
                  {board.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? <p className="text-sm text-slate-500">加载中...</p> : null}
        {error ? <p className="mb-3 text-sm text-rose-600">{error}</p> : null}

        <div
          ref={boardRef}
          className="gallery-board theme-feltboard relative min-h-[680px] overflow-hidden"
          onDragOver={(event) => {
            event.preventDefault();
            event.dataTransfer.dropEffect = "move";
          }}
          onDrop={(event) => void dropToBoard(event)}
        >
          {items.map((item) => (
            <article
              key={item.id}
              className="group absolute"
              style={{
                left: `${item.layout.x}px`,
                top: `${item.layout.y}px`,
                width: `${item.layout.w}px`,
                height: `${item.layout.h}px`,
                transform: `rotate(${item.layout.rotation}deg)`,
                zIndex: item.layout.z,
              }}
              draggable
              onDragStart={(event) => {
                event.dataTransfer.setData(
                  "application/x-mg-board-image",
                  JSON.stringify({ imageId: item.id }),
                );
                event.dataTransfer.effectAllowed = "move";
              }}
            >
              <FrameShell frameStyle={item.frameStyle} className="h-full w-full overflow-hidden">
                <img
                  src={toMediaUrl(item.renderedUrlLocal || item.originalUrlLocal)}
                  alt={item.aiCategory || "photo"}
                  className="h-full w-full object-cover"
                />
              </FrameShell>

              <button
                type="button"
                className="absolute -right-1 -top-1 hidden rounded-full border border-white/70 bg-white/85 px-2 py-1 text-[10px] text-slate-700 group-hover:block"
                onClick={async () => {
                  if (!boardId) return;
                  try {
                    await removeFromBoard(boardId, item.id);
                    await refreshBoardData(boardId);
                  } catch (err) {
                    setError(err instanceof Error ? err.message : "移除失败");
                  }
                }}
              >
                移除
              </button>
            </article>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
          <span className="surface-muted px-2 py-1">板：{boardName}</span>
          <span className="surface-muted px-2 py-1">
            Dock 待贴 {dockItems.length} 张 {placing ? "· 正在贴图..." : ""}
          </span>
        </div>

        <ProcessedDock items={dockItems} />

        <div className="mt-3 text-xs text-slate-500">
          没有待贴照片？请前往 <Link href="/studio" className="underline">后台制作</Link> 上传并生成成片。
        </div>
      </WidgetSurface>

      {menuOpen ? (
        <ContextCommandMenu
          x={menuX}
          y={menuY}
          items={[
            { label: "后台制作", onSelect: () => router.push("/studio") },
            { label: "回收站", onSelect: () => router.push("/studio/recycle") },
          ]}
        />
      ) : null}
    </main>
  );
}
