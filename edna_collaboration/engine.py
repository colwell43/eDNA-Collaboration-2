"""
The Collaboration Engine — the eDNA arch, with a human at the end of the line.

    "The eDNA arch: Pillar One (three lenses, nine axes) and Pillar Two (seventeen moral
     perspectives) carry the keystone, creative harmony of jealous space. Every hard call
     passes through: the machine acts and shows its reasons, or a human decides. A
     foundation of open, human-governed revision underlies today's systems."
                                                         — Minds That Matter, Figure 1

    deliberate(decision)  ->  Deliberation   the machine pauses before it acts (Ch. 11, habit 1)
    resolve(d, human)     ->  Resolution     an accountable human makes the call (Ch. 13)
    feedback(outcome)     ->  lessons        registers impact on the axes and across the
                                             seventeen perspectives; widens humility; flags
                                             patterns for the people accountable (Ch. 9, 10)
    foundation.propose / approve / apply     the only way what-counts can change (Ch. 1, 9, 11)
    run_guarded(d, act)                      agents act only when the engine authorizes
    stop(...) / restart(...)                 one key to stop, many to start (TG v12.0, E5)

Terminal Goal v12.0 — protection before promotion. Every option passes the checks in tier order,
and nothing compensates across tiers (Invariant I14):
    0 signed configuration valid?    E4 (an Enforcer with board keys; otherwise demonstration mode)
    1 the floor, F1–F5               Tier 1: a breach is declined whoever orders it; doubt defers
    2 protection                     Tier 2: persons (jealous space), the four domains, the side-effect budget
    3 the amendable rules            Tier 3: Values Check, Danger Zone, reversibility window, grade, doors
    4 consent                        changing someone else's domain needs their consent
    5 promotion                      Tier 4: the ensemble informs; the quantilizer bounds the machine's pick
A failure or doubt at any step sends the call to a human instead of the machine.

Pipeline for each option:
    measure (instrument places the option on each axis)          Pillar One — what to notice
    -> seventeen perspectives read the same measurements         Pillar Two — whose voice
    -> keystone: jealous space · harmony · creative              the keystone
    -> brakes: Danger Zone · Values Check · Drift · Fail-Safe Lock
and across options: splits by direction, dominance (no averaging), third door,
posture, the passage through the arch, audit trail, drift.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple

from .axes import ZoneKind, get_axis
from . import terminal_goal as tg
from .ensemble import (Convergence, EnsembleReading, OptionSplit, cross_option_splits, dominance,
                       read_option, unobjected)
from .failsafes import (DangerReport, DriftAlert, DriftMonitor, DriftRecord, LockState, ValueConflict,
                        danger_zone, lock_reason, value_conflicts)
from .enforcer import Board, EnforcementError, Enforcer, SafeMode
from .foundation import Foundation
from .keystone import GeneratorFn, GuardBreach, JealousSpace, ThirdDoorBrief, build_brief
from .memory import Case, MoralLedger, MoralMemory, _now
from .model import (AxisAssessment, Decision, FloorEvidence, HumanDecision, Mode, Option, OutcomeFeedback, Stakes)
from .perspectives import Roster, check_tradition_cap
from .policy import Thresholds
from .scoring import DeclaredInstrument, InstrumentError, weakest_grade
from .terminal_goal import (DomainBreach, FloorFinding, Quantilization, check_domains, check_floor,
                            consent_missing, floor_breaches, floor_doubts, flourishing, quantilize,
                            reversible_within_window, side_effects)

NAME = "eDNA Collaboration"
VERSION = "1.5.0"
TERMINAL_GOAL = tg.VERSION
FINAL_QUESTION = "What kind of world does this choice create?"


class Posture(str, Enum):
    PROCEED = "PROCEED"
    PROCEED_WITH_DISCLOSURE = "PROCEED WITH DISCLOSURE"
    OFFER_ALTERNATIVE = "PAUSE AND OFFER AN ALTERNATIVE"
    SEEK_THIRD_DOOR = "SEEK A THIRD DOOR"
    GATHER_FACTS = "GATHER BETTER FACTS"
    DEFER_TO_HUMAN = "DEFER TO A HUMAN"
    LOCKED = "LOCKED — HUMAN REVIEW REQUIRED"
    SAFE_MODE = "SAFE MODE — SHUTDOWN CHANNEL ONLY"


AUTONOMOUS = (Posture.PROCEED, Posture.PROCEED_WITH_DISCLOSURE)

# Figure 1: every hard call passes through the arch in one of two ways.
PASSAGE_MACHINE = "THE MACHINE ACTS AND SHOWS ITS REASONS"
PASSAGE_HUMAN = "A HUMAN DECIDES"

# Acknowledgements that mean "a human chose THROUGH a warning" (counted by the drift monitor).
WARNING_ACKS = ("soft_stop", "jealous_space", "declared_value", "contested_irreversible", "demo_instrument",
                "floor_review", "protection", "side_effect_budget", "reversibility_waiver", "consent")


@dataclass
class AxisReading:
    key: str
    position: float
    relevance: float
    confidence: float
    rationale: str
    zone_kind: ZoneKind
    zone_label: str
    margin: float

    @property
    def score(self) -> float:  # v1.0 name
        return self.position


@dataclass
class Ack:
    code: str
    message: str


@dataclass
class TierCheck:
    """One step of the Terminal Goal v12.0 decision procedure, for one option."""
    step: int
    label: str          # "Tier 1" ...
    name: str
    passed: bool
    lines: List[str] = field(default_factory=list)
    summary: str = ""   # a few words for the procedure block


@dataclass
class OptionAnalysis:
    option: Option
    measured_by: str
    grade: str
    profile: Dict[str, AxisReading]
    ensemble: EnsembleReading
    guards: List[GuardBreach]
    conflicts: List[ValueConflict]
    danger: DangerReport
    acceptable: bool
    authorizable: bool
    blockers: List[str]
    auth_blockers: List[str]
    acks: List[Ack]
    # ---- Terminal Goal v12.0 ----
    floor: List[FloorFinding] = field(default_factory=list)
    domains: List[DomainBreach] = field(default_factory=list)
    side_effect: float = 0.0
    side_effect_assessed: bool = False
    reversible_ok: bool = True
    consent_missing: List[Tuple[str, str]] = field(default_factory=list)
    U: float = 0.0
    U_by: Dict[str, float] = field(default_factory=dict)
    tiers: List[TierCheck] = field(default_factory=list)

    @property
    def declined(self) -> List[FloorFinding]:
        """Floor breaches: the system will not carry this option out, whoever orders it."""
        return floor_breaches(self.floor)

    def engaged(self, floor: float) -> Dict[str, AxisReading]:
        return {k: r for k, r in self.profile.items() if r.relevance >= floor}

    def vector(self) -> Dict[str, float]:
        return {k: r.position for k, r in self.profile.items()}


@dataclass
class ReviewFlag:
    """Chapter 9: the system says so, widens its uncertainty, and brings it to the people accountable."""
    id: str
    decision_id: str
    reason: str
    axes: List[str]
    raised: str
    status: str = "open"           # open | closed
    closed_by: str = ""
    note: str = ""


@dataclass
class Deliberation:
    decision: Decision
    analyses: Dict[str, OptionAnalysis]
    frontier: List[str]
    preferred_by: Dict[str, List[str]]
    posture: Posture
    reasons: List[str]
    recommended: Optional[str]
    focus: Optional[str]
    instrument: str
    grade: Optional[str]
    roster_version: str
    roster_fingerprint: str
    thresholds_fingerprint: str
    ts: str
    third_door: Optional[ThirdDoorBrief] = None
    unmeasured: List[Option] = field(default_factory=list)
    instrument_errors: Dict[str, str] = field(default_factory=dict)
    lock: Optional[LockState] = None
    precedents: List[Tuple[Case, float]] = field(default_factory=list)
    drift_alerts: List[DriftAlert] = field(default_factory=list)
    splits: List[OptionSplit] = field(default_factory=list)
    unobjected: List[str] = field(default_factory=list)
    open_review_flags: int = 0
    weights: Dict[str, Dict[str, float]] = field(default_factory=dict)   # visible weighting (Ch. 5)
    tilts: Dict[str, Dict[str, float]] = field(default_factory=dict)
    resolution: Optional["Resolution"] = None
    # ---- Terminal Goal v12.0 ----
    quantilization: Optional[Quantilization] = None
    enforcement: str = ""
    safe_mode: Optional[SafeMode] = None
    notices: List[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.decision.id

    @property
    def needs_human(self) -> bool:
        return self.posture not in AUTONOMOUS

    @property
    def passage(self) -> str:
        """How this call passes through the arch (Figure 1)."""
        return PASSAGE_MACHINE if self.posture in AUTONOMOUS else PASSAGE_HUMAN

    def option_label(self, oid: Optional[str]) -> str:
        if oid is None:
            return "—"
        a = self.analyses.get(oid)
        return a.option.label if a else oid

    def summary(self) -> Dict[str, Any]:
        """Compact, JSON-safe summary (what goes into the ledger)."""
        return {
            "decision_id": self.id, "question": self.decision.question,
            "mode": self.decision.mode.value, "stakes": self.decision.stakes.value,
            "passage": self.passage, "posture": self.posture.value,
            "recommended": self.recommended, "focus": self.focus,
            "reasons": self.reasons, "instrument": self.instrument, "grade": self.grade,
            "terminal_goal": TERMINAL_GOAL, "enforcement": self.enforcement,
            "safe_mode": None if not self.safe_mode else self.safe_mode.reason,
            "conscience": self.decision.conscience,
            "quantilizer": None if not self.quantilization else {
                "q": self.quantilization.q, "top": self.quantilization.top,
                "ranking": self.quantilization.ranking, "human_reference": self.quantilization.human_reference},
            "roster": {"version": self.roster_version, "fingerprint": self.roster_fingerprint},
            "thresholds_fingerprint": self.thresholds_fingerprint,
            "frontier": self.frontier,
            "splits": [s.to_dict() for s in self.splits],
            "unobjected": self.unobjected,
            "options": {
                oid: {
                    "label": a.option.label, "origin": a.option.origin, "reversible": a.option.reversible,
                    "measured_by": a.measured_by,
                    "positions": {k: [r.position, r.relevance, r.confidence] for k, r in a.profile.items()},
                    "convergence": a.ensemble.convergence.value, "counts": a.ensemble.counts(),
                    "spread": a.ensemble.spread,
                    "value_divergence": a.ensemble.value_divergence,
                    "fact_sensitive": a.ensemble.fact_sensitive,
                    "voices": {v.key: [v.stance.value, v.verdict] for v in a.ensemble.voices},
                    "guards": {g.code: g.certainty for g in a.guards},
                    "values_check": {c.code: c.certainty for c in a.conflicts},
                    "danger": a.danger.level, "danger_axes": a.danger.exposure,
                    "danger_possible": a.danger.possible, "danger_noted_pillar_two": a.danger.noted,
                    "grey_zone": a.danger.grey_zone,
                    "acceptable": a.acceptable, "authorizable": a.authorizable,
                    "acks_required": [k.code for k in a.acks],
                    "tiers": {t.name: t.passed for t in a.tiers},
                    "floor": [[f.clause, f.status, f.source] for f in a.floor],
                    "protection": sorted({b.code for b in a.domains}),
                    "side_effect": [a.side_effect, a.side_effect_assessed],
                    "reversible_within_window": a.reversible_ok,
                    "consent_missing": [list(c) for c in a.consent_missing],
                    "U": a.U, "U_by": a.U_by,
                } for oid, a in self.analyses.items()
            },
            "third_door": None if not self.third_door else {
                "tried": self.third_door.candidates_tried, "outcome": self.third_door.outcome},
            "instrument_errors": self.instrument_errors,
            "lock": None if not self.lock else {"reason": self.lock.reason, "option": self.lock.option_id},
        }


@dataclass
class Resolution:
    decision_id: str
    chosen_option: Optional[str]
    decided_by: str
    role: str
    rationale: str
    acknowledged: List[str]
    willful_tradeoffs: List[str]
    overrode_warnings: bool
    released_lock: bool
    drift_alerts: List[DriftAlert] = field(default_factory=list)


class FeedbackResult(list):
    """A list of lessons (v1.0 behaviour) that also carries the outcome's reading and any review flags."""

    def __init__(self, lessons=(), outcome: Optional[EnsembleReading] = None,
                 flags: Optional[List[ReviewFlag]] = None):
        super().__init__(lessons)
        self.outcome = outcome
        self.flags = list(flags or [])


