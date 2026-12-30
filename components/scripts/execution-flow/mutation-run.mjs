// Runs Stryker from the folder it was installed in, apart from the project (execution_flow/mutation.py copies this file
// there): node <that folder>/run.mjs run <options file>. The ps beside it serves an image that has none.
import { fileURLToPath } from 'node:url';

process.env.PATH += `:${fileURLToPath(new URL('bin', import.meta.url))}`;
await import('./node_modules/@stryker-mutator/core/bin/stryker.js');
