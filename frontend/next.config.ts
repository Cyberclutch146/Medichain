import fs from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

/**
 * Forward only `NEXT_PUBLIC_*` variables from the shared `backend/.env` file so
 * the frontend shares the single `.env` source of truth without ever exposing
 * backend secrets (Twilio, OpenRouter, Gemini, MASTER_KEK, etc.).
 */
function loadPublicEnvFromBackend(): Record<string, string> {
  const envPath = path.resolve(__dirname, "../backend/.env");
  if (!fs.existsSync(envPath)) return {};
  const publicEnv: Record<string, string> = {};
  for (const rawLine of fs.readFileSync(envPath, "utf8").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const eq = line.indexOf("=");
    if (eq <= 0) continue;
    const key = line.slice(0, eq).trim();
    if (!key.startsWith("NEXT_PUBLIC_")) continue;
    if (process.env[key] !== undefined) continue;
    let val = line.slice(eq + 1).trim();
    if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
      val = val.slice(1, -1);
    }
    publicEnv[key] = val;
  }
  return publicEnv;
}

const nextConfig: NextConfig = {
  env: loadPublicEnvFromBackend(),
  images: {
    // AVIF first: the duotone photography compresses ~40% smaller than WebP.
    formats: ["image/avif", "image/webp"],
  },
};

export default nextConfig;
