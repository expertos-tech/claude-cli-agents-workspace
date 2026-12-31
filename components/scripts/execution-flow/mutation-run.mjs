// Runs Stryker from the folder it was installed in, apart from the project (execution_flow/mutation.py copies this file
// there): node <that folder>/run.mjs run <options file>. The ps beside it serves an image that has none.
import { fileURLToPath } from 'node:url';
import { MutantTestPlanner } from './node_modules/@stryker-mutator/core/dist/src/mutants/mutant-test-planner.js';

// An error in code that runs as its file loads (const price = () => ...) needs every test. Given the test files, Stryker
// turns it on only as a test starts, too late, and looks for tests named as those files, which jest does not find: no
// test would ever see it. Here it is on before the file loads, with the tests of the first run by their own names.
const { planMutant } = MutantTestPlanner.prototype;
MutantTestPlanner.prototype.planMutant = function (mutant) {
  const plan = planMutant.call(this, mutant);
  if (this.globalTestFilter && plan.runOptions?.testFilter === this.globalTestFilter) {
    plan.runOptions.testFilter = [...this.testCoverage.testsById.keys()];
    plan.runOptions.mutantActivation = 'static';
  }
  return plan;
};

process.env.PATH += `:${fileURLToPath(new URL('bin', import.meta.url))}`;
await import('./node_modules/@stryker-mutator/core/bin/stryker.js');
