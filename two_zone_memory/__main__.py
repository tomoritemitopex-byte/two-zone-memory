"""Park ions, use one fresh, let one go stale, watch the re-read earn it back."""
from __future__ import annotations

from two_zone_memory import IonRegistry, RegistryParams, check_ops


def main() -> None:
    registry = IonRegistry(RegistryParams(coherence_budget_s=60.0))
    for i in range(3):
        registry.park(f"ion-{i}", now=0.0)
    print(f"t=0: parked 3 ions, memory load {registry.memory_load()}/8")

    print(f"t=10 check ion-0: {check_ops(registry, ['ion-0'], 10.0) or 'OK'}")

    print(f"t=70 check ion-1: {check_ops(registry, ['ion-1'], 70.0)}")

    registry.refresh("ion-1", now=70.0)
    print(f"t=71 after re-read of ion-1: {check_ops(registry, ['ion-1'], 71.0) or 'OK'}  <- earned back")

    registry.move("ion-2", now=72.0, zone="logic")
    print(f"t=80 ion-2 moved to logic, check: {check_ops(registry, ['ion-2'], 80.0) or 'OK'}  <- non-memory zone, no staleness")

    for i in range(3, 8):
        registry.park(f"ion-{i}", now=80.0)
    try:
        registry.park("ion-8", now=80.0)
    except Exception as e:
        print(f"9th ion: REFUSED ({e})")


if __name__ == "__main__":
    main()
