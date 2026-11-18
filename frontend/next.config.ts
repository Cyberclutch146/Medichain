import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    // AVIF first: the duotone photography compresses ~40% smaller than WebP.
    formats: ["image/avif", "image/webp"],
  },
};

export default nextConfig;
