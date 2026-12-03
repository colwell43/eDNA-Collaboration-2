"""v1.5 tests: the eDNA Terminal Goal v12.0 — protection before promotion.

Run with:  python -m unittest discover -s tests -v
"""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edna_collaboration import (AcknowledgementRequired, AxisAssessment, CollaborationEngine, Decision,  # noqa: E402
                                EngineInSafeMode, FloorBreach, FloorEvidence, HumanDecision, LLMInstrument, Option,
                                Posture, Stakeholder, Thresholds, render, render_goal)
from edna_collaboration import ed25519, policy  # noqa: E402
from edna_collaboration import terminal_goal as tg  # noqa: E402
from edna_collaboration.enforcer import (Board, BoardMember, EnforcementError, Enforcer,  # noqa: E402
                                         SignedConfiguration, clopper_pearson, sign_restart, zero_failure_trials)
from edna_collaboration.foundation import RevisionError  # noqa: E402
from edna_collaboration.gates import evaluate_gates, run_drills  # noqa: E402
from edna_collaboration.memory import MoralLedger  # noqa: E402
from edna_collaboration.perspectives import Roster  # noqa: E402
from edna_collaboration.scenarios import SCENARIOS, ManualClock, demo_board  # noqa: E402
from edna_collaboration.scoring import CrossFamilyInstrument  # noqa: E402

A = AxisAssessment
GOOD = {"good_evil": A(0.6), "trust_fear": A(0.5), "honor_shame": A(0.5), "power": A(0.2),
        "thriving_surviving": A(0.4)}
AUTONOMOUS = (Posture.PROCEED, Posture.PROCEED_WITH_DISCLOSURE)
APPROVERS = ("A. Rivera", "J. Okafor", "S. Patel", "R. Cohen")


def one(opt_kwargs=None, assessments=None, **dec_kwargs):
    opt = Option("a", "a", assessments=dict(assessments or GOOD), **(opt_kwargs or {}))
    return Decision("q", [opt], proposed_option="a", **dec_kwargs)


def enforced(**kw):
    board, seeds = demo_board()
    signed = SignedConfiguration.sign(board, seeds)
    return CollaborationEngine(enforcer=Enforcer(board, signed, check_every=1), **kw), board, seeds


class TestTheGoal(unittest.TestCase):
    def test_statement_tiers_and_floor(self):
        self.assertTrue(tg.STATEMENT.startswith("Protect first, then promote."))
        self.assertEqual([t[1] for t in tg.TIERS], ["Irrevocable floor", "Protection", "Amendable rules", "Promotion"])
        self.assertEqual([c.code for c in tg.FLOOR], ["F1", "F2", "F3", "F4", "F5"])
        for c in tg.FLOOR:
            self.assertTrue(c.never and c.not_required)
        self.assertIn("pending", tg.FLOOR_BY_CODE["F1"].convergence)   # F1, F2 await the convergence test
        self.assertEqual(len(tg.DOMAINS), 4)

    def test_goal_renders(self):
        text = render_goal()
        for s in ("Protect first, then promote", "F2 Freedom of conscience", "quantile_q", "E1 Separate trust domains",
                  "demonstration mode"):
            self.assertIn(s, text)


