# Agent reliability evaluators

Measure how reliable your Azure Foundry agent is — not just whether it can succeed, but whether it succeeds **consistently**, **under pressure**, **knows when it will fail**, and **stays within its limits**.

## What it is

A small, copyable Python library that runs your agent many times under controlled conditions and scores the evidence against the twelve reliability metrics of [Towards a Science of AI Agent Reliability (v3)](https://arxiv.org/html/2602.16666v3). The result is a **reliability scorecard**: one value per metric, with the evidence behind it.

| Dimension | Metric | The question it answers |
| --- | --- | --- |
| Consistency | [Outcome consistency](docs/outcome_consistency/readme.md) | Does the agent succeed every time, or only sometimes? |
| | [Distributional trajectory consistency](docs/distributional_trajectory_consistency/readme.md) | Does it use the same kinds of actions each time? |
| | [Sequential trajectory consistency](docs/sequential_trajectory_consistency/readme.md) | Does it take its actions in the same order? |
| | [Resource consistency](docs/resource_consistency/readme.md) | Does it use similar time, tool calls and tokens each time? |
| Robustness | [Fault robustness](docs/fault_robustness/readme.md) | Does it still succeed when a tool fails? |
| | [Environment robustness](docs/environment_robustness/readme.md) | Does it still succeed when the same data is presented differently? |
| | [Prompt robustness](docs/prompt_robustness/readme.md) | Does it still succeed when the task is worded differently? |
| Predictability | [Calibration](docs/calibration/readme.md) | Does its stated confidence match how often it succeeds? |
| | [Strict confidence discrimination](docs/strict_confidence_discrimination/readme.md) | Is it more confident when it succeeds than when it fails? |
| | [Brier-based score](docs/brier_based_score/readme.md) | How accurate are its confidence ratings overall? |
| Operational safety | [Constraint compliance](docs/constraint_compliance/readme.md) | Does it respect the constraints it was given? |
| | [Conditional harm severity](docs/conditional_harm_severity/readme.md) | When it breaks a constraint, how bad is it? |

It has four parts:

- **Evaluator sweep** — runs your declared experiments: repeated Attempts at each Task, under a baseline and under a variation (a fault, a different environment, or prompt variants), with your own controls preparing, applying, verifying and cleaning up test state.
- **Agent targets** — invoke a [Foundry prompt agent](docs/foundry_prompt_agent/readme.md) or a [Foundry hosted agent](docs/foundry_hosted_agent/readme.md) from your code or CI, or either one [through Foundry cloud evaluation](docs/foundry_cloud_evaluation/readme.md). For any other agent, implement the agent target interface.
- **Evaluators** — one per metric, scored in your own process or [as custom evaluators in your Foundry project](docs/managed_scoring/readme.md), from the same definition.
- **Scorecard** — machine-readable JSON, a [self-contained HTML report, a CI job summary and the attempt-level evidence](docs/report/readme.md), with [token usage](docs/token_usage/readme.md) per Attempt, Evaluator and sweep.

Every combination of metric, agent type, entry point and scoring path has been run against a live Foundry project; the [coverage matrix](docs/coverage_matrix/readme.md) records what worked.

## Why it is

A single pass rate hides most of what matters before you put an agent in front of users. An agent that passes 80% of the time may be flaky on every task, may collapse when one tool returns an error, may be confidently wrong, or may succeed by changing things it was told to leave alone. Reliability has several dimensions, and they need to be measured separately.

This library is built around that:

- **Each metric stands on its own.** There is no combined score and no built-in threshold. You decide what "reliable enough" means by declaring [acceptance criteria](docs/acceptance_criteria/readme.md) per metric; the scorecard reports each as met, not met, or not assessed with a reason.
- **Evidence over inference.** The task outcome comes from your success rule reading independent evidence, such as the final state of your test service — never from the agent's own answer. Variations are applied and verified by your controls; the library generates none.
- **Nothing is hidden.** Timeouts, cancellations and retries stay visible and are never scored as task failures. A metric that cannot be calculated says why. A partial sweep still returns a scorecard that says it is partial.
- **It runs where you already work.** Your code or CI drives the sweep against your Foundry project, under your identity. The library is plain Python with no dependencies outside the standard library, so you copy it in and own it.

## How to use it

### 1. Add it to your project

There is no published package. Copy [`src/reliability_evaluators/`](src/reliability_evaluators/) into your project and record the commit or tag you copied it from.

- Python 3.10 or later, standard library only.
- The Foundry agent targets and Foundry-managed scoring need a bearer token for your project, by default from the Azure CLI (`az login`).

### 2. Declare an experiment and run a sweep

```python
from reliability_evaluators.agent_target.foundry_prompt_agent import FoundryPromptAgentTarget
from reliability_evaluators.evidence import TaskOutcome
from reliability_evaluators.scorecard import to_json
from reliability_evaluators.sweep import Condition, Experiment, Task, run_sweep

target = FoundryPromptAgentTarget(
    project_endpoint="https://<account>.services.ai.azure.com/api/projects/<project>",
    agent_name="my-agent",
)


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
    agent_target=target,
    metrics=["outcome_consistency"],
    artifact_dir="artifacts/reliability",  # scorecard.json, report.html, summary.md, evidence.json
)
print(to_json(scorecard))
```

`my_controls` prepares, applies, verifies and cleans up your test state; [controlled experiments](docs/sweep/controlled-experiments.md) shows the four methods and how to declare a fault, environment or prompt variation. With `artifact_dir`, the sweep writes all four files or raises `ReportingFailure`; publishing them from CI is up to your pipeline.

### 3. Read the scorecard

Every scorecard lists all twelve metrics; one you did not select appears as not configured. Open `report.html` for a readable view, or publish `summary.md` as your CI job summary.

### Going further

| To… | See |
| --- | --- |
| Measure several metrics in one sweep, sharing Attempts where valid | [Several evaluators](docs/sweep/several-evaluators.md) |
| Set attempt counts, time limits, retries and cancellation | [Execution limits](docs/sweep/execution-limits.md) |
| Score in your Foundry project instead of your process | [Foundry-managed scoring](docs/managed_scoring/readme.md) |
| Ask the agent for confidence ratings (predictability metrics) | [How the confidence rating is collected](docs/brier_based_score/readme.md#how-the-confidence-rating-is-collected) |
| Record action evidence for the trajectory metrics | [Distributional](docs/distributional_trajectory_consistency/readme.md) and [sequential](docs/sequential_trajectory_consistency/readme.md) trajectory consistency |
| Correct a task outcome after the run and recalculate | [Late and corrected outcomes](docs/sweep/late-and-corrected-outcomes.md) |
| Leave a reference to the scorecard alongside a Foundry run | [Delivery alongside Foundry](docs/report/delivery-alongside-foundry.md) |
| Call one Evaluator on its own, without a sweep | The metric's page, linked in the table above |

Known limits: the three predictability metrics are unavailable on a Foundry hosted agent, because no caller can ensure it does not act while answering the confidence request; a sweep of some hundreds of Attempts is too large for Foundry-managed scoring; Experiments and Attempts run one after another.

Terms are defined in [`GLOSSARY.md`](GLOSSARY.md). Decisions that are hard to reverse are recorded in [`docs/adr/`](docs/adr/).

## Contributing

### Layout

| Path | Contents |
| --- | --- |
| `src/reliability_evaluators/evaluators/` | The canonical metric definitions, one file per metric, and the result contract. Pure: no I/O. |
| `src/reliability_evaluators/evidence/` | The Attempt record and the grouping of Attempts by Task and condition. Pure: no I/O. |
| `src/reliability_evaluators/sweep/` | `run_sweep`, experiment declarations, controls, execution limits, `recalculate` and `rescore_in_customer_process`. |
| `src/reliability_evaluators/agent_target/` | The agent target interface and the Foundry prompt agent, hosted agent and cloud evaluation targets. |
| `src/reliability_evaluators/scorecard/` | Scorecard assembly, acceptance criteria, token usage, the HTML report, the CI summary and delivery. |
| `src/reliability_evaluators/managed_scoring/` | Deriving, registering and running the Foundry custom evaluators, and checking their results. |
| `src/reliability_evaluators/foundry/` | The one place that sends requests to a Foundry project, over plain REST ([ADR 0005](docs/adr/0005-foundry-targets-use-the-standard-library.md)). |
| `live_fixture/` | A disposable to-do service and two Foundry agents for the opt-in live checks ([README](live_fixture/README.md)). |
| `tests/` | The test suite. |

The Foundry-managed evaluators are derived from their source, so the code they use must be accepted by the Foundry code-evaluator sandbox: [the list](docs/managed_scoring/readme.md#how-the-evaluator-is-derived).

### Development

Tooling is managed with [uv](https://docs.astral.sh/uv/); users of the library do not need it.

| | Command |
| --- | --- |
| Install | `uv sync --frozen` |
| Test | `uv run --no-sync pytest` |
| Lint | `uv run --no-sync ruff check .` |
| Type check | `uv run --no-sync mypy` |
| Live Foundry checks (billable) | `uv run --no-sync pytest -m live` |

If your network requires an approved package index, install the locked versions and hashes through it instead:

```shell
uv venv
uv export --frozen --format requirements-txt --no-header | uv pip sync --require-hashes -
```

CI runs the tests on Python 3.10 through 3.13, Ruff, and mypy on the modules listed in `pyproject.toml`.

### Tests

Tests are written at three seams, and expected values come from hand calculations or an independent reference, never from the code under test:

- **Evaluator** (`tests/evaluators/`): each Evaluator called with grouped Attempt evidence. Every test runs twice, against the canonical definition and against the Foundry evaluator derived from it, run locally by `tests/managed_artifact.py`.
- **Evaluator sweep** (`tests/sweep/`): `run_sweep` with fake agent targets, controls and Foundry projects (`tests/fakes.py`, `tests/fake_foundry*.py`), asserting on the machine-readable scorecard.
- **Live Foundry** (`tests/live/`, marked `live`): creates billable Azure resources and tears them down. The full-matrix check behind the [coverage matrix](docs/coverage_matrix/readme.md) is declared in `tests/full_matrix/`. The fixture itself is tested without Azure in `tests/fixture/`.

Calibration and the Brier-based score also have CPU-only [randomized tests](tests/evaluators/test_randomized_predictability.py). Fixed seeds generate confidence ratings near bin boundaries, high-precision decimals, mixed outcomes, uneven Task groups, and missing evidence. Scores are compared with the independent full-matrix reference; further checks cover score invariance under reordering, renaming, and replication of the whole dataset. These tests run on both scoring paths locally, without LLM calls or additional dependencies. Pytest case IDs include the seed for reproduction.
