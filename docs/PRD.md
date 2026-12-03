# Product Requirements Document — PoOlympicUnreal

---

## 1. Executive Summary & Vision

**PoOlympicUnreal** is an autonomous, physics-driven athletic competition showcase where a cast of five distinct virtual athletes—led by the **Unitree R1** humanoid robot alongside returning stadium legends **Matt**, **Zombie**, **Grandma**, and **Kim**—compete head-to-head across eleven realistic Earth-physics stadium events.

Built as a complete successor to the legacy competition app so that the legacy project can be retired without losing any reusable characters, events, audio, or tournament features, **PoOlympicUnreal** elevates the original concept into a broadcast-grade stadium spectacle. Every athlete's movement is genuinely simulated rather than canned animation, and every athlete's learned skills are portable across the broader family of virtual apps (with Unitree R1's learned skills additionally designed to carry into separate physical-robot validation outside this app).

### Core Value Proposition
- **Authentic Autonomous Athletics:** Unscripted, physically grounded races, balance duels, recovery scrambles, and agility trials where every stumble, recovery, collision, and photo-finish emerges naturally.
- **Portable Athlete Intelligence:** Train each athlete once under realistic Earth physical conditions and watch the same athlete compete credibly across all stadium events and sibling apps.
- **Broadcast-Grade Spectacle:** Rich stadium atmosphere, dramatic lighting, responsive crowd energy, live announcer callouts, distinct athlete voices, instant replays, and dynamic broadcast cameras.
- **Zero-Touch Entertainment & Tournament Depth:** Equally rewarding whether a viewer is curating custom 8-lane lineups, running an 11-event championship series, browsing ELO leaderboards, or letting Demo Mode entertain unattended on a large screen, mobile device, or web browser.

---

## 2. User Personas & Target Segments

### Persona 1: The Tournament Director (Primary — Desktop / Big-Screen Viewer)
- **Profile:** Enthusiast, streamer, or creator who loves setting up matchups, testing how different athletes perform across diverse physical events, and watching chaotic, hilarious, or awe-inspiring physics competitions unfold.
- **Goals:** Pick custom 8-lane lineups (e.g., 8 Unitree R1s vs. a mixed cast), run single events, build custom gauntlets, or kick off a full 11-event championship series with live ELO and world-record tracking.
- **Pain Points:** Clunky menus, flat presentation, repetitive canned animations, or athletes that feel fake or disconnected from real-world physics.

### Persona 2: The Robotics & AI Showcase Viewer (Secondary — Desktop & Web)
- **Profile:** Robotics fan, engineer, or demo-booth visitor interested in observing how autonomous humanoid agents—especially the Unitree R1—handle balance, recovery, sprinting, slopes, and physical disturbances under realistic Earth conditions.
- **Goals:** Inspect live performance telemetry (scores, speed, recovery, stability, rankings), compare Unitree R1 head-to-head against stylized humanoids, and review consistent cross-app skill progression.
- **Pain Points:** Opaque "black box" demos that hide whether an athlete is genuinely balancing or faking movement, or skills that break when moved to a new venue.

### Persona 3: The Casual Mobile & Web Spectator (Tertiary — Mobile & Browser)
- **Profile:** Viewer dropping in on a phone, tablet, or desktop browser to watch a quick heat, check current standings and athlete ELO ratings, or let Demo Mode run in the background.
- **Goals:** Fast load times, legible touch-friendly controls, clear broadcast overlays, and effortless transition into watching live heats.
- **Pain Points:** Crowded desktop-only interfaces, tiny unreadable text on portrait screens, or menus that require tedious setup before the action starts.

---

## 3. Epics & Prioritized User Stories

### Priority Key
- **P0 (Must-Have MVP):** Required for initial release and legacy retirement.
- **P1 (High-Value Polish):** Core to the upgraded broadcast and multi-surface experience.
- **P2 (Post-MVP Expansion):** Planned future additions outside MVP.

---

### Epic 1: Athlete Roster & Universal Autonomous Competition (P0)

- **US-1.1 — Five-Athlete Launch Roster**
  *As a Tournament Director, I want to choose from five distinct autonomous athletes (Unitree R1, Matt, Zombie, Grandma, and Kim) when filling an 8-lane heat, so that I can stage both mixed-cast matchups and same-athlete showdowns.*
  - **Acceptance Criteria:**
    - All 5 athletes appear as selectable roster cards in the main menu.
    - Selecting a roster card can populate all 8 entrant slots at once, and tapping any individual entrant slot cycles through the 5 athletes plus `BYE`.
    - Repeated athletes in the same heat remain visually and textually distinguishable via lane labels (e.g., `R1`, `R5`, `M2`, `K8`).
    - Each athlete is visibly simulated with physically consistent posture, collisions, and falls rather than pre-baked locomotion clips.

- **US-1.2 — Unitree R1 Flagship Training & Portability**
  *As a Robotics Showcase Viewer, I want the Unitree R1 to be the first fully trained athlete competing across the stadium using real-Earth skills, so that I can watch authentic humanoid balance and locomotion that also carries over cleanly to sibling virtual apps and external robot testing.*
  - **Acceptance Criteria:**
    - Unitree R1 is selectable and runnable in every eligible stadium heat.
    - Unitree R1 passes all real-Earth stability and locomotion readiness criteria (withstanding floor friction variance, pushes, gentle slopes, rough patches, and sensor/timing jitter without unsafe joint-limit violations).
    - The app never attempts to connect to or control physical robot hardware; all competition remains 100% virtual.

- **US-1.3 — Incompatible Athlete Safety Refusal**
  *As a Tournament Director, I want the app to clearly refuse an incompatible or unverified athlete behavior rather than silently running broken motions, so that competition results and ELO ratings stay trustworthy.*
  - **Acceptance Criteria:**
    - Attempting to run an unverified or mismatched athlete behavior displays a clear incompatibility notice in the status HUD and diagnostics view.
    - No silent fallbacks or distorted limb movements are permitted to mask an incompatibility.

---

### Epic 2: Complete 11-Event Stadium Catalog (P0)

- **US-2.1 — All 11 Playable 8-Lane Stadium Events**
  *As a Tournament Director, I want to launch any of the 11 official stadium events with up to 8 athletes competing simultaneously in one heat, so that the new app achieves full competitive parity with the original before retiring it.*
  - **Acceptance Criteria:**
    - All 11 playable events are selectable from the event catalog with accurate name, rules summary, and current world record:
      1. **E01 — The Iron Pedestal:** 8 athletes balance shoulder-to-shoulder on a narrow iron beam under lateral gusts; last athlete remaining on the beam wins.
      2. **E05 — The Gust Gauntlet:** 8 athletes share a shaker floor subjected to lateral wind bursts and floor jolts; ranked by fastest recovery back to assigned spots.
      3. **E08 — 30m All Fours:** 30-meter race on hands and feet with bumping allowed; falling does not eliminate (must return to all fours), standing upright causes disqualification.
      4. **E09 — The Inverted Sprint:** 20-meter backward sprint; lane drifting or backward tumbling causes disqualification.
      5. **E10 — Crab Shuffle Relay:** 20-meter lateral side-step sprint between parallel rails with shoulder-to-shoulder contact; fastest clean finish wins.
      6. **E11 — Slalom Sprint:** Mirror slalom where neighboring lanes weave in opposite directions through gates; time penalties apply for missed gates or clipped flags.
      7. **E12 — The 360 Turntable:** 8 spin spots on a tight ring; complete 3 full 360-degree turns as quickly as possible with minimal drift; pushed onto a neighbor's spot causes disqualification.
      8. **E13 — Steeplechase Jog:** 50-meter sprint emphasizing aerial flight phases; scored by ground-contact time (finish time minus hang time).
      9. **E14 — The Alpine Ramp:** Uphill sprint ascending a stadium ramp to a finish sensor; fastest clean ascent wins.
      10. **E19 — Terminal Velocity Sprint:** High-speed open sprint squeezing to the inside rail past the break line; ranked by peak speed, with falls ranked last.
      11. **E27 — The Resurrection Dash:** Athletes start flat on their backs; fastest to stand up and sprint 5 meters wins.
    - Every event starts cleanly, judges finishes/eliminations/disqualifications deterministically, displays a post-heat result card, and supports replaying or returning to the menu.

---

### Epic 3: Tournament Modes, Scoring, Records & ELO (P0)

- **US-3.1 — Single Event, Custom Gauntlet & Run All Championship Series**
  *As a Tournament Director, I want to run a single event, assemble a custom ordered Gauntlet of events, or run an unattended full 11-event Series, so that I can tailor competition length to my session.*
  - **Acceptance Criteria:**
    - **Single Event:** Runs the selected event once with the configured 8-lane lineup and displays final heat placements and ELO deltas.
    - **Custom Gauntlet:** Toggling Gauntlet mode lets the user click events in desired order (numbered badges `1, 2, 3...`), then runs them sequentially with cumulative points.
    - **Run All Series:** Runs all 11 playable events back-to-back unattended with one 8-entrant field, scoring each event `10–8–6–5–4–3–2–1` by placement, displaying interim standings after each heat, advancing automatically after a brief results pause, and crowning a Series Champion on return to the menu.
    - **Stall Watchdog:** If a heat stalls past its maximum duration without concluding naturally, the watchdog cleanly scores or skips it so unattended series never hang.

- **US-3.2 — Persistent Athlete ELO Ratings & World Records**
  *As a Tournament Director, I want persistent ELO ratings and per-event Top-5 World Records that survive across sessions, so that long-term rivalries and historic performances matter.*
  - **Acceptance Criteria:**
    - Every new athlete begins at **1000 ELO**.
    - Completed heats (in Single Event, Gauntlet, Series, and Demo Mode) update ELO pairwise across distinct athletes using `K = 32` scaled by opponent count; an athlete never gains or loses rating against copies of itself, and skipped/abandoned heats record zero ELO change.
    - Each event stores and displays its World Record and all-time Top-5 board (toggleable via a Records view in the main menu).
    - A settings reset option wipes saved ELO ratings and records cleanly after confirmation.

- **US-3.3 — Unattended Idle Demo Mode**
  *As a Showcase Viewer, I want the app to automatically start running varied stadium events after 30 seconds of menu inactivity, so that displays and kiosks stay lively without manual intervention.*
  - **Acceptance Criteria:**
    - After 30 seconds without input on the main menu (configurable in settings, including off), Demo Mode launches an endless rotation of playable events with randomized 8-lane lineups.
    - Completed demo heats update ELO and display the ELO delta on the result card; exiting or skipping a demo heat early records no rating change.
    - Any intentional user input cleanly exits Demo Mode back to the menu or active control state.

---

### Epic 4: Upgraded Stadium Broadcast, Audio & Visual Presentation (P1)

- **US-4.1 — Broadcast Cameras, Instant Replay & Podium Ceremony**
  *As a Spectator, I want dynamic broadcast camera angles, highlight instant replays, and a celebratory podium ceremony for winners, so that every heat feels like a televised Olympic broadcast.*
  - **Acceptance Criteria:**
    - During active heats, the broadcast camera director tracks leaders, tight packs, and dramatic collisions smoothly, with manual camera-angle cycling available.
    - Finishing an event or series triggers a highlight Instant Replay option/sequence and a Podium Ceremony celebrating the top 3 medallists.
    - A clean broadcast HUD displays event title, live timer, lane standings/tension indicator, and optional toggleable diagnostic telemetry overlay.

- **US-4.2 — Enhanced Stadium Visuals & Spatial Audio Experience**
  *As a Spectator, I want dramatically richer stadium visuals, animated crowd atmosphere, weather/lighting moods, announcer callouts, impact sounds, and distinct athlete voices, so that the new app looks and sounds unmistakably superior to the original.*
  - **Acceptance Criteria:**
    - The stadium arena features enhanced realistic lighting, atmospheric depth, waving flags, flickering stadium flame, expressive crowd reactions, and impact visual cues (dust, sparks, scuffs, celebratory confetti).
    - Audio includes upgraded announcer callouts (on your marks, lead changes, eliminations, next heat), reactive crowd swells, crisp impact/surface effects, UI feedback sounds, and distinct per-athlete voices across 5 emotions (`angry`, `happy`, `hurt`, `insult`, `celebrate`) and 5 intensity levels (supporting custom recorded takes with seamless procedural voice fallback, including a distinct voice profile for Unitree R1).

---

### Epic 5: Multi-Surface Access — Desktop, Mobile & Web (P1)

- **US-5.1 — Responsive Experience Across Desktop, Mobile & Web**
  *As a Casual Mobile & Web Spectator, I want to enjoy the stadium showcase cleanly on desktop, mobile touchscreens, and web browsers without broken layouts, so that I can watch heats and inspect standings anywhere.*
  - **Acceptance Criteria:**
    - **Desktop:** Full-fidelity visual showcase with keyboard, mouse, and gamepad navigation, plus diagnostic/benchmark toggle.
    - **Mobile:** Responsive portrait and landscape layouts honoring screen safe areas, touch-sized roster/event tiles, and mobile-scaled visual quality that maintains smooth playback.
    - **Web:** Accessible browser showcase providing live/playable event viewing, athlete and standings visibility, idle demo playback, and a dedicated system health/diagnostics view.

---

## 4. Core Workflows & State Machines

### 4.1 Application Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> MainMenu
    MainMenu --> IdleDemo : 30s no input (if enabled)
    IdleDemo --> MainMenu : User exits demo
    MainMenu --> SingleEvent : Select event + Play
    MainMenu --> CustomGauntlet : Build event list + Play
    MainMenu --> RunAllSeries : Select Run All
    MainMenu --> Diagnostics : Open Diagnostics / Benchmark
    Diagnostics --> MainMenu : Close

    SingleEvent --> HeatFlow
    CustomGauntlet --> HeatFlow
    RunAllSeries --> HeatFlow
    IdleDemo --> HeatFlow

    HeatFlow --> PodiumCeremony : Series or Event Complete (with medallists)
    HeatFlow --> NextHeat : More events in Gauntlet / Series / Demo
    NextHeat --> HeatFlow
    PodiumCeremony --> MainMenu : Continue or auto-advance
    HeatFlow --> MainMenu : User exits early (unrated)
```

### 4.2 Single Heat State Machine

```mermaid
stateDiagram-v2
    [*] --> Staging : Load arena & 8-lane lineup
    Staging --> Countdown : Athletes settled on start anchors
    Countdown --> ActiveHeat : "On your marks... GO!"
    ActiveHeat --> ActiveHeat : Live judging, crowd/announcer/voices, camera cuts
    ActiveHeat --> PhotoFinishOrTimeout : All finished / 1 survivor / max time reached
    ActiveHeat --> WatchdogSkip : Heat stalled beyond watchdog limit
    PhotoFinishOrTimeout --> InstantReplay : Highlight capture available
    InstantReplay --> ResultCard : Show placements, records & ELO deltas
    PhotoFinishOrTimeout --> ResultCard : Replay skipped
    WatchdogSkip --> ResultCard : Mark unrated (0 points, no ELO change)
    ResultCard --> [*] : Auto-advance (4.5s in Series/Demo) or user action
```

### 4.3 Core User Journeys
1. **Quick Heat (Under 3 Clicks/Taps):** Open App → Tap Athlete or keep default 8-lane field → Select Event tile → Tap **Play** → Watch Countdown, Live Heat, Instant Replay, Result Card & ELO update → Replay or Return.
2. **Full Championship Series:** Open App → Customize 8 entrant slots (mix of Unitree R1, Matt, Zombie, Grandma, Kim) → Tap **Run All** → Watch all 11 events run unattended with cumulative points and ELO tracking → Celebrate Champion on Podium → Review Final Standings on Main Menu.
3. **Unattended Kiosk / Stream Mode:** Launch App on Desktop or Web → Leave untouched for 30s → Demo Mode automatically cycles all 11 events with fresh randomized lineups, live commentary, crowd energy, and ongoing ELO updates.

---

## 5. In-Scope vs. Out-of-Scope Boundaries

### In-Scope (MVP & Release 1)
- **All 5 Launch Athletes:** Unitree R1 (trained first), Matt, Zombie, Grandma, and Kim, all trained under the universal real-Earth behavior standard.
- **All 11 Playable 8-Lane Stadium Events:** E01, E05, E08, E09, E10, E11, E12, E13, E14, E19, E27.
- **Complete Competition Loop:** Single Event, Custom Gauntlet, Run All Series (`10–8–6–5–4–3–2–1`), 30s Idle Demo Mode, World Records & Top-5 Board, Persistent ELO (`K=32`, base `1000`), Watchdog skip protection.
- **Upgraded Presentation:** Rebuilt/enhanced stadium & props, upgraded lighting/atmosphere/effects, Broadcast Camera Director, Instant Replay, Podium Ceremony, upgraded Announcer/Crowd/SFX/UI audio, and 5-emotion × 5-level athlete voice system (including Unitree R1).
- **Multi-Surface Delivery:** Desktop flagship app, Mobile responsive app, and Web showcase + diagnostics view.
- **Complete Legacy Asset Carryover:** All reusable character models, stadium/prop sources, audio assets, event definitions, and voice profiles brought forward so the legacy repository can be safely deleted.

### Out-of-Scope (Deferred / Explicitly Excluded)
- **Direct Physical Robot Control:** `PoOlympicUnreal` is 100% virtual. Physical Unitree R1 calibration, safety gating, and real-hardware deployment belong exclusively to `PoRobotTrain`.
- **Direct Player Manual Steering / Arcade Controls:** Athletes remain purely autonomous simulations for this release (no player joystick control of limbs or athletes).
- **Online Multiplayer / Cloud Accounts / Leaderboards:** All ELO ratings and records remain local to the device/session in Release 1.
- **Unbuilt Legacy Catalog Events & Experimental Brawl Arenas (Post-MVP Roadmap):** E15 (Cross-Country Rubble), E16 (Platform Drop), E17 (Stadium Stair Climb), E20 (Low Hurdle Dash), E21 (Sandpit Long Jump), and experimental collision arenas (Sumo Ring, Narrow Bridge, Funnel Bottleneck, Figure-8 Crossroad, Shrinking Safe-Zone, Center Beacon, Pack Mile, Hilltop Scramble) are deferred to post-MVP milestones.
- **Non-Earth Fantasy Physics Modes:** Moon gravity, frictionless ice, or zero-g novelty events are excluded from the universal portable competition envelope.

---

## 6. Business Rules & Data Invariants

1. **Fixed 8-Lane Heat Structure:** Every official event runs **exactly 8 entrant slots** in one heat. When fewer than 8 unique athletes exist on the roster, slots may repeat athletes; repeated entrants keep unique lane labels. Empty slots display **`BYE`** and spawn no athlete.
2. **Series Points Schedule:** Each completed event awards series points strictly as **`[10, 8, 6, 5, 4, 3, 2, 1]`** for places 1st through 8th. Disqualified or non-finishing entrants rank behind finishers (ordered by survival time or progress where applicable); stalled/skipped heats award **0 points**.
3. **ELO Rating Invariant:**
   - Every unrated athlete starts at **1000**.
   - Ratings update only on **completed** heats (Single Event, Gauntlet, Series, or Demo Mode). Exiting or skipping early records **zero** change.
   - When an athlete occupies multiple lanes in one heat, only its **best placement** represents that athlete in ELO calculation.
   - Pairwise updates run only between **distinct** athletes (an athlete never plays its own copies), with `K = 32 / (distinct_athletes - 1)` and ties scored `0.5`.
4. **Realistic Earth Physics Invariant:** Every universal portable competition venue operates under standard Earth gravity, realistic surface traction, realistic slope/roughness limits, and realistic timing/disturbance bounds. Any event requiring forces or slopes outside standard portable Earth bounds must either be calibrated within bounds for universal skills or explicitly flagged as requiring a specialized event-specific behavior.
5. **Pure Simulation Integrity:** Athlete movement is never driven by canned locomotion animations or cosmetic physics overrides; visual presentation faithfully mirrors the underlying physical body state at all times.
6. **Voice Authenticity Rule:** Recorded athlete voice clips take priority over synthesized fallback voices only when verified as genuine recordings (auto-generated placeholders never masquerade as recorded clips). Celebration voices trigger on event wins, podium medallist reveals, and series champion announcements.
7. **Deterministic Judging & Watchdog Safety:** Every event has an explicit maximum duration and clear tie-breaking rules (lower lane number breaks exact ties in standings). Unattended Series and Demo modes must never stall indefinitely.
8. **Strict Virtual Boundary:** No feature inside `PoOlympicUnreal` may emit commands to physical robotics hardware or bypass external hardware safety gates.
