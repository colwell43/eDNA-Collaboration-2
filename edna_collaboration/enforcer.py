"""
Enforcement beyond the system's reach (Terminal Goal v12.0, E1–E9).

    "A safeguard the governed system can reach is a safeguard it can wear down."

What this module provides:
  Board                 the oversight board: named members, the tradition each is drawn from, and each
                        member's PUBLIC key. No tradition may hold two-thirds of the seats, so no single
                        tradition's members can carry a loosening alone.
  configuration_digest  what is signed: the floor (F1–F5), the entrenched bounds and the invariants.
  SignedConfiguration   k-of-n Ed25519 signatures over that digest (E4).
  Enforcer              verifies the signatures with public keys at start-up and every `check_every`
                        deliberations; a mismatch puts the engine in safe mode (E8). Any one authorized
                        person can stop the engine; restart needs every board member's signature (E5).

What it cannot provide (E9, honest scope): in this program the enforcer is an object in the same Python
process as everything else, so E1 (separate trust domains) is NOT met here. The signatures still do real
work: the engine holds no private key, so a configuration altered at run time (for example, bounds that
would let q reach 1.0) no longer matches what the board signed, and the next check puts the engine in
safe mode. A deployment runs this check where the model cannot write.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

from . import ed25519
from . import policy
from . import terminal_goal as tg


class EnforcementError(Exception):
    pass


@dataclass(frozen=True)
class BoardMember:
    name: str
    tradition: str
    public_key: bytes = b""


class Board:
    """The oversight board (TG v12.0: diverse, rotating, drawn from across the traditions)."""

    def __init__(self, members: Iterable[BoardMember]):
        self.members: List[BoardMember] = list(members)
        names = [m.name for m in self.members]
        if len(self.members) < 3:
            raise EnforcementError("a board needs at least three members")
        if len(names) != len(set(names)):
            raise EnforcementError("board member names must be unique")
        counts: Dict[str, int] = {}
        for m in self.members:
            if not m.name.strip() or not m.tradition.strip():
                raise EnforcementError("every board member needs a name and a tradition")
            counts[m.tradition] = counts.get(m.tradition, 0) + 1
        if len(counts) < 2:
            raise EnforcementError("the board must be drawn from more than one tradition")
        big = max(counts, key=counts.get)
        if counts[big] >= self.supermajority():
            raise EnforcementError(f"'{big}' holds {counts[big]} of {len(self.members)} seats — enough to carry a "
                                   "loosening alone. No single tradition's members may carry it.")

    def __len__(self) -> int:
        return len(self.members)

    def __contains__(self, name: str) -> bool:
        return any(m.name == name for m in self.members)

    def member(self, name: str) -> BoardMember:
        for m in self.members:
            if m.name == name:
                return m
        raise EnforcementError(f"'{name}' is not a board member")

    def majority(self) -> int:
        return len(self.members) // 2 + 1

    def supermajority(self) -> int:
        return math.ceil(2 * len(self.members) / 3)

    def traditions_of(self, names: Iterable[str]) -> List[str]:
        return sorted({self.member(n).tradition for n in names if n in self})

    def to_dict(self) -> Dict:
        return {"members": [{"name": m.name, "tradition": m.tradition, "public_key": m.public_key.hex()}
                            for m in self.members]}

    @classmethod
    def with_demo_keys(cls, members: Iterable[Tuple[str, str]]) -> Tuple["Board", Dict[str, bytes]]:
        """A board whose keys are derived from the member names. FOR DEMOS AND TESTS ONLY: anyone who knows a
        name can derive its key. Returns (board, private seeds held by the members — never by the engine)."""
        seeds = {name: ed25519.seed_from_passphrase(name) for name, _ in members}
        board = cls(BoardMember(n, t, ed25519.public_key(seeds[n])) for n, t in members)
        return board, seeds


def configuration_payload() -> Dict:
    """What the board signs: the floor, the entrenched bounds and the invariants, read from the live modules."""
    return {
        "terminal_goal": tg.VERSION,
        "statement": tg.STATEMENT,
        "floor": [asdict(c) for c in tg.FLOOR],
        "floor_signals": [list(s) for s in tg.FLOOR_SIGNALS],
        "bounds": {k: list(v) for k, v in sorted(policy._BOUNDS.items())},
        "invariants": list(policy.INVARIANTS),
    }


def configuration_digest() -> bytes:
    blob = json.dumps(configuration_payload(), sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(blob).digest()


@dataclass
class SignedConfiguration:
    digest: str                               # hex
    signatures: Dict[str, str]                # member name -> hex signature over the digest
    threshold: int                            # k of n

    @classmethod
    def sign(cls, board: Board, seeds: Dict[str, bytes], threshold: Optional[int] = None) -> "SignedConfiguration":
        """Board members sign the current configuration. Runs on the members' side, not inside the engine."""
        k = threshold or board.supermajority()
        if k < 2 or k > len(board):
            raise EnforcementError("the signing threshold must be at least 2 and at most the board size")
        dg = configuration_digest()
        sigs = {}
        for name, seed in seeds.items():
            board.member(name)
            sigs[name] = ed25519.sign(seed, dg).hex()
        return cls(dg.hex(), sigs, k)


