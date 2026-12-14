# two-zone-memory

Rung 10 of the QCCD-native chain.

On this chain, state is not a Merkle tree on a disk. State is ions, parked
in memory zones, holding their superposition between blocks. That makes the
old blockchain assumption — "state persists until someone changes it" — a
physics claim, and physics gets a vote: **coherence time**. An ion left in
memory too long loses the state it was holding. A chain that pretends
otherwise is running on hope.

## The rule

1. **Every ion has a residency clock.** `IonRegistry` records where each
   ion sits and since when. Clocks are minted by placement events, not by
   anyone's word.
2. **Coherence time is a deadline.** An ion whose residency exceeds its
   declared coherence budget is `STALE_STATE`. Any op that uses it is
   refused until someone re-reads it (a rung-1 certificate) or formally
   re-initializes it. There is no "probably still fine."
3. **Shuttling resets the clock — conservatively.** Moving an ion between
   zones starts a fresh residency window. Real shuttling costs some
   coherence; we budget as if it costs all of it. Optimism is not a
   feature here.
4. **Memory zones have capacity.** The registry refuses to park an ion in
   a full zone. Capacity is a declared constant of the machine, same
   honesty class as rung 4's calibration numbers.
5. **Unknown ions do not exist.** An op referencing an ion the registry
   has never seen is refused, not "auto-registered."

## What it is not

- Not a virtual machine. There is no swap space. If the memory is full,
  the chain is full, and that is a fact the operators see.
- Not garbage collection. A stale ion is not deleted; it is marked
  suspect and must earn its way back with a fresh readout.

## Five Machines scoreboard

| # | Machine | Status |
|---|---------|--------|
| 1 | Polyglot Router | N/A — stdlib Python only |
| 2 | Elm | N/A — no UI surface in this rung |
| 3 | Bend/Dafny/property tests | ✅ property tests: staleness deadline, refresh rules, capacity, unknown ions |
| 4 | TLA+ | N/A — registry is a keyed map with a monotonic clock; invariants covered by tests |
| 5 | Playwright + SOL gate | N/A — no browser surface |

## Demo

```
python -m two_zone_memory
```

Parks ions, uses one fresh, lets one go stale, and shows the re-read
earning it back.

## Status

**Pre-hardware.** Coherence budgets are declared constants (conservative
rounding of textbook trapped-ion figures), not measurements.
