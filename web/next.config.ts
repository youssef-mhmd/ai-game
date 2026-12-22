import type { NextConfig } from "next";

// GitHub Pages serves the site from /repository-name. The deploy workflow sets
// this; locally it is empty.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const nextConfig: NextConfig = {
  output: "export", // plain files in web/out, no server needed
  basePath,
};

export default nextConfig;
