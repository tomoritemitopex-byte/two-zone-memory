"""Rung 10: state is ions parked in memory zones, and coherence time is a
deadline, not a suggestion."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MemoryError_(ValueError):
    pass


class IonState(str, Enum):
    FRESH = "FRESH"
    STALE = "STALE"


@dataclass(frozen=True)
class RegistryParams:
    memory_zone: str = "memory"
    memory_capacity: int = 8
    coherence_budget_s: float = 60.0

    def __post_init__(self) -> None:
        if self.memory_capacity < 1:
            raise MemoryError_("capacity must be at least 1")
        if self.coherence_budget_s <= 0:
            raise MemoryError_("coherence budget must be positive")


@dataclass
class _Residency:
    zone: str
    since: float
    state: IonState = IonState.FRESH


@dataclass
class IonRegistry:
    params: RegistryParams = field(default_factory=RegistryParams)
    _ions: dict[str, _Residency] = field(default_factory=dict)

    def park(self, ion_id: str, now: float, zone: str | None = None) -> None:
        zone = zone or self.params.memory_zone
        if ion_id in self._ions:
            raise MemoryError_(f"ion {ion_id} already parked; move it, do not re-park it")
        self._admit(ion_id, zone, now)

    def move(self, ion_id: str, now: float, zone: str | None = None) -> None:
        if ion_id not in self._ions:
            raise MemoryError_(f"unknown ion {ion_id}: the registry does not invent ions")
        zone = zone or self.params.memory_zone
        current = self._ions[ion_id]
        if current.zone == zone:
            raise MemoryError_(f"ion {ion_id} is already in {zone}")
        del self._ions[ion_id]
        self._admit(ion_id, zone, now)

    def _admit(self, ion_id: str, zone: str, now: float) -> None:
        if zone == self.params.memory_zone:
            occupied = sum(1 for r in self._ions.values() if r.zone == self.params.memory_zone)
            if occupied >= self.params.memory_capacity:
                raise MemoryError_(
                    f"memory zone full ({occupied}/{self.params.memory_capacity}): "
                    "there is no swap space on an ion trap"
                )
        self._ions[ion_id] = _Residency(zone=zone, since=now, state=IonState.FRESH)

    def usability(self, ion_id: str, now: float) -> IonState:
        if ion_id not in self._ions:
            raise MemoryError_(f"unknown ion {ion_id}")
        residency = self._ions[ion_id]
        if residency.zone != self.params.memory_zone:
            return IonState.FRESH
        if now - residency.since > self.params.coherence_budget_s:
            residency.state = IonState.STALE
        return residency.state

    def refresh(self, ion_id: str, now: float) -> None:
        """A fresh readout earns the ion back: the clock restarts."""
        if ion_id not in self._ions:
            raise MemoryError_(f"unknown ion {ion_id}")
        residency = self._ions[ion_id]
        if residency.zone != self.params.memory_zone:
            raise MemoryError_("only memory-resident ions need refresh")
        residency.since = now
        residency.state = IonState.FRESH

    def residency_of(self, ion_id: str) -> tuple[str, float]:
        if ion_id not in self._ions:
            raise MemoryError_(f"unknown ion {ion_id}")
        r = self._ions[ion_id]
        return r.zone, r.since

    def memory_load(self) -> int:
        return sum(1 for r in self._ions.values() if r.zone == self.params.memory_zone)


def check_ops(registry: IonRegistry, ion_ids: list[str], now: float) -> list[str]:
    """Refusals for a batch of ops at `now`: stale or unknown ions."""
    refusals = []
    for ion_id in ion_ids:
        try:
            state = registry.usability(ion_id, now)
        except MemoryError_ as e:
            refusals.append(str(e))
            continue
        if state is IonState.STALE:
            refusals.append(
                f"ion {ion_id}: STALE_STATE — coherence budget exceeded, "
                "re-read required before use"
            )
    return refusals
