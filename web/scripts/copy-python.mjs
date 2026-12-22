// Puts the Python game and the Pyodide runtime where the browser can load them.
// Runs automatically before `npm run dev` and `npm run build`.
import { copyFileSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const web = join(import.meta.dirname, "..");
const root = join(web, "..");
const out = join(web, "public", "pyodide");
mkdirSync(out, { recursive: true });

const files = ["bridge.py", "config.py"];
for (const folder of ["game", "ai"]) {
  for (const name of readdirSync(join(root, folder))) {
    if (name.endsWith(".py")) files.push(`${folder}/${name}`);
  }
}
const sources = Object.fromEntries(files.map((file) => [file, readFileSync(join(root, file), "utf8")]));

let bytes = 0; // the page needs the total to show loading progress
for (const name of ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]) {
  copyFileSync(join(web, "node_modules", "pyodide", name), join(out, name));
  if (/\.(wasm|zip)$/.test(name)) bytes += statSync(join(out, name)).size;
}
writeFileSync(join(web, "public", "python.json"), JSON.stringify({ bytes, sources }));
console.log(`Copied ${files.length} Python files and the Pyodide runtime`);
