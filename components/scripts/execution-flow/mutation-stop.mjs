// A reporter of vitest that ends the run at the first test that fails, for ng test, which has no option for it: the
// configuration of the project stays as it is. It ends the process, since under ng test a run that is cancelled may
// never end (execution_flow/mutation.py copies this file to the folder of the tool).
export default class Stop {
  onTestCaseResult(test) {
    if (test.result().state === 'failed') process.exit(1);
  }
}
