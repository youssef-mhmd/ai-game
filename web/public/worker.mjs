// Runs the Python game off the main thread, so the page stays responsive.
import { loadPyodide } from "./pyodide/pyodide.mjs";

// Downloading fills the bar to 95%. Starting Python is the rest.
const DOWNLOAD_SHARE = 95;

/** Count the bytes of Pyodide's two big files as they arrive. */
function reportDownloads(totalBytes) {
  const plainFetch = self.fetch;
  let received = 0;
  let shown = 0;
  self.fetch = async (...request) => {
    const response = await plainFetch(...request);
    if (!response.ok || !response.body || !/\.(wasm|zip)$/.test(new URL(response.url).pathname)) {
      return response;
    }
    const counter = new TransformStream({
      transform(chunk, controller) {
        received += chunk.byteLength;
        const percent = Math.min(DOWNLOAD_SHARE, Math.floor((DOWNLOAD_SHARE * received) / totalBytes));
        if (percent > shown) postMessage({ type: "progress", percent: (shown = percent) });
        controller.enqueue(chunk);
      },
    });
    return new Response(response.body.pipeThrough(counter), {
      headers: { "Content-Type": response.headers.get("Content-Type") ?? "" },
    });
  };
}

async function start() {
  const response = await fetch(new URL("./python.json", import.meta.url), { cache: "no-cache" });
  if (!response.ok) throw new Error(`python.json answered ${response.status}`);
  const { bytes, sources } = await response.json();
  reportDownloads(bytes);

  const python = await loadPyodide({ indexURL: new URL("./pyodide/", import.meta.url).href });
  for (const [path, source] of Object.entries(sources)) {
    const folder = path.split("/").slice(0, -1).join("/");
    if (folder) python.FS.mkdirTree(folder);
    python.FS.writeFile(path, source);
  }
  const call = python.pyimport("bridge").call;
  call("move", JSON.stringify({ size: 4, moves: [5], level: "medium" })); // warm up, so the first real move is quick
  return call;
}

const ready = start();
ready.then(
  () => postMessage({ type: "ready" }),
  (error) => postMessage({ type: "failed", error: String(error) }),
);

onmessage = async ({ data }) => {
  try {
    const call = await ready;
    postMessage({ type: "answer", result: JSON.parse(call(data.name, data.request)) });
  } catch (error) {
    postMessage({ type: "answer", error: String(error) });
  }
};
