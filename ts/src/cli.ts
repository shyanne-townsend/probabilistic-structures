/**
 * Small CLI that loads a Python-serialized structure and answers a query.
 *
 * Usage:
 *   node --import tsx src/cli.ts <file.json> query <item>
 *   node --import tsx src/cli.ts <file.json> info
 *   node --import tsx src/cli.ts jaccard <a.json> <b.json>
 */

import {
  BloomFilter,
  CountingBloomFilter,
  CountMinSketch,
  HyperLogLog,
  loadFile,
  MinHash,
} from "./index.js";

function usage(): never {
  console.error(
    "usage:\n" +
      "  cli <file.json> info\n" +
      "  cli <file.json> query <item>\n" +
      "  cli jaccard <a.json> <b.json>",
  );
  process.exit(2);
}

function main(argv: string[]): number {
  if (argv.length < 2) usage();

  if (argv[0] === "jaccard") {
    const a = loadFile(argv[1]);
    const b = loadFile(argv[2]);
    if (a instanceof MinHash && b instanceof MinHash) {
      console.log(a.jaccard(b).toFixed(6));
      return 0;
    }
    console.error("jaccard requires two minhash files");
    return 1;
  }

  const file = argv[0];
  const cmd = argv[1];
  const s = loadFile(file);

  if (cmd === "info") {
    console.log(s.constructor.name);
    if (s instanceof HyperLogLog) console.log("cardinality", s.cardinality());
    if (s instanceof CountMinSketch) console.log("total", s.total);
    return 0;
  }

  if (cmd === "query") {
    const item = argv[2];
    if (item === undefined) usage();
    if (s instanceof BloomFilter || s instanceof CountingBloomFilter) {
      console.log(s.contains(item) ? "true" : "false");
    } else if (s instanceof CountMinSketch) {
      console.log(s.estimate(item));
    } else if (s instanceof HyperLogLog) {
      console.log(s.cardinality());
    } else {
      console.error("query not supported for this structure");
      return 1;
    }
    return 0;
  }

  usage();
}

process.exit(main(process.argv.slice(2)));
