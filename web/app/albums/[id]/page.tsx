"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import type { MouseEvent } from "react";

import { DarkroomCeremony } from "@/components/darkroom-ceremony";
import { GalleryCanvas } from "@/components/gallery-canvas";
import { ContextCommandMenu } from "@/components/context-command-menu";
import { WidgetSurface } from "@/components/widget-surface";
import {
  Album,
  FrameStyle,
  ImageAsset,
  getAlbum,
  getPreferences,
  listImages,
  randomizeLayout,
  relockStyle,
  setImageFrame,
  toMediaUrl,
  uploadImages,
} from "@/lib/api";

function filesFromTransfer(dataTransfer: DataTransfer): File[] {
  const all = Array.from(dataTransfer.files || []);
  return all.filter((file) => file.type.startsWith("image/"));
}

export default function AlbumDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const albumId = params.id;

  const [album, setAlbum] = useState<Album | null>(null);
  const [images, setImages] = useState<ImageAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [ceremonyVisible, setCeremonyVisible] = useState(false);
  const [ceremonyPreview, setCeremonyPreview] = useState("");
  const [dropActive, setDropActive] = useState(false);

  const [menuOpen, setMenuOpen] = useState(false);
  const [menuX, setMenuX] = useState(0);
  const [menuY, setMenuY] = useState(0);

  const hasPending = useMemo(
    () => images.some((item) => item.processStatus === "queued" || item.processStatus === "processing"),
    [images],
  );

  const refresh = async () => {
    setError("");
    try {
      const [albumData, imageData] = await Promise.all([getAlbum(albumId), listImages(albumId)]);
      setAlbum(albumData);
      setImages(imageData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, [albumId]);

  useEffect(() => {
    if (!hasPending) {
      return;
    }

    const timer = setInterval(() => {
      void refresh();
    }, 2200);

    return () => clearInterval(timer);
  }, [hasPending, albumId]);

  useEffect(() => {
    const close = () => setMenuOpen(false);
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, []);

  const handleDropUpload = async (files: File[]) => {
    if (files.length === 0) {
      return;
    }
    try {
      const pref = await getPreferences();
      const created = await uploadImages(albumId, files, pref.defaultMedium);
      if (created[0] && created[0].medium === "polaroid") {
        setCeremonyPreview(toMediaUrl(created[0].originalUrlLocal));
        setCeremonyVisible(true);
        setTimeout(() => setCeremonyVisible(false), 2600);
      }
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    }
  };

  const onFrameChange = async (imageId: string, frame: FrameStyle) => {
    try {
      await setImageFrame(imageId, frame);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "切换相框失败");
    }
  };

  const openContextMenu = (event: MouseEvent) => {
    event.preventDefault();
    setMenuX(event.clientX);
    setMenuY(event.clientY);
    setMenuOpen(true);
  };

  return (
    <main
      className="mac-shell"
      onContextMenu={openContextMenu}
      onDragOver={(event) => {
        event.preventDefault();
        setDropActive(true);
      }}
      onDragLeave={() => setDropActive(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDropActive(false);
        const files = filesFromTransfer(event.dataTransfer);
        void handleDropUpload(files);
      }}
    >
      <DarkroomCeremony previewUrl={ceremonyPreview} visible={ceremonyVisible} />

      <WidgetSurface variant="elevated" className="p-5 md:p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <Link href="/" className="text-xs text-slate-500 hover:text-slate-700">
              返回书架
            </Link>
            <h1 className="mt-1 text-2xl font-semibold text-slate-900">
              {album?.name ?? "相册"} <span className="text-sm text-slate-500">{album?.theme}</span>
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {dropActive ? "松开鼠标导入照片" : "直接拖拽照片到此页导入"} · 右键查看管理菜单
            </p>
          </div>
          <div className="text-right text-xs text-slate-500">
            <div>风格锁：{album?.styleLock.preset ?? "-"}</div>
            <div className="mt-1">队列：{hasPending ? "处理中" : "空闲"}</div>
          </div>
        </div>

        {loading ? <p className="mt-3 text-sm text-slate-500">加载中...</p> : null}
        {error ? <p className="mt-3 text-sm text-rose-600">{error}</p> : null}

        <div className="mt-4 ios-widget-fadeup">
          {album ? <GalleryCanvas theme={album.theme} images={images} onFrameChange={onFrameChange} /> : null}
        </div>

        <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-600">
          <span className="surface-muted px-2 py-1">拍立得：快速显影</span>
          <span className="surface-muted px-2 py-1">胶片：可去暗房继续制作</span>
        </div>
      </WidgetSurface>

      {menuOpen ? (
        <ContextCommandMenu
          x={menuX}
          y={menuY}
          items={[
            {
              label: "重新排布",
              onSelect: () => {
                void randomizeLayout(albumId).then(refresh);
                setMenuOpen(false);
              },
            },
            {
              label: "重锁风格",
              onSelect: () => {
                void relockStyle(albumId).then(refresh);
                setMenuOpen(false);
              },
            },
            {
              label: "前往暗房",
              onSelect: () => {
                router.push("/darkroom");
                setMenuOpen(false);
              },
            },
            {
              label: "前往照片管理",
              onSelect: () => {
                router.push("/photos");
                setMenuOpen(false);
              },
            },
          ]}
        />
      ) : null}
    </main>
  );
}
