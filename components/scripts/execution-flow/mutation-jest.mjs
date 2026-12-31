// A plugin of Stryker for jest (execution_flow/mutation.py copies this file beside run.mjs): each error runs only the
// test files given, where Stryker runs every test file that reaches the code: one of them that cannot load would hide
// what the tests given say.
import { JestTestRunner } from './node_modules/@stryker-mutator/jest-runner/dist/src/jest-test-runner.js';

const { mutantRun, run } = JestTestRunner.prototype;
JestTestRunner.prototype.mutantRun = function (options) {
  this.given = options.testFiles;
  // an error on before the tests load may change their names: all of them, by no name (see run.mjs)
  return mutantRun.call(this, options.mutantActivation === 'static' ? { ...options, testFilter: undefined } : options);
};
JestTestRunner.prototype.run = function (settings) {
  return run.call(this, this.given ? { ...settings, testFiles: this.given } : settings);
};

export const strykerPlugins = [];