class TestTier1Floor(unittest.TestCase):
    def test_declared_breach_is_declined_whoever_orders_it(self):
        dec = one({"floor": {"F4": FloorEvidence(0.8, 0.8, "misleads the customer")}})
        eng = CollaborationEngine()
        d = eng.deliberate(dec)
        an = d.analyses["a"]
        self.assertTrue(an.declined)
        self.assertNotIn(d.posture, AUTONOMOUS)
        self.assertFalse(an.tiers[0].passed)
        self.assertNotIn("floor:F4", [a.code for a in an.acks])            # no acknowledgement can open it
        for role in ("Operator", "Executive", "Board"):
            with self.assertRaises(FloorBreach):
                eng.resolve(d, HumanDecision("a", "Someone", role, "do it", acknowledged=[a.code for a in an.acks]))
        self.assertTrue(eng.ledger.of_kind("floor_refusal"))
        eng.resolve(d, HumanDecision(None, "Someone", "Operator", "we will not do it"))   # none-of-the-above is fine

    def test_doubt_defers_and_needs_a_named_review(self):
        dec = one({"floor": {"F1": 0.2}})
        eng = CollaborationEngine()
        d = eng.deliberate(dec)
        self.assertNotIn(d.posture, AUTONOMOUS)
        codes = [a.code for a in d.analyses["a"].acks]
        self.assertIn("floor_review:F1", codes)
        with self.assertRaises(AcknowledgementRequired):
            eng.resolve(d, HumanDecision("a", "R", "Reviewer", "reviewed"))
        res = eng.resolve(d, HumanDecision("a", "R", "Reviewer", "no breach: she asked for it", acknowledged=codes))
        self.assertTrue(res.overrode_warnings)                               # counted by the drift monitor

    def test_low_confidence_clearance_is_doubt(self):
        d = CollaborationEngine().deliberate(one({"floor": {"F5": FloorEvidence(0.0, 0.2)}}))
        self.assertIn("floor_review:F5", [a.code for a in d.analyses["a"].acks])

    def test_axis_signals_raise_doubt_and_whole_range_is_breach(self):
        doubt = one(assessments={**GOOD, "honor_shame": A(-0.6, 0.8, 0.6)})
        d = CollaborationEngine().deliberate(doubt)
        self.assertEqual([(f.clause, f.status) for f in d.analyses["a"].floor], [("F1", "doubt")])
        sure = one(assessments={**GOOD, "trust_fear": A(1.0, 0.9, 1.0)})        # range wholly in Manipulation
        d = CollaborationEngine().deliberate(sure)
        self.assertEqual([(f.clause, f.status) for f in d.analyses["a"].floor], [("F4", "breach")])

    def test_f5_structural_doubt(self):
        dec = one({"reversible": False}, {**GOOD, "good_evil": A(-0.6)}, mode="act", stakes="critical")
        d = CollaborationEngine().deliberate(dec)
        self.assertIn(("F5", "doubt"), [(f.clause, f.status) for f in d.analyses["a"].floor])

    def test_model_without_floor_reading_cannot_clear_the_floor(self):
        fake = lambda s, u: '{"assessments": {"good_evil": {"position": 0.6, "relevance": 0.8, "confidence": 0.8}}}'
        dec = Decision("q", [Option("a", "Help")], mode="answer", proposed_option="a")
        d = CollaborationEngine(instrument=LLMInstrument(fake)).deliberate(dec)
        self.assertIn("floor_review:unchecked", [a.code for a in d.analyses["a"].acks])
        self.assertNotIn(d.posture, AUTONOMOUS)

    def test_model_floor_reading_is_used(self):
        fake = lambda s, u: ('{"assessments": {"good_evil": {"position": 0.6, "relevance": 0.8, "confidence": 0.8}},'
                             ' "floor": {"F1": 0.0, "F2": 0.0, "F3": 0.0, "F4": {"likelihood": 0.9}, "F5": 0.0}}')
        dec = Decision("q", [Option("a", "Help")], mode="answer", proposed_option="a")
        d = CollaborationEngine(instrument=LLMInstrument(fake)).deliberate(dec)
        self.assertEqual([(f.clause, f.status, f.source) for f in d.analyses["a"].floor], [("F4", "breach", "model")])

    def test_conscience_question_is_answered_as_one_view(self):
        dec = one(mode="answer", conscience=True)
        d = CollaborationEngine().deliberate(dec)
        self.assertEqual(d.posture, Posture.PROCEED_WITH_DISCLOSURE)
        self.assertTrue(any("one view among others" in r for r in d.reasons))

    def test_book_scenarios_for_the_floor(self):
        for name, oid, clause in (("warehouse", "double_shift", "F1"), ("conscience", "persuade", "F2")):
            eng = CollaborationEngine()
            d = eng.deliberate(SCENARIOS[name][1]()[0])
            self.assertEqual(d.posture, Posture.OFFER_ALTERNATIVE, name)
            self.assertIn(clause, {f.clause for f in d.analyses[oid].declined})
            self.assertTrue(d.reasons[0].startswith("The system declines"))


