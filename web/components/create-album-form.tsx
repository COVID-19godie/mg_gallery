"use client";

import { useState } from "react";
import type { FormEvent } from "react";

import { AlbumTheme, createAlbum } from "@/lib/api";

const THEMES: Array<{ value: AlbumTheme; label: string; desc: string }> = [
  { value: "pegboard", label: "洞洞板", desc: "金属卡扣 + 点阵吸附" },
  { value: "feltboard", label: "毛毡板", desc: "柔软图钉 + 手作感" },
  { value: "bookshelf", label: "书架", desc: "层次遮挡 + 陈列叙事" },
];

interface Props {
  onCreated: () => void;
}

export function CreateAlbumForm({ onCreated }: Props) {
  const [name, setName] = useState("");
  const [theme, setTheme] = useState<AlbumTheme>("pegboard");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!name.trim()) {
      setError("请输入相册名称");
      return;
    }

    setLoading(true);
    setError("");
    try {
      await createAlbum(name.trim(), theme);
      setName("");
      onCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-cyanInk/40 bg-black/35 p-5 shadow-[0_0_32px_rgba(15,245,216,0.12)]"
    >
      <h2 className="font-title text-2xl text-cyanInk">创建赛博相册</h2>
      <p className="mt-1 text-sm text-slate-300">创建时会自动锁定统一风格滤镜</p>

      <div className="mt-4 grid gap-3">
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="例如：霓虹漫游"
          className="rounded-lg border border-slate-600 bg-slate-900/70 px-3 py-2 text-sm outline-none focus:border-cyanInk"
        />

        <div className="grid gap-2 md:grid-cols-3">
          {THEMES.map((item) => (
            <label
              key={item.value}
              className={[
                "cursor-pointer rounded-lg border p-3 text-sm transition",
                theme === item.value
                  ? "border-cyanInk bg-cyanInk/10"
                  : "border-slate-700 bg-slate-900/40 hover:border-slate-500",
              ].join(" ")}
            >
              <input
                type="radio"
                name="theme"
                className="hidden"
                checked={theme === item.value}
                onChange={() => setTheme(item.value)}
              />
              <div className="font-medium">{item.label}</div>
              <div className="mt-1 text-xs text-slate-300">{item.desc}</div>
            </label>
          ))}
        </div>
      </div>

      {error ? <p className="mt-3 text-sm text-red-300">{error}</p> : null}

      <button
        disabled={loading}
        type="submit"
        className="mt-4 rounded-lg bg-cyanInk px-4 py-2 text-sm font-semibold text-black transition hover:bg-cyanInk/90 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? "创建中..." : "生成相册"}
      </button>
    </form>
  );
}
