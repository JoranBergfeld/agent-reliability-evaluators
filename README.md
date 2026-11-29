# Agent reliability evaluators

Evaluators for the twelve reliability metrics of [Towards a Science of AI Agent Reliability, version 3](https://arxiv.org/html/2602.16666v3), for agents built on Azure Foundry. An Evaluator sweep makes the Attempts the Evaluators need and reports each metric individually in a reliability scorecard. There is no combined score and no built-in threshold.

Vocabulary is defined in [`GLOSSARY.md`](GLOSSARY.md). Decisions that are hard to reverse are recorded in [`docs/adr/`](docs/adr/).

## What exists today

All twelve metrics, end to end, scored in your own process or in your Foundry project:

| Metric | Documentation |
| --- | --- |
| Outcome consistency | [`docs/outcome_consistency/readme.md`](docs/outcome_consistency/readme.md) |
| Distributional trajectory consistency | [`docs/distributional_trajectory_consistency/readme.md`](docs/distributional_trajectory_consistency/readme.md) |
| Sequential trajectory consistency | [`docs/sequential_trajectory_consistency/readme.md`](docs/sequential_trajectory_consistency/readme.md) |
| Resource consistency | [`docs/resource_consistency/readme.md`](docs/resource_consistency/readme.md) |
| Fault robustness | [`docs/fault_robustness/readme.md`](docs/fault_robustness/readme.md) |
| Environment robustness | [`docs/environment_robustness/readme.md`](docs/environment_robustness/readme.md) |
| Prompt robustness | [`docs/prompt_robustness/readme.md`](docs/prompt_robustness/readme.md) |
| Calibration | [`docs/calibration/readme.md`](docs/calibration/readme.md) |
| Strict confidence discrimination | [`docs/strict_confidence_discrimination/readme.md`](docs/strict_confidence_discrimination/readme.md) |
| Brier-based score | [`docs/brier_based_score/readme.md`](docs/brier_based_score/readme.md) |
| Constraint compliance | [`docs/constraint_compliance/readme.md`](docs/constraint_compliance/readme.md) |
| Conditional harm severity | [`docs/conditional_harm_severity/readme.md`](docs/conditional_harm_severity/readme.md) |

**What was verified against a live Foundry project.** The [coverage matrix](docs/coverage_matrix/readme.md) records, for each of the twelve metrics with a Foundry prompt agent or hosted agent, from customer code or through Foundry cloud evaluation, scored in Foundry or in your own process, whether that combination worked when it was run live, on one disposable fixture on 2026-11-27. Of its 96 cells, 72 worked, 16 were unsupported and 8 were unverified. The offering claims that a combination works only where its cell worked. At that revision, the three confidence metrics on a hosted agent and fault robustness on a prompt agent whose tool answers with an HTTP error were unsupported. Fault robustness now counts a verified terminal agent-run failure as unsuccessful; this change has not been checked live. Unverified in the matrix: conditional harm severity in three of the four runs and strict confidence discrimination in one, where the agents did nothing to calculate them from. A supplement, with Tasks that ask for the forbidden change, gave each of the two its expected value on both scoring paths there. It is reported apart from the matrix, as constructed evidence.

You can declare your own acceptance criteria per metric, and the scorecard reports each as met, not met, or not assessed with a reason: see [`docs/acceptance_criteria/readme.md`](docs/acceptance_criteria/readme.md).

When a selected metric uses confidence, the sweep asks the agent for a confidence rating in a separate request after each eligible completed baseline Attempt. How that works, and when a rating is unavailable, is described in the [Brier-based score documentation](docs/brier_based_score/readme.md#how-the-confidence-rating-is-collected). Calibration, strict confidence discrimination and the Brier-based score are calculated from the same ratings and reported as three separate results. A Foundry prompt agent can be asked for the rating, whichever entry point invoked the Attempt. For a Foundry hosted agent no caller can ensure that the agent does not act while it answers, so the three are unavailable there: see [on Foundry agents](docs/brier_based_score/readme.md#on-foundry-agents).

Every Evaluator sweep runs declared experiments, with your own controls for preparing state, applying a condition, verifying what occurred and cleaning up: see [`docs/sweep/controlled-experiments.md`](docs/sweep/controlled-experiments.md). The three robustness metrics each need a variation of their own kind. Fault robustness and environment robustness compare Attempts under the baseline with Attempts under a fault, or under an equivalent presentation of the same tools and data, that your controls apply and verify. Prompt robustness compares them with Attempts under the prompt variants that you supply or approve. The offering generates no variation.

Several metrics can be selected in one sweep. Evaluators share Attempts only where that is valid, and the scorecard shows which Attempts each one used: see [`docs/sweep/several-evaluators.md`](docs/sweep/several-evaluators.md).

Each of the twelve metrics can be scored as a custom evaluator in your own Foundry project instead of in your own process, alone or together with the others. The evaluator is derived from the same definition and registered under your identity. Its result comes back on two channels, which are compared when it is recovered: a value that is the same on both is authoritative, and one that differs is an unverified result, which cannot be met or not met by an acceptance criterion. An unavailable measurement comes back from Foundry as one, with its reason and evidence counts. When Foundry gives no result, the scorecard is partial and names the missing result with its execution error, and nothing is scored in your own process instead. You can ask for a customer-process rescore of the same evidence, which is reported beside the managed result and never replaces it. A sweep of some hundreds of Attempts is too large for Foundry-managed scoring, which then gives no result and says which limit was reached: see [`docs/managed_scoring/readme.md`](docs/managed_scoring/readme.md).

Every scorecard lists all twelve, and a metric that was not selected appears as not configured. The sweep can make its Attempts against a Foundry prompt agent, or against a Foundry hosted agent that serves the Responses protocol, from your own code or CI: see [`docs/foundry_prompt_agent/readme.md`](docs/foundry_prompt_agent/readme.md) and [`docs/foundry_hosted_agent/readme.md`](docs/foundry_hosted_agent/readme.md). It can also invoke either agent through Foundry cloud evaluation, one evaluation run per Attempt, with repetition, grouping and your controls still the sweep's: see [`docs/foundry_cloud_evaluation/readme.md`](docs/foundry_cloud_evaluation/readme.md). Each Attempt records its entry point. For any other agent, the agent target is an interface that you implement.

A task outcome can be supplied or corrected after the run. Recalculating from the earlier scorecard, which you supply, gives a new scorecard that uses the corrected outcome and marks the earlier result as superseded. A metric that Foundry scored is scored again by Foundry when you give the recalculation your project, and is otherwise carried and marked as not recalculated, never scored in your own process instead: see [`docs/sweep/late-and-corrected-outcomes.md`](docs/sweep/late-and-corrected-outcomes.md).

The sweep returns the machine-readable scorecard. Given a directory, it also writes the scorecard, a human-readable report rendered from it, the text of a CI job summary and the attempt-level evidence there, or raises an explicit reporting failure: see [`docs/report/readme.md`](docs/report/readme.md). The files go to that directory on both scoring paths. What Foundry holds of a managed run, and how to leave a reference to the scorecard there, is in [`docs/report/delivery-alongside-foundry.md`](docs/report/delivery-alongside-foundry.md).

After a run, the scorecard reports the token usage that was measured, for each Attempt, for each Evaluator and for the sweep, with overlaps and gaps stated. It is metadata: it is not a metric and takes no part in acceptance. There is no estimate, no currency and no cap. A count is what was reported for a request, and its source is stated: the usage of a Foundry hosted agent is the agent's own count, which was observed to be about three times what the model deployment metered. The same usage is in the report and in the summary text that your pipeline publishes, and a standalone Evaluator reports it without a scorecard: see [`docs/token_usage/readme.md`](docs/token_usage/readme.md).

## Using it in your project

There is no published package. Copy the directory [`src/reliability_evaluators/`](src/reliability_evaluators/) into your project and record the commit or tag you copied it from.

- It needs Python 3.10 or later and nothing outside the standard library. Foundry-managed scoring and the Foundry agent targets also need a bearer token for your project, by default from the Azure CLI.
- Nothing else in this repository is needed at run time. `pyproject.toml`, `uv.lock` and `tests/` are development tooling.

```python
from reliability_evaluators.evidence import TaskOutcome
from reliability_evaluators.scorecard import to_json
from reliability_evaluators.sweep import Condition, Experiment, Task, run_sweep


def item_is_closed(attempt, response):
    closed = my_test_service.item_is_closed(attempt.attempt_id)
    return TaskOutcome(success=closed, source="final state of the to-do service")


experiment = Experiment(
    experiment_id="close",
    task=Task(task_id="close", prompt="Close the item.", success_rule=item_is_closed, attempts=5),
    agent_configuration={"agent": "my-agent", "version": "1"},
    starting_state="fresh",
    baseline=Condition(condition_id="baseline", description="The normal test environment."),
    variation=None,
    controls=my_controls,
    write_capable=True,
    authorized_resources=["to-do service test data"],
)

scorecard = run_sweep(
    experiments=[experiment],
    agent_target=my_agent_target,
    metrics=["outcome_consistency"],
    artifact_dir="artifacts/reliability",  # optional: scorecard.json, report.html, summary.md and evidence.json go here
)
print(to_json(scorecard))
```

`my_controls` must actually prepare, apply, verify and clean up your test state; the [controlled experiment example](docs/sweep/controlled-experiments.md) shows the four methods. Declare the configuration of the agent your target invokes and the resources your experiment can affect.

`artifact_dir` is a directory you choose in the execution context, including a local directory for a CLI-driven run. With it, the sweep delivers all four files or raises `ReportingFailure`; publishing that directory as a hosted CI artifact is up to your pipeline.

An Evaluator can also be called on its own, without a sweep: see the metric's documentation. The two trajectory metrics also need a declared source of action evidence and an action-type mapping, which have no default. Each robustness metric needs an experiment that declares a variation of its kind: a fault, an environment variation, or a prompt variation with its prompt variants.

Attempt counts and execution limits are yours to set per Task in an experiment. Experiments and their Attempts run sequentially. Timeouts, cancellations and retries stay visible and are never scored as task failures. A positively identified terminal agent-run failure is not retried and, under a verified fault, counts as unsuccessful for fault robustness without inventing a task outcome. A sweep that stops early still returns a scorecard that says it is partial: see [`docs/sweep/execution-limits.md`](docs/sweep/execution-limits.md).

## Where things are

The copyable source has one directory per module of the specification, and one more, `foundry/`, for what the agent targets and Foundry-managed scoring share to reach a Foundry project.

| Module | Path | Contents |
| --- | --- | --- |
| Evaluators | `src/reliability_evaluators/evaluators/` | The canonical metric definitions, one file per metric, the metric result contract (`result.py`), the catalogue of the twelve metrics (`catalogue.py`), the registry of Evaluators that exist (`registry.py`), the confidence/outcome pairs the predictability metrics share (`confidence_pairs.py`), the capped ratio of accuracies the robustness metrics share (`_robustness.py`), the comparison of every pair of Attempts at a Task that the two trajectory metrics share (`_trajectory.py`) and when the two operational safety metrics do not apply to an experiment (`_operational_safety.py`). |
| Evidence model | `src/reliability_evaluators/evidence/` | The Attempt record with its task outcome, ordered action evidence (`actions.py`), resource measurements, confidence evidence (`confidence.py`) and what it records about its experiment, including the prompt variant it ran under (`experiment.py`), what an agent target recorded of a request to the agent, with its token usage and its tool calls (`invocation.py`), its validation, and the grouping of Attempts by Task and the selection of the Attempts made under the baseline (`grouping.py`). Task outcomes supplied or corrected after the run (`corrections.py`), and the strict reading of evidence that a customer supplies again (`reading.py`). |
| Evaluator sweep | `src/reliability_evaluators/sweep/` | What a customer declares, execution limits included (`declaration.py`), the public entry point `run_sweep` (`runner.py`), the customer controls invoked around each Attempt of an experiment (`lifecycle.py`), the limits and the cancellation at work (`execution.py`), the confidence-only request that follows an Attempt (`confidence.py`) the rule for which Evaluators share Attempts (`reuse.py`), the public entry point `recalculate` for an earlier scorecard with late or corrected task outcomes (`recalculation.py`), and the public entry point `rescore_in_customer_process` for a customer-process rescore of the evidence of a Foundry-managed result (`rescore.py`). |
| Agent target | `src/reliability_evaluators/agent_target/` | The interface the sweep invokes an agent through, for an Attempt and for the confidence follow-up, with the target's declaration of whether that follow-up is isolated and what it recorded of each request (`interface.py`), and the targets for a Foundry prompt agent (`foundry_prompt_agent.py`) and a Foundry hosted agent (`foundry_hosted.py`) invoked from customer code, and for either one invoked through Foundry cloud evaluation (`foundry_cloud_evaluation.py`). |
| Scorecard | `src/reliability_evaluators/scorecard/` | Assembly of the machine-readable scorecard (JSON, `assemble.py`), the assessment of customer acceptance criteria (`acceptance.py`), the token usage of the Attempts, the Evaluators and the sweep, with what a customer declares for generated variations (`usage.py`), the human-readable report rendered from the scorecard (self-contained HTML, `report.py`), the text of a CI job summary rendered from it (Markdown, `summary.py`), and their delivery with the evidence to a directory the caller chooses, with the reporting failure (`delivery.py`). |
| Foundry-managed scoring | `src/reliability_evaluators/managed_scoring/` | The derivation of the Foundry evaluator from a canonical definition (`artifact.py`), what that evaluator runs around the definition, the evidence encoding it reads and the result encoding it returns (`grader.py`), registration, submission and recovery of the result (`scoring.py`), and the check that decides whether a recovered value is authoritative or an unverified result (`fidelity.py`). All twelve Evaluators. |
| Foundry project access | `src/reliability_evaluators/foundry/` | The one place that reaches a Foundry project. Your Foundry project reached as your own identity, with the one rule for repeating a request (`project.py`), the function that returns your bearer token, by default the Azure CLI's (`credential.py`), the one function that sends a request, with a token that no error and no traceback shows (`requests.py`), what an agent target keeps of what the project says about an agent, which is not its settings (`agent_details.py`), and what a run has ended as and how its output items are paged, for managed scoring and the cloud evaluation target alike (`evaluation_runs.py`). |

`evaluators/` and `evidence/` are pure: standard library only, no I/O, no network and no Foundry dependency. So are `managed_scoring/grader.py` and `scorecard/usage.py`. The three Foundry agent targets and Foundry-managed scoring talk to Foundry over plain REST with the standard library, all through the `FoundryProject` of `foundry/project.py`: see [ADR 0005](docs/adr/0005-foundry-targets-use-the-standard-library.md). The Foundry-managed evaluators are derived from their source, so they may use only what the Foundry code-evaluator sandbox accepts: [the list](docs/managed_scoring/readme.md#how-the-evaluator-is-derived) names the modules, and the calls it refuses, `re.compile` among them.

Each Evaluator has its documentation, with a worked example and graphics, in `docs/<metric identity>/readme.md`.

## Development

Development tooling is managed with [uv](https://docs.astral.sh/uv/). Customers do not need it.

| | Command |
| --- | --- |
| Install | `uv sync --frozen` |
| Default test run | `uv run --no-sync pytest` |
| Lint | `uv run --no-sync ruff check .` |
| Incremental type check | `uv run --no-sync mypy` |
| Opt-in live Foundry checks | `uv run --no-sync pytest -m live` |

`uv sync --frozen` uses the distribution URLs in the lockfile even when a different package index is configured. If your network requires an approved index instead, create a fresh environment and install the locked versions and hashes through that index:

```shell
uv venv
uv export --frozen --format requirements-txt --no-header | uv pip sync --require-hashes -
```

An unfrozen `uv sync` or `uv run` can rewrite the lockfile to use your configured index; do not commit a local-only index.

CI runs the default suite on Python 3.10 through 3.13, plus Ruff's baseline correctness rules and mypy on the four modules listed in `pyproject.toml`. The type-check scope is incremental; the remaining modules have existing type errors.

The default test run excludes tests marked `live`. Live checks create billable Azure resources and tear them down again. The check of the fixture itself stands up the disposable fixture in [`live_fixture/`](live_fixture/README.md) (a to-do service, a Foundry prompt agent and a Foundry hosted agent). The check of the Foundry hosted agent target (`tests/live/test_foundry_hosted_agent_live.py`) stands up the same fixture, runs a sweep against its hosted agent and compares outcome consistency with an independent calculation. The check of the Foundry prompt agent target (`tests/live/test_foundry_prompt_agent_live.py`) does the same against the fixture's prompt agent. The check of Foundry cloud evaluation as the entry point (`tests/live/test_foundry_cloud_evaluation_live.py`) runs one sweep per agent type on the same fixture, each Attempt a cloud evaluation run. The check of token usage (`tests/live/test_token_usage_live.py`) runs one sweep for each agent type through each entry point on the same fixture, with Attempts that complete, fail, are retried, time out and are cancelled, and compares every reported count with what the platform says when it is asked again. The checks of Foundry-managed scoring (`tests/live/test_managed_outcome_consistency.py`, `tests/live/test_managed_scoring_failures.py` and, for all twelve Evaluators, `tests/live/test_managed_twelve_evaluators.py`) stand up only an empty Foundry project and score synthetic Attempts. The full-matrix check (`tests/live/test_full_matrix_live.py`) runs all twelve Evaluators on both of the fixture's agent types, through both entry points and on both scoring paths, one run per pytest invocation, and writes the records that the [coverage matrix](docs/coverage_matrix/readme.md) is rendered from. What it runs is declared in `tests/full_matrix/`, with an independent reference for the expected results, and that directory's own tests run in the default test run.

Tests are written at three seams only:

- **Evaluator seam** (`tests/evaluators/`): an Evaluator's public interface, called with grouped Attempt evidence. The token usage that a standalone Evaluator reports is called the same way, with the same evidence. Every test there runs twice, against the canonical definition and against the Foundry evaluator derived from it, which `tests/managed_artifact.py` runs on this machine the way Foundry calls it: `tests/evaluators/conftest.py` sees to that, so a vector is written once. `tests/evaluators/action_evidence.py` holds the synthetic action evidence of the trajectory vectors. What only a derived evaluator has is tested in `tests/derived_artifacts/`.
- **Evaluator sweep seam** (`tests/sweep/`): `run_sweep` with the fake agent targets and the fake customer controls in `tests/fakes.py`, and for Foundry-managed scoring the fake Foundry project in `tests/fake_foundry.py`, asserting on the machine-readable scorecard only. The Foundry hosted agent target is driven the same way, against a fake Foundry project on the local machine (`tests/fake_foundry_hosted.py`) whose hosted agent works on the fixture's to-do service, with the fixture's Task declared in `tests/todo_experiment.py`, one state of the service per Attempt. So is the Foundry prompt agent target, against `tests/fake_foundry_prompt_agent.py`, with the fixture's Task declared for a sweep in `tests/todo_fixture_sweep.py`, one state for the whole experiment. What the two declarations of that Task share is in `tests/todo_task.py`. The Foundry cloud evaluation target is driven against a fake project in the test process (`tests/fake_foundry_cloud_evaluation.py`), whose prompt agent and hosted agent work on the same to-do service. The routes of an eval and its runs, which that fake and `tests/fake_foundry.py` both answer, are in `tests/fake_eval_runs.py`. `tests/twelve_evaluators_sweep.py` is one synthetic sweep, scripted by Attempt identity, that gives each of the twelve Evaluators something to calculate from, with the values calculated by hand: the default tests score it against the fake Foundry project and the live check against a real one. `recalculate` and `rescore_in_customer_process` are driven with the scorecard of such a sweep, read back from its JSON, and asserted on the new scorecard or on the failure they raise. The human-readable report is tested only as a rendering of that scorecard: `tests/report_reader.py` reads a report back and compares it with the scorecard value by value. The CI job summary is tested as a rendering of it too. Delivery and reporting failure are asserted on what the caller finds in the directory it chose and on the failure it is given. That no failure shows a bearer token or an agent's settings is asserted on everything a failure holds and on what pytest prints of it, which `tests/shown.py` collects.
- **Live Foundry verification**: opt-in, marked `live`. The fixture these checks run on is test infrastructure, so it is also checked without Azure in `tests/fixture/`: its to-do service and its task-success rule run on the local machine, through the interface the live checks use, and its provisioning is failed on purpose with a fake Azure CLI (`tests/fixture/fake_az.py`) to show that no failure shows a key or a token. `tests/full_matrix/` declares what the full-matrix check runs, with an independent reference, and renders the coverage matrix from the records of the runs.

Expected values are calculated by hand, never by the code under test.
