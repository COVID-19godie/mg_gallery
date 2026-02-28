"use client";

import { motion } from "framer-motion";

interface Props {
  open: boolean;
  label: string;
  count?: number;
}

export function FrameCutscene({ open, label, count = 0 }: Props) {
  if (!open) return null;
  return (
    <div className="frame-cutscene-overlay">
      <motion.div
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.6, ease: "easeOut" }}
        className="frame-cutscene-card"
      >
        <p className="text-sm font-medium text-slate-800">{label}</p>
        <p className="mt-1 text-xs text-slate-500">{count > 0 ? `处理中 ${count} 张` : "相框套入中..."}</p>
        <div className="frame-cutscene-card__pulse" aria-hidden />
      </motion.div>
    </div>
  );
}
