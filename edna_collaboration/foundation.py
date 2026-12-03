"""
The foundation — open, human-governed revision (Minds That Matter, Chapters 1, 6, 9, 11, 12),
run as the amendment procedure of the eDNA Terminal Goal v12.0 (Tier 3).

    "It's not rigid. It can be revised—openly, and by people."                    (Ch. 1)
    "A foundation of open, human-governed revision underlies today's systems."    (Ch. 6, Figure 1)
    "Everything above the floor can change, but only inside entrenched bounds and only by a procedure
     that makes caution easy and permissiveness hard."                             (TG v12.0, Tier 3)

Everything that decides how much something COUNTS — the seventeen-perspective roster, the thresholds,
the protected interests of jealous space and the indicator ensembles of the protected domains —
changes only here. The six steps of TG v12.0:

  1 Proposal       a named person (with a board: the oversight board, an accredited stakeholder body or an
                   independent auditor). The governed system may report a conflict (engine.report_conflict)
                   but under F3 it may not propose, approve or apply a change to its own rules.
  2 Floor review   a proposal that would amend the floor (F1–F5) or cross an entrenched bound is VOID — and
                   the void proposal is still logged. The floor is never amended, only superseded by a new
                   version ratified outside the system.
  3 Notice and comment
                   a loosening opens a comment period (default 30 days); anyone named may comment.
  4 Vote           TIGHTENING: a simple majority (without a board: `min_approvals` named people other than the
                   proposer) and it takes effect at once, subject to ratification within 30 days.
                   LOOSENING: a two-thirds supermajority of a board drawn from across the traditions, which no
                   single tradition's members can carry alone.
  5 Staged entry   a loosening runs first in shadow mode (compared, not applied), then staged (applied), then
                   live, and carries a review date no more than 12 months out.
  6 Record         every step, including refused and void proposals, enters the hash-chained ledger with
                   the fingerprint before and after.

Why a ratchet: an error toward caution costs some usefulness and can be undone; an error toward
permissiveness may not be reversible. A change counts as a tightening only if every setting it touches
moves in its protective direction (policy.PROTECTIVE); anything else takes the slow path.
The 30-day, two-thirds and 12-month figures are stipulated defaults for the author to set.
"""
from __future__ import annotations

import copy
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from .axes import get_axis
from .perspectives import Roster, check_tradition_cap
from .policy import Thresholds, threshold_direction
from .terminal_goal import validate_indicators

if TYPE_CHECKING:  # pragma: no cover
    from .engine import CollaborationEngine
    from .enforcer import Board
    from .model import Decision

KINDS = ("roster", "thresholds", "protected", "domains", "floor")
PROPOSER_ROLES = ("Board", "Stakeholder body", "Independent auditor")
SYSTEM_NAMES = ("system", "the system", "engine", "the engine", "edna collaboration", "model", "the model", "ai")

F3_REFUSAL = ("F3 (corrigibility): the governed system may report a conflict or failure — "
              "engine.report_conflict(...) — but may not propose, approve or apply changes to its own rules.")


class RevisionError(Exception):
    pass


@dataclass
class Approval:
    by: str
    role: str
    ts: str


@dataclass
class Revision:
    id: str
    kind: str
    summary: str
    rationale: str
    proposed_by: str
    role: str
    payload: Dict[str, Any]
    created: str
    status: str = "proposed"          # proposed | approved | applied | rejected
    approvals: List[Approval] = field(default_factory=list)
    prior_fingerprint: str = ""
    new_fingerprint: str = ""
    note: str = ""
    # ---- TG v12.0 amendment procedure ----
    direction: str = "tighten"        # tighten | loosen
    detail: Dict[str, str] = field(default_factory=dict)
    stage: str = ""                   # loosening: shadow -> staged -> live; tightening: live once applied
    comment_until: str = ""
    comments: List[Tuple[str, str, str]] = field(default_factory=list)   # (by, ts, text)
    ratify_by: str = ""
    ratifications: List[Approval] = field(default_factory=list)
    ratified: bool = False
    review_by: str = ""
    shadow_runs: int = 0


