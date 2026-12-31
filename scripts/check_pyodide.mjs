// Run every example in Pyodide (Python in WebAssembly) and compare with pyodide.json, which says
// which notebooks are known to run there. Fails when the two disagree, so the record stays true.
//
//   npm i --no-save pyodide@314.0.8
//   ASENSE_DATA_DIR=fixture/data node scripts/check_pyodide.mjs
import { loadPyodide } from "pyodide";
import fs from "fs";

const root = new URL("..", import.meta.url).pathname;
const dataDir = process.env.ASENSE_DATA_DIR ?? `${root}fixture/data`;
const expected = JSON.parse(fs.readFileSync(`${root}pyodide.json`, "utf8")).notebooks;

const py = await loadPyodide();
await py.loadPackage(["duckdb", "polars", "pyarrow"]);
py.FS.mkdirTree("/data");
py.FS.mount(py.FS.filesystems.NODEFS, { root: dataDir }, "/data");
py.FS.mkdirTree("/ex");
const names = fs.readdirSync(`${root}examples`).filter((f) => f.endsWith(".py"));
for (const f of names) py.FS.writeFile(`/ex/${f}`, fs.readFileSync(`${root}examples/${f}`));
py.runPython("import os, sys\nos.environ['ASENSE_DATA'] = '/data'\nsys.path.insert(0, '/ex')");

let bad = 0;
for (const f of names.filter((n) => /^0/.test(n)).sort()) {
  const key = f.replace(/\.py$/, "");
  let ok = true;
  let why = "";
  try {
    py.runPython(`import runpy, io, contextlib\nwith contextlib.redirect_stdout(io.StringIO()): runpy.run_path('/ex/${f}')`);
  } catch (e) {
    ok = false;
    why = String(e).trim().split("\n").pop();
  }
  const match = ok === expected[key];
  if (!match) bad++;
  console.log(`${match ? "ok  " : "DIFF"} ${key}: runs in Pyodide = ${ok}${why ? ` (${why})` : ""}${match ? "" : `; pyodide.json says ${expected[key]}`}`);
}
process.exit(bad ? 1 : 0);
