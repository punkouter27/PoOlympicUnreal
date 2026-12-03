"""Slice 4 tests: ELO (K=32, base 1000), MeetSeries (10-8-6-5-4-3-2-1), BYE, Watchdog, Top-5 Records."""

from __future__ import annotations

from tools.olympicsim.rules import (
    BYE,
    ELO_INITIAL,
    PLAYABLE_EVENTS,
    POINTS_TABLE,
    ROSTER_IDS,
    AgentElo,
    LaneResult,
    MeetSeries,
    WorldRecords,
    get_event_spec,
    lane_label,
    rank_heat,
)


def test_playable_11_events_complete_and_earth_compliant():
    nums = [e.number for e in PLAYABLE_EVENTS]
    assert nums == [1, 5, 8, 9, 10, 11, 12, 13, 14, 19, 27]
    for ev in PLAYABLE_EVENTS:
        assert ev.slope_deg <= 8.0, f"Event {ev.number} slope {ev.slope_deg} exceeds R37 real-Earth 8 deg limit"
        assert ev.gust_mps <= 0.8, f"Event {ev.number} gust {ev.gust_mps} exceeds R37 push 0.8 m/s limit"
        assert ev.watchdog_s > ev.max_duration_s


def test_points_schedule_and_tie_breaker_and_bye():
    spec = get_event_spec(1)  # Iron Pedestal: higher_better
    raw = [
        LaneResult(0, "unitree_r1_a5", True, False, False, 18.0, survival_s=18.0),
        LaneResult(1, "matt", True, False, False, 18.0, survival_s=18.0),  # exact tie -> lower lane wins
        LaneResult(2, "zombie", True, False, False, 14.0, survival_s=14.0),
        LaneResult(3, "grandma", True, False, False, 12.0, survival_s=12.0),
        LaneResult(4, "kim", True, False, False, 10.0, survival_s=10.0),
        LaneResult(5, "unitree_r1_a5", False, True, True, 2.0, survival_s=2.0),  # DQ
        LaneResult(6, BYE, False, False, False, 0.0),
        LaneResult(7, "matt", True, False, False, 8.0, survival_s=8.0),
    ]
    out = rank_heat(spec, raw)
    assert out.results[0].lane == 0 and out.results[0].points == POINTS_TABLE[0]
    assert out.results[1].lane == 1 and out.results[1].points == POINTS_TABLE[1]
    assert out.results[0].label == "R1"
    assert out.results[1].label == "M2"
    bye_res = next(r for r in out.results if r.lane == 6)
    assert bye_res.label == BYE and bye_res.points == 0 and bye_res.place == 8


def test_elo_invariants_best_lane_no_self_play_and_skip_zero():
    elo = AgentElo()
    for cid in ROSTER_IDS:
        assert elo.rating_of(cid) == ELO_INITIAL

    # Same athlete in all 8 lanes -> zero ELO change (never plays its own copies)
    spec = get_event_spec(19)
    solo_raw = [LaneResult(i, "unitree_r1_a5", True, False, False, 2.0 - i * 0.1) for i in range(8)]
    solo_out = rank_heat(spec, solo_raw)
    deltas = elo.record_event(solo_out)
    assert deltas == {"unitree_r1_a5": 0.0}
    assert elo.rating_of("unitree_r1_a5") == ELO_INITIAL

    # Mixed cast with repeated athletes: R1 wins lane 0 (place 1) and loses lane 5 (place 6) -> best place 1 counts
    mixed_raw = [
        LaneResult(0, "unitree_r1_a5", True, False, False, 3.5),
        LaneResult(1, "kim", True, False, False, 3.1),
        LaneResult(2, "grandma", True, False, False, 2.9),
        LaneResult(3, "matt", True, False, False, 2.6),
        LaneResult(4, "zombie", True, False, False, 2.2),
        LaneResult(5, "unitree_r1_a5", True, False, False, 1.5),
        LaneResult(6, "kim", True, False, False, 1.4),
        LaneResult(7, BYE, False, False, False, 0.0),
    ]
    mixed_out = rank_heat(spec, mixed_raw)
    deltas = elo.record_event(mixed_out)
    assert deltas["unitree_r1_a5"] > 0.0
    assert deltas["zombie"] < 0.0
    assert abs(sum(deltas.values())) < 0.05  # zero-sum pairwise ELO

    # Watchdog-skipped heat -> zero ELO change & zero points
    before = elo.snapshot()
    skipped = rank_heat(spec, mixed_raw, watchdog_skipped=True)
    assert all(r.points == 0 for r in skipped.results)
    assert elo.record_event(skipped) == {}
    assert elo.snapshot() == before

    # Reset restores 1000
    elo.reset()
    assert all(v == ELO_INITIAL for v in elo.snapshot().values())


def test_meet_series_and_top5_world_records():
    entrants = ["unitree_r1_a5", "matt", "zombie", "grandma", "kim", "unitree_r1_a5", "kim", BYE]
    elo = AgentElo()
    records = WorldRecords()
    series = MeetSeries([get_event_spec(1), get_event_spec(14)], entrants, elo=elo, records=records)

    assert series.active and series.current_event is not None
    # Event 1: lane 0 wins
    raw1 = [LaneResult(i, entrants[i], entrants[i] != BYE, False, False, 20.0 - i) for i in range(8)]
    series.submit_outcome(rank_heat(get_event_spec(1), raw1))
    assert series.active and series.current_event.number == 14

    # Event 14 (lower_better): lane 0 wins fastest
    raw2 = [LaneResult(i, entrants[i], entrants[i] != BYE, False, False, 10.0 + i) for i in range(8)]
    series.submit_outcome(rank_heat(get_event_spec(14), raw2))

    assert not series.active
    assert series.champion == "unitree_r1_a5"
    standings = series.standings()
    assert standings[0]["points"] == 20
    assert len(records.top5(1)) == 5
    assert records.top5(1)[0]["metric"] == 20.0
    assert lane_label("grandma", 3) == "G4"