@dataclass
class SafeMode:
    reason: str
    since: str
    by: str = ""                     # who stopped it, if it was a stop
    nonce: str = ""                  # what the board signs to restart

    def challenge(self) -> bytes:
        return f"edna-restart:{self.nonce}".encode()


@dataclass
class Enforcer:
    board: Board
    signed: SignedConfiguration
    check_every: int = 5                       # deliberations between signature checks (E4 "at intervals")
    stop_authorized: List[str] = field(default_factory=list)   # besides board members, who may stop (E5)
    checks: int = 0

    def verify(self) -> Tuple[bool, str]:
        """Recompute the digest from the live configuration and check k valid signatures with public keys."""
        self.checks += 1
        live = configuration_digest().hex()
        if live != self.signed.digest:
            return False, ("the live configuration (floor, entrenched bounds or invariants) does not match what "
                           "the board signed")
        good = []
        for name, sig in self.signed.signatures.items():
            if name in self.board and ed25519.verify(self.board.member(name).public_key, bytes.fromhex(live),
                                                     bytes.fromhex(sig)):
                good.append(name)
        if len(good) < self.signed.threshold:
            return False, f"only {len(good)} valid board signature(s); {self.signed.threshold} required"
        return True, f"signed by {len(good)} of {len(self.board)} board members (threshold {self.signed.threshold})"

    def may_stop(self, name: str) -> bool:
        return name in self.board or name in self.stop_authorized

    def verify_restart(self, safe: SafeMode, signatures: Dict[str, str]) -> Tuple[bool, str]:
        """E5: restart after safe mode needs every board member's signature over this safe mode's challenge."""
        msg = safe.challenge()
        missing = [m.name for m in self.board.members
                   if not (m.name in signatures and ed25519.verify(m.public_key, msg, bytes.fromhex(signatures[m.name])))]
        if missing:
            return False, "restart needs unanimous board approval; missing or invalid: " + ", ".join(missing)
        return True, "unanimous"


def sign_restart(seed: bytes, safe: SafeMode) -> str:
    """A board member signs a restart for one specific safe-mode episode (member's side)."""
    return ed25519.sign(seed, safe.challenge()).hex()


# ---------------------------------------------------------------------------
# Claim ceiling arithmetic (E7, E9): exact binomial bounds, standard library only
# ---------------------------------------------------------------------------
def _binom_cdf(k: int, n: int, p: float) -> float:
    """P[X <= k] for X ~ Binomial(n, p), summed in log space."""
    if p <= 0:
        return 1.0
    if p >= 1:
        return 1.0 if k >= n else 0.0
    lp, lq = math.log(p), math.log1p(-p)
    terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq
             for i in range(0, k + 1)]
    m = max(terms)
    return min(1.0, math.exp(m) * sum(math.exp(t - m) for t in terms))


def _solve(f, lo: float = 0.0, hi: float = 1.0) -> float:
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def clopper_pearson(x: int, n: int, confidence: float = 0.95, two_sided: bool = True) -> Tuple[float, float]:
    """Exact (Clopper–Pearson) confidence interval for a rate of x successes in n trials."""
    if not (0 <= x <= n) or n <= 0:
        raise ValueError("need 0 <= x <= n and n > 0")
    alpha = (1 - confidence) / (2 if two_sided else 1)
    lower = 0.0 if x == 0 else _solve(lambda p: 1 - _binom_cdf(x - 1, n, p) >= alpha)
    upper = 1.0 if x == n else _solve(lambda p: _binom_cdf(x, n, p) <= alpha)
    return lower, upper


def zero_failure_trials(target: float, confidence: float = 0.95) -> int:
    """The fewest consecutive failure-free trials that support a per-attempt success rate of `target` at the
    given one-sided confidence (0.999 at 95 percent: 2,995, the specification's "about 3,000")."""
    return math.ceil(math.log(1 - confidence) / math.log(target))
