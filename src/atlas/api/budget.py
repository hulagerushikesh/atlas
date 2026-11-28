"""
Daily spend cap.

Design rationale:
    The API is the only surface that turns on a meter without a human in the
    loop (the CLI scripts are run by hand). A hard daily cap means a runaway
    client, a bug in a retry loop, or a public endpoint being discovered can
    cost at most one day's budget — the same guard sextant carries as
    SEXTANT_DAILY_BUDGET_USD.

    Spend is the pipeline's own cost estimate (atlas.cost), accumulated
    per UTC day. Where that total lives is the backend's business
    (atlas.api.spendstore): Redis when there is one, Firestore on Cloud Run
    where instances come and go, in-process otherwise.

    Budget 0 (the default) disables the check so tests and local dev are not
    affected. The check happens BEFORE the metered call and the charge AFTER,
    so a single request can overshoot by at most its own cost.
"""

from __future__ import annotations

import datetime as dt

import structlog

from atlas.api.spendstore import MemorySpendBackend, SpendBackend

logger = structlog.get_logger(__name__)


class BudgetExceeded(Exception):
    """Raised by SpendMeter.check() when today's spend has reached the cap."""

    def __init__(self, spent_usd: float, budget_usd: float, scope: str = "") -> None:
        self.spent_usd = spent_usd
        self.budget_usd = budget_usd
        self.scope = scope
        super().__init__(
            f"daily budget exhausted: ${spent_usd:.4f} of ${budget_usd:.2f} spent today (UTC)"
        )


def _today() -> str:
    return dt.datetime.now(dt.UTC).date().isoformat()


def seconds_until_utc_midnight() -> int:
    now = dt.datetime.now(dt.UTC)
    tomorrow = (now + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((tomorrow - now).total_seconds()))


class SpendMeter:
    """Per-UTC-day USD accumulator with an optional hard cap.

    A `scope` meter keeps its own total under a prefixed day key and passes
    every charge and check on to `parent`, so a sub-cap can never lift the cap.
    """

    def __init__(self, budget_usd: float = 0.0, backend: SpendBackend | None = None,
                 *, scope: str = "", parent: SpendMeter | None = None,
                 headroom_usd: float = 0.0) -> None:
        self._budget = max(0.0, budget_usd)
        # Spend is only known after the work is done, so a check that waits
        # for the cap to be reached lets the last job run past it. Headroom
        # refuses once less than one job's worth is left instead.
        self._headroom = max(0.0, headroom_usd)
        self._backend: SpendBackend = backend or MemorySpendBackend()
        self._scope = scope
        self._parent = parent
        # Mirror of what this process has charged today. The backend is the
        # truth; the mirror is what the cap falls back on when the backend is
        # unreachable, so an outage in the counter cannot uncap the spend.
        self._day = _today()
        self._local = 0.0

    def adopt_mirror(self, other: SpendMeter) -> None:
        """Carry *other*'s count of today's local charges into this meter."""
        self._day, self._local = other._day, other._local

    @property
    def scope(self) -> str:
        return self._scope

    @property
    def parent(self) -> SpendMeter | None:
        return self._parent

    @property
    def budget_usd(self) -> float:
        return self._budget

    @property
    def headroom_usd(self) -> float:
        return self._headroom

    def stops_at(self, spent_usd: float) -> bool:
        """Whether a meter that has spent *spent_usd* today refuses new work."""
        return self.enabled and (spent_usd >= self._budget
                                 or spent_usd + self._headroom > self._budget)

    @property
    def backend(self) -> SpendBackend:
        return self._backend

    @property
    def enabled(self) -> bool:
        return self._budget > 0

    def _key(self) -> str:
        return f"{self._scope}-{self._day}" if self._scope else self._day

    def _roll_day(self) -> None:
        today = _today()
        if today != self._day:
            self._day = today
            self._local = 0.0

    async def today_usd(self) -> float:
        self._roll_day()
        try:
            return await self._backend.total(self._key())
        except Exception as exc:
            logger.warning("spend_meter_read_failed", error=str(exc))
            return self._local

    async def add(self, usd: float) -> float:
        """Record spend; returns the new daily total."""
        if usd <= 0:
            return await self.today_usd()
        if self._parent is not None:
            await self._parent.add(usd)
        self._roll_day()
        self._local += usd
        try:
            return await self._backend.add(self._key(), usd)
        except Exception as exc:
            logger.warning("spend_meter_write_failed", error=str(exc))
            return self._local

    async def check(self) -> None:
        """Raise BudgetExceeded if today's spend has reached the cap."""
        if self._parent is not None:
            await self._parent.check()
        if not self.enabled:
            return
        spent = await self.today_usd()
        if self.stops_at(spent):
            logger.warning("daily_budget_exhausted", spent_usd=spent, budget_usd=self._budget,
                           scope=self._scope or "all")
            raise BudgetExceeded(spent, self._budget, self._scope)
