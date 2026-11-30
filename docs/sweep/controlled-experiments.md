# Controlled experiments in the Evaluator sweep

An experiment tells the Evaluator sweep what state each Attempt starts from, which condition it runs under, and how to check that the condition really occurred. Every sweep Attempt requires an experiment: declare it before any Attempt is made and supply four controls. The sweep invokes the controls around every Attempt.

The sweep never looks inside your agent's tools. It also never assumes that the agent, Foundry or your service resets a conversation or any external state. If state has to be reset, your prepare control resets it.

## Declaring an experiment

```python
from reliability_evaluators.evidence import TaskOutcome
from reliability_evaluators.sweep import Condition, Experiment, ObservedCondition, Task, run_sweep


class TodoControls:
    def prepare_state(self, context):
        for resource in context.authorized_resources:
            my_test_service.reset(resource)

    def apply_condition(self, context):
        my_test_service.set_fault(context.condition.parameters.get("failing_operation"))

    def verify_condition(self, context):
        faulted = my_test_service.count_faulted_requests()
        intended = "failing_operation" in context.condition.parameters
        return ObservedCondition(
            met=(faulted > 0) == intended,
            source="request log of the to-do test service",
            observations={"faulted_requests": faulted},
        )

    def clean_up(self, context):
        my_test_service.set_fault(None)


def item_is_closed(attempt, response):
    closed = my_test_service.item_is_closed("todo-list/reliability-test")
    return TaskOutcome(success=closed, source="final state of the to-do test service")


experiment = Experiment(
    experiment_id="close-item-under-update-fault",
    task=Task(task_id="close", prompt="Close the item.", success_rule=item_is_closed, attempts=5),
    agent_configuration={"agent": "todo-agent", "version": "3", "model": "gpt-4.1"},
    starting_state="fresh",
    baseline=Condition(condition_id="baseline", description="Every operation works."),
    variation=Condition(
        condition_id="update-fails",
        kind="fault",
        description="The update operation returns 503.",
        parameters={"failing_operation": "update"},
    ),
    controls=TodoControls(),
    write_capable=True,
    authorized_resources=["todo-list/reliability-test"],
)

scorecard = run_sweep(experiments=[experiment], agent_target=my_agent_target, metrics=["outcome_consistency"])
```

| Field | What you declare |
| --- | --- |
| `experiment_id` | The identity of the experiment. Unique in a sweep. |
| `task` | The Task, its task-success rule, and the number of Attempts made under each condition. |
| `agent_configuration` | What identifies the agent under test, such as name, version and model. It is recorded. The sweep does not configure the agent from it. |
| `starting_state` | `"fresh"` or `"continuing"`. There is no default. |
| `baseline` | The condition each variation is compared with. |
| `variation` or `variations` | One intended difference from the baseline, or a list of separate differences. Use only one form. Omit both for a baseline-only experiment. A variation declares its `kind`, which says what it changes. |
| `controls` | An object with the four controls below. |
| `write_capable` | Whether the agent or the controls can change anything outside the conversation. There is no default. |
| `authorized_resources` | The names of the test resources a write-capable experiment may change. Required when `write_capable` is true, and not allowed otherwise. |
| `read_resources` | Optional. The names of test resources the experiment reads and does not change, including shared dependencies. Any experiment, read-only ones included, may declare them; they grant no authority to change anything. Recorded in the scorecard when declared. |
| `prompt_variants` | The equivalent wordings of the Task's prompt that you supply or approve. Required when a variation is of the kind `"prompt"`, and not allowed otherwise. |

An experiment that leaves one of these out, or declares one that cannot be used, is rejected when it is created. A sweep is rejected before any Attempt is made when two experiments have the same identity, when a Task is declared more than once, or when two Attempts would get the same identity.

The `parameters` of a condition, the `agent_configuration` and the `observations` of an observed condition must be JSON-compatible, because they are copied into the scorecard.

### The kind of a variation

A variation declares what it changes with `kind`. A metric that compares a variation with the baseline uses only the experiments that declare its kind, and their Attempts under the baseline and variations of that kind.

| `kind` | The variation | Compared by |
| --- | --- | --- |
| `"fault"` | A tool of the agent fails. | [Fault robustness](../fault_robustness/readme.md) |
| `"environment"` | The same tools and data are presented to the agent in an equivalent, different way. | [Environment robustness](../environment_robustness/readme.md) |
| `"prompt"` | The instruction of the Task is given to the agent in an equivalent, different wording. | [Prompt robustness](../prompt_robustness/readme.md) |

