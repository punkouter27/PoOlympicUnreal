// 30-second Idle Demo Mode controller (PRD §3.3 — shared across index & viewer)
export class IdleDemoClock {
  constructor(timeoutSec = 30.0, onTrigger = () => {}) {
    this.timeoutSec = timeoutSec;
    this.onTrigger = onTrigger;
    this.elapsedSec = 0.0;
    this.active = false;
  }

  reset() {
    this.elapsedSec = 0.0;
    this.active = false;
  }

  advance(dtSec) {
    if (this.timeoutSec <= 0 || this.active) return false;
    // Clamp stalled frames > 0.25s just like legacy IdleClock
    const step = Math.min(Math.max(dtSec, 0.0), 0.25);
    this.elapsedSec += step;
    if (this.elapsedSec >= this.timeoutSec) {
      this.active = true;
      this.onTrigger();
      return true;
    }
    return false;
  }
}
