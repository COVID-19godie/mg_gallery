"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function DarkroomRedirectPage() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/studio");
  }, [router]);
  return null;
}
