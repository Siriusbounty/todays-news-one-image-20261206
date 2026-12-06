// Today's News in One Image — 6 December 2026 (Node 22, stdlib only).
//
// The entry is a finished front page held by this repository as
// entry.png; this program's whole job is to place those exact bytes at
// /output/entry.png, then check the picture against the competition's
// gates (PNG, at most 1024x1024, at most 1 MiB) and report what it
// found on stderr, so a local run shows what the gate will see.
//
// Locally, MAKEFUN_OUTPUT_DIR stands in for /output:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const MAX_BYTES = 1_048_576;
const MAX_SIDE = 1024;

// Read a PNG's pixel size from its IHDR chunk; null when the bytes are
// not a PNG at all. The gate refuses the picture, never this program,
// so a null here only warns — the copy above stands either way.
function pngSize(bytes) {
  if (bytes.length < 24) return null;
  if (!bytes.subarray(0, 8).equals(PNG_MAGIC)) return null;
  if (bytes.toString('ascii', 12, 16) !== 'IHDR') return null;
  return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20) };
}

const source = new URL('./entry.png', import.meta.url);
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';

copyFileSync(source, join(outDir, 'entry.png'));

const bytes = readFileSync(source);
console.error(`entry.png copied: ${bytes.length} bytes`);

const size = pngSize(bytes);
if (size === null) {
  console.error('warning: entry.png does not start with a PNG header');
} else {
  console.error(`entry.png dimensions: ${size.width}x${size.height}`);
  if (bytes.length > MAX_BYTES) console.error('warning: past the 1 MiB gate limit');
  if (size.width > MAX_SIDE || size.height > MAX_SIDE) {
    console.error('warning: past the 1024x1024 gate limit');
  }
}
