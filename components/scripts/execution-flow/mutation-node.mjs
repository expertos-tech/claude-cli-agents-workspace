// Runs test files with the runner of Node and stops them all at the first test that fails, which node --test cannot do:
// node <the folder of the tool>/node.mjs <test file>... (execution_flow/mutation.py copies this file there).
import { resolve } from 'node:path';
import { run } from 'node:test';

const stop = new AbortController();
const files = process.argv.slice(2).map((file) => resolve(file));
const tests = run({ files, concurrency: true, signal: stop.signal });

function failed(test) {
  if (test.todo || stop.signal.aborted) return;
  process.exitCode = 1;
  stop.abort();
}

// test:complete comes as each test ends, in the versions that say there whether it passed; test:fail, in the order of
// the files
tests.on('test:complete', (test) => test.details?.passed === false && failed(test));
tests.on('test:fail', failed);
tests.resume();
