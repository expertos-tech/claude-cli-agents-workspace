"""The parity runner of aiwp-cmds.sh, one module per responsibility. parity.py, beside this folder, is its command.

matrix      the scenarios (matrix.json), their admissions, and their coverage of the plan
lab         the lab folder: whose it is, the probe, what a result was made of
trees       the old and the new programs, the components and the harness, laid out in the lab
suite       the text of a suite with the harness's functions and the new scenarios
runs        one scenario run, old then new, under a time limit
record      one recorded call (runs inside a scenario)
state       what the repositories and folders of a fixture hold
translate   an old command line in the new command's words
profiles    the profile of one fixture
newside     what stands where the old script stood, in the new variant (runs inside a scenario)
normal      what two runs of one thing never share: shas, times, temporary folders, a session
compare     the differences of two runs, and which decision admits each
report      what a person reads at the end
"""
