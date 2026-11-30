from datetime import UTC, datetime, timedelta

from app.models.ticket import PlanTier, Priority
from app.sla import BASE_SLA, TIER_MULTIPLIER, compute_sla_due_at, recompute_sla_due_at


def test_base_completeness() -> None:
    assert set(BASE_SLA) == set(Priority)


def test_multiplier_completeness() -> None:
    assert set(TIER_MULTIPLIER) == set(PlanTier)


def test_compute_sla_due_at() -> None:
    created_at = datetime(2026, 1, 1, tzinfo=UTC)
    priority = Priority.URGENT
    plan_tier = PlanTier.ENTERPRISE

    assert compute_sla_due_at(
        created_at, priority, plan_tier
    ) == created_at + timedelta(hours=1)


# TODO: Re-factor these tests to try out @pytest.mark.parametrize ?
def test_de_escalation_restarts_from_created_at() -> None:
    t0 = datetime(2026, 11, 1, tzinfo=UTC)
    now = t0 + timedelta(hours=1)
    prev_priority = Priority.URGENT
    new_priority = Priority.NORMAL
    plan_tier = PlanTier.FREE
    current_due_at = t0 + timedelta(hours=4)

    assert recompute_sla_due_at(
        current_due_at=current_due_at,
        prev_priority=prev_priority,
        new_priority=new_priority,
        plan_tier=plan_tier,
        created_at=t0,
        now=now,
    ) == t0 + timedelta(hours=24)


def test_escalation_uses_now_when_earlier() -> None:
    t0 = datetime(2026, 11, 1, tzinfo=UTC)
    now = t0 + timedelta(hours=1)
    prev_priority = Priority.LOW
    new_priority = Priority.URGENT
    plan_tier = PlanTier.FREE
    current_due_at = t0 + timedelta(hours=48)

    assert recompute_sla_due_at(
        current_due_at=current_due_at,
        prev_priority=prev_priority,
        new_priority=new_priority,
        plan_tier=plan_tier,
        created_at=t0,
        now=now,
    ) == now + timedelta(hours=4)


def test_escalation_never_extends_deadline() -> None:
    t0 = datetime(2026, 11, 1, tzinfo=UTC)
    now = t0 + timedelta(hours=46)
    prev_priority = Priority.LOW
    new_priority = Priority.URGENT
    plan_tier = PlanTier.FREE
    current_due_at = t0 + timedelta(hours=48)

    assert recompute_sla_due_at(
        current_due_at=current_due_at,
        prev_priority=prev_priority,
        new_priority=new_priority,
        plan_tier=plan_tier,
        created_at=t0,
        now=now,
    ) == t0 + timedelta(hours=48)
