// Puts the Python game and the Pyodide runtime where the browser can load them.
// Runs automatically as part of `npm run dev` and `npm run build`.
//
// The Python source is written into the worker file itself. Browsers cache files
// separately, so two files could come from different versions of the site.
import { copyFileSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const web = join(import.meta.dirname, "..");
const root = join(web, "..");
const publicFolder = join(web, "public");
const pyodide = join(web, "node_modules", "pyodide");

const files = ["bridge.py", "config.py"];
for (const folder of ["game", "ai"]) {
  for (const name of readdirSync(join(root, folder))) {
    if (name.endsWith(".py")) files.push(`${folder}/${name}`);
  }
}
const sources = Object.fromEntries(files.map((file) => [file, readFileSync(join(root, file), "utf8")]));

// The version is in the folder name, so an upgrade never mixes with cached files.
const { version } = JSON.parse(readFileSync(join(pyodide, "package.json"), "utf8"));
const runtime = `pyodide-${version}`;
mkdirSync(publicFolder, { recursive: true });
for (const name of readdirSync(publicFolder)) {
  if (name.startsWith("pyodide-") && name !== runtime) rmSync(join(publicFolder, name), { recursive: true });
}
mkdirSync(join(publicFolder, runtime), { recursive: true });

let bytes = 0; // the page needs the total to show loading progress
for (const name of ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]) {
  const target = join(publicFolder, runtime, name);
  copyFileSync(join(pyodide, name), target);
  if (/\.(wasm|zip)$/.test(name)) bytes += statSync(target).size;
}

const bundle = JSON.stringify({ runtime, bytes, sources });
const worker = readFileSync(join(web, "worker", "worker.mjs"), "utf8");
writeFileSync(join(publicFolder, "worker.mjs"), `const BUNDLE = ${bundle};\n${worker}`);
console.log(`Bundled ${files.length} Python files with Pyodide ${version}`);
