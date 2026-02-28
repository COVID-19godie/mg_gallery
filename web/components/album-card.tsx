import Link from "next/link";

import { Album } from "@/lib/api";

const THEME_LABEL: Record<Album["theme"], string> = {
  pegboard: "洞洞板",
  feltboard: "毛毡板",
  bookshelf: "书架",
};

export function AlbumCard({ album }: { album: Album }) {
  return (
    <Link
      href={`/albums/${album.id}`}
      className="group rounded-xl border border-slate-700 bg-slate-900/45 p-4 transition hover:-translate-y-0.5 hover:border-cyanInk/70"
    >
      <div className="flex items-center justify-between">
        <h3 className="font-title text-lg text-slate-100 group-hover:text-cyanInk">{album.name}</h3>
        <span className="rounded-full border border-rustGlow/70 px-2 py-0.5 text-xs text-rustGlow">
          {THEME_LABEL[album.theme]}
        </span>
      </div>

      <p className="mt-3 text-xs text-slate-300">
        风格锁：{album.styleLock.preset} · {album.styleLock.source}
      </p>
      <p className="mt-1 text-xs text-slate-500">{new Date(album.createdAt).toLocaleString()}</p>
    </Link>
  );
}
