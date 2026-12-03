"""Pure competition rules, 11-event catalog, ELO (K=32, base 1000), Series & Records (PRD §6)."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

ENTRANT_COUNT = 8
POINTS_TABLE: tuple[int, ...] = (10, 8, 6, 5, 4, 3, 2, 1)
ROSTER_IDS: tuple[str, ...] = ("unitree_r1_a5", "matt", "zombie", "grandma", "kim")
LANE_LETTERS: dict[str, str] = {
    "unitree_r1_a5": "R",
    "matt": "M",
    "zombie": "Z",
    "grandma": "G",
    "kim": "K",
}
BYE = "BYE"
RESULT_PAUSE_SECONDS = 4.5
IDLE_DEMO_SECONDS = 30.0
ELO_INITIAL = 1000.0
ELO_K_BASE = 32.0


@dataclass(frozen=True)
class EventSpec:
    number: int
    slug: str
    name: str
    skill: str
    scoring: str  # "higher_better" or "lower_better"
    metric_unit: str
    distance_m: float
    max_duration_s: float
    watchdog_s: float
    command_xyz: tuple[float, float, float]
    slope_deg: float = 0.0
    gust_mps: float = 0.0
    start_supine: bool = False
    target_turns: float = 0.0
    rules_summary: str = ""


PLAYABLE_EVENTS: tuple[EventSpec, ...] = (
    EventSpec(
        number=1,
        slug="iron_pedestal",
        name="The Iron Pedestal",
        skill="Standing Still",
        scoring="higher_better",
        metric_unit="s",
        distance_m=0.0,
        max_duration_s=20.0,
        watchdog_s=30.0,
        command_xyz=(0.0, 0.0, 0.0),
        gust_mps=0.6,
        rules_summary="8 athletes balance shoulder to shoulder on a narrow iron beam under gusts; last standing wins.",
    ),
    EventSpec(
        number=5,
        slug="gust_gauntlet",
        name="The Gust Gauntlet",
        skill="Push Shock",
        scoring="lower_better",
        metric_unit="s",
        distance_m=0.0,
        max_duration_s=20.0,
        watchdog_s=30.0,
        command_xyz=(0.0, 0.0, 0.0),
        gust_mps=0.8,
        rules_summary="8 athletes share a shaker floor hit by lateral gusts; lowest recovery drift-time wins.",
    ),
    EventSpec(
        number=8,
        slug="30m_all_fours",
        name="30m All Fours",
        skill="Quadruped Crawl",
        scoring="lower_better",
        metric_unit="s",
        distance_m=30.0,
        max_duration_s=30.0,
        watchdog_s=45.0,
        command_xyz=(0.6, 0.0, 0.0),
        rules_summary="30m race on hands and feet; falling does not eliminate, standing upright causes DQ.",
    ),
    EventSpec(
        number=9,
        slug="inverted_sprint",
        name="The Inverted Sprint",
        skill="Backward Walking",
        scoring="lower_better",
        metric_unit="s",
        distance_m=20.0,
        max_duration_s=25.0,
        watchdog_s=35.0,
        command_xyz=(-0.4, 0.0, 0.0),
        rules_summary="20m reverse sprint; lane drifting or backward tumbling causes DQ.",
    ),
    EventSpec(
        number=10,
        slug="crab_shuffle",
        name="Crab Shuffle Relay",
        skill="Lateral Shuffling",
        scoring="lower_better",
        metric_unit="s",
        distance_m=20.0,
        max_duration_s=25.0,
        watchdog_s=35.0,
        command_xyz=(0.0, 0.3, 0.0),
        rules_summary="20m lateral side-step sprint between parallel rails; fastest clean finish wins.",
    ),
    EventSpec(
        number=11,
        slug="slalom_sprint",
        name="Slalom Sprint",
        skill="Velocity Vectoring",
        scoring="lower_better",
        metric_unit="s",
        distance_m=32.0,
        max_duration_s=30.0,
        watchdog_s=45.0,
        command_xyz=(0.7, 0.2, 0.35),
        rules_summary="Mirror slalom weaving through gates; time penalties added for missed gates or clipped flags.",
    ),
    EventSpec(
        number=12,
        slug="360_turntable",
        name="The 360 Turntable",
        skill="In-Place Yaw Pivot",
        scoring="lower_better",
        metric_unit="s",
        distance_m=0.0,
        max_duration_s=20.0,
        watchdog_s=30.0,
        command_xyz=(0.0, 0.0, 0.5),
        target_turns=3.0,
        rules_summary="8 spin spots on a tight ring; complete 3 full turns with minimal drift without entering neighbor spot.",
    ),
    EventSpec(
        number=13,
        slug="steeplechase_jog",
        name="Steeplechase Jog",
        skill="Flight Phase Running",
        scoring="lower_better",
        metric_unit="s",
        distance_m=50.0,
        max_duration_s=30.0,
        watchdog_s=45.0,
        command_xyz=(0.8, 0.0, 0.0),
        rules_summary="50m sprint scored on ground-contact time (finish time minus aerial hang time).",
    ),
    EventSpec(
        number=14,
        slug="alpine_ramp",
        name="The Alpine Ramp",
        skill="Mild Incline",
        scoring="lower_better",
        metric_unit="s",
        distance_m=16.0,
        max_duration_s=25.0,
        watchdog_s=35.0,
        command_xyz=(0.7, 0.0, 0.0),
        slope_deg=8.0,  # Calibrated to UNITE v3 real-Earth world_limits.terrain_slope_max_deg (R37)
        rules_summary="Ascending an 8-degree real-Earth stadium ramp into a finish sensor.",
    ),
    EventSpec(
        number=19,
        slug="terminal_velocity",
        name="Terminal Velocity Sprint",
        skill="High-Speed Limit",
        scoring="higher_better",
        metric_unit="m/s",
        distance_m=50.0,
        max_duration_s=25.0,
        watchdog_s=35.0,
        command_xyz=(0.8, 0.0, 0.0),
        rules_summary="Open sprint squeezing inside past the break line; ranked by peak speed, falls rank last.",
    ),
    EventSpec(
        number=27,
        slug="resurrection_dash",
        name="The Resurrection Dash",
        skill="Get-Up from Ground",
        scoring="lower_better",
        metric_unit="s",
        distance_m=5.0,
        max_duration_s=20.0,
        watchdog_s=30.0,
        command_xyz=(0.6, 0.0, 0.0),
        start_supine=True,
        rules_summary="Start flat on your back; fastest to stand up and sprint 5m wins.",
    ),
)

_BY_NUMBER: dict[int, EventSpec] = {e.number: e for e in PLAYABLE_EVENTS}
_BY_SLUG: dict[str, EventSpec] = {e.slug: e for e in PLAYABLE_EVENTS}


def get_event_spec(key: int | str) -> EventSpec:
    if isinstance(key, int):
        return _BY_NUMBER[key]
    return _BY_SLUG[key]


def lane_label(creature_id: str, lane_index: int) -> str:
    if creature_id == BYE or not creature_id:
        return BYE
    letter = LANE_LETTERS.get(creature_id, creature_id[0].upper())
    return f"{letter}{lane_index + 1}"


@dataclass
class LaneResult:
    lane: int
    creature_id: str
    finished: bool
    disqualified: bool
    fell: bool
    metric: float
    progress_m: float = 0.0
    survival_s: float = 0.0
    place: int = 0
    points: int = 0

    @property
    def label(self) -> str:
        return lane_label(self.creature_id, self.lane)


@dataclass
class HeatOutcome:
    event_number: int
    event_name: str
    results: list[LaneResult]
    completed: bool = True
    watchdog_skipped: bool = False
    elo_deltas: dict[str, float] = field(default_factory=dict)

    def podium(self) -> list[LaneResult]:
        return [r for r in self.results if r.creature_id != BYE and not r.disqualified][:3]


def rank_heat(spec: EventSpec, raw_results: Sequence[LaneResult], *, completed: bool = True, watchdog_skipped: bool = False) -> HeatOutcome:
    """Rank 8 lanes deterministically per PRD §6 (finishers > non-finishers > DQ/BYE, lower lane breaks ties)."""
    active = [LaneResult(**asdict(r)) for r in raw_results]
    if len(active) != ENTRANT_COUNT:
        raise ValueError(f"Expected {ENTRANT_COUNT} lane results, got {len(active)}")

    def _sort_key(r: LaneResult):
        if r.creature_id == BYE:
            return (4, 0.0, r.lane)
        if r.disqualified:
            return (3, -r.survival_s, r.lane)
        if spec.number == 19 and r.fell:
            # Terminal Velocity: a fall ranks behind upright finishers
            return (2, -r.metric, r.lane)
        if not r.finished and spec.scoring == "lower_better":
            return (1, -r.progress_m, -r.survival_s, r.lane)
        val = -r.metric if spec.scoring == "higher_better" else r.metric
        return (0, val, r.lane)

    ordered = sorted(active, key=_sort_key)
    for idx, r in enumerate(ordered):
        r.place = idx + 1
        if not completed or watchdog_skipped or r.creature_id == BYE:
            r.points = 0
        else:
            r.points = POINTS_TABLE[idx] if idx < len(POINTS_TABLE) else 0

    return HeatOutcome(
        event_number=spec.number,
        event_name=spec.name,
        results=ordered,
        completed=completed and not watchdog_skipped,
        watchdog_skipped=watchdog_skipped,
    )


class AgentElo:
    """Persistent pairwise athlete ELO (PRD §6: base 1000, K=32/(N-1), best lane per athlete, no self-play)."""

    def __init__(self, ratings: dict[str, float] | None = None):
        self._ratings: dict[str, float] = {cid: ELO_INITIAL for cid in ROSTER_IDS}
        if ratings:
            for k, v in ratings.items():
                self._ratings[k] = float(v)

    def rating_of(self, creature_id: str) -> float:
        return self._ratings.setdefault(creature_id, ELO_INITIAL)

    def snapshot(self) -> dict[str, float]:
        return {k: round(v, 2) for k, v in self._ratings.items()}

    def reset(self) -> None:
        self._ratings = {cid: ELO_INITIAL for cid in ROSTER_IDS}

    def record_event(self, outcome: HeatOutcome) -> dict[str, float]:
        """Update ELO from a completed HeatOutcome; skipped/abandoned heats record zero change."""
        if not outcome.completed or outcome.watchdog_skipped:
            outcome.elo_deltas = {}
            return {}

        # Best placing among each distinct athlete's lanes
        best_place: dict[str, int] = {}
        for r in outcome.results:
            if r.creature_id == BYE or not r.creature_id:
                continue
            if r.creature_id not in best_place or r.place < best_place[r.creature_id]:
                best_place[r.creature_id] = r.place

        athletes = sorted(best_place.keys())
        n = len(athletes)
        if n < 2:
            outcome.elo_deltas = {a: 0.0 for a in athletes}
            return dict(outcome.elo_deltas)

        k_pair = ELO_K_BASE / (n - 1)
        deltas = {a: 0.0 for a in athletes}
        old = {a: self.rating_of(a) for a in athletes}

        for i in range(n):
            for j in range(i + 1, n):
                a, b = athletes[i], athletes[j]
                ea = 1.0 / (1.0 + 10.0 ** ((old[b] - old[a]) / 400.0))
                if best_place[a] < best_place[b]:
                    sa = 1.0
                elif best_place[a] > best_place[b]:
                    sa = 0.0
                else:
                    sa = 0.5
                delta = k_pair * (sa - ea)
                deltas[a] += delta
                deltas[b] -= delta

        for a, d in deltas.items():
            self._ratings[a] = old[a] + d

        outcome.elo_deltas = {a: round(d, 2) for a, d in deltas.items()}
        return dict(outcome.elo_deltas)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.snapshot(), indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> AgentElo:
        if not path.is_file():
            return cls()
        return cls(json.loads(path.read_text(encoding="utf-8")))


class WorldRecords:
    """Top-5 World Records per event (PRD §3.2)."""

    def __init__(self, board: dict[str, list[dict]] | None = None):
        self._board: dict[str, list[dict]] = {str(e.number): [] for e in PLAYABLE_EVENTS}
        if board:
            for k, entries in board.items():
                self._board[str(k)] = list(entries)

    def record_outcome(self, outcome: HeatOutcome) -> bool:
        if not outcome.completed or outcome.watchdog_skipped:
            return False
        spec = get_event_spec(outcome.event_number)
        key = str(spec.number)
        entries = list(self._board.get(key, []))
        prev_best = entries[0]["metric"] if entries else None

        for r in outcome.results:
            if r.creature_id == BYE or r.disqualified or not r.finished:
                continue
            entries.append({"creature_id": r.creature_id, "label": r.label, "metric": round(r.metric, 4)})

        reverse = spec.scoring == "higher_better"
        entries.sort(key=lambda x: x["metric"], reverse=reverse)
        self._board[key] = entries[:5]
        new_best = self._board[key][0]["metric"] if self._board[key] else None
        return new_best is not None and new_best != prev_best

    def top5(self, event_number: int) -> list[dict]:
        return list(self._board.get(str(event_number), []))

    def reset(self) -> None:
        self._board = {str(e.number): [] for e in PLAYABLE_EVENTS}

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self._board, indent=2) + "\n", encoding="utf-8")


class MeetSeries:
    """Runs Single Event, Custom Gauntlet, or full 11-Event Run All Series unattended."""

    def __init__(
        self,
        events: Iterable[EventSpec],
        entrants: Sequence[str],
        elo: AgentElo | None = None,
        records: WorldRecords | None = None,
    ):
        self.events = list(events)
        if not self.events:
            raise ValueError("MeetSeries requires at least one event")
        if len(entrants) != ENTRANT_COUNT:
            raise ValueError(f"MeetSeries requires exactly {ENTRANT_COUNT} entrants")
        self.entrants = list(entrants)
        self.elo = elo or AgentElo()
        self.records = records or WorldRecords()
        self.points = [0] * ENTRANT_COUNT
        self.history: list[HeatOutcome] = []
        self.index = 0
        self.active = True

    @property
    def current_event(self) -> EventSpec | None:
        return self.events[self.index] if self.active and self.index < len(self.events) else None

    def submit_outcome(self, outcome: HeatOutcome) -> None:
        if not self.active:
            return
        if outcome.completed and not outcome.watchdog_skipped:
            for r in outcome.results:
                self.points[r.lane] += r.points
            self.elo.record_event(outcome)
            self.records.record_outcome(outcome)
        self.history.append(outcome)
        self.index += 1
        if self.index >= len(self.events):
            self.active = False

    def standings(self) -> list[dict]:
        rows = [
            {
                "lane": i,
                "creature_id": self.entrants[i],
                "label": lane_label(self.entrants[i], i),
                "points": self.points[i],
            }
            for i in range(ENTRANT_COUNT)
            if self.entrants[i] != BYE
        ]
        # Ties broken by lower lane number (PRD §6)
        rows.sort(key=lambda r: (-r["points"], r["lane"]))
        for rank, row in enumerate(rows, start=1):
            row["rank"] = rank
        return rows

    @property
    def champion(self) -> str:
        s = self.standings()
        return s[0]["creature_id"] if s else ""