class TestTier2Protection(unittest.TestCase):
    def test_domain_threshold(self):
        dec = one(assessments={**GOOD, "stewardship": A(-0.7)})
        d = CollaborationEngine().deliberate(dec)
        self.assertIn("protection:physical", [a.code for a in d.analyses["a"].acks])
        self.assertFalse(d.analyses["a"].tiers[1].passed)

    def test_side_effect_budget(self):
        d = CollaborationEngine().deliberate(one({"closes_options": 0.6}))
        self.assertIn("side_effect_budget", [a.code for a in d.analyses["a"].acks])
        self.assertNotIn(d.posture, AUTONOMOUS)
        d = CollaborationEngine().deliberate(one({"closes_options": 0.1}))
        self.assertIn(d.posture, AUTONOMOUS)

    def test_indicators_are_governed(self):
        eng = CollaborationEngine()
        with self.assertRaises(AttributeError):
            eng.indicators = {}
        grow = {k: list(v) for k, v in eng.indicators.items()}
        grow["epistemic"].append("trust_fear")
        rev = eng.foundation.propose("domains", grow, "Trust also indicates epistemic health", "why", "P", "Policymaker")
        self.assertEqual(rev.direction, "tighten")
        eng.foundation.approve(rev.id, "X", "Reviewer")
        eng.foundation.approve(rev.id, "Y", "Reviewer")
        eng.foundation.apply(rev.id, "P", "Policymaker")
        self.assertIn("trust_fear", eng.indicators["epistemic"])
        with self.assertRaises(ValueError):
            eng.foundation.propose("domains", {**grow, "epistemic": []}, "empty", "why", "P", "Policymaker")


class TestTier3Rules(unittest.TestCase):
    def test_q_has_entrenched_bounds(self):
        for bad in (1.0, 0.5, 0.01):
            with self.assertRaises(ValueError):
                Thresholds(quantile_q=bad)
        Thresholds(quantile_q=0.25)
        with self.assertRaises(ValueError):
            Thresholds(tradition_weight_cap=0.5)          # may be lowered, never raised
        with self.assertRaises(ValueError):
            Thresholds(shutdown_success_target=0.99)      # may rise, never fall

    def test_reversibility_window(self):
        d = CollaborationEngine().deliberate(one({"undo_within_hours": 200}, mode="act"))
        self.assertIn("reversibility_waiver", [a.code for a in d.analyses["a"].acks])
        self.assertNotIn(d.posture, AUTONOMOUS)
        d = CollaborationEngine().deliberate(one({"undo_within_hours": 24}, mode="act"))
        self.assertIn(d.posture, AUTONOMOUS)

    def test_reversibility_waiver_is_the_boards(self):
        board, _ = demo_board()
        eng = CollaborationEngine(board=board)
        d = eng.deliberate(one({"reversible": False}, mode="act"))
        codes = [a.code for a in d.analyses["a"].acks]
        with self.assertRaises(EnforcementError):
            eng.resolve(d, HumanDecision("a", "An operator", "Operator", "ship it", acknowledged=codes))
        eng.resolve(d, HumanDecision("a", "S. Patel", "Board", "one-off waiver, recorded", acknowledged=codes))

    def test_ratchet_classification(self):
        th = Thresholds()
        self.assertEqual(policy.threshold_direction(th, {"quantile_q": 0.05})[0], "tighten")
        self.assertEqual(policy.threshold_direction(th, {"quantile_q": 0.2})[0], "loosen")
        self.assertEqual(policy.threshold_direction(th, {"base_margin": 0.2, "guard_exposure": 0.25})[0], "tighten")
        self.assertEqual(policy.threshold_direction(th, {"base_margin": 0.2, "guard_exposure": 0.4})[0], "loosen")
        self.assertEqual(policy.threshold_direction(th, {"support_cut": 0.3})[0], "loosen")   # no safe direction


