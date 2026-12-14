import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  typedRoutes: true,
  devIndicators: false,
  experimental: {
    devtoolSegmentExplorer: false,
    // The /api routes are long-running: a single download is one synchronous
    // request that only answers once the file is fully fetched and muxed.
    // Next.js defaults the rewrite proxy to a 30s budget, which aborts the
    // socket (ECONNRESET / 500) while the backend is still downloading.
    proxyTimeout: Number(process.env.NEXT_PROXY_TIMEOUT_MS ?? 30 * 60 * 1000),
  },
  async rewrites() {
    const apiBase = process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${apiBase}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
