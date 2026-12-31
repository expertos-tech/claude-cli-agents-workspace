// A plugin of Stryker for jest (execution_flow/mutation.py copies this file beside run.mjs): each error runs only the
// test files given, where Stryker runs every test file that reaches the code: one of them that cannot load would hide
// what the tests given say. And jest takes them as paths, not as patterns: app/[id]/page.test.js is no pattern of itself.
import { JestTestRunner } from './node_modules/@stryker-mutator/jest-runner/dist/src/jest-test-runner.js';
import { JestWrapper } from './node_modules/@stryker-mutator/jest-runner/dist/src/utils/jest-wrapper.js';

const { init, mutantRun, run } = JestTestRunner.prototype;
JestTestRunner.prototype.init = async function () {
  await init.call(this);
  // Stryker would run the tests of every project in one environment, its own. With no report, the command of the tests
  // puts the errors again, each project in the environment it has (by_command of execution_flow/mutation.py).
  if (this.jestConfig.projects?.length) throw new Error('jest has projects: each has an environment of its own');
};
JestTestRunner.prototype.mutantRun = function (options) {
  this.given = options.testFiles;
  // an error on before the tests load may change their names: all of them, by no name (see run.mjs)
  return mutantRun.call(this, options.mutantActivation === 'static' ? { ...options, testFilter: undefined } : options);
};
JestTestRunner.prototype.run = function (settings) {
  return run.call(this, this.given ? { ...settings, testFiles: this.given } : settings);
};

const { runCLI } = JestWrapper.prototype;
JestWrapper.prototype.runCLI = function (argv, ...others) {
  return runCLI.call(this, argv.findRelatedTests ? argv : { ...argv, runTestsByPath: true }, ...others);
};

export const strykerPlugins = [];
