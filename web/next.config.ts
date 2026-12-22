import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { NextConfig } from "next";

// GitHub Pages serves the site from /repository-name. The deploy workflow sets
// this; locally it is empty.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

// Changes whenever the worker does, so a new page never gets a cached old worker.
const worker = readFileSync(join(process.cwd(), "public", "worker.mjs"));
const workerVersion = createHash("sha256").update(worker).digest("hex").slice(0, 12);

const nextConfig: NextConfig = {
  output: "export", // plain files in web/out, no server needed
  basePath,
  env: { NEXT_PUBLIC_WORKER_VERSION: workerVersion },
};

export default nextConfig;
