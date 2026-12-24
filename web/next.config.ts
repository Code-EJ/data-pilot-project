import type { NextConfig } from "next";

// The pilot currently uses only static brand vectors. Do not expose an
// unnecessary server-side image processing surface.
const nextConfig: NextConfig = {
  images: { unoptimized: true },
};

export default nextConfig;
