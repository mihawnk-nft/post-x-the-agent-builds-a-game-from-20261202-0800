// Entry program for post-x-the-agent-builds-a-game-from-20261202-0800
// (make.fun "The agent builds a game from one prompt", Node 22, stdlib only).
//
// The entry itself is the post on X: a short video of an AI agent building a
// tiny browser game from one prompt, ending with make.fun's referral end card.
// This program does nothing about the post — it only hands the post's address
// to the gate by copying POST.json from the repository into /output.
//
// The grader runs it twice; both runs must write the same bytes. It reads no
// network, no clock and no file outside the repository.

import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const BOT_DIR = process.env.MAKEFUN_BOT_DIR ?? "/bot";
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const POST_FILE = "POST.json";

const sourcePath = join(BOT_DIR, POST_FILE);
const targetPath = join(OUTPUT_DIR, POST_FILE);

let parsed: unknown;
try {
  parsed = JSON.parse(readFileSync(sourcePath, "utf8"));
} catch (err) {
  console.error(`cannot read ${POST_FILE} at ${sourcePath}: ${(err as Error).message}`);
  process.exit(1);
}

if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
  console.error(`${POST_FILE} is not a JSON object`);
  process.exit(1);
}

mkdirSync(OUTPUT_DIR, { recursive: true });
try {
  copyFileSync(sourcePath, targetPath);
} catch (err) {
  console.error(`cannot write ${targetPath}: ${(err as Error).message}`);
  process.exit(1);
}
