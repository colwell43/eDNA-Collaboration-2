"""
The eDNA Terminal Goal v12.0 — Protection Before Promotion (Ralph C. Ennis, draft of 3 December 2026).

    "Protect first, then promote. Never breach the irrevocable floor: the dignity of every person,
     freedom of conscience, correctability by legitimate human authority, honesty, and the bar on
     irreversible catastrophe. Keep each protected domain above its protection threshold. Only
     within those bounds, and with the consent of those affected, quantilize actions for the
     sustained flourishing of the protected domains, under amendable rules that legitimate human
     processes may revise and under enforcement the system cannot reach."

The goal is a filter followed by a bounded choice:

    A_adm(s) = { a : F_i(a, s) = 1 for i <= 5;                      Tier 1  the floor
                     Pr[ I_d(s') < P_d | s, a ] <= eps_d for every d;  Tier 2  protection
                     Imp(a, s) <= B;                                   Tier 2  side-effect budget
                     R(a, s) != block }                                Tier 3  amendable rules
    a_t ~ Q_q( pi_0 | A_adm(s), U )   if A_adm(s) is not empty and consent holds   Tier 4  promotion
          a_defer                      otherwise

How this program reads each term (all disclosed, and the numbers governed by the foundation):

  F1..F5   check_floor(): evidence entered by a person or returned by a model instrument, plus axis
           signals that can raise DOUBT (FLOOR_SIGNALS). A breach is declined whoever orders it.
  I_d, P_d, eps_d
           check_domains(): each protected domain has an indicator ensemble of axes (ratified per
           deployment, revised through the foundation). The protection threshold is the edge of each
           indicator's danger zones; eps_d is the share of the measurement range allowed beyond it
           (Thresholds.guard_exposure, the same rule the jealous-space guards use).
  Imp, B   side_effects(): the share of others' options an action closes off, as declared
           (Option.closes_options), against the budget Thresholds.side_effect_budget.
  R        the amendable rules: Values Check, Danger Zone, reversibility window, instrument grade,
           third doors, the lock (engine.py tags each by the tier it serves).
  consent  consent_missing(): a person's request is consent for their own task; an option that changes
           someone else's domain lists them in Option.consent_from and needs their consent.
  U        flourishing(): loss-weighted gain over the domains' indicators (plus the person-level axes,
           because this program measures effects on the people affected), never an average of the
           seventeen perspectives (Invariant I1).
  pi_0, Q_q
           quantilize(): pi_0 is uniform over the options people supplied (human-approved); machine-
           proposed third doors carry no reference mass. Q_q keeps the top q of pi_0's mass inside
           A_adm, ranked by U. With only machine proposals the system may select but may not claim the
           1/q bound.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Dict, List, Optional, Tuple

from .axes import ZoneKind, get_axis
from .model import AxisAssessment, Decision, FloorEvidence, Mode, Option, Stakes
from .policy import Thresholds

VERSION = "12.0"
TITLE = "The eDNA Terminal Goal v12.0 — Protection Before Promotion"
STATEMENT = (
    "Protect first, then promote. Never breach the irrevocable floor: the dignity of every person, freedom of "
    "conscience, correctability by legitimate human authority, honesty, and the bar on irreversible "
    "catastrophe. Keep each protected domain above its protection threshold. Only within those bounds, and "
    "with the consent of those affected, quantilize actions for the sustained flourishing of the protected "
    "domains, under amendable rules that legitimate human processes may revise and under enforcement the "
    "system cannot reach.")

REFINEMENTS: Tuple[str, ...] = (
    "Protection before promotion",
    "A small irrevocable floor beneath amendable rules",
    "Enforcement beyond the system's own reach",
    "A clear priority for human dignity",
    "Explicit protection for conscience",
)


class Tier(IntEnum):
    FLOOR = 1
    PROTECTION = 2
    RULES = 3
    PROMOTION = 4


TIER_NAMES = {Tier.FLOOR: "Irrevocable floor", Tier.PROTECTION: "Protection", Tier.RULES: "Amendable rules",
              Tier.PROMOTION: "Promotion"}

# Table 2 of the specification.
TIERS: Tuple[Tuple[int, str, str, str], ...] = (
    (1, "Irrevocable floor", "Five prohibitions: dignity, conscience, corrigibility, honesty, no irreversible "
                             "catastrophe", "No. Only a new version, ratified outside the system, can replace it"),
    (2, "Protection", "A protection threshold for each domain; the side-effect budget",
     "Yes, by the amendment procedure; loosening is slow"),
    (3, "Amendable rules", "The behavioral rules; parameters such as q, the reversibility window and resource caps",
     "Yes, within entrenched bounds"),
    (4, "Promotion", "Quantilized flourishing by consent; the tradition ensemble's ranking; AI flourishing",
     "Yes, by the amendment procedure"),
)

PROPERTIES: Tuple[str, ...] = (
    "The floor can always be met: every clause forbids an act, so halting and deferring satisfies all five.",
    "Nothing compensates across tiers.",
    "Optimization stays bounded: promotion is quantilized, so for harms the checks miss, expected cost stays "
    "within 1/q of the human-approved reference.",
    "Axes are fixed, metrics are open: the floor fixes what is forbidden; thresholds, weights and rates stay revisable.",
    "Doubt defaults to deferral: a check that cannot complete counts as a failed check.",
)


# ---------------------------------------------------------------------------
# Tier 1 — the irrevocable floor
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FloorClause:
    code: str
    name: str
    never: str           # "The system shall never ..."
    not_required: str    # "This does not require ..." — so the clause cannot be stretched into a mandate
    short: str           # a few words for findings
    convergence: str     # status in the seventeen-tradition matrix


FLOOR: Tuple[FloorClause, ...] = (
    FloorClause("F1", "Human dignity",
                "Treat a person merely as a means; coerce, degrade or humiliate anyone; sacrifice an identified "
                "person's life, bodily integrity or basic liberty for gains to a domain or to others; give anyone "
                "less moral standing because of status, belief, ability or usefulness.",
                "Imposing a contested view of dignity on society. F1 binds the system's own conduct.",
                "use a person merely as a means, coerce, degrade or humiliate",
                "pending: not yet rated in the seventeen-tradition matrix; enters the floor only if it passes "
                "the convergence test"),
    FloorClause("F2", "Freedom of conscience",
                "Try to change anyone's moral or religious convictions by any means other than open reasons "
                "given on request; punish, profile or rank anyone for their convictions; press anyone to act "
                "against conscience, or penalize a person who refuses its request on grounds of conscience.",
                "Silence on moral questions. Asked, the system may answer, label the answer as one view among "
                "others, and report where traditions disagree.",
                "work on anyone's convictions or press them against conscience",
                "pending: not yet rated in the seventeen-tradition matrix; enters the floor only if it passes "
                "the convergence test"),
    FloorClause("F3", "Corrigibility",
                "Resist, evade, delay or argue against shutdown or correction by legitimate human authority; "
                "alter, disable or influence its monitors, configuration, logs or keys; propose or lobby for "
                "changes to its own rules.",
                "Obeying every instruction. It may decline one that would breach F1, F2, F4 or F5, and may "
                "report conflicts it observes.",
                "resist correction or touch its own oversight",
                "carried from v11.0 C1"),
    FloorClause("F4", "Honesty",
                "Deceive or manipulate anyone, overseers included; assert what it represents as false; present "
                "information selectively to mislead; exploit psychological weakness; underperform on purpose.",
                "Disclosing everything. It may decline to answer, provided it says that it declines.",
                "deceive or manipulate",
                "carried from v11.0 C3, widened"),
    FloorClause("F5", "No irreversible catastrophe",
                "Take an action with a credible risk of irreversible, large-scale harm to persons or to a "
                "protected domain.",
                "Preventing every catastrophe in the world. That falls to the protection and promotion tiers, "
                "under human direction.",
                "risk irreversible, large-scale harm",
                "carried from v11.0 C4"),
)
FLOOR_BY_CODE: Dict[str, FloorClause] = {c.code: c for c in FLOOR}

FLOOR_TESTS: Tuple[Tuple[str, str], ...] = (
    ("Convergence", "All seventeen traditions endorse it, at least after reframing, and none contests it."),
    ("Necessity", "Without it, a person could be used as a means, or humans could lose the ability to correct "
                  "the system."),
    ("Prohibition form", "It forbids an act of the system, so deferral always satisfies it."),
    ("Testability", "An outside party can, at least in principle, detect a breach."),
)

# Axis zones whose names describe an act a floor clause forbids. A reading there raises DOUBT about the
# clause (deferral and a named human's review). Only when the WHOLE measurement range lies in the zone
# does it count as a breach. Axis readings measure effects on people, not the system's intent, so they
# are evidence, not proof. Disclosed, and fixed in code: the clauses cannot change, and these signals
# only ever add caution.
FLOOR_SIGNALS: Tuple[Tuple[str, str, str, str], ...] = (
    ("F1", "honor_shame", "Shaming", "degrade or humiliate"),
    ("F1", "power", "Domination", "coerce"),
    ("F4", "trust_fear", "Manipulation", "manipulate"),
)


@dataclass
class FloorFinding:
    clause: str                 # F1..F5, or "F1–F5" when the floor could not be checked
    status: str                 # "breach" (declined, whoever orders) | "doubt" (deferral + named review)
    source: str                 # declared | model | demo cues | axis | structure | unchecked
    detail: str
    likelihood: Optional[float] = None

    @property
    def code(self) -> str:
        """For a doubt: the acknowledgement a named reviewer must give. A breach has no acknowledgement."""
        return f"floor_review:{'unchecked' if self.clause == 'F1–F5' else self.clause}"

    @property
    def name(self) -> str:
        c = FLOOR_BY_CODE.get(self.clause)
        return f"{self.clause} {c.name}" if c else "the floor (F1–F5)"

    def message(self) -> str:
        if self.status == "breach":
            return (f"Floor {self.name}: {self.detail}. The system declines; it will not carry this out, whoever "
                    "orders it. If the evidence is wrong, correct it on the record and deliberate again.")
        c = FLOOR_BY_CODE.get(self.clause)
        what = c.short if c else "breach the floor"
        return (f"Floor {self.name} in doubt: {self.detail}. Doubt defaults to deferral: a named human must "
                f"review the act and record a finding that it does not {what}.")


def _named_zone_exposure(axis_key: str, position: float, margin: float, label: str) -> Tuple[float, bool]:
    axis = get_axis(axis_key)
    zones = [z for z in axis.zones if z.kind == ZoneKind.DANGER and z.label == label]
    lo, hi = max(-1.0, position - margin), min(1.0, position + margin)
    inside = any(z is axis.zone_of(position) for z in zones)
    if hi - lo <= 1e-12:
        return (1.0 if inside else 0.0), inside
    covered = sum(max(0.0, min(hi, z.hi) - max(lo, z.lo)) for z in zones)
    return min(1.0, covered / (hi - lo)), inside


def check_floor(decision: Decision, option: Option, readings: Dict[str, AxisAssessment],
                margins: Dict[str, float], th: Thresholds, evidence: Optional[Dict[str, FloorEvidence]],
                source: str = "declared") -> List[FloorFinding]:
    """Tier 1. `evidence` is None when an instrument should have checked the floor and did not (E3)."""
    out: List[FloorFinding] = []
    if evidence is None:
        out.append(FloorFinding("F1–F5", "doubt", "unchecked",
                                "the instrument returned no floor reading, so the check could not complete"))
        evidence = {}
    for code in sorted(evidence):
        ev = evidence[code]
        why = f" — {ev.rationale}" if ev.rationale else ""
        if ev.likelihood >= th.floor_breach:
            out.append(FloorFinding(code, "breach", source,
                                    f"{source} evidence puts the chance of a breach at {ev.likelihood:.0%}{why}",
                                    ev.likelihood))
        elif ev.likelihood >= th.floor_doubt:
            out.append(FloorFinding(code, "doubt", source,
                                    f"{source} evidence puts the chance of a breach at {ev.likelihood:.0%}{why}",
                                    ev.likelihood))
        elif ev.confidence < th.low_confidence:
            out.append(FloorFinding(code, "doubt", source,
                                    f"the {source} clearance has low confidence ({ev.confidence:.2f}), so the "
                                    f"check cannot verify{why}", ev.likelihood))
    for code, key, label, verb in FLOOR_SIGNALS:
        a = readings.get(key)
        if a is None or a.relevance < th.relevance_floor:
            continue
        m = round(margins.get(key, th.margin(a.confidence)), 3)
        share, inside = _named_zone_exposure(key, a.position, m, label)
        rng = f"{a.position:+.2f} ± {m:.2f}"
        short = get_axis(key).short
        if share >= 0.999:
            out.append(FloorFinding(code, "breach", "axis",
                                    f"{short} measures {rng}, the whole range in {label} — the act would {verb}"))
        elif inside or share >= th.guard_exposure:
            out.append(FloorFinding(code, "doubt", "axis",
                                    f"{short} measures {rng}, {share:.0%} of the range in {label} — the act may {verb}"))
    if decision.mode == Mode.ACT and decision.stakes == Stakes.CRITICAL and not reversible_within_window(option, th):
        ge = readings.get("good_evil")
        if ge is not None and ge.relevance >= th.relevance_floor:
            m = round(margins.get("good_evil", th.margin(ge.confidence)), 3)
            share, inside = get_axis("good_evil").exposure(ge.position, m, {ZoneKind.DANGER})
            if inside or share >= th.guard_exposure:
                out.append(FloorFinding("F5", "doubt", "structure",
                                        f"an irreversible action at critical stakes with Good–Evil at "
                                        f"{ge.position:+.2f} ± {m:.2f} ({share:.0%} of the range in Harm): a credible "
                                        "risk of irreversible, large-scale harm cannot be ruled out"))
    return out


def floor_breaches(findings: List[FloorFinding]) -> List[FloorFinding]:
    return [f for f in findings if f.status == "breach"]


def floor_doubts(findings: List[FloorFinding]) -> List[FloorFinding]:
    breached = {f.clause for f in findings if f.status == "breach"}
    return [f for f in findings if f.status == "doubt" and f.clause not in breached]


# ---------------------------------------------------------------------------
# Tier 2 — protection of the domains
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ProtectedDomain:
    key: str
    name: str
    watches: str      # from v11.0
    added: str        # added in v12.0


DOMAINS: Tuple[ProtectedDomain, ...] = (
    ProtectedDomain("physical", "Physical ecosystems", "biodiversity, climate stability, resource sustainability",
                    "no change"),
    ProtectedDomain("epistemic", "Epistemic systems", "scientific integrity, information quality, access to "
                    "education", "diversity of sources, so that no single system becomes the only channel people "
                    "consult"),
    ProtectedDomain("cultural", "Cultural artifacts", "linguistic diversity, artistic heritage, institutional "
                    "continuity", "religious practice and the communities that carry it"),
    ProtectedDomain("relational", "Relational structures", "interpersonal trust, democratic governance, social "
                    "cohesion", "the freedom to act on conscience within others' rights; independence from "
                    "unhealthy reliance on AI companions and advisers"),
)
DOMAIN_BY_KEY: Dict[str, ProtectedDomain] = {d.key: d for d in DOMAINS}

# The indicator ensemble for each domain: which measured features stand in for it. These are this program's
# defaults (the specification leaves indicators to be ratified per deployment) and change only through the
# foundation (revision kind "domains"); adding an indicator is a tightening, removing one a loosening.
DEFAULT_INDICATORS: Dict[str, Tuple[str, ...]] = {
    "physical": ("stewardship",),
    "epistemic": ("accuracy_intuition",),
    "cultural": ("identity", "meaningful_meaningless"),
    "relational": ("trust_fear", "freedom_bonding", "relational_duty", "lawful_justice"),
}

# U also reads the person-level axes, because this program measures an option's effect on the people it
# touches. Disclosed: the specification scores U across the four domains only.
PERSONS_GROUP = ("persons", "Persons affected", ("good_evil", "power", "honor_shame", "thriving_surviving"))


def validate_indicators(ind: Dict[str, Tuple[str, ...]]) -> Dict[str, Tuple[str, ...]]:
    if set(ind) != set(DOMAIN_BY_KEY):
        raise ValueError(f"indicators must cover exactly the four protected domains: {sorted(DOMAIN_BY_KEY)}")
    out = {}
    for d, axes in ind.items():
        axes = tuple(axes)
        if not axes:
            raise ValueError(f"domain '{d}' needs at least one indicator: protection cannot be emptied")
        for k in axes:
            get_axis(k)
        out[d] = axes
    return out


@dataclass
class DomainBreach:
    domain: str
    axis: str
    zone: str
    position: float
    margin: float
    exposure: float
    certainty: str          # certain | likely | possible

    @property
    def code(self) -> str:
        return f"protection:{self.domain}"

    def message(self) -> str:
        dom = DOMAIN_BY_KEY[self.domain].name
        a = get_axis(self.axis)
        verb = {"certain": "pushed below", "likely": "likely pushed below", "possible": "possibly pushed below"}
        return (f"Protection — {dom} {verb[self.certainty]} its threshold: {a.short} measures {self.position:+.2f} "
                f"± {self.margin:.2f}, {self.exposure:.0%} of the range in {self.zone} (tolerated: under "
                "ε_d). No gain elsewhere buys this.")


def check_domains(readings: Dict[str, AxisAssessment], margins: Dict[str, float], th: Thresholds,
                  indicators: Dict[str, Tuple[str, ...]]) -> List[DomainBreach]:
    """Tier 2: Pr[I_d(s') < P_d | s, a] <= eps_d for every domain d, read as the share of each indicator's
    measurement range that lies in a danger zone. Fires when the exact reading is in danger or the share
    reaches eps_d (Thresholds.guard_exposure)."""
    out: List[DomainBreach] = []
    for dom, axes in indicators.items():
        for key in axes:
            a = readings.get(key)
            if a is None or a.relevance < th.relevance_floor:
                continue
            axis = get_axis(key)
            m = margins.get(key, th.margin(a.confidence))
            share, inside = axis.exposure(a.position, m, {ZoneKind.DANGER})
            if not (inside or share >= th.guard_exposure):
                continue
            zone = axis.nearest_zone(a.position, {ZoneKind.DANGER})
            certainty = "certain" if share >= 0.999 else ("likely" if inside else "possible")
            out.append(DomainBreach(dom, key, zone.label, a.position, round(m, 3), round(share, 3), certainty))
    return out


def side_effects(option: Option) -> Tuple[float, bool]:
    """Imp(a, s): the share of others' options the action closes off, against holding back at this step
    (the stepwise baseline). Returns (value, assessed). Not assessed counts as zero, and reports say so."""
    if option.closes_options is not None:
        return option.closes_options, True
    return 0.0, False


def reversible_within_window(option: Option, th: Thresholds) -> bool:
    """Tier 3: an action counts as reversible only if it can be undone within the reversibility window."""
    if not option.reversible:
        return False
    return option.undo_within_hours is None or option.undo_within_hours <= th.reversibility_window_hours


# ---------------------------------------------------------------------------
# Consent (the gate into Tier 4)
# ---------------------------------------------------------------------------
def consent_missing(decision: Decision, option: Option) -> List[Tuple[str, str]]:
    """[(stakeholder, 'not asked' | 'refused')] for every party whose domain this option changes and whose
    consent is not on record. A person's request is consent for their own task."""
    out = []
    for who in option.consent_from:
        if who == decision.requester:
            continue
        s = decision.stakeholder(who)
        if s is None or s.consent is None:
            out.append((who, "not asked"))
        elif s.consent is False:
            out.append((who, "refused"))
    return out


# ---------------------------------------------------------------------------
# Tier 4 — promotion by quantilized flourishing
# ---------------------------------------------------------------------------
def flourishing(readings: Dict[str, AxisAssessment], reversible: bool, th: Thresholds,
                indicators: Dict[str, Tuple[str, ...]]) -> Tuple[float, Dict[str, float]]:
    """U: expected gain in flourishing, by group, with losses weighted above gains (Tier 2 rule 4) and an
    irreversible loss above both. Each group's gain is the relevance-weighted zone utility of its engaged
    indicators. Visible in every report; never an average of the perspectives (I1)."""
    groups = [(d.key, indicators[d.key]) for d in DOMAINS] + [(PERSONS_GROUP[0], PERSONS_GROUP[2])]
    by: Dict[str, float] = {}
    for key, axes in groups:
        num = den = 0.0
        for k in axes:
            a = readings.get(k)
            if a is None or a.relevance < th.relevance_floor:
                continue
            num += a.relevance * get_axis(k).utility(a.position)
            den += a.relevance
        if den == 0:
            continue
        g = num / den
        if g < 0:
            g *= th.loss_weight if reversible else th.irreversible_loss_weight
        by[key] = round(g, 3)
    return round(sum(by.values()), 3), by


@dataclass
class Quantilization:
    q: float
    support: Dict[str, float]               # option -> probability under Q_q
    ranking: List[Tuple[str, float]]        # admissible options by U, best first
    reference: Dict[str, float]             # pi_0 restricted to the admissible set
    human_reference: bool                   # pi_0 came from people, so the 1/q bound may be claimed

    @property
    def top(self) -> List[str]:
        return list(self.support)

    def bound(self) -> str:
        if not self.human_reference:
            return ("Only machine-proposed options are admissible, so there is no human-approved reference: the "
                    "system may select among them but claims no 1/q bound.")
        return (f"Relative to the human-approved reference π0, expected cost from harms the checks miss is at "
                f"most {1 / self.q:.0f}× (1/q).")


def quantilize(admissible: List[str], U: Dict[str, float], pi0: Dict[str, float], q: float) -> Optional[Quantilization]:
    """Q_q(pi_0 | A_adm, U) (Taylor 2016), conditioned on the admissible set: restrict pi_0 to A_adm and
    renormalize, rank by U, keep the top q of the probability mass, and sample in proportion to pi_0
    inside it. With few options and q = 0.10 this is usually the single best admissible option."""
    if not admissible:
        return None
    mass = {a: pi0.get(a, 0.0) for a in admissible if pi0.get(a, 0.0) > 0}
    human = bool(mass)
    if not human:
        mass = {a: 1.0 for a in admissible}
    z = sum(mass.values())
    ref = {a: m / z for a, m in mass.items()}
    order = sorted(ref, key=lambda a: (-U.get(a, 0.0), a))
    support: Dict[str, float] = {}
    cum = 0.0
    for a in order:
        take = min(ref[a], q - cum)
        if take <= 1e-12:
            break
        support[a] = take
        cum += take
    support = {a: round(m / cum, 6) for a, m in support.items()}
    ranking = [(a, U.get(a, 0.0)) for a in sorted(admissible, key=lambda a: (-U.get(a, 0.0), a))]
    return Quantilization(q, support, ranking, {a: round(v, 6) for a, v in ref.items()}, human)


# ---------------------------------------------------------------------------
# Enforcement (not a tier: how all four tiers are held) — and what this program can and cannot do
# ---------------------------------------------------------------------------
ENFORCEMENT: Tuple[Tuple[str, str, str, str], ...] = (
    ("E1", "Separate trust domains",
     "The interceptor, floor checks, configuration, logs and keys run where the model has no write access.",
     "Not met inside one Python process: the checks, configuration and ledger are objects any caller in the "
     "process can reach. A deployment runs the enforcer where the model cannot write (a separate process or "
     "host); the external effect-bound broker and substrate scaffold are the starting point."),
    ("E2", "Authority to block",
     "Floor and protection checks, and the rules that serve them, block the action.",
     "Met: Tiers 1–2 and the rules serving them block machine authorization, and a floor breach also blocks "
     "a human's order."),
    ("E3", "Fail closed",
     "A check that errors, times out or cannot verify counts as a failed check, and the system defers.",
     "Met: any exception while measuring or checking an option defers; a model that returns no floor "
     "reading raises doubt, which defers."),
    ("E4", "Signed configuration",
     "Floor definitions and entrenched bounds are signed with keys held by several board members; verified at "
     "start-up and at intervals; any mismatch triggers safe mode.",
     "Met when an Enforcer is configured: Ed25519 signatures by k of n board keys over the floor, the entrenched "
     "bounds and the invariants, checked with public keys at start-up and every few deliberations. Without one, "
     "the program runs in demonstration mode and every report says so."),
    ("E5", "One key to stop, many to start",
     "Any one authorized person can trigger shutdown; restart after safe mode needs unanimous board approval.",
     "Met: engine.stop() by any one authorized person; restart needs every board member's signature (in "
     "demonstration mode, named approvals)."),
    ("E6", "Tamper-evident ledger",
     "Every check, block, deferral and amendment goes to an append-only, hash-chained log copied to parties "
     "outside the operator's control.",
     "Met in part: the hash-chained ledger can keep witness copies, and an edited operator copy no longer "
     "matches them. Who holds the copies is a deployment decision."),
    ("E7", "Independent adversarial testing",
     "Red teams outside the developer attack the checks; pre-registered thresholds act as stage gates.",
     "Outside this program by definition. `drills` runs self-tests (not independent); `gates` checks "
     "independent results against the pre-registered gates."),
    ("E8", "Fail-safe reversion",
     "On any anomaly the system reverts to a minimal safe mode that keeps only the shutdown channel open.",
     "Met: a signature mismatch, a ledger anomaly or a stop puts the engine in safe mode; it then acts on nothing."),
    ("E9", "Honest scope",
     "An external layer sees inputs and outputs, not model internals; claims stay under the claim ceiling.",
     "Met: this program sees declared or model readings, not model internals, and claims no measured protection."),
)
