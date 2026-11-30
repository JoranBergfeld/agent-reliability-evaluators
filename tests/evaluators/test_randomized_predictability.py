"""Seeded random evidence checked against the independent full-matrix reference.

Both scoring paths run locally through this directory's conftest.py; no agent is invoked.
Each seed is a separate pytest case so failures can be reproduced without new dependencies.
"""

from dataclasses import replace
from random import Random

import pytest

from reliability_evaluators.evaluators import brier_based_score, calibration
from reliability_evaluators.evidence import (
    Attempt,
    ConfidenceRating,
    ConfidenceUnavailable,
    ExecutionStatus,
    TaskOutcome,
    group_by_task,
)
from tests.full_matrix.reference import Fact, expected_results, read_rating

EVALUATORS = [calibration, brier_based_score]
SOURCE = "seeded random evidence"


def random_facts(seed, kind):
    random = Random(seed)
    facts = []
    for number in range(0 if seed == 0 else random.randint(1, 24)):
        boundary = random.randrange(0, 101, 10)
        rating = random.choice([
            str(boundary),
            f"{random.randrange(100)}.{random.randrange(10**18):018d}",
            f"{boundary - 1}.{'9' * 18}" if boundary else "0",
            f"{boundary}.{'0' * 17}1" if boundary < 100 else "100",
        ])
        state = "complete"
        if kind != "complete":
            states = ["no rating", "unreadable", "no outcome", "failed"]
            state = random.choice(states + (["complete"] if kind == "mixed" else []))
        returned = state != "failed"
        facts.append(Fact(
            attempt_id=f"attempt-{number}",
            task=f"task-{random.randrange(4)}",
            variation=None,
            returned=returned,
            condition_observed=True,
            success=bool(random.getrandbits(1)) if returned and state != "no outcome" else None,
            actions=None,
            tool_calls=None,
            elapsed=None,
            violation_weight=None,
            confidence_answer=None if state == "no rating" else "Quite sure." if state == "unreadable" else rating,
        ))
    return facts


def attempts_from(facts):
    attempts = []
    for fact in facts:
        confidence = None
        if fact.confidence_answer is not None:
            confidence = (
                ConfidenceUnavailable(reason="no numeric rating", original_response=fact.confidence_answer)
                if fact.confidence_answer == "Quite sure."
                else ConfidenceRating(rating=fact.confidence_answer, original_response=fact.confidence_answer)
            )
        attempts.append(Attempt(
            attempt_id=fact.attempt_id,
            task_id=fact.task,
            execution_status=ExecutionStatus.COMPLETED if fact.returned else ExecutionStatus.FAILED,
            task_outcome=TaskOutcome(success=fact.success, source=SOURCE) if fact.success is not None else None,
            confidence=confidence,
        ))
    return attempts


@pytest.mark.parametrize("evaluator", EVALUATORS, ids=lambda evaluator: evaluator.DEFINITION.metric.metric_id)
@pytest.mark.parametrize("kind", ["complete", "mixed", "unavailable"])
@pytest.mark.parametrize("seed", range(16))
def test_random_evidence_matches_the_independent_reference(evaluator, kind, seed):
    facts = random_facts(seed, kind)
    result = evaluator.evaluate(group_by_task(attempts_from(facts)))
    expected = expected_results(facts)[evaluator.DEFINITION.metric.metric_id]
    valid_ids = {
        fact.attempt_id for fact in facts
        if fact.returned and fact.success is not None and read_rating(fact.confidence_answer) is not None
    }

    assert result.counts["confidence_outcome_pairs"].total == len(facts)
    assert result.counts["confidence_outcome_pairs"].valid == len(valid_ids)
    assert set(result.attempt_ids) == valid_ids
    if expected is None:
        assert result.state.value == "unavailable"
        assert result.value is None
        assert result.reason == "no valid confidence/outcome pair"
    else:
        assert result.state.value == "available"
        assert 0 <= result.value <= 1
        assert result.value == pytest.approx(float(expected), rel=0, abs=1e-12)


@pytest.mark.parametrize("evaluator", EVALUATORS, ids=lambda evaluator: evaluator.DEFINITION.metric.metric_id)
@pytest.mark.parametrize("seed", range(1, 9))
def test_random_scores_ignore_order_identities_and_whole_dataset_replication(evaluator, seed):
    attempts = attempts_from(random_facts(seed, "complete"))
    original = evaluator.evaluate(group_by_task(attempts))
    shuffled = attempts.copy()
    Random(seed).shuffle(shuffled)
    renamed = [
        replace(attempt, attempt_id=f"renamed-{number}", task_id=f"renamed-{attempt.task_id}")
        for number, attempt in enumerate(attempts)
    ]
    replicated = attempts + [replace(attempt, attempt_id=f"copy-{attempt.attempt_id}") for attempt in attempts]

    for transformed in (shuffled, renamed, replicated):
        result = evaluator.evaluate(group_by_task(transformed))
        assert result.state == original.state
        assert result.value == original.value
        assert result.counts["confidence_outcome_pairs"].valid == len(transformed)
