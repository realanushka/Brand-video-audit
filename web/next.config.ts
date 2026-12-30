import type { NextConfig } from "next";

const engine = process.env.API_PROXY_TARGET ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  distDir: process.env.WEB_BUILD ?? ".next", // the browser test uses its own copy
  poweredByHeader: false,
  images: { unoptimized: true },
  experimental: { proxyClientMaxBodySize: "700mb" }, // the API has its own, exact limits
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${engine}/api/:path*` }];
  },
};

export default nextConfig;
