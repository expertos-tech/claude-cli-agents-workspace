// Runs Stryker from the folder it was installed in, apart from the project (execution_flow/mutation.py copies this file
// there): node <that folder>/run.mjs run <options file>. The ps beside it serves an image that has none.
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { MutantTestPlanner } from './node_modules/@stryker-mutator/core/dist/src/mutants/mutant-test-planner.js';

// An error in code that runs as its file loads (const price = () => ...) needs every test. Given the test files, Stryker
// turns it on only as a test starts, too late: no test would ever see it. Here it is on before the file loads. The
// runner of jest also needs the test files of each error (jest.mjs); a Stryker that has none of this ends here.
const { planMutant } = MutantTestPlanner.prototype;
MutantTestPlanner.prototype.planMutant = function (mutant) {
  const plan = planMutant.call(this, mutant);
  if (this.globalTestFilter && plan.runOptions) {
    plan.runOptions.testFiles = this.globalTestFilter;
    if (plan.runOptions.testFilter === this.globalTestFilter) plan.runOptions.mutantActivation = 'static';
  }
  return plan;
};
if (existsSync(new URL('node_modules/@stryker-mutator/jest-runner', import.meta.url))) await import('./jest.mjs');

process.env.PATH += `:${fileURLToPath(new URL('bin', import.meta.url))}`;
await import('./node_modules/@stryker-mutator/core/bin/stryker.js');
