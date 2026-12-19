
import type { NextConfig } from "next"; // Import the Next.js configuration type

const backendBaseUrl =
  process.env.BACKEND_API_BASE_URL ??
  "http://127.0.0.1:8157"; // Resolve the server-side FastAPI backend address

const normalizedBackendUrl =
  backendBaseUrl.replace(/\/+$/, ""); // Remove trailing slashes from the backend address

const nextConfig: NextConfig = {
  devIndicators: false,
  experimental: {
    proxyTimeout: 600000, // 10 minutes
  },
  cacheComponents: true, // Preserve the existing component caching configuration

  partialPrefetching: true, // Preserve the existing partial prefetching configuration

  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"], // Preserve the Tailwind CSS processing configuration

        as: "*.css", // Treat processed files as CSS
      },
    },
  },

  async rewrites() {
    return [
      {
        source: "/backend-api/:path*", // Receive same-origin backend requests from the frontend

        destination:
          `${normalizedBackendUrl}/:path*`, // Forward requests to the FastAPI backend
      },
    ]; // Return the backend proxy routing configuration
  },
};

export default nextConfig; // Export the completed Next.js configuration
