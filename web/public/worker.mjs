// Runs the Python game off the main thread, so the page stays responsive.
import { loadPyodide } from "./pyodide/pyodide.mjs";

async function start() {
  const [python, sources] = await Promise.all([
    loadPyodide({ indexURL: new URL("./pyodide/", import.meta.url).href }),
    fetch(new URL("./python.json", import.meta.url), { cache: "no-cache" }).then((r) => {
      if (!r.ok) throw new Error(`python.json answered ${r.status}`);
      return r.json();
    }),
  ]);
  for (const [path, source] of Object.entries(sources)) {
    const folder = path.split("/").slice(0, -1).join("/");
    if (folder) python.FS.mkdirTree(folder);
    python.FS.writeFile(path, source);
  }
  return python.pyimport("bridge").call;
}

const ready = start();
ready.then(
  () => postMessage({ type: "ready" }),
  (error) => postMessage({ type: "failed", error: String(error) }),
);

onmessage = async ({ data }) => {
  try {
    const bridge = await ready;
    postMessage({ type: "answer", result: JSON.parse(bridge(data.name, data.request)) });
  } catch (error) {
    postMessage({ type: "answer", error: String(error) });
  }
};