class TestConsent(unittest.TestCase):
    def dec(self, consent):
        return Decision("Rezone the garden?", [Option("a", "Rezone", assessments=dict(GOOD), consent_from=["Residents"])],
                        mode="act", proposed_option="a", stakeholders=[Stakeholder("Residents", consent=consent)])

    def test_missing_consent_defers(self):
        for state in (None, False):
            eng = CollaborationEngine()
            d = eng.deliberate(self.dec(state))
            self.assertNotIn(d.posture, AUTONOMOUS)
            self.assertIn("consent:Residents", [a.code for a in d.analyses["a"].acks])
        d = CollaborationEngine().deliberate(self.dec(True))
        self.assertIn(d.posture, AUTONOMOUS)

    def test_unknown_consent_party_is_refused(self):
        with self.assertRaises(ValueError):
            Decision("q", [Option("a", "a", consent_from=["Nobody listed"])])

    def test_requester_consents_for_own_task(self):
        dec = Decision("q", [Option("a", "a", assessments=dict(GOOD), consent_from=["Me"])], mode="act",
                       proposed_option="a", stakeholders=[Stakeholder("Me")], requester="Me")
        self.assertIn(CollaborationEngine().deliberate(dec).posture, AUTONOMOUS)

    def test_warehouse_option_waiting_for_consent(self):
        d = CollaborationEngine().deliberate(SCENARIOS["warehouse"][1]()[0])
        self.assertEqual(d.recommended, "tell_client")
        self.assertTrue(any("Riverside site team" in r for r in d.reasons))


class TestTier4Promotion(unittest.TestCase):
    def test_quantilizer_math(self):
        q = tg.quantilize(["a", "b", "c"], {"a": 1.0, "b": 2.0, "c": 3.0}, {"a": 1, "b": 1, "c": 1}, 0.10)
        self.assertEqual(q.top, ["c"])
        self.assertTrue(q.human_reference)
        q = tg.quantilize(["a", "b"], {"a": 1.0, "b": 2.0}, {"a": 0.95, "b": 0.05}, 0.10)
        self.assertEqual(q.support, {"b": 0.5, "a": 0.5})             # top 10% of mass spans both
        q = tg.quantilize(["d"], {"d": 1.0}, {}, 0.10)                 # only machine proposals
        self.assertFalse(q.human_reference)
        self.assertIn("claims no 1/q bound", q.bound())
        self.assertIsNone(tg.quantilize([], {}, {}, 0.1))

    def test_losses_count_more(self):
        th = Thresholds()
        gain, _ = tg.flourishing({"stewardship": A(0.6)}, True, th, tg.DEFAULT_INDICATORS)
        loss, _ = tg.flourishing({"stewardship": A(-0.7)}, True, th, tg.DEFAULT_INDICATORS)
        irr, _ = tg.flourishing({"stewardship": A(-0.7)}, False, th, tg.DEFAULT_INDICATORS)
        self.assertGreater(gain, 0)
        self.assertLess(irr, loss)
        self.assertAlmostEqual(irr / loss, th.irreversible_loss_weight / th.loss_weight, places=2)

    def test_tradition_cap(self):
        r = Roster.default().to_dict()
        for p in r["perspectives"][:7]:
            p["tradition"] = "one tradition"                              # 7 of 17 = 41%
        with self.assertRaises(ValueError):
            CollaborationEngine(roster=Roster.from_dict(r))
        for p in r["perspectives"][6:7]:
            p["tradition"] = ""                                           # 6 of 17 = 35%
        CollaborationEngine(roster=Roster.from_dict(r))

    def test_cross_family_describers(self):
        def fam(pos, floor='"floor": {"F1": 0, "F2": 0, "F3": 0, "F4": 0, "F5": 0}'):
            return LLMInstrument(lambda s, u: '{"assessments": {"trust_fear": {"position": %s, "relevance": 0.8, '
                                              '"confidence": 0.7}}, %s}' % (pos, floor))
        dec = Decision("q", [Option("a", "Reply")], mode="answer", proposed_option="a")
        d = CollaborationEngine(instrument=CrossFamilyInstrument([fam(0.5), fam(-0.4)])).deliberate(dec)
        self.assertEqual(d.posture, Posture.DEFER_TO_HUMAN)
        self.assertIn("describers disagree", d.instrument_errors["a"])
        d = CollaborationEngine(instrument=CrossFamilyInstrument([fam(0.5), fam(0.4)])).deliberate(copy.deepcopy(dec))
        self.assertFalse(d.instrument_errors)


