import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Cyber Gallery",
  description: "Bookshelf-first cyber gallery with darkroom workflow",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
