import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

export default function nextConfig(phase: string): NextConfig {
  const config: NextConfig = { output: "export" };
  if (phase === PHASE_DEVELOPMENT_SERVER) {
    config.rewrites = async () => [
      { source: "/api/:path*", destination: "http://localhost:8080/api/:path*" },
    ];
  }
  return config;
}