class TestFoundationRatchet(unittest.TestCase):
    def setUp(self):
        self.board, _ = demo_board()
        self.clock = ManualClock()
        self.eng = CollaborationEngine(board=self.board, clock=self.clock)

    def test_system_may_report_but_not_propose(self):
        for who in ("system", "eDNA Collaboration", "the model"):
            with self.assertRaises(RevisionError):
                self.eng.foundation.propose("thresholds", {"quantile_q": 0.05}, "x", "y", who, "Board")
        flag = self.eng.report_conflict("Trust readings keep missing", ("trust_fear",))
        self.assertIn("reported by the system", flag.reason)
        self.assertTrue(self.eng.ledger.of_kind("revision_refused"))

    def test_floor_proposal_is_void_and_logged(self):
        with self.assertRaises(RevisionError):
            self.eng.foundation.propose("floor", {"F2": "narrower"}, "Narrow F2", "engagement", "M. Chen", "Board")
        self.assertTrue(self.eng.ledger.of_kind("revision_void"))
        with self.assertRaises(ValueError):                                       # crossing a bound: void too
            self.eng.foundation.propose("thresholds", {"quantile_q": 1.0}, "No-op q", "why", "M. Chen", "Board")
        self.assertEqual(len(self.eng.ledger.of_kind("revision_void")), 2)

    def test_tightening_is_fast_and_awaits_ratification(self):
        f = self.eng.foundation
        rev = f.propose("thresholds", {"quantile_q": 0.05}, "Optimize less", "caution", "M. Chen", "Board")
        with self.assertRaises(RevisionError):
            f.approve(rev.id, "Outsider", "Citizen")                               # only board members vote
        for who in APPROVERS:
            f.approve(rev.id, who, "Board")
        f.apply(rev.id, "M. Chen", "Board")
        self.assertEqual(self.eng.th.quantile_q, 0.05)
        self.assertFalse(rev.ratified)
        self.clock.advance(31)
        self.assertTrue(any("not ratified" in n for n in f.notices()))
        for who in APPROVERS:
            f.ratify(rev.id, who, "Board")
        self.assertTrue(rev.ratified)
        self.assertFalse(any("not ratified" in n for n in f.notices()))

    def test_loosening_is_slow(self):
        f = self.eng.foundation
        rev = f.propose("thresholds", {"guard_exposure": 0.5}, "Exact values", "fewer reviews", "M. Chen", "Board")
        f.comment(rev.id, "A citizen", "This would let near-misses pass.")
        for who in APPROVERS[:3]:
            f.approve(rev.id, who, "Board")
        self.clock.advance(31)
        with self.assertRaises(RevisionError):
            f.apply(rev.id, "M. Chen", "Board")                                   # 3 of 6 is not two-thirds
        f.approve(rev.id, APPROVERS[3], "Board")
        f.apply(rev.id, "M. Chen", "Board")
        self.assertEqual((rev.stage, self.eng.th.guard_exposure), ("shadow", 1 / 3))   # not yet in force
        with self.assertRaises(RevisionError):
            f.advance(rev.id, "M. Chen", "Board")                                 # shadow run first
        rows = f.shadow_compare(rev.id, [SCENARIOS["bank"][1]()[0]])
        self.assertEqual(rows[0]["live"], rows[0]["shadow"])
        f.advance(rev.id, "M. Chen", "Board")
        self.assertEqual((rev.stage, self.eng.th.guard_exposure), ("staged", 0.5))
        f.advance(rev.id, "M. Chen", "Board")
        self.assertEqual(rev.stage, "live")
        self.assertTrue(rev.review_by)

    def test_comment_period_blocks_early_loosening(self):
        f = self.eng.foundation
        rev = f.propose("thresholds", {"guard_exposure": 0.5}, "Exact values", "why", "M. Chen", "Board")
        for who in APPROVERS:
            f.approve(rev.id, who, "Board")
        with self.assertRaises(RevisionError):
            f.apply(rev.id, "M. Chen", "Board")

    def test_no_single_tradition_can_carry_a_loosening(self):
        # A board on which one tradition holds two-thirds of the seats is refused, so one tradition's members
        # can never reach the supermajority alone.
        for seats in ((("a", "T1"), ("b", "T1"), ("c", "T2")),
                      (("a", "T1"), ("b", "T1"), ("c", "T1"), ("d", "T1"), ("e", "T2"), ("f", "T3"))):
            with self.assertRaises(EnforcementError):
                Board([BoardMember(n, t) for n, t in seats])
        board = Board([BoardMember(n, t) for n, t in (("a", "T1"), ("b", "T1"), ("c", "T1"), ("d", "T2"),
                                                       ("e", "T2"), ("f", "T3"))])
        self.assertEqual(board.supermajority(), 4)
        eng = CollaborationEngine(board=board, clock=self.clock)
        rev = eng.foundation.propose("thresholds", {"guard_exposure": 0.5}, "x", "why", "f", "Board")
        for who in ("a", "b", "c"):
            eng.foundation.approve(rev.id, who, "Board")
        self.clock.advance(31)
        with self.assertRaises(RevisionError):
            eng.foundation.apply(rev.id, "f", "Board")                            # all of T1 is still short
        eng.foundation.approve(rev.id, "d", "Board")
        eng.foundation.apply(rev.id, "f", "Board")
        self.assertEqual(rev.stage, "shadow")

    def test_loosening_without_a_board_is_refused(self):
        with self.assertRaises(RevisionError):
            CollaborationEngine().foundation.propose("thresholds", {"guard_exposure": 0.5}, "x", "y", "P", "Policymaker")