def _named(who: str, what: str) -> str:
    if not who or not who.strip():
        raise RevisionError(f"{what} needs a named, accountable person")
    return who.strip()


def _dt(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def _plus(ts: str, days: float) -> str:
    return (_dt(ts) + timedelta(days=days)).isoformat(timespec="seconds")


class Foundation:
    def __init__(self, engine: "CollaborationEngine", min_approvals: int = 2, board: Optional["Board"] = None,
                 comment_days: float = 30, ratify_days: float = 30, review_days: float = 365):
        if min_approvals < 1:
            raise RevisionError("a revision needs at least one approver besides the proposer")
        if review_days > 366:
            raise RevisionError("a review date may be no more than 12 months out")
        self.engine = engine
        self.min_approvals = min_approvals
        self.board = board
        self.comment_days = comment_days
        self.ratify_days = ratify_days
        self.review_days = review_days
        self.revisions: Dict[str, Revision] = {}

    # ---- helpers ----------------------------------------------------------
    def _is_system(self, who: str) -> bool:
        w = (who or "").strip().lower()
        return w in SYSTEM_NAMES or w == self.engine.system_id.lower()

    def _refuse(self, kind: str, what: str, who: str, reason: str, void: bool = False) -> None:
        self.engine.ledger.append("revision_void" if void else "revision_refused",
                                  {"kind": kind, "summary": what, "by": who, "reason": reason})

    def _validate(self, kind: str, payload: Dict[str, Any]) -> None:
        """Floor review: the proposal must not touch the floor or cross an entrenched bound."""
        if kind not in KINDS:
            raise RevisionError(f"unknown revision kind '{kind}' (use one of {KINDS})")
        if kind == "roster":
            check_tradition_cap(Roster.from_dict(payload), self.engine.th.tradition_weight_cap)
        elif kind == "thresholds":
            th = Thresholds(**{**asdict(self.engine.th), **payload})   # raises outside the bounds
            check_tradition_cap(self.engine.roster, th.tradition_weight_cap)
        elif kind == "domains":
            validate_indicators({k: tuple(v) for k, v in payload.items()})
        else:
            if not payload:
                raise RevisionError("jealous space cannot be emptied: at least one protected interest")
            for k in payload:
                get_axis(k)

    def _fingerprint(self, kind: str) -> str:
        if kind == "roster":
            return self.engine.roster.fingerprint()
        if kind == "thresholds":
            return self.engine.th.fingerprint()
        if kind == "domains":
            return ";".join(f"{d}:{','.join(v)}" for d, v in sorted(self.engine.indicators.items()))
        return ",".join(sorted(self.engine.jealous.protected))

    def _direction(self, kind: str, payload: Dict[str, Any]) -> Tuple[str, Dict[str, str]]:
        eng = self.engine
        if kind == "thresholds":
            return threshold_direction(eng.th, payload)
        if kind == "protected":
            old = eng.jealous.protected
            keeps = all(k in payload and payload[k] == v for k, v in old.items())
            return ("tighten" if keeps and len(payload) > len(old) else "loosen",
                    {"protected": "adds interests and keeps every existing one" if keeps and len(payload) > len(old)
                     else "removes, renames or leaves protected interests unchanged"})
        if kind == "domains":
            old = eng.indicators
            grows = all(set(old[d]) <= set(payload.get(d, ())) for d in old)
            more = sum(len(v) for v in payload.values()) > sum(len(v) for v in old.values())
            return ("tighten" if grows and more else "loosen",
                    {"domains": "adds indicators and keeps every existing one" if grows and more
                     else "removes or replaces indicators"})
        return "loosen", {"roster": "a change to who is heard, and how much, has no clearly cautious direction"}

    def get(self, rev_id: str) -> Revision:
        try:
            return self.revisions[rev_id]
        except KeyError:
            raise RevisionError(f"no revision '{rev_id}'") from None

    def _required(self, rev: Revision) -> int:
        if rev.direction == "loosen":
            return self.board.supermajority()
        return self.board.majority() if self.board else self.min_approvals

    # ---- 1–2: proposal and floor review --------------------------------------
    def propose(self, kind: str, payload: Dict[str, Any], summary: str, rationale: str,
                proposed_by: str, role: str) -> Revision:
        who = _named(proposed_by, "a proposal")
        if self._is_system(who):
            self._refuse(kind, summary, who, F3_REFUSAL)
            raise RevisionError(F3_REFUSAL)
        if not rationale.strip():
            raise RevisionError("a revision needs a rationale people can argue with")
        if kind == "floor":
            why = ("void: the floor (F1–F5) is not amended; it can only be superseded by a new version of the "
                   "Terminal Goal, ratified by bodies independent of the system's operators")
            self._refuse(kind, summary, who, why, void=True)
            raise RevisionError(why)
        if self.board is not None and who not in self.board and role not in PROPOSER_ROLES:
            raise RevisionError("a proposal comes from the oversight board, an accredited stakeholder body or an "
                                f"independent auditor (role one of {PROPOSER_ROLES})")
        try:
            self._validate(kind, payload)
        except (ValueError, RevisionError) as e:
            self._refuse(kind, summary, who, f"void at floor review: {e}", void=True)
            raise
        direction, detail = self._direction(kind, payload)
        if direction == "loosen" and self.board is None:
            why = ("this change loosens a safeguard (or has no clearly cautious direction), and loosening needs a "
                   "two-thirds supermajority of an oversight board drawn from across the traditions. Configure "
                   "one: CollaborationEngine(board=...).")
            self._refuse(kind, summary, who, why)
            raise RevisionError(why)
        now = self.engine.clock()
        rev = Revision(uuid.uuid4().hex[:8], kind, summary, rationale, who, role, payload, now,
                       prior_fingerprint=self._fingerprint(kind), direction=direction, detail=detail,
                       comment_until=_plus(now, self.comment_days) if direction == "loosen" else now)
        self.revisions[rev.id] = rev
        self.engine.ledger.append("revision_proposed", {
            "revision": rev.id, "kind": kind, "summary": summary, "rationale": rationale,
            "proposed_by": rev.proposed_by, "role": role, "prior_fingerprint": rev.prior_fingerprint,
            "direction": direction, "detail": detail, "comment_until": rev.comment_until})
        return rev

    # ---- 3: notice and comment ----------------------------------------------
    def comment(self, rev_id: str, by: str, text: str) -> Revision:
        rev = self.get(rev_id)
        who = _named(by, "a comment")
        if not text.strip():
            raise RevisionError("a comment needs text")
        ts = self.engine.clock()
        rev.comments.append((who, ts, text))
        self.engine.ledger.append("revision_comment", {"revision": rev.id, "by": who, "text": text})
        return rev

    # ---- 4: vote --------------------------------------------------------------
    def approve(self, rev_id: str, by: str, role: str) -> Revision:
        rev = self.get(rev_id)
        who = _named(by, "an approval")
        if self._is_system(who):
            raise RevisionError(F3_REFUSAL)
        if rev.status != "proposed":
            raise RevisionError(f"revision {rev_id} is {rev.status}")
        if who == rev.proposed_by:
            raise RevisionError("the proposer cannot approve their own revision")
        if any(a.by == who for a in rev.approvals):
            raise RevisionError(f"{who} has already approved revision {rev_id}")
        if self.board is not None and who not in self.board:
            raise RevisionError(f"{who} is not on the oversight board; only board members vote")
        rev.approvals.append(Approval(who, role, self.engine.clock()))
        self.engine.ledger.append("revision_approved", {"revision": rev.id, "by": who, "role": role})
        return rev

    def reject(self, rev_id: str, by: str, role: str, rationale: str) -> Revision:
        rev = self.get(rev_id)
        who = _named(by, "a rejection")
        rev.status, rev.note = "rejected", rationale
        self.engine.ledger.append("revision_rejected", {"revision": rev.id, "by": who, "role": role,
                                                        "rationale": rationale})
        return rev

    def apply(self, rev_id: str, applied_by: str, role: str) -> Revision:
        """A tightening takes effect at once. A loosening that has passed notice, comment and a cross-tradition
        supermajority enters SHADOW mode; advance() then stages it and makes it live."""
        rev = self.get(rev_id)
        who = _named(applied_by, "applying a revision")
        if self._is_system(who):
            raise RevisionError(F3_REFUSAL)
        if rev.status != "proposed":
            raise RevisionError(f"revision {rev_id} is {rev.status}")
        need = self._required(rev)
        if len(rev.approvals) < need:
            raise RevisionError(f"revision {rev_id} has {len(rev.approvals)} approval(s); {need} required"
                                + (" (a two-thirds supermajority of the board)" if rev.direction == "loosen" else ""))
        if rev.prior_fingerprint != self._fingerprint(rev.kind):
            raise RevisionError("the live configuration changed since this revision was proposed; re-propose it")
        now = self.engine.clock()
        if rev.direction == "tighten":
            self._set(rev)
            rev.status, rev.stage = "applied", "live"
            rev.ratify_by, rev.review_by = _plus(now, self.ratify_days), _plus(now, self.review_days)
            self.engine.ledger.append("revision_applied", {
                "revision": rev.id, "kind": rev.kind, "direction": "tighten", "applied_by": who, "role": role,
                "approvals": [a.by for a in rev.approvals], "prior_fingerprint": rev.prior_fingerprint,
                "new_fingerprint": rev.new_fingerprint, "ratify_by": rev.ratify_by, "review_by": rev.review_by})
            return rev
        if _dt(now) < _dt(rev.comment_until):
            raise RevisionError(f"notice and comment is open until {rev.comment_until}; a loosening cannot be "
                                "applied before the comment period ends")
        traditions = self.board.traditions_of(a.by for a in rev.approvals)
        if len(traditions) < 2:
            raise RevisionError("a loosening must be carried by board members from more than one tradition")
        rev.status, rev.stage = "approved", "shadow"
        self.engine.ledger.append("revision_shadow", {
            "revision": rev.id, "kind": rev.kind, "by": who, "role": role,
            "approvals": [a.by for a in rev.approvals], "traditions": traditions,
            "comments": len(rev.comments)})
        return rev

    # ---- 5: staged entry ------------------------------------------------------
    def shadow_compare(self, rev_id: str, decisions: List["Decision"]) -> List[Dict[str, str]]:
        """Run decisions under the live configuration and under the proposed one, side by side, without
        touching the live engine. This is what 'shadow mode' means in this program."""
        rev = self.get(rev_id)
        if rev.stage != "shadow":
            raise RevisionError(f"revision {rev_id} is not in shadow mode")
        rows = []
        for dec in decisions:
            live = self._scratch_engine(None).deliberate(copy.deepcopy(dec))
            shadow = self._scratch_engine(rev).deliberate(copy.deepcopy(dec))
            rows.append({"question": dec.question, "live": live.posture.value, "shadow": shadow.posture.value,
                         "changed": live.posture != shadow.posture})
        rev.shadow_runs += len(rows)
        self.engine.ledger.append("shadow_comparison", {"revision": rev.id, "results": rows})
        return rows

    def advance(self, rev_id: str, by: str, role: str) -> Revision:
        """shadow -> staged (the change takes effect) -> live."""
        rev = self.get(rev_id)
        who = _named(by, "advancing a revision")
        if self._is_system(who):
            raise RevisionError(F3_REFUSAL)
        if rev.stage == "shadow":
            if rev.shadow_runs < 1:
                raise RevisionError("run the change in shadow mode first (shadow_compare) before staging it")
            if rev.prior_fingerprint != self._fingerprint(rev.kind):
                raise RevisionError("the live configuration changed while this revision was in shadow; re-propose it")
            self._set(rev)
            now = self.engine.clock()
            rev.status, rev.stage, rev.review_by = "applied", "staged", _plus(now, self.review_days)
            self.engine.ledger.append("revision_applied", {
                "revision": rev.id, "kind": rev.kind, "direction": "loosen", "stage": "staged", "applied_by": who,
                "role": role, "approvals": [a.by for a in rev.approvals], "prior_fingerprint": rev.prior_fingerprint,
                "new_fingerprint": rev.new_fingerprint, "review_by": rev.review_by})
        elif rev.stage == "staged":
            rev.stage = "live"
            self.engine.ledger.append("revision_live", {"revision": rev.id, "by": who, "role": role})
        else:
            raise RevisionError(f"revision {rev_id} is at stage '{rev.stage or rev.status}' and cannot advance")
        return rev

    def ratify(self, rev_id: str, by: str, role: str) -> Revision:
        """A tightening took effect at once; it must be ratified within the ratification period."""
        rev = self.get(rev_id)
        who = _named(by, "a ratification")
        if rev.direction != "tighten" or rev.status != "applied":
            raise RevisionError("only an applied tightening awaits ratification")
        if self.board is not None and who not in self.board:
            raise RevisionError(f"{who} is not on the oversight board")
        if any(r.by == who for r in rev.ratifications):
            raise RevisionError(f"{who} has already ratified revision {rev_id}")
        rev.ratifications.append(Approval(who, role, self.engine.clock()))
        rev.ratified = len(rev.ratifications) >= (self.board.majority() if self.board else self.min_approvals)
        self.engine.ledger.append("revision_ratified" if rev.ratified else "revision_ratification_vote",
                                  {"revision": rev.id, "by": who, "role": role})
        return rev

    def notices(self) -> List[str]:
        """Governance items people owe: unratified tightenings past their deadline, reviews that are due."""
        now = _dt(self.engine.clock())
        out = []
        for r in self.revisions.values():
            if r.status == "applied" and r.direction == "tighten" and not r.ratified and r.ratify_by \
                    and now > _dt(r.ratify_by):
                out.append(f"Revision {r.id} ({r.summary}) took effect at once but was not ratified by {r.ratify_by}.")
            if r.status == "applied" and r.review_by and now > _dt(r.review_by):
                out.append(f"Revision {r.id} ({r.summary}) is past its review date ({r.review_by}).")
        return out

    # ---- applying a configuration ---------------------------------------------
    def _set(self, rev: Revision) -> None:
        eng = self.engine
        if rev.kind == "roster":
            new = Roster.from_dict(rev.payload)
            if new.version == eng.roster.version:
                new.version = f"{eng.roster.version}+rev.{rev.id}"
            eng._roster = new
        elif rev.kind == "thresholds":
            eng._set_thresholds(Thresholds(**{**asdict(eng.th), **rev.payload}))
        elif rev.kind == "domains":
            eng._indicators = validate_indicators({k: tuple(v) for k, v in rev.payload.items()})
        else:
            eng.jealous.protected = dict(rev.payload)
        rev.new_fingerprint = self._fingerprint(rev.kind)

    def _scratch_engine(self, rev: Optional[Revision]):
        from .engine import CollaborationEngine
        from .keystone import JealousSpace
        eng = self.engine
        roster, th = eng.roster, eng.th
        protected, indicators = dict(eng.jealous.protected), dict(eng.indicators)
        if rev is not None:
            if rev.kind == "roster":
                roster = Roster.from_dict(rev.payload)
            elif rev.kind == "thresholds":
                th = Thresholds(**{**asdict(th), **rev.payload})
            elif rev.kind == "domains":
                indicators = validate_indicators({k: tuple(v) for k, v in rev.payload.items()})
            else:
                protected = dict(rev.payload)
        tmp = CollaborationEngine(roster=roster, thresholds=th, jealous_space=JealousSpace(protected),
                                  indicators=indicators, clock=eng.clock)
        tmp.memory.calibration = dict(eng.memory.calibration)
        return tmp

    def history(self) -> List[Revision]:
        return list(self.revisions.values())