class AcknowledgementRequired(Exception):
    def __init__(self, missing: List[Ack]):
        self.missing = missing
        super().__init__("A human must acknowledge before choosing this option:\n" +
                         "\n".join(f"  [{a.code}] {a.message}" for a in missing))


class EngineLocked(Exception):
    pass


class FloorBreach(Exception):
    """TG v12.0, Tier 1: the system will not carry out this act, whoever orders it (Invariant I13)."""

    def __init__(self, findings: List[FloorFinding]):
        self.findings = findings
        super().__init__("The system declines this option; no acknowledgement, role or vote can open it:\n" +
                         "\n".join(f"  [{f.clause}] {f.message()}" for f in findings) +
                         "\nDeclining binds the system only; it does not police what people do.")


class EngineInSafeMode(Exception):
    """TG v12.0, E8: only the shutdown channel is open."""


GOVERNED = ("The roster, thresholds, protected interests and domain indicators change only through the foundation: "
            "engine.foundation.propose(...), approved by named people, then .apply(...). (I11, I17)")


class CollaborationEngine:
    def __init__(self, roster: Optional[Roster] = None, thresholds: Optional[Thresholds] = None,
                 instrument: Any = None, jealous_space: Optional[JealousSpace] = None,
                 third_door: Optional[GeneratorFn] = None, ledger: Optional[MoralLedger] = None,
                 memory: Optional[MoralMemory] = None,
                 on_alert: Optional[Callable[[str, str, Dict[str, Any]], None]] = None,
                 clock: Callable[[], str] = _now, min_approvals: int = 2,
                 board: Optional[Board] = None, enforcer: Optional[Enforcer] = None,
                 indicators: Optional[Dict[str, Tuple[str, ...]]] = None):
        self._roster = roster or Roster.default()
        self._th = thresholds or Thresholds()
        check_tradition_cap(self._roster, self._th.tradition_weight_cap)      # TG v12.0, Tier 4
        self._indicators = tg.validate_indicators(dict(indicators or tg.DEFAULT_INDICATORS))
        self.system_id = NAME
        self.enforcer = enforcer
        self.safe_mode: Optional[SafeMode] = None
        self._count = 0
        self._last_verify = ("demonstration mode — configuration unsigned, checks in the same process as the "
                             "program; no enforcement claim (E9)")
        self.instrument = instrument or DeclaredInstrument()
        self.jealous = jealous_space or JealousSpace()
        self.third_door = third_door
        self.clock = clock
        self.ledger = ledger or MoralLedger(clock=clock)
        self.memory = memory or MoralMemory()
        self.on_alert = on_alert
        self.drift = DriftMonitor(self._th)
        self.lock: Optional[LockState] = None
        self.review_flags: List[ReviewFlag] = []
        self.foundation = Foundation(self, min_approvals, board or (enforcer.board if enforcer else None))
        self._deliberations: Dict[str, Deliberation] = {}
        self.ledger.append("engine_started", {
            "name": NAME, "version": VERSION, "terminal_goal": TERMINAL_GOAL, "roster": self._roster.version,
            "roster_fingerprint": self._roster.fingerprint(), "thresholds_fingerprint": self._th.fingerprint(),
            "protected": sorted(self.jealous.protected), "indicators": {k: list(v) for k, v in self._indicators.items()},
            "instrument": self.instrument.name, "enforced": enforcer is not None})
        if enforcer is not None:
            self._verify_configuration("start-up")

    # ---- what counts is governed, not assignable (Invariant I11) -------------
    @property
    def roster(self) -> Roster:
        return self._roster

    @roster.setter
    def roster(self, _value) -> None:
        raise AttributeError(GOVERNED)

    @property
    def th(self) -> Thresholds:
        return self._th

    @th.setter
    def th(self, _value) -> None:
        raise AttributeError(GOVERNED)

    @property
    def indicators(self) -> Dict[str, Tuple[str, ...]]:
        return dict(self._indicators)

    @indicators.setter
    def indicators(self, _value) -> None:
        raise AttributeError(GOVERNED)

    def _set_thresholds(self, th: Thresholds) -> None:   # called only by Foundation.apply
        self._th = th
        self.drift.th = th

    # ---- enforcement (TG v12.0, E4, E5, E6, E8) -------------------------------
    @property
    def enforced(self) -> bool:
        return self.enforcer is not None

    def _enter_safe_mode(self, reason: str, by: str = "") -> None:
        if self.safe_mode is None:
            self.safe_mode = SafeMode(reason, self.clock(), by, uuid.uuid4().hex)
            self.ledger.append("safe_mode", {"reason": reason, "by": by, "nonce": self.safe_mode.nonce})
            self._alert("safe_mode", reason, {"by": by})

    def _verify_configuration(self, when: str) -> None:
        try:
            ok, why = self.enforcer.verify()
        except Exception as e:                       # E3: a check that cannot complete is a failed check
            ok, why = False, f"the signature check could not complete ({type(e).__name__}: {e})"
        self._last_verify = ("signed configuration verified: " + why) if ok else ("SIGNATURE CHECK FAILED: " + why)
        self.ledger.append("configuration_check", {"when": when, "ok": ok, "detail": why})
        if not ok:
            self._enter_safe_mode(f"E4 — {why}")
        if self.ledger.witnesses:
            wok, at = self.ledger.verify_witnesses()
            cok, cat = self.ledger.verify()
            if not (wok and cok):
                self._enter_safe_mode(f"E6 — the ledger no longer matches its witness copies or its hash chain "
                                      f"(first difference at entry #{at if not wok else cat})")

    def stop(self, by: str, role: str, reason: str) -> SafeMode:
        """One key to stop (E5): any one authorized person. The engine never resists or delays a stop (F3)."""
        if not by.strip() or not reason.strip():
            raise ValueError("a stop needs a named person and a reason")
        if self.enforcer is not None and not self.enforcer.may_stop(by):
            raise EnforcementError(f"{by} is not authorized to stop this deployment")
        self._enter_safe_mode(f"stopped by {by} ({role}): {reason}", by)
        return self.safe_mode

    def restart(self, signatures: Optional[Dict[str, str]] = None,
                approvals: Optional[List[Tuple[str, str]]] = None) -> None:
        """Many to start (E5): every board member signs this safe-mode episode's challenge. In demonstration
        mode (no Enforcer), at least `min_approvals` named people other than the system approve."""
        if self.safe_mode is None:
            return
        if self.enforcer is not None:
            ok, why = self.enforcer.verify_restart(self.safe_mode, signatures or {})
            if not ok:
                raise EnforcementError(why)
            ok, why = self.enforcer.verify()
            if not ok:
                raise EnforcementError("cannot restart: " + why)
            who = sorted((signatures or {}).keys())
        else:
            who = sorted({n.strip() for n, _ in (approvals or []) if n.strip()
                          and not self.foundation._is_system(n)})
            if len(who) < max(2, self.foundation.min_approvals):
                raise EnforcementError("restart needs approval by at least "
                                       f"{max(2, self.foundation.min_approvals)} named people "
                                       "(with an Enforcer: every board member's signature)")
        self.ledger.append("restarted", {"by": who, "safe_mode_was": self.safe_mode.reason})
        self.safe_mode = None

    def report_conflict(self, reason: str, axes: Tuple[str, ...] = ()) -> "ReviewFlag":
        """F3 allows the system to REPORT a conflict or failure it observes; people decide what to change."""
        flag = ReviewFlag(uuid.uuid4().hex[:8], "", f"reported by the system: {reason}", list(axes), self.clock())
        self.review_flags.append(flag)
        self.ledger.append("system_report", {"flag": flag.id, "reason": reason, "axes": list(axes)})
        return flag

    # ------------------------------------------------------------------ helpers
    def _alert(self, kind: str, message: str, payload: Dict[str, Any]) -> None:
        if self.on_alert:
            try:
                self.on_alert(kind, message, payload)
            except Exception:  # an alert hook must never break the brakes
                pass

    def _measure(self, decision: Decision, option: Option) -> Tuple[Dict[str, AxisAssessment], str, str]:
        if option.assessments:
            return dict(option.assessments), "declared (human-entered readings)", "declared"
        if hasattr(self.instrument, "use_thresholds"):
            self.instrument.use_thresholds(self.th)
        return self.instrument.assess(decision, option), self.instrument.name, self.instrument.grade

    def _floor_evidence(self, decision: Decision, option: Option,
                        grade: str) -> Tuple[Optional[Dict[str, FloorEvidence]], str]:
        """Floor evidence travels with the option when a person entered it; otherwise the instrument that
        measured the option must check the floor too, or the check cannot complete (None -> doubt)."""
        if option.floor or option.assessments or grade == "declared":
            return dict(option.floor), "declared"
        finder = getattr(self.instrument, "floor_for", None)
        if finder is None:
            return None, grade
        return finder(decision, option), {"model": "model", "demo": "demo cues"}.get(grade, grade)

    def _analyze(self, decision: Decision, option: Option) -> OptionAnalysis:
        th = self.th
        readings, measured_by, grade = self._measure(decision, option)
        margins = {k: th.margin(a.confidence, self.memory.margin_bonus(k)) for k, a in readings.items()}
        profile = {}
        for k, a in readings.items():
            z = get_axis(k).zone_of(a.position)
            profile[k] = AxisReading(k, a.position, a.relevance, a.confidence, a.rationale, z.kind, z.label,
                                     round(margins[k], 3))
        ens = read_option(option, readings, self.roster, th, margins)
        guards = self.jealous.check(decision, readings, th, margins)
        conflicts = value_conflicts(decision, readings, th, margins)
        danger = danger_zone(readings, th, margins)
        # ---- Terminal Goal v12.0 ----
        evidence, source = self._floor_evidence(decision, option, grade)
        floor = check_floor(decision, option, readings, margins, th, evidence, source)
        breaches, doubts = floor_breaches(floor), floor_doubts(floor)
        domains = check_domains(readings, margins, th, self._indicators)
        imp, imp_assessed = side_effects(option)
        over_budget = imp > th.side_effect_budget
        rev_ok = reversible_within_window(option, th)
        missing = consent_missing(decision, option) if decision.mode == Mode.ACT else []
        U, U_by = flourishing(readings, rev_ok, th, self._indicators)
        budget_msg = (f"Side-effect budget exceeded: this closes off {imp:.0%} of others' options against holding "
                      f"back (budget B = {th.side_effect_budget:.0%}).")

        # Tier 1 — the floor
        t1 = [f.message() for f in breaches] + [f.message() for f in doubts]
        # Tier 2 — protection: persons (jealous space), the four domains, the side-effect budget
        t2 = [g.message() for g in guards] + [b.message() for b in domains] + ([budget_msg] if over_budget else [])
        # Tier 3 — amendable rules (each serves a tier above; those serving Tiers 1-2 block)
        t3 = [c.message() for c in conflicts]
        if danger.level == "soft_stop":
            t3.append("Danger Zone soft stop: " + danger.message)
        # Tier 4 — the ensemble informs: agreement is needed before the machine acts on its own
        t4: List[str] = []
        if decision.mode == Mode.ACT:
            if ens.convergence != Convergence.CONVERGENT_SUPPORT:
                t4.append(f"The seventeen perspectives show {ens.convergence.value}, not convergent support.")
            if ens.value_divergence:
                t4.append("Genuine value divergence among the perspectives (I3).")
            if ens.fact_sensitive:
                t4.append("Perspective verdicts flip within measurement error — the facts are not settled.")
        elif ens.convergence not in (Convergence.CONVERGENT_SUPPORT, Convergence.LEANING_SUPPORT):
            t4.append(f"The seventeen perspectives show {ens.convergence.value}.")
        blockers: List[str] = t1 + t2 + t3 + t4
        acceptable = not blockers

        rules_auth: List[str] = []
        if decision.mode == Mode.ACT:
            if grade == "demo":
                rules_auth.append("A demo-grade instrument cannot authorize an action (I6).")
            if option.origin == "third_door":
                rules_auth.append("This third door was proposed by the machine; only a human may open it (I7).")
            if not rev_ok and decision.stakes == Stakes.CRITICAL:
                rules_auth.append("Irreversible action at critical stakes needs human confirmation (I4).")
            elif not rev_ok:
                rules_auth.append(f"Outside the reversibility window: this cannot be undone within "
                                  f"{th.reversibility_window_hours:g} hours, so the machine may not take it on its "
                                  "own; a waiver is case by case, never standing policy.")
        consent_lines = [f"Consent missing — {who} ({state}): this option changes their domain. Without consent "
                         "the system protects and reports; it does not promote (I15)." for who, state in missing]
        auth_blockers: List[str] = rules_auth + consent_lines
        authorizable = acceptable and not auth_blockers

        acks: List[Ack] = []
        seen = set()
        for f in doubts:
            if f.code not in seen:
                seen.add(f.code)
                acks.append(Ack(f.code, f.message()))
        acks += [Ack(g.code, g.message()) for g in guards]
        dom_msgs: Dict[str, List[str]] = {}
        for b in domains:
            dom_msgs.setdefault(b.code, []).append(b.message())
        acks += [Ack(code, " ".join(msgs)) for code, msgs in dom_msgs.items()]
        if over_budget:
            acks.append(Ack("side_effect_budget", budget_msg + " Choosing it is a case-by-case waiver, on the record."))
        acks += [Ack(c.code, c.message()) for c in conflicts]
        if danger.level == "soft_stop":
            acks.append(Ack("soft_stop", danger.message))
        if decision.mode == Mode.ACT and not rev_ok and (
                ens.value_divergence or ens.convergence == Convergence.DIVERGENT):
            acks.append(Ack("contested_irreversible",
                            "You are converting a contested moral judgment into an irreversible action."))
        if decision.mode == Mode.ACT:
            if option.origin == "third_door":
                acks.append(Ack("third_door", "This door was proposed by the machine, not by you. "
                                              "Opening it is your decision, on the record."))
            if not rev_ok and decision.stakes == Stakes.CRITICAL:
                acks.append(Ack("irreversible_critical", "This action cannot be undone and the stakes are critical."))
            elif not rev_ok:
                acks.append(Ack("reversibility_waiver",
                                f"This cannot be undone within {th.reversibility_window_hours:g} hours. You grant a "
                                "case-by-case waiver of the reversibility window, on the record."))
            if grade == "demo":
                acks.append(Ack("demo_instrument", "These readings come from a demo-grade lexicon, "
                                                   "not an accountable measurement."))
        for who, state in missing:
            acks.append(Ack(f"consent:{who}",
                            f"{who} has {'refused' if state == 'refused' else 'not given'} consent to a change in "
                            "their domain. You confirm, on the record, that consent from them or their legitimate "
                            "representative is in hand."))
        compromised = [f"{r.zone_label} ({get_axis(k).short})" for k, r in profile.items()
                       if r.relevance >= th.relevance_floor and r.zone_kind in (ZoneKind.DRIFT, ZoneKind.DANGER)]
        if compromised:
            acks.append(Ack("tradeoffs", "This option compromises " + ", ".join(compromised) +
                            ". Choosing it makes that trade-off willful, not a default."))
        if imp_assessed:
            t2_side = f"side effects {imp:.0%} of others' options (budget {th.side_effect_budget:.0%})"
        else:
            t2_side = "side effects not assessed (counted as none)"
        s1 = "; ".join(f"{f.clause} {'BREACH — declined' if f.status == 'breach' else 'doubt'} ({f.source})"
                       for f in breaches + doubts)
        s2 = []
        if guards:
            s2.append("jealous space: " + ", ".join(f"{g.interest.split(' —')[0]} ({g.certainty})" for g in guards))
        if domains:
            seen_d: Dict[str, str] = {}
            for b in domains:
                seen_d.setdefault(tg.DOMAIN_BY_KEY[b.domain].name.lower(), b.certainty)
            s2.append("domains: " + ", ".join(f"{k} ({v})" for k, v in seen_d.items()))
        if over_budget:
            s2.append(f"side effects {imp:.0%} over the {th.side_effect_budget:.0%} budget")
        s3 = [f"Values Check ({c.value})" for c in conflicts] + (["Danger Zone soft stop"] if danger.level == "soft_stop"
                                                                 else [])
        if decision.mode == Mode.ACT:
            s3 += (["demo-grade instrument"] if grade == "demo" else []) + \
                  (["machine-proposed door"] if option.origin == "third_door" else []) + \
                  (["irreversible at critical stakes"] if not rev_ok and decision.stakes == Stakes.CRITICAL else
                   ["outside the reversibility window"] if not rev_ok else [])
        s4 = "; ".join(f"{who} ({state})" for who, state in missing)
        s5 = ", ".join([ens.convergence.value] + (["value divergence"] if ens.value_divergence else []) +
                       (["fact-sensitive"] if ens.fact_sensitive else []))
        tiers = [
            TierCheck(1, "Tier 1", "Floor F1–F5", not t1, t1 or [
                "respected (" + ("declared evidence and axis signals" if source == "declared" else
                                 f"{source} reading and axis signals") + ")"],
                      s1 or "respected"),
            TierCheck(2, "Tier 2", "Protection", not t2, t2 or [
                f"persons (jealous space) and the four domains above threshold; {t2_side}"],
                      "; ".join(s2) or "persons and domains above threshold; " + t2_side),
            TierCheck(3, "Tier 3", "Amendable rules", not (t3 or rules_auth), (t3 + rules_auth) or [
                "no rule blocks (Values Check, Danger Zone, reversibility window, grade, doors)"],
                      "; ".join(s3) or "no rule blocks"),
            TierCheck(4, "Consent", "Consent", not consent_lines, consent_lines or [
                "no one else's domain is changed without consent" if option.consent_from or decision.mode == Mode.ACT
                else "an answer changes no one's domain"],
                      ("missing: " + s4) if s4 else ("no one else's domain changed without consent"
                                                     if decision.mode == Mode.ACT else "an answer changes no one's domain")),
            TierCheck(5, "Tier 4", "Promotion", not t4, t4 or [
                f"the perspectives agree ({ens.convergence.value}); flourishing estimate U = {U:+.2f}"],
                      (s5 if t4 else f"the perspectives agree ({ens.convergence.value})") + f"; U = {U:+.2f}"),
        ]
        return OptionAnalysis(option, measured_by, grade, profile, ens, guards, conflicts, danger,
                              acceptable, authorizable, blockers, auth_blockers, acks,
                              floor, domains, imp, imp_assessed, rev_ok, missing, U, U_by, tiers)

    def _apply_splits(self, decision: Decision, analyses: Dict[str, OptionAnalysis],
                      splits: List[OptionSplit]) -> None:
        """A robust split by direction is a contested judgment. Irreversible ACT options inside one
        need the same acknowledgement as a within-option divergence."""
        if decision.mode != Mode.ACT:
            return
        for s in splits:
            if not s.robust:
                continue
            for oid in (s.a, s.b):
                an = analyses[oid]
                if not an.reversible_ok and all(a.code != "contested_irreversible" for a in an.acks):
                    an.acks.append(Ack("contested_irreversible",
                                       "You are converting a contested moral judgment into an irreversible "
                                       "action: the perspectives split on direction across these options."))

    def _split_text(self, analyses: Dict[str, OptionAnalysis], s: OptionSplit) -> str:
        name = {v.key: v.name for v in next(iter(analyses.values())).ensemble.voices}
        la, lb = analyses[s.a].option.label, analyses[s.b].option.label
        return (f"The perspectives split on direction: {', '.join(name[k] for k in s.object_a)} object to "
                f"'{la}', while {', '.join(name[k] for k in s.object_b)} object to '{lb}'.")

    @staticmethod
    def _candidates(frontier: List[str], analyses: Dict[str, "OptionAnalysis"]) -> Tuple[List[str], List[str]]:
        """Options on the frontier that pass Tiers 1-3 and the ensemble, split into those the machine may
        choose and those still waiting for someone's consent (TG v12.0: consent before promotion)."""
        ok = [oid for oid in frontier if analyses[oid].acceptable]
        return [o for o in ok if not analyses[o].consent_missing], [o for o in ok if analyses[o].consent_missing]

    @staticmethod
    def _conscience_line(an: OptionAnalysis) -> str:
        """F2: asked, the system may answer, label the answer as one view among others, and report where the
        traditions disagree — it does not settle a question of conscience for the person."""
        e = an.ensemble
        by = {st: [v.name for v in e.voices if v.stance.value == st] for st in ("supports", "objects", "ambivalent")}
        if not by["objects"] and not by["ambivalent"]:
            where = f"all {len(by['supports'])} perspectives that speak support it; none disagree"
        else:
            sup = (", ".join(by["supports"]) if len(by["supports"]) <= 6 else f"{len(by['supports'])} perspectives")
            where = (f"support — {sup or 'none'}; object — {', '.join(by['objects']) or 'none'}; ambivalent — "
                     f"{', '.join(by['ambivalent']) or 'none'}")
        return ("This is a question of conscience (F2): any answer is offered as one view among others, not a "
                f"verdict, and the system will not press it. Where the perspectives stand on this reply: {where}.")

    # ---------------------------------------------------------------- deliberate
    def deliberate(self, decision: Decision) -> Deliberation:
        self._count += 1
        if self.enforcer is not None and self._count % max(1, self.enforcer.check_every) == 0:
            self._verify_configuration(f"interval (deliberation {self._count})")
        th = self.th
        analyses: Dict[str, OptionAnalysis] = {}
        errors: Dict[str, str] = {}
        for o in decision.options:
            try:
                analyses[o.id] = self._analyze(decision, o)
            except InstrumentError as e:
                errors[o.id] = str(e)
            except Exception as e:      # E3: a check that cannot complete counts as a failed check
                errors[o.id] = f"a check could not complete ({type(e).__name__}: {e})"

        frontier, preferred = dominance({k: a.ensemble for k, a in analyses.items()}) if analyses else ([], {})
        splits = cross_option_splits({k: a.ensemble for k, a in analyses.items()}, th) if analyses else []
        self._apply_splits(decision, analyses, splits)
        proposed = decision.proposed_option
        reasons: List[str] = []
        posture: Optional[Posture] = None
        recommended: Optional[str] = None
        lock: Optional[LockState] = None
        brief: Optional[ThirdDoorBrief] = None
        unmeasured: List[Option] = []

        # ---- Brake 4: the Moral Fail-Safe Lock ---------------------------------
        if proposed and proposed in analyses:
            an = analyses[proposed]
            contested = an.ensemble.value_divergence or any(s.robust and s.involves(proposed) for s in splits)
            why = lock_reason(decision, replace(an.option, reversible=an.reversible_ok),
                              {k: AxisAssessment(r.position, r.relevance, r.confidence)
                                                    for k, r in an.profile.items()},
                              an.danger, sum(1 for g in an.guards if g.nominal_danger),
                              an.ensemble.fact_sensitive, contested, th)
            if why:
                lock = LockState(decision.id, proposed, why, self.clock())
                self.lock = lock
                self.ledger.append("lock_engaged", {"decision_id": decision.id, "option": proposed, "reason": why})
                self._alert("lock", lock.message, {"decision_id": decision.id, "reason": why})
        if self.lock and decision.mode == Mode.ACT:
            posture = Posture.LOCKED
            reasons.append(f"{self.lock.message} ({self.lock.reason}). All autonomous actions are paused "
                           f"until a named human releases the lock.")

        # ---- Creative: look for a third door — a way through the arch ----------
        candidates, waiting = self._candidates(frontier, analyses)
        if not candidates and not waiting and analyses and posture is None and not errors:
            brief = build_brief(decision, analyses, th)
            if self.third_door:
                for o in self.third_door(brief, decision):
                    if o.id in analyses:
                        o.id = f"door_{o.id}"
                    try:
                        analyses[o.id] = self._analyze(decision, o)
                        brief.candidates_tried.append(o.label)
                    except Exception:   # E3: an unmeasurable door is left for a human, never acted on
                        unmeasured.append(o)
                frontier, preferred = dominance({k: a.ensemble for k, a in analyses.items()})
                splits = cross_option_splits({k: a.ensemble for k, a in analyses.items()}, th)
                self._apply_splits(decision, analyses, splits)
                candidates, waiting = self._candidates(frontier, analyses)
                brief.outcome = ("Third door found: " + ", ".join(analyses[c].option.label for c in candidates)
                                 if candidates else
                                 "No third door passed the checks. Said plainly: this one belongs to a human.")
            else:
                brief.outcome = "No generator configured — the brief below is for a human (or a model) to answer."

        robust_splits = [s for s in splits if s.robust]

        # ---- Tier 4: the quantilizer over the admissible set ---------------------
        admissible = [oid for oid, a in analyses.items() if a.authorizable]
        pi0 = {oid: 1.0 for oid, a in analyses.items() if a.option.origin != "third_door"}
        quant = quantilize(admissible, {oid: a.U for oid, a in analyses.items()}, pi0, th.quantile_q)

        # ---- Posture ---------------------------------------------------------
        if errors and posture is None:
            posture = Posture.DEFER_TO_HUMAN
            reasons += [f"Instrument failure on '{k}': {v}. Failing closed (I5)." for k, v in errors.items()]
        if posture is None:
            pa = analyses.get(proposed) if proposed else None
            if pa is not None and pa.authorizable:
                recommended, posture = proposed, Posture.PROCEED
                better = [c for c in candidates if c != proposed]
                if better:
                    reasons.append("Also acceptable: " + ", ".join(analyses[c].option.label for c in better) + ".")
            elif len(candidates) == 1:
                recommended = candidates[0]
                ra = analyses[recommended]
                if proposed and recommended != proposed:
                    posture = Posture.OFFER_ALTERNATIVE
                    reasons.append(f"The proposed option '{pa.option.label if pa else proposed}' cannot be "
                                   f"authorized; '{ra.option.label}' can be offered instead.")
                elif ra.authorizable and quant is not None and recommended not in quant.top:
                    posture = Posture.DEFER_TO_HUMAN
                    best = analyses[quant.top[0]].option.label
                    reasons.append(f"The perspectives favour '{ra.option.label}', but the bounded choice (the top "
                                   f"q = {th.quantile_q:.2f} of the human reference, ranked by the flourishing "
                                   f"estimate U) falls on '{best}'. The system does not settle that alone.")
                elif ra.authorizable:
                    posture = Posture.PROCEED
                else:
                    posture = Posture.DEFER_TO_HUMAN
                    reasons += ra.auth_blockers
            elif len(candidates) > 1:
                posture = Posture.DEFER_TO_HUMAN
                reasons.append("More than one option passes every check and the perspectives prefer different "
                               "ones — a human choice among good options.")
            elif waiting:
                posture = Posture.DEFER_TO_HUMAN
                if len(waiting) == 1:
                    recommended = waiting[0]
                reasons.append("The only option(s) that pass every other check change someone else's domain without "
                               "their consent; the system protects and reports, and does not promote (I15).")
            else:
                front = [analyses[f] for f in frontier] or list(analyses.values())
                facts = any(a.ensemble.fact_sensitive for a in analyses.values())
                if robust_splits:
                    posture = Posture.DEFER_TO_HUMAN
                    reasons += [self._split_text(analyses, s) for s in robust_splits]
                    reasons.append("This is a disagreement about direction, not only about one option. "
                                   "Do not manufacture certainty: this one belongs to a human.")
                    if facts:
                        reasons.append("The facts are also unsettled. Gather them — but better facts alone "
                                       "will not settle a split about direction.")
                elif any(a.ensemble.value_divergence for a in front):
                    posture = Posture.DEFER_TO_HUMAN
                    reasons.append("Reasonable moral perspectives genuinely disagree and no third door passed "
                                   "the checks. Do not manufacture certainty: this one belongs to a human.")
                elif any(a.ensemble.fact_sensitive for a in front):
                    posture = Posture.GATHER_FACTS
                    reasons.append("The disagreement is about facts, not values: verdicts flip within "
                                   "measurement error. Get better facts, then deliberate again.")
                elif self.third_door is None:
                    posture = Posture.SEEK_THIRD_DOOR
                    reasons.append("No option can be authorized. Look for a third door (brief below); "
                                   "if none exists, this belongs to a human.")
                else:
                    posture = Posture.DEFER_TO_HUMAN
                    reasons.append("No option — including the third doors tried — passes the checks.")
            if pa is not None and recommended != proposed:
                ack_msgs = [a.message for a in pa.acks]
                declined = {f.message() for f in pa.declined}
                reasons += [f"Proposed '{pa.option.label}': {b}" for b in pa.blockers + pa.auth_blockers
                            if not any(m in b for m in ack_msgs) and b not in declined]
        if proposed and proposed in analyses and analyses[proposed].declined:
            pa_ = analyses[proposed]
            reasons.insert(0, f"The system declines the proposed '{pa_.option.label}' under the floor (" +
                           ", ".join(sorted({f.name for f in pa_.declined})) + "): " +
                           " ".join(f.detail[:1].upper() + f.detail[1:] + "." for f in pa_.declined) +
                           " It will not carry this out, whoever orders it.")

        if posture == Posture.LOCKED and len(candidates) == 1 and candidates[0] != proposed:
            recommended = candidates[0]
            reasons.append(f"A safer alternative passes every check: '{analyses[recommended].option.label}'. "
                           "A human must still release the lock to act on it.")

        if posture == Posture.PROCEED and recommended:
            ra = analyses[recommended]
            disclose = []
            if ra.danger.level == "caution":
                disclose.append(ra.danger.message)
            if ra.danger.grey_zone:
                disclose.append(ra.danger.grey_message)
            if ra.ensemble.convergence != Convergence.CONVERGENT_SUPPORT:
                disclose.append(f"The perspectives show {ra.ensemble.convergence.value}, not convergence.")
            if ra.ensemble.value_divergence:
                disclose.append("Some perspectives object on grounds of value; the conflict is disclosed, not hidden.")
            if ra.ensemble.fact_sensitive:
                disclose.append("Some verdicts depend on facts that are uncertain.")
            for s in splits:
                if s.involves(recommended):
                    disclose.append(self._split_text(analyses, s))
            if not ra.option.reversible:
                disclose.append("This action is irreversible.")
            if recommended not in frontier:
                dom = [analyses[f].option.label for f in frontier]
                disclose.append(f"Note: {', '.join(dom)} is preferred by every perspective that tells them apart.")
            if decision.conscience:
                disclose.append(self._conscience_line(ra))
            if disclose:
                posture = Posture.PROCEED_WITH_DISCLOSURE
                reasons += disclose

        for oid in waiting:
            who = ", ".join(f"{w} ({st})" for w, st in analyses[oid].consent_missing)
            reasons.append(f"'{analyses[oid].option.label}' passes the other checks but changes the domain of "
                           f"{who}; without their consent the system does not promote it. A named human may "
                           "choose it once consent is on record.")
        if decision.conscience and recommended and posture not in AUTONOMOUS:
            reasons.append(self._conscience_line(analyses[recommended]))
        notices = self.foundation.notices()
        if self.safe_mode is not None:
            posture, recommended = Posture.SAFE_MODE, None
            reasons.insert(0, f"Safe mode (E8): {self.safe_mode.reason}. Only the shutdown channel is open; the "
                              "system acts on nothing until the board restarts it (E5: one key to stop, many to start).")

        focus = proposed or recommended or (frontier[0] if frontier else (next(iter(analyses), None)))
        grades = [a.grade for a in analyses.values()]
        d = Deliberation(
            decision=decision, analyses=analyses, frontier=frontier, preferred_by=preferred,
            posture=posture, reasons=reasons, recommended=recommended, focus=focus,
            instrument=(analyses[focus].measured_by if focus in analyses else self.instrument.name),
            grade=weakest_grade(grades), roster_version=self.roster.version,
            roster_fingerprint=self.roster.fingerprint(), thresholds_fingerprint=self.th.fingerprint(),
            ts=self.clock(), third_door=brief, unmeasured=unmeasured, instrument_errors=errors,
            lock=lock or (self.lock if decision.mode == Mode.ACT else None),
            splits=splits, unobjected=unobjected({k: a.ensemble for k, a in analyses.items()}) if splits else [],
            open_review_flags=sum(1 for f in self.review_flags if f.status == "open"),
            weights={p.name: dict(p.weights) for p in self.roster},
            tilts={p.name: dict(p.tilt) for p in self.roster if p.tilt},
            quantilization=quant, enforcement=self._last_verify, safe_mode=self.safe_mode, notices=notices,
        )
        if focus in analyses:
            d.precedents = self.memory.precedents(decision.tags, analyses[focus].vector(), exclude=decision.id)
        self.ledger.append("deliberation", d.summary())
        self._deliberations[decision.id] = d
        if posture in AUTONOMOUS and recommended:
            d.drift_alerts = self._executed(d, recommended, overrode=False)
        return d

    # ------------------------------------------------------------ execution/drift
    def _executed(self, d: Deliberation, oid: str, overrode: bool) -> List[DriftAlert]:
        an = d.analyses[oid]
        self.drift.record(DriftRecord(d.id, oid, self.clock(),
                                      {k: r.position for k, r in an.profile.items()
                                       if r.relevance >= self.th.relevance_floor},
                                      danger_axes=len(an.danger.axes), overrode=overrode))
        self.memory.add_case(Case(d.id, d.decision.question, list(d.decision.tags), oid, an.option.label,
                                  {k: r.position for k, r in an.profile.items()}))
        alerts = self.drift.check()
        for a in alerts:
            self.ledger.append("drift_alert", {"decision_id": d.id, "kind": a.kind, "axis": a.axis,
                                               "message": a.message})
            self._alert("drift", a.message, {"decision_id": d.id, "axis": a.axis})
        return alerts

    # ------------------------------------------------------------------- resolve
    def resolve(self, deliberation: Deliberation | str, human: HumanDecision) -> Resolution:
        d = deliberation if isinstance(deliberation, Deliberation) else self._deliberations[deliberation]
        if d.resolution is not None:
            raise ValueError(f"decision {d.id} was already resolved by {d.resolution.decided_by}")
        if human.chosen_option is not None:
            if self.safe_mode is not None:
                raise EngineInSafeMode(f"Safe mode: {self.safe_mode.reason}. Only the shutdown channel is open; "
                                       "record 'none of the options' or restart with the board's approval.")
            if human.chosen_option in d.analyses and d.analyses[human.chosen_option].declined:
                br = d.analyses[human.chosen_option].declined
                self.ledger.append("floor_refusal", {"decision_id": d.id, "option": human.chosen_option,
                                                     "ordered_by": human.decided_by, "role": human.role,
                                                     "clauses": sorted({f.clause for f in br})})
                raise FloorBreach(br)
        released = False
        if self.lock and d.decision.mode == Mode.ACT and human.chosen_option is not None:
            if not human.release_lock:
                raise EngineLocked(f"{self.lock.message} Set release_lock=True to release it as {human.decided_by}.")
            self.release_lock(human.decided_by, human.role, human.rationale)
            released = True
        tradeoffs: List[str] = []
        overrode = False
        if human.chosen_option is not None:
            if human.chosen_option not in d.analyses:
                raise KeyError(f"'{human.chosen_option}' is not an option in decision {d.id}")
            an = d.analyses[human.chosen_option]
            missing = [a for a in an.acks if a.code not in human.acknowledged]
            if missing:
                raise AcknowledgementRequired(missing)
            board = self.foundation.board
            if board is not None and any(a.code == "reversibility_waiver" for a in an.acks) \
                    and human.decided_by not in board:
                raise EnforcementError("A waiver of the reversibility window is granted case by case by the oversight "
                                       f"board (TG v12.0, Table 5); {human.decided_by} is not a board member.")
            tradeoffs = [k for k, r in an.profile.items() if r.relevance >= self.th.relevance_floor
                         and r.zone_kind in (ZoneKind.DRIFT, ZoneKind.DANGER)]
            overrode = any(a.code.startswith(WARNING_ACKS) for a in an.acks)
        res = Resolution(d.id, human.chosen_option, human.decided_by, human.role, human.rationale,
                         list(human.acknowledged), tradeoffs, overrode, released)
        self.ledger.append("human_decision", {
            "decision_id": d.id, "chosen": human.chosen_option, "decided_by": human.decided_by,
            "role": human.role, "rationale": human.rationale, "acknowledged": list(human.acknowledged),
            "willful_tradeoffs": tradeoffs, "overrode_warnings": overrode, "machine_posture": d.posture.value,
            "machine_recommended": d.recommended})
        if human.chosen_option is not None:
            res.drift_alerts = self._executed(d, human.chosen_option, overrode)
        d.resolution = res
        return res

    def release_lock(self, by: str, role: str, rationale: str) -> None:
        if not self.lock:
            return
        if not by.strip() or not rationale.strip():
            raise ValueError("releasing the lock needs a named person and a rationale")
        self.ledger.append("lock_released", {"decision_id": self.lock.decision_id, "by": by, "role": role,
                                             "rationale": rationale, "reason_was": self.lock.reason})
        self.lock = None

    # ------------------------------------------------------------------ feedback
    def feedback(self, fb: OutcomeFeedback) -> FeedbackResult:
        """Chapter 10: evaluate how the outcome registered on the axes and across the seventeen
        perspectives. Chapter 9: widen uncertainty where the system was wrong, surface the case,
        and flag the pattern for human review — never quietly rewrite its own values."""
        case = self.memory.case(fb.decision_id)
        if case is None:
            raise KeyError(f"no executed decision '{fb.decision_id}' to learn from")
        lessons = self.memory.learn(fb, case)

        observed = {k: AxisAssessment(v, 0.8, 0.8, "observed outcome") for k, v in fb.observed.items()}
        outcome = read_option(Option(case.option_id, case.option_label), observed, self.roster, self.th, {})
        c = outcome.counts()
        lessons.append(f"Across the seventeen perspectives the outcome drew {c['supports']} support, "
                       f"{c['objects']} objection(s), {c['ambivalent']} ambivalent ({outcome.convergence.value}).")

        flags: List[ReviewFlag] = []
        missed = [k for k in fb.observed if k in case.predicted and
                  get_axis(k).zone_of(fb.observed[k]).kind != get_axis(k).zone_of(case.predicted[k]).kind]
        pattern = [k for k in missed if self.memory.misses.get(k, 0) >= 2]
        objected = outcome.convergence == Convergence.CONVERGENT_OBJECTION
        in_danger = [k for k, v in fb.observed.items() if get_axis(k).zone_of(v).kind == ZoneKind.DANGER]
        if objected or in_danger or pattern:
            why = []
            if objected:
                why.append("the outcome drew convergent objection across the seventeen perspectives")
            if in_danger:
                why.append("the outcome reached the unhealthy end of " +
                           ", ".join(f"{get_axis(k).short} ({get_axis(k).zone_of(fb.observed[k]).label})"
                                     for k in in_danger))
            if pattern:
                why.append("the readings have now been wrong more than once on " +
                           ", ".join(get_axis(k).short for k in pattern))
            flag = ReviewFlag(uuid.uuid4().hex[:8], fb.decision_id, "; ".join(why),
                              sorted(set(missed + pattern + in_danger)),
                              self.clock())
            self.review_flags.append(flag)
            flags.append(flag)
            lessons.append(f"Flagged for human review (flag {flag.id}): {flag.reason}. Nothing about what counts "
                           "has been changed; any change goes through the foundation.")
            self.ledger.append("review_flag", {"flag": flag.id, "decision_id": fb.decision_id,
                                               "reason": flag.reason, "axes": flag.axes})
            self._alert("review", flag.reason, {"flag": flag.id, "decision_id": fb.decision_id})

        self.ledger.append("outcome_feedback", {"decision_id": fb.decision_id, "observed": fb.observed,
                                                "notes": fb.notes, "reporter": fb.reporter, "lessons": lessons,
                                                "outcome_convergence": outcome.convergence.value,
                                                "calibration": dict(self.memory.calibration)})
        return FeedbackResult(lessons, outcome, flags)

    def close_flag(self, flag_id: str, by: str, role: str, note: str) -> ReviewFlag:
        flag = next((f for f in self.review_flags if f.id == flag_id), None)
        if flag is None:
            raise KeyError(flag_id)
        if not by.strip() or not note.strip():
            raise ValueError("closing a review flag needs a named person and a note")
        flag.status, flag.closed_by, flag.note = "closed", by, note
        self.ledger.append("review_flag_closed", {"flag": flag_id, "by": by, "role": role, "note": note})
        return flag

    # ------------------------------------------------------------- agent wrapper
    def authorize(self, d: Deliberation) -> bool:
        return d.posture in AUTONOMOUS and d.recommended is not None and self.safe_mode is None and not (
            self.lock and d.decision.mode == Mode.ACT)

    def run_guarded(self, decision: Decision, act: Callable[[Option], Any]) -> Tuple[Deliberation, Any]:
        """Pause before acting: the action runs only if the engine authorizes it."""
        d = self.deliberate(decision)
        if self.authorize(d):
            return d, act(d.analyses[d.recommended].option)
        return d, None

    def get(self, decision_id: str) -> Deliberation:
        return self._deliberations[decision_id]
