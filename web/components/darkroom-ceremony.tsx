"use client";

import { motion } from "framer-motion";
import { FrameShell } from "@/components/frame-shell";

interface Props {
  previewUrl: string;
  visible: boolean;
}

export function DarkroomCeremony({ previewUrl, visible }: Props) {
  if (!visible || !previewUrl) {
    return null;
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center bg-slate-700/25 backdrop-blur-xl"
    >
      <div className="widget-surface widget-surface--elevated relative w-[min(84vw,420px)] p-4">
        <FrameShell frameStyle="polaroid" className="h-[380px] w-full overflow-hidden">
          <motion.img
            src={previewUrl}
            alt="develop-preview"
            className="h-full w-full object-cover"
            initial={{ filter: "brightness(1.8) grayscale(1) contrast(0.75)" }}
            animate={{ filter: "brightness(1) grayscale(0.05) contrast(1.02)" }}
            transition={{ duration: 1.2, ease: "easeInOut" }}
          />
        </FrameShell>

        <motion.div
          className="absolute inset-x-4 top-4 h-24 rounded-t-2xl bg-gradient-to-b from-amber-200/50 via-white/10 to-transparent"
          initial={{ y: -140, opacity: 0.3 }}
          animate={{ y: 260, opacity: 0.75 }}
          transition={{ duration: 1.2, ease: "easeInOut" }}
        />

        <motion.div
          className="absolute bottom-6 left-1/2 -translate-x-1/2 rounded-full border border-white/45 bg-white/72 px-3 py-1 text-xs text-slate-700"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.25 }}
        >
          拍立得快速显影中...
        </motion.div>
      </div>
    </motion.div>
  );
}
