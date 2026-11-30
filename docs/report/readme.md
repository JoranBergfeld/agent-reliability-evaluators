# The human-readable report, and what is written where

An Evaluator sweep returns the reliability scorecard as JSON-compatible data. Give it a directory and it also writes the scorecard, a human-readable report of it, the text of a CI job summary and the attempt-level evidence there:

```python
from reliability_evaluators.scorecard import ReportingFailure
from reliability_evaluators.sweep import run_sweep

try:
    scorecard = run_sweep(
        experiments=experiments,
        agent_target=my_agent_target,
        metrics=["outcome_consistency"],
        artifact_dir="artifacts/reliability",
    )
except ReportingFailure as failure:
    print(failure)  # what could not be done, and what was kept
    raise
```

| File | Contents |
| --- | --- |
| `scorecard.json` | The machine-readable scorecard. This is what a pipeline reads. |
| `report.html` | The human-readable report, rendered from the scorecard. |
| `summary.md` | The text of a CI job summary, in Markdown, rendered from the scorecard, for your pipeline to publish. See [the CI job summary](../token_usage/readme.md#the-ci-job-summary). |
| `evidence.json` | The attempt-level evidence on its own: `{"schema_version": 1, "attempts": [...]}`, the same Attempts as in the scorecard. |
| `attempts.jsonl` | During a sweep and after an abrupt interruption: one fully recorded Attempt per complete line. Removed after the evidence is finalized. |
| `reporting-failure.json` | Only after a reporting failure. See [Reporting failure](#reporting-failure). |

`experiments` are your [declared experiments](../sweep/controlled-experiments.md). Choose a directory in the execution context of the sweep, including a local directory for a CLI-driven run or a directory your CI publishes as a build artifact. The offering writes these files there and keeps nothing anywhere else. Access to them, their retention and their deletion are governed by that platform ([ADR 0003](../adr/0003-no-evidence-store.md)). Publishing a local directory as a hosted CI artifact is the caller's responsibility and is not required to validate CLI delivery.

The sweep runs in your own process whichever scoring path a metric uses, so a metric scored by Foundry-managed scoring changes nothing about where the files go. What Foundry holds of such a run, and how to leave a reference to the scorecard there, is in [delivery alongside Foundry](delivery-alongside-foundry.md).

Without `artifact_dir` nothing is written. `render_report(scorecard)` in `reliability_evaluators.scorecard` returns the report as a string for a scorecard you already have, and `render_summary(scorecard)` the summary.

With `artifact_dir`, each fully recorded Attempt is appended to `attempts.jsonl`, flushed and synced before the next Attempt starts. On normal delivery, `evidence.json` is built from that journal and checked against the scorecard; the journal is removed after the evidence is synced. A reporting failure stops further Attempts and retains the evidence it can.

An abruptly terminated process can leave `attempts.jsonl` without a scorecard or `reporting-failure.json`. Each complete newline-terminated JSON line is a recorded Attempt; an incomplete last line may be discarded. An Attempt interrupted before it was fully recorded is not in the journal. The platform and filesystem still govern retention and durability. A later run refuses to overwrite an unfinished journal: move it to a safe location or choose another artifact directory.

## What the report shows

The report is one HTML file. It opens from disk or from a CI artifact view, with no server, no scripts and no external resources.

- **Each metric on its own.** All twelve metrics are listed, in the order of the scorecard, each with its state, its value or the reason there is none, its definition (version, what it measures, calculation, fidelity conventions, scale, interpretation), its counts and denominators, its scoring path, its fidelity, the limitation of an unverified result and what Foundry-managed scoring recorded about it, and the assessment of your acceptance criterion for it if you declared one. There is no combined score and no threshold of the offering's own.
- **States that cannot be mistaken for each other.** A metric shows the state the scorecard records for it, with its meaning next to it. Each state has its own colour and outline.

  | State in the scorecard | Shown with |
  | --- | --- |
  | `available` | Available: a value was validly calculated from the evidence. |
  | `unavailable` | Unavailable measurement: the metric could not be validly calculated from the evidence. No number is reported. |
  | `not_applicable` | Not applicable: the protocol of the metric does not apply to the declared experiment. Nothing was measured. |
  | `not_configured` | Not configured: the metric was not selected, so it was not measured. |
  | no state, and an `execution_failure` | Execution failure: this metric has no result, because the Attempts that supply its evidence were cut short. Nothing was measured, and no Task failed because of it. |
  | no state, an `execution_failure` and a `managed_scoring.error` | Managed scoring failure: Foundry-managed scoring gave no result for this metric. Nothing was measured, and no Task failed because of it. The metric was not scored in the customer's own process instead. |
  | anything else | A note that the report has no description of this state, and the state as recorded. |

- **Complete or partial, at the top.** The status of the scorecard is the first thing in the report, marked and with its meaning: complete, or partial. A partial scorecard has a section `missing` that lists what was planned and is not in the scorecard, and why: the Attempts that were not made, the Attempts that did not complete with how their execution ended, and the metrics that have no result, whether their Attempts were cut short or Foundry-managed scoring gave none. See [execution limits and partial scorecards](../sweep/execution-limits.md#what-the-scorecard-says).
- **Execution failure apart from all of those.** How the running of an Attempt ended is its execution status. It is shown in the attempt-level evidence and is not a metric state. An Attempt that did not complete is marked, shows its execution error, and has a dash where the scorecard records no task outcome for it: it is not shown as a failed Task. A metric that left it out says so in its counts, with the reason. A metric that has no result because its Attempts were cut short has a marking of its own, which is neither that of an unavailable measurement nor that of a state the report does not know. How an experiment ended is marked in the same way as the execution status of an Attempt whenever it is not `completed`, with the reason next to it. Earlier scorecards can also contain executions of Tasks outside experiments.
- **Declared experiments.** Every [controlled experiment](../sweep/controlled-experiments.md) in the scorecard is shown as the scorecard records it: its Task, agent configuration, starting-state policy, baseline and variation, the test resources it may change, and its execution with the Attempts planned and recorded.
- **Token usage, apart from the metrics.** What the scorecard reports under `token_usage` has a section of its own, after the declared experiments and before the attempt-level evidence: the sweep total with its coverage, the total of each Evaluator with whether it overlaps with another, the shared preparation, and the usage of each Attempt with its execution status. A note says that it is not a reliability metric, that a missing count is never zero, and that overlapping totals are not additive. No metric block shows usage. See [token usage](../token_usage/readme.md).
- **Attempt-level evidence.** Every Attempt in the scorecard has its own block with everything the scorecard records for it: today its identity, Task, execution status, execution error, task outcome with its source, the ordered action evidence with its source, the resource measurements with their units and boundaries, the confidence evidence (the rating, its normalized value, the original response, or the reason there is no rating), the operational constraints that applied and the violation assessments with their evidence and source, each with the severity rating of its violation (the label and the level it stands for) or a dash where there is no rating. An Attempt of an experiment also shows its experiment, its starting-state policy, the intended condition with its role, the observed condition with its source, and the customer controls that were invoked around it. Wherever a metric names an Attempt, in the evidence its value rests on, in the evidence it excluded or in a confidence/outcome pair, the identity links to that Attempt.

- **A customer-process rescore.** A scorecard that holds a [customer-process rescore](../managed_scoring/readme.md#a-customer-process-rescore) says so at the top of its report. The rescore is shown in a block of its own directly below the metric it was requested for, laid out like a metric, with its own scoring path, fidelity and acceptance assessment, and marked as not being the Foundry-managed result. The block of the metric above it shows what Foundry-managed scoring gave, unchanged.
- **Superseded results.** A scorecard that was [recalculated](../sweep/late-and-corrected-outcomes.md) after a task outcome was supplied or corrected says so at the top of its report. The results it replaces are shown in a section of their own, after the attempt-level evidence, with the corrections that replaced them. Each superseded metric is laid out like a current one and is marked as not being the current result. A corrected Attempt shows its current task outcome and the records that were replaced.
- **A Foundry-managed result that was not recalculated.** A [recalculation](../sweep/late-and-corrected-outcomes.md#a-metric-that-foundry-managed-scoring-scored) that was not given your Foundry project carries such a result over and marks it `not_recalculated`. The report says so directly under the name of the metric, before its value: it is the earlier result, and not the one for the corrected outcomes. The CI job summary shows its state as `available, not recalculated`.

## A rendering of the scorecard, and nothing else

The report is produced from the scorecard's JSON text. It reads no other input.

- Every value in the report is a value of the scorecard, shown where the scorecard has it. Nothing is calculated, combined, averaged or rounded for display.
- Every value of the scorecard is in the report. A field that the report has no layout of its own for is laid out by its shape, as a group of fields, a table or a list. A field or a state that a later scorecard adds therefore appears without a change to the report.
- Each shown value carries, in the HTML attribute `data-scorecard`, the [JSON Pointer](https://www.rfc-editor.org/rfc/rfc6901) of that value in the scorecard. The tests use it to compare the report with the scorecard value by value, in both directions.

How values are written:

| In the scorecard | In the report |
| --- | --- |
| A string | The string, unchanged. Text from your evidence is shown as text and never interpreted as HTML. |
| A number | The number exactly as `scorecard.json` writes it. |
| `true`, `false` | `true`, `false` |
| `null` | A dash (—): no value is recorded. |
| An empty list or object | `none` |
| A field name | The name, unchanged. A name can be data, such as a tool name in an action-type mapping. |

### Precision

A number is shown with every digit the scorecard has for it. A Task value of one ninth is shown as `0.1111111111111111`, not as `0.11`. A very small or very large number is written with an exponent, as the JSON writes it: an elapsed time of under ten microseconds can read `7.70005863159895e-06` seconds.

The scorecard holds a number that is not whole as a double-precision floating-point value, and its JSON writes it as the shortest decimal text that reads back as exactly that value. That is the limit of the representation: a value that floating-point arithmetic cannot hold exactly is shown with the small error it was calculated with, the way the sum of 0.1 and 0.2 is `0.30000000000000004`. The report does not hide that by rounding.

## Reporting failure

When `artifact_dir` is given, the sweep either delivers all four files or raises `ReportingFailure`. It never returns as if it had delivered.

| What happened | What is raised | What is at the location |
| --- | --- | --- |
| The directory cannot be created or used | `ReportingFailure`, before any Attempt is made | Nothing from the offering |
| The directory has an unfinished `attempts.jsonl` from an earlier run | `ReportingFailure`, before any Attempt is made | The earlier journal, untouched |
| The declaration is rejected | `ReportingFailure`, caused by the `ValueError`, before any Attempt is made | `reporting-failure.json` |
| The Foundry project of Foundry-managed scoring cannot be used | `ReportingFailure`, caused by the `ManagedScoringFailure`, before any Attempt is made | `reporting-failure.json` |
| The sweep stops after Attempts were made, for example on a task-success rule that returns no task outcome | `ReportingFailure`, caused by the original error | `evidence.json` with the Attempts made until then, those of an experiment included, and `reporting-failure.json` |
| The scorecard was produced, and one of the files cannot be produced or written | `ReportingFailure`, caused by the original error | The files written before the one that failed, and `reporting-failure.json` |

- The files are written in the order evidence, scorecard, summary, report, and writing stops at the first failure. A report or a summary is therefore never present without the scorecard it renders, and a reporting failure never leaves a report.
- When the directory is opened, an `evidence.json`, `scorecard.json`, `report.html`, `summary.md` or `reporting-failure.json` that an earlier run left in it is removed, unless an unfinished journal prevents the run from opening the directory. What the directory holds afterwards is from this run, so an old report cannot be read as the result of a run that failed.
- `reporting-failure.json` has `"status": "reporting_failed"`, the third scorecard status next to `complete` and `partial` and the only one that no scorecard carries, what could not be done (`failure`), the error (`error`) and the names of the files that were kept (`retained`).
- The exception says the same in its message, in `retained`, and in the original error as its cause. It also carries `evidence`, the attempt-level evidence that existed, and `scorecard`, the scorecard if one was produced. When nothing could be written to the location, the exception is the only place they still are, and the caller can keep them another way.
- Evidence is written to the location the caller chose or handed back on the exception. It is kept nowhere else.

In CI, let `ReportingFailure` fail the job. A `reporting-failure.json` with no `report.html` next to it is a failed run, not a clean one. Do not publish a `summary.md` that has a `reporting-failure.json` next to it as the summary of a clean run.

## Assumptions

These are assumptions, not confirmed decisions.

- **The human-readable report is a self-contained HTML file** (specification assumption 19, with JSON as the machine-readable format). Self-contained means one file with its styles inline and with no scripts, no images, no fonts and no links to anything outside the file.
- The file names, the separate `evidence.json` and the content of `reporting-failure.json` are choices of this implementation. The specification asks only that the scorecard, the report and the evidence are written to a location the caller chooses.
- A rejected declaration is raised as `ReportingFailure` only when `artifact_dir` is given. Without it, `run_sweep` raises the `ValueError` or `EvidenceError` itself.

## What is not there yet

- Token usage has a section and a note of its own in the report, and is laid out by shape inside that section.
- The declared experiments, the conditions, the customer controls and the confidence evidence have no layout of their own in the report: they are laid out by shape. Only how an execution ended is marked.
- Delivery has been exercised on a local file system through the live CLI test for both a customer-code run scored in the customer process and a Foundry-managed run, including a partial managed run: see [delivery alongside Foundry](delivery-alongside-foundry.md#observed-live). In `tests/live/test_scorecard_delivery_live.py`, the customer-code check uses five Attempts against the live hosted agent and checks that `scorecard.json`, `report.html`, `evidence.json` and `summary.md` were delivered to the caller-selected directory. It reads back the scorecard, report and evidence to verify their contents, faithful report rendering and the customer-process value against the delivered evidence. It also checks that nothing was written to the working directory; it does not check the summary wording. This validates CLI delivery to a caller-selected directory for both scoring paths; no hosted CI job or remote artifact publication was tested or is required for that claim.
- The offering leaves no reference to the scorecard in Foundry. One can be left on the evaluation of a managed run, by you: see [leaving a reference in Foundry](delivery-alongside-foundry.md#leaving-a-reference-in-foundry).