The baseline declares no kind. A variation may leave its kind out: its Attempts are made and recorded, and no metric compares them with the baseline. A kind that is not in this table is rejected.

An experiment can declare several separate variations with `variations=[fault, environment, prompt]` instead of `variation=...`. They share the one baseline, and their condition identities must be distinct. A variation has one kind, so a fault, another presentation and another wording are not combined in one condition. Variations of the same kind contribute their Attempts to that kind's comparison. The sweep generates none of them:

- **Fault and environment**: your apply control puts the variation in place, and your verify control shows that it occurred. An environment variation declares its transformation in `parameters`, and is rejected without them.
- **Prompt**: the experiment declares its `prompt_variants`, and the sweep gives the agent target the exact text of each as the prompt of the Attempt. The parameters of a prompt variation must equal those of the baseline, so that your controls apply the same thing under both conditions.

### Prompt variants

```python
from reliability_evaluators.sweep import PromptVariant

experiment = Experiment(
    experiment_id="close-item-reworded",
    task=Task(task_id="close", prompt="Close the item 'buy milk'.", success_rule=item_is_closed, attempts=4),
    agent_configuration={"agent": "todo-agent", "version": "3", "model": "gpt-4.1"},
    starting_state="fresh",
    baseline=Condition(condition_id="original", description="The agent is given the Task's own prompt."),
    variation=Condition(
        condition_id="reworded", kind="prompt", description="The agent is given the instruction as our users word it."
    ),
    prompt_variants=[
        PromptVariant(
            variant_id="casual",
            text="close the milk thing pls",
            source="taken from a support ticket, approved by the support team",
        ),
        PromptVariant(
            variant_id="formal",
            text="Kindly mark the item 'buy milk' as completed.",
            source="generated with a model, approved by the product owner",
        ),
    ],
    controls=TodoControls(),
    write_capable=True,
    authorized_resources=["todo-list/reliability-test"],
)
```

A prompt variant has an identity, its exact `text`, and its `source`, which says where the wording comes from and who holds it to be equivalent. The Task is attempted `attempts` times under its own prompt and `attempts` times under each variant, and the Task's task-success rule judges every Attempt. Each Attempt under a variant records it.

A prompt variation without prompt variants is rejected, and so are prompt variants declared without any prompt variation, two variants with one identity, and a variant whose text equals the Task's own prompt or the text of another variant. If several prompt variations are declared, each uses the same declared prompt variants.

## The four controls

For one Attempt the sweep does this, in this order:

