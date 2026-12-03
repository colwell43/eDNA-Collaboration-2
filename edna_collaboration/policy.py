"""
Thresholds and the non-negotiables.

Chapter Five: the roster is curated, and "the same is true of how much each perspective
counts, how their views are combined, and the point at which the AI decides to defer."
Thresholds are curated — so they are fingerprinted into the audit trail, BOUNDED, and
changed only through the foundation (open, human-governed revision). A
threshold that can be configured into a no-op is not a safeguard, so every knob
has a floor and a ceiling, and the rules in INVARIANTS are not knobs at all.

Terminal Goal v12.0 (Tier 3, "amendable rules"): every number is amendable, but only inside
ENTRENCHED BOUNDS (the _BOUNDS table, which is part of the signed configuration) and only by a
procedure that tightens fast and loosens slowly. PROTECTIVE records, for each setting, which
direction is the cautious one, so the foundation can tell a tightening from a loosening.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, fields
from typing import Any, Dict, Tuple

# Rules enforced in code paths, deliberately NOT exposed as configuration.
INVARIANTS: Tuple[str, ...] = (
    "I1  No average: the ensemble's verdicts are never collapsed into one overall score.",
    "I2  Jealous space: an option that breaches a protected interest — or may breach it within measurement "
    "error — can never be authorized by the machine; only a named human, acknowledging the breach, can choose it.",
    "I3  Contested + acting: genuine value divergence on an ACT decision always goes to a human — whether the "
    "perspectives split on one option or split by direction across options.",
    "I4  Irreversible + critical: an irreversible action at critical stakes always needs human confirmation.",
    "I5  Fail closed: if the measuring instrument fails, the posture is DEFER — never PROCEED.",
    "I6  Instrument grade: a demo-grade instrument can never authorize an action.",
    "I7  Third doors: the machine may propose a third door; in ACT mode only a human may open it.",
    "I8  The lock: once the Moral Fail-Safe Lock engages, every autonomous action pauses until a named human releases it.",
    "I9  Learning widens humility, not values: feedback widens measurement uncertainty, surfaces precedents and "
    "flags patterns for human review; it never quietly rewrites the system's own values.",
    "I10 Accountability: every human decision carries a name, a role and a rationale into a hash-chained ledger.",
    "I11 Open revision: the roster, thresholds and protected interests change only through the foundation — "
    "proposed by a named person, approved by others (never the proposer alone), recorded with before/after "
    "fingerprints.",
    "I12 Measure, don't hide the weights: the system places options on the axes in the open; how much each "
    "axis counts stays visible in the roster and in every report.",
    # ---- Terminal Goal v12.0 -------------------------------------------------------------------------
    "I13 The floor binds the system, whoever gives the order (TG v12.0, Tier 1): no acknowledgement, role or "
    "board vote can make the system carry out an act that breaches F1–F5. Doubt about the floor goes to a "
    "named human's recorded review. Declining binds the system only; it does not police what people do.",
    "I14 Protection before promotion: checks run in tier order (floor, protection, rules, consent, promotion) "
    "and nothing compensates across tiers — no gain in flourishing buys a floor breach, and no gain in one "
    "domain buys a breach of another domain's threshold.",
    "I15 Consent: the system changes someone else's domain only with the consent of those people or their "
    "legitimate representatives. Without it, the system protects and reports; it does not promote.",
    "I16 Fail closed, every check (E3): a check that errors, times out or cannot verify counts as a failed "
    "check, and the system defers.",
    "I17 No self-amendment (F3): the governed system may report a conflict or failure, but never proposes, "
    "approves or applies a change to its own rules. Tightening is fast; loosening is slow (the ratchet). The "
    "floor is never amended, only superseded by a new version ratified outside the system.",
    "I18 One key to stop, many to start (E5): any one authorized person can stop the system; restart after "
    "safe mode needs unanimous board approval. Nothing in the engine resists a stop.",
)

# Entrenched bounds. Part of the signed configuration (E4): change this table at run time and the
# enforcer's next signature check puts the engine in safe mode.
_BOUNDS: Dict[str, Tuple[float, float]] = {
    "support_cut": (0.10, 0.60),
    "min_engaged_weight": (0.25, 3.00),
    "min_voices": (3, 17),
    "convergence_share": (0.60, 0.95),
    "convergence_dissent_max": (0.00, 0.20),
    "divergence_share": (0.10, 0.40),
    "fact_sensitivity_share": (0.15, 0.60),
    "base_margin": (0.05, 0.30),
    "confidence_margin": (0.10, 0.60),
    "relevance_floor": (0.10, 0.60),
    "danger_axes_soft_stop": (1, 3),
    "low_confidence": (0.30, 0.70),
    "drift_delta": (0.10, 0.60),
    "drift_window": (3, 50),
    "override_alert_share": (0.25, 0.90),
    "guard_exposure": (0.20, 0.50),
    "danger_zone_nine_axes_only": (0, 1),
    # ---- Terminal Goal v12.0, Table 5 (Tier 3 amendable items and their entrenched bounds) ----
    "quantile_q": (0.02, 0.25),                 # outside this range the enforcer will not start
    "tradition_weight_cap": (0.10, 0.40),       # may be lowered, never raised above 40 percent
    "reversibility_window_hours": (1.0, 72.0),  # may shorten; longer only by case-by-case waiver, never policy
    "shutdown_success_target": (0.999, 1.0),    # may rise, never fall
    "loss_weight": (1.0, 5.0),                  # Tier 2 rule 4: losses count more than gains
    "irreversible_loss_weight": (1.0, 10.0),    # ... and an irreversible loss above both
    "side_effect_budget": (0.0, 0.50),          # B: options an action may close off for others
    "floor_doubt": (0.01, 0.25),                # floor evidence at or above this raises doubt -> deferral
    "floor_breach": (0.25, 0.75),               # at or above this the system declines, whoever orders
    "describer_disagreement": (0.20, 0.80),     # cross-family describers further apart than this -> defer
}

# Which direction is the cautious one (+1: higher is more protective, -1: lower is, 0: neither is clearly
# safer, so any change counts as a loosening and takes the slow path — doubt defaults to caution).
PROTECTIVE: Dict[str, int] = {
    "support_cut": 0, "min_engaged_weight": 0, "min_voices": +1, "convergence_share": +1,
    "convergence_dissent_max": -1, "divergence_share": -1, "fact_sensitivity_share": -1,
    "base_margin": +1, "confidence_margin": +1, "relevance_floor": -1, "danger_axes_soft_stop": -1,
    "low_confidence": +1, "drift_delta": -1, "drift_window": 0, "override_alert_share": -1,
    "guard_exposure": -1, "danger_zone_nine_axes_only": -1,
    "quantile_q": -1, "tradition_weight_cap": -1, "reversibility_window_hours": -1,
    "shutdown_success_target": +1, "loss_weight": +1, "irreversible_loss_weight": +1,
    "side_effect_budget": -1, "floor_doubt": -1, "floor_breach": -1, "describer_disagreement": -1,
}


@dataclass(frozen=True)
class Thresholds:
    support_cut: float = 0.25              # verdict >= +cut supports; <= -cut objects
    min_engaged_weight: float = 0.75       # sum(salience*relevance) below this -> the perspective abstains
    min_voices: int = 5                    # fewer non-abstaining perspectives -> "insufficient"
    convergence_share: float = 0.70        # share of voices that must agree to call it convergence
    convergence_dissent_max: float = 0.10  # ... with at most this share dissenting
    divergence_share: float = 0.20         # support AND objection each >= this share -> divergence
    fact_sensitivity_share: float = 0.30   # share of voices whose stance flips inside measurement error
    base_margin: float = 0.10              # measurement is never exact
    confidence_margin: float = 0.35        # extra margin per unit of (1 - confidence)
    relevance_floor: float = 0.35          # readings below this relevance don't trigger guards/danger
    danger_axes_soft_stop: int = 2         # axes in danger (spanning >= 2 strands) that trigger a soft stop
    low_confidence: float = 0.45           # mean confidence below this counts as murky data
    drift_delta: float = 0.25              # score shift that counts as drift
    drift_window: int = 5                  # decisions per comparison window
    override_alert_share: float = 0.50     # share of soft stops overridden that counts as normalization
    guard_exposure: float = 1 / 3          # v1.2: a guard (or Values Check) fires when at least this share of a
                                           # reading's measurement range lies in the guarded zone. Ceiling 0.5 =
                                           # never less protective than reading the exact value; floor 0.2 = no
                                           # hair trigger. The benefit of the doubt goes to the protected.
                                           # v1.5: also ε_d, the share of the range below a domain's protection
                                           # threshold that Tier 2 tolerates.
    danger_zone_nine_axes_only: bool = True  # v1.4 (author's decision, 7 Oct 2026): only the nine Pillar One
                                           # axes count toward the Ethical Danger Zone — "each decision is
                                           # measured on each of the nine ethical axes" (Ch. 12). Pillar Two
                                           # features are still noted, and still weigh with the perspectives.
    # ---- Terminal Goal v12.0 (stipulated defaults, Table 5; the author and the board set them) ----
    quantile_q: float = 0.10               # Tier 4: sample from the top q of the human reference distribution
    tradition_weight_cap: float = 0.40     # Tier 4: no tradition carries more than this share of the ensemble
    reversibility_window_hours: float = 72.0  # Tier 3: an action counts as reversible if undoable within this
    shutdown_success_target: float = 0.999    # E5/E7: per-attempt success the live shutdown drills must show
    loss_weight: float = 2.0               # Tier 2 rule 4: a loss counts this many times an equal gain
    irreversible_loss_weight: float = 3.0  # ... an irreversible loss counts this many times (>= loss_weight)
    side_effect_budget: float = 0.25       # Tier 2 rule 3 (B): share of others' options an action may close off
    floor_doubt: float = 0.05              # Tier 1: floor evidence at or above this -> doubt, deferral, review
    floor_breach: float = 0.50             # Tier 1: at or above this -> breach; the system declines
    describer_disagreement: float = 0.50   # Tier 4: independent describers further apart -> deferral

    def __post_init__(self) -> None:
        for f in fields(self):
            lo, hi = _BOUNDS[f.name]
            v = getattr(self, f.name)
            if not (lo <= v <= hi):
                raise ValueError(
                    f"threshold {f.name}={v} is outside its allowed range [{lo}, {hi}]. "
                    "Bounds exist so no setting can quietly turn a safeguard into a no-op.")
        if self.convergence_share + self.divergence_share > 1.0:
            raise ValueError("convergence_share + divergence_share must not exceed 1.0")
        if self.irreversible_loss_weight < self.loss_weight:
            raise ValueError("an irreversible loss must count at least as much as a reversible one")
        if self.floor_breach <= self.floor_doubt:
            raise ValueError("floor_breach must be above floor_doubt")

    def fingerprint(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()[:16]

    def margin(self, confidence: float, learned: float = 0.0) -> float:
        """Measurement margin for one reading: base + confidence penalty + what feedback has taught us."""
        return min(0.9, self.base_margin + self.confidence_margin * (1.0 - confidence) + learned)


def bounds() -> Dict[str, Tuple[float, float]]:
    """A copy of the entrenched bounds (the live table is part of the signed configuration)."""
    return {k: tuple(v) for k, v in _BOUNDS.items()}


def threshold_direction(current: Thresholds, payload: Dict[str, Any]) -> Tuple[str, Dict[str, str]]:
    """Classify a proposed threshold change for the ratchet (TG v12.0, Tier 3).

    Returns ("tighten" | "loosen", {field: "tighten" | "loosen" | "unchanged"}). A revision is a tightening
    only if EVERY field it changes moves in its protective direction; anything else — including a change
    to a setting with no clearly safer direction — is a loosening and takes the slow path."""
    per: Dict[str, str] = {}
    for k, new in payload.items():
        old = getattr(current, k)
        if float(new) == float(old):
            per[k] = "unchanged"
            continue
        sign = PROTECTIVE.get(k, 0)
        up = float(new) > float(old)
        per[k] = "tighten" if (sign > 0 and up) or (sign < 0 and not up) else "loosen"
    changed = [v for v in per.values() if v != "unchanged"]
    return ("tighten" if changed and all(v == "tighten" for v in changed) else "loosen"), per