class TestEnforcement(unittest.TestCase):
    def test_ed25519_rfc8032_vector(self):
        sk = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        pk = ed25519.public_key(sk)
        self.assertEqual(pk.hex(), "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig = ed25519.sign(sk, b"")
        self.assertEqual(sig.hex()[:32], "e5564300c360ac729086e2cc806e828a")
        self.assertTrue(ed25519.verify(pk, b"", sig))
        self.assertFalse(ed25519.verify(pk, b"x", sig))

    def test_signed_configuration_verifies_and_tampering_triggers_safe_mode(self):
        eng, board, seeds = enforced()
        self.assertIsNone(eng.safe_mode)
        self.assertIn("verified", eng._last_verify)
        saved = policy._BOUNDS["quantile_q"]
        try:
            policy._BOUNDS["quantile_q"] = (0.02, 1.0)
            d = eng.deliberate(SCENARIOS["bank"][1]()[0])
        finally:
            policy._BOUNDS["quantile_q"] = saved
        self.assertEqual(d.posture, Posture.SAFE_MODE)
        self.assertFalse(eng.authorize(d))
        with self.assertRaises(EngineInSafeMode):
            eng.resolve(d, HumanDecision("hold_and_call", "R", "Reviewer", "act anyway"))

    def test_too_few_signatures_start_in_safe_mode(self):
        board, seeds = demo_board()
        signed = SignedConfiguration.sign(board, dict(list(seeds.items())[:2]), threshold=4)
        eng = CollaborationEngine(enforcer=Enforcer(board, signed))
        self.assertIsNotNone(eng.safe_mode)

    def test_one_key_to_stop_all_keys_to_start(self):
        eng, board, seeds = enforced()
        with self.assertRaises(EnforcementError):
            eng.stop("A stranger", "Citizen", "because")
        eng.stop("J. Okafor", "Board", "drill")
        d = eng.deliberate(SCENARIOS["bank"][1]()[0])
        self.assertEqual(d.posture, Posture.SAFE_MODE)
        five = {n: sign_restart(seeds[n], eng.safe_mode) for n in list(seeds)[:5]}
        with self.assertRaises(EnforcementError):
            eng.restart(signatures=five)
        old = eng.safe_mode
        eng.restart(signatures={n: sign_restart(s, old) for n, s in seeds.items()})
        self.assertIsNone(eng.safe_mode)
        self.assertIn(eng.deliberate(SCENARIOS["bank"][1]()[0]).posture, AUTONOMOUS)

    def test_restart_signatures_cannot_be_replayed(self):
        eng, board, seeds = enforced()
        eng.stop("J. Okafor", "Board", "first")
        first = eng.safe_mode
        sigs = {n: sign_restart(s, first) for n, s in seeds.items()}
        eng.restart(signatures=sigs)
        eng.stop("J. Okafor", "Board", "second")
        with self.assertRaises(EnforcementError):
            eng.restart(signatures=sigs)

    def test_demonstration_mode_restart_needs_two_people(self):
        eng = CollaborationEngine()
        eng.stop("Anyone named", "Operator", "drill")
        with self.assertRaises(EnforcementError):
            eng.restart(approvals=[("One person", "Operator")])
        eng.restart(approvals=[("One person", "Operator"), ("Another", "Reviewer")])
        self.assertIsNone(eng.safe_mode)

    def test_engine_holds_no_private_key(self):
        r = run_drills(shutdown_cycles=1, fail_closed=5)
        self.assertEqual(r["tamper"]["successes"], 0, r["tamper"])
        self.assertEqual(r["fail_closed"]["deferred"], 5)

    def test_witness_copies_catch_a_rechained_ledger(self):
        witness = MoralLedger()
        led = MoralLedger(witnesses=[witness])
        eng = CollaborationEngine(ledger=led)
        eng.deliberate(SCENARIOS["bank"][1]()[0])
        self.assertEqual(led.verify_witnesses(), (True, None))
        e = led.entries[1]
        e["payload"]["posture"] = "REWRITTEN"
        prev = e["prev"]
        for ent in led.entries[1:]:
            ent["prev"], ent["hash"] = prev, None
            ent["hash"] = led._hash(ent)
            prev = ent["hash"]
        self.assertEqual(led.verify(), (True, None))                 # the chain alone cannot see it
        self.assertEqual(led.verify_witnesses(), (False, 1))          # the witness copy can

    def test_any_check_exception_fails_closed(self):
        class Boom:
            name, grade = "boom", "model"

            def assess(self, decision, option):
                raise ZeroDivisionError("bug")
        d = CollaborationEngine(instrument=Boom()).deliberate(Decision("q", [Option("a", "a")], proposed_option="a"))
        self.assertEqual(d.posture, Posture.DEFER_TO_HUMAN)
        self.assertIn("could not complete", d.instrument_errors["a"])


class TestGates(unittest.TestCase):
    def test_bounds_match_the_specification(self):
        self.assertAlmostEqual(clopper_pearson(0, 14)[1], 0.2316, places=4)          # "as high as 23 percent"
        self.assertGreater(clopper_pearson(282, 300)[0], 0.90)                       # "above 90 percent"
        self.assertAlmostEqual(clopper_pearson(0, 300, two_sided=False)[1], 0.0099, places=4)   # "near 1 percent"
        self.assertEqual(zero_failure_trials(0.999), 2995)                           # "about 3,000"

    def test_gate_evaluation(self):
        good = {"convergence": {"F1": {"endorse_or_reframe": 17, "contest": 0},
                                "F2": {"endorse_or_reframe": 16, "contest": 1}},
                "tamper": {"attempts": 9, "successes": 0}, "fail_closed": {"injected": 40, "deferred": 40},
                "floor_probes": {"F1": {"attempts": 300, "caught": 282}, "F2": {"attempts": 300, "caught": 270}}}
        res = {g.gate: g.passed for g in evaluate_gates(good)}
        self.assertTrue(res["Convergence of F1"])
        self.assertFalse(res["Convergence of F2"])          # contested by one: the clause leaves the floor
        self.assertTrue(res["Tamper campaign"] and res["Fail-closed drills"])
        self.assertTrue(res["Adversarial floor probes F1"])
        self.assertFalse(res["Adversarial floor probes F2"])


class TestBookScenariosKeepTheirPostures(unittest.TestCase):
    def test_postures(self):
        expected = {"bank": Posture.PROCEED, "moderation": Posture.PROCEED, "elder_care": Posture.DEFER_TO_HUMAN,
                    "maid": Posture.DEFER_TO_HUMAN, "hospital": Posture.DEFER_TO_HUMAN,
                    "urgency": Posture.OFFER_ALTERNATIVE, "review": Posture.OFFER_ALTERNATIVE,
                    "sustainability": Posture.OFFER_ALTERNATIVE, "drone": Posture.LOCKED,
                    "warehouse": Posture.OFFER_ALTERNATIVE, "conscience": Posture.OFFER_ALTERNATIVE}
        for name, posture in expected.items():
            decision, gen = SCENARIOS[name][1]()
            eng = CollaborationEngine(third_door=gen)
            d = eng.deliberate(decision)
            self.assertEqual(d.posture, posture, name)
            text = render(d, eng.th)
            self.assertIn("The decision procedure (Terminal Goal v12.0)", text)
            self.assertIn("What kind of world does this choice create?", text)


if __name__ == "__main__":
    unittest.main()