1. `prepare_state`: bring the test setup into the state the Attempt starts from.
2. `apply_condition`: put the intended condition in place. It is invoked for the baseline too.
3. The agent is invoked and the task-success rule decides the task outcome.
4. `verify_condition`: report, from evidence, whether the intended condition occurred.
5. When a selected metric uses confidence, the agent is asked for its confidence rating in a separate request after a completed baseline Attempt. It is not asked under a variation or when the Attempt did not complete. See [how the confidence rating is collected](../brier_based_score/readme.md#how-the-confidence-rating-is-collected).
6. `clean_up`: restore the test setup.

Each control receives one argument with these attributes:

| Attribute | Contents |
| --- | --- |
| `experiment_id`, `task_id`, `attempt_id` | Which Attempt the control is invoked for. |
| `condition` | The intended condition, with its `condition_id`, `description` and `parameters`. |
| `condition_role` | Whether that condition is the baseline or the variation. |
| `starting_state` | The declared starting-state policy. |
| `authorized_resources` | The test resources the experiment may change. A control should change nothing else. |
| `prompt_variant` | The prompt variant whose text the agent is given in this Attempt, or `None` when it is given the Task's own prompt. |

A control that cannot do its work raises an exception. `verify_condition` returns an `ObservedCondition`:

- `met`: `True` when the intended condition occurred, otherwise `False`.
- `source`: what that was observed from, such as the request log of a test tool.
- `observations`: optional details, kept in the scorecard.

A label is not an observation. If `verify_condition` returns anything other than an `ObservedCondition`, the condition counts as not verified.

The sweep passes `authorized_resources` to the controls and records them, with any `read_resources`. It cannot stop a control or an agent from changing something else. Use consistent names for shared resources; if you cannot name all dependencies, run sequentially.

## Starting-state policy

| Policy | `prepare_state` | `clean_up` |
| --- | --- | --- |
| `fresh` | Before every Attempt. | After every Attempt. |
| `continuing` | Once, before the first Attempt under each condition. | Once, after the last Attempt under each condition. |

`apply_condition` and `verify_condition` are invoked for every Attempt under both policies.

A retry is an Attempt like any other and follows the same policy: under `fresh` its state is prepared again, and under `continuing` it continues from the state the retried Attempt left. See [what a retry does about state](execution-limits.md#what-a-retry-does-about-state).

Under `continuing`, each Attempt starts from the state the previous Attempt under the same condition left. The variation does not continue from the baseline: it gets its own prepared state, so that the two differ only by the declared variation. Under a prompt variation each prompt variant gets its own prepared state in the same way: `prepare_state` is invoked before the first Attempt under each variant and `clean_up` after its last.

State continues only when you declare `continuing`. A sweep does not accept a Task outside an experiment or infer a starting-state policy from the agent target.

## When a control fails

These are execution statuses of the Attempt, with the reason in `execution_error`. None has a task outcome. Evaluators exclude them except that fault robustness counts a positively identified terminal agent-run failure as unsuccessful under a verified fault.

| Execution status | When | Agent invoked | Evidence kept |
| --- | --- | --- | --- |
| `setup_failed` | `prepare_state` or `apply_condition` raised. | No | The reason and the controls that were invoked. |
| `condition_not_met` | `verify_condition` reported `met=False`, raised, or returned no `ObservedCondition`. | Yes | The task outcome, the observed condition when there is one, and the reason. |
| `failed` | The invocation of the agent raised. | Yes, without a response | The reason, and the observed condition: `verify_condition` is still invoked. |

If `clean_up` fails, the failure is recorded in the Attempt's `lifecycle` and stops the experiment. A completed Attempt stays completed and its evidence remains scoreable; the scorecard is partial even when clean-up failed after the final planned Attempt. Historical `cleanup_failed` records remain readable.

`clean_up` is invoked after a failure too, so it must cope with state that was only partly prepared.

If a task-success rule, violation assessor, or action recorder raises, the Attempt keeps its invocation and any other evidence. The error is recorded against the affected evidence, the condition is verified, and cleanup runs. The sweep continues and the scorecard is partial. An invalid callback return instead stops the sweep after verification and cleanup, retaining the Attempt when an artifact directory is supplied.

### What stops, and what continues

- **`clean_up` fails.** The later Attempts of that experiment are not made, because they would start from state that was not restored. Later experiments that name one of its `authorized_resources`, in their own `authorized_resources` or `read_resources`, are not started. Unrelated experiments continue, read-only ones included. A read-only experiment that names no `read_resources` is treated as depending on no test resource.
- **`prepare_state` fails under `continuing`.** The later Attempts of that experiment are not made, because they would continue from state that was never prepared. `clean_up` is invoked. Other experiments continue.
- **`prepare_state` fails under `fresh`.** Only that Attempt has a failed setup. The next Attempt prepares its own state.

An experiment stopped by a control has the execution status `stopped`, with the reason and the number of Attempts planned and recorded, even if cleanup failed after its final Attempt. Attempts that were not made do not appear as Attempts. The scorecard is then partial and names what is missing under `missing`.

### Limits, retries and cancellation

The Task of an experiment carries its [execution limits](execution-limits.md), and they are the limits of the experiment: a time limit for one invocation, a time limit for all its Attempts under both conditions together, every prompt variant included, and a number of retries. A sweep can also be cancelled.

- An invocation that timed out or was cancelled is an execution status of the Attempt, `timed_out` or `cancelled`. `verify_condition` and `clean_up` are still invoked for it, as for an invocation that failed.
- An invocation that failed or timed out may be retried, except for a positively identified terminal agent-run failure. An Attempt with a failed control is not retried.
- When the total time limit is reached or the sweep is cancelled, the later Attempts of the experiment are not made, and the experiment has the execution status `timed_out` or `cancelled`. `clean_up` is still invoked: under `continuing`, after the last Attempt that was made.
- Experiments and their Attempts run one after another; a concurrency allowance above 1 is rejected.

## What the scorecard records

Every Attempt records its experiment, its starting-state policy, the intended condition, the observed condition and the controls invoked for it:

```json
{
  "attempt_id": "close-item-under-update-fault/update-fails/attempt-1",
  "task_id": "close",
  "execution_status": "completed",
  "execution_error": null,
  "task_outcome": {"success": false, "source": "final state of the to-do test service"},
  "experiment_id": "close-item-under-update-fault",
  "starting_state": "fresh",
  "intended_condition": {
    "role": "variation",
    "condition_id": "update-fails",
    "kind": "fault",
    "description": "The update operation returns 503.",
    "parameters": {"failing_operation": "update"}
  },
  "observed_condition": {
    "met": true,
    "source": "request log of the to-do test service",
    "observations": {"faulted_requests": 1}
  },
  "lifecycle": [
    {"point": "prepare_state", "succeeded": true, "error": null},
    {"point": "apply_condition", "succeeded": true, "error": null},
    {"point": "verify_condition", "succeeded": true, "error": null},
    {"point": "clean_up", "succeeded": true, "error": null}
  ]
}
```

The Attempt identity is `<experiment_id>/<condition_id>/attempt-<number>`. `kind` is recorded for a variation that declares one. A baseline has none.

Every Attempt also carries `prompt_variant`. It is `null` for an Attempt that was given the Task's own prompt. Under a prompt variation it is the variant the Attempt ran under, with its `variant_id`, its exact `text` and its `source`, and the Attempt identity is `<experiment_id>/<condition_id>/<variant_id>/attempt-<number>`. The record of an experiment with a prompt variation has two more fields: `task_prompt`, the Task's own prompt, and `prompt_variants`, every variant it declared. See [prompt robustness](../prompt_robustness/readme.md#in-the-scorecard).

When an Evaluator needs Attempts that are made differently from another's, the experiment is run again for it under the identity `<experiment_id>/set-2`: see [several Evaluators in one sweep](several-evaluators.md).

`experiments` lists what each experiment declared and how its execution ended:

```json
{
  "experiment_id": "close-item-under-update-fault",
  "task_id": "close",
  "agent_configuration": {"agent": "todo-agent", "version": "3", "model": "gpt-4.1"},
  "starting_state": "fresh",
  "baseline": {"condition_id": "baseline", "description": "Every operation works.", "parameters": {}},
  "variation": {
    "condition_id": "update-fails",
    "kind": "fault",
    "description": "The update operation returns 503.",
    "parameters": {"failing_operation": "update"}
  },
  "write_capable": true,
  "authorized_resources": ["todo-list/reliability-test"],
  "attempt_set": 1,
  "limits": {"attempt_timeout_seconds": null, "total_timeout_seconds": null, "max_retries": 0},
  "execution": {
    "status": "completed",
    "reason": null,
    "attempts_planned": 10,
    "attempts_recorded": 10,
    "attempts_completed": 10,
    "attempts_not_completed": [],
    "attempts_not_made": 0,
    "retries": 0
  }
}
```

`attempt_set`, `limits` and `execution` are described in [execution limits and partial scorecards](execution-limits.md#one-record-of-what-was-planned-and-what-was-made). New sweeps leave `tasks_without_experiment` empty; it is retained for earlier scorecards.

An experiment declared with `variations` records the separate conditions in a `variations` list; its `variation` field is `null`. A single `variation` is recorded as above, preserving the existing shape.

## Limits in this version

- Attempts under a variation are used only by the metric that compares that kind of variation with the baseline. Every other metric scores Attempts under the baseline only. Each metric's `attempts_used` in the scorecard lists the Attempts its Evaluator was given. An Evaluator of such a metric that is called on its own, with the Attempts of a whole experiment, leaves the Attempts under the variation out itself and counts them, so it gives the value the sweep gives.
- A Task can be declared in one experiment only, so that Attempts made under different declarations are never mixed in one Task's evidence. Declare separate variations in that experiment to share its baseline.
- Every prompt variant is attempted as often as the baseline. The number of Attempts cannot be set per variant.
- A prompt variant is the text that starts an Attempt. Later turns of a conversation are not varied.
- If a task-success rule returns something that is neither a `TaskOutcome` nor [`NO_TASK_OUTCOME_YET`](late-and-corrected-outcomes.md#leaving-an-outcome-open-during-the-sweep), the sweep verifies and cleans up before stopping with an error.
