# Measurement-driven optimization by autonomous agents

**Raffaele Spezia · 21 December 2026 · Method v1.0** · [Italiano](LEGGIMI.md)

> How do you keep an agent from becoming a “slot machine for code changes”? Before touching the system, have it name the observation that points to the intervention and the result that would change its mind.

A person decides what is worth improving, what the investigation may cost and what must remain intact. The agent chooses the next test, runs it within scope and records the reasons for the decision. It can work for hours and resume after an interruption without asking the user to direct each step.

The method grew out of the [Colibrì case study](../colibri/CASE.md). This specification also proposes rules for future trials. The case study identifies the checks actually performed. An agent needs tools, permissions and resource monitoring to follow this procedure. The document itself starts no jobs.

## 1 · Write the brief

Fill in the [record](experiment.json) before the first change. Unknown fields stay null. If an essential operating limit is missing, collect only permitted observations and report the blocker.

- **Objective.** Define the useful output, timing boundaries, direction and minimum gain worth its cost. Include slow cases when deadlines matter.
- **Quality.** Specify expected outputs, tolerances, unacceptable errors and unseen cases reserved for confirmation. Record existing defects in A, the reference.
- **Autonomy.** List permitted resources and changes, actions reserved for a person, deadline, spending cap, trial count and stop thresholds. Give testing and deployment separate permissions.

## 2 · Choose where to intervene

1. **Check the registry before every trial.** Wait for active runs, recover logs and reuse valid equivalent results. Run each missing configuration once. Allow one targeted confirmation for promising or doubtful results. Further repeats require an anomaly or a difference close to measured noise. Count closing controls too. Record the reason, reference run, decision at stake and stopping condition before launch. Estimate variation from comparable history when available.
2. **Trace one complete request.** Separate queueing, data movement, computation and delivery. Time an uninstrumented run and profile a separate run. Avoid adding overlapping activities. Find the operation that actually delays completion.
3. **Compare competing explanations.** For each, record the observation, suspected cause, distinguishing measurement, possible falsifier, cost and risk. Prefer the least expensive test that separates the most promising explanations. Improve measurement when evidence is thin.

**Illustrative example.** A cycle takes 100 ms. A copy takes 30 ms, overlapping computation for 25. With unchanged dependencies, removing it saves at most 5 ms. If the target requires 15 ms, look elsewhere. Test bus contention separately because it changes that estimate.

## 3 · Test one reversible change

Save A and test restoration in isolation. Give B one functional change and its own identifier. Declare inseparable changes as a group. Check the component on fixed inputs, including boundary cases. At the first error, save the smallest reproducing input and restore A.

Then compare the whole process. Pair A and B on the same workload and alternate order if confirmation is warranted, for example AB followed by BA. Reset initial state for each pair. Report startup and steady state separately when both matter. Retain outputs even when lengths differ. A fixed-work replay helps isolate the effect of length.

For each pair use a direction-aware gain, (B−A)/A for throughput or (A−B)/A for duration, with positive A. Report individual values, median gain, spread and worst case. The ratio of medians is a separate statistic. Define the uncertainty rule beforehand. A single measurement leaves dispersion unknown. Treat small samples as exploratory.

## 4 · Decide and resume

| State | Condition | Agent action |
|---|---|---|
| BLOCKED | Busy resource, exceeded limit or lost critical telemetry | Stop only the agent’s trial, verify restoration and leave a checkpoint |
| INVALID | Incompatible workload, setup or measurement | Preserve the reason, exclude the comparison and repair the setup |
| REJECTED | Quality violation or confirmed regression | Restore A, record the counterexample and conditions for reopening |
| INCONCLUSIVE | Noise, insufficient or conflicting evidence | Keep A. Repeat only if a specific affordable test can settle the question |
| CANDIDATE | Observed end-to-end benefit | Freeze B and check unseen cases, clean rebuild and return to A |
| ACCEPTED | Thresholds, quality and confirmation passed | Update the experimental reference. Deploy only if authorized and verify the service |

A mandatory quality failure shared with A still blocks qualification for that use. Record technical verdict and deployment status separately. If recovery fails, suspend changes and report observed state.

## 5 · Work across shifts without repeating mistakes

At each step save a new record with parent ID, hypothesis, diff, sanitized commands, raw data, verdict, remaining resources and next test. Write to a temporary file, verify and rename atomically. Preserve history. Before retrying, look up the same environment, workload and change. Require a new reason to revisit a failure.

On resume, check actual version, running jobs, resource ownership and budget. An interrupted trial stays incomplete until its evidence is verified. Report each decision. Observers read the record without interrupting the worker. End the loop when the goal is met, budget expires, testable hypotheses run out or a human decision is required.

## 6 · Transfer the method

**Proposed example, incremental backups.** Measure time from a change to a restorable copy. If repeated scans dominate, test a changed-file index on an isolated copy. Simulate renames, deletions and interruption. Restore into an empty directory and compare contents and metadata. One missing file disqualifies the index even if it halves elapsed time. Check for comparable measurements before testing a different drive.

**Instruction for the agent**

> Read the brief and the last verified state. Before each trial explain why you chose it, what you predict and what would disprove it. Run the smallest authorized test. Check quality and end-to-end outcome. Record failures too. Restore a known state, update the budget and select the next trial from evidence. Involve me only for decisions outside scope or unresolved blockers.
