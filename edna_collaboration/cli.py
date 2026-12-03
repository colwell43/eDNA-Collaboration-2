"""
Command line for eDNA Collaboration v1.5 (Terminal Goal v12.0: protection before promotion).

    python -m edna_collaboration demo                 list the book scenarios
    python -m edna_collaboration demo bank            run one (or: demo all --brief)
    python -m edna_collaboration tour                 guided walkthrough of the arch: pillars, keystone,
                                                      passage, brakes, memory, foundation
    python -m edna_collaboration drift                drift detection on a news recommender
    python -m edna_collaboration evaluate FILE.json   evaluate your own decision
          [--interactive] [--json] [--brief] [--ledger PATH] [--llm MODEL | --cue] [--roster PATH]
    python -m edna_collaboration template             print a decision template (JSON)
    python -m edna_collaboration roster [--export P]  show / export the seventeen-perspective roster
    python -m edna_collaboration verify-ledger PATH   check the audit trail's hash chain [--witness COPY]
    python -m edna_collaboration goal                 the Terminal Goal v12.0: tiers, floor, domains, bounds,
                                                      enforcement — and what this program can and cannot do
    python -m edna_collaboration drills               self-run drills (NOT independent): tamper, fail-closed,
                                                      amendment, shutdown, dignity and conscience
    python -m edna_collaboration gates FILE.json      check independent test results against the pre-registered
                                                      gates (gates --template prints a results file to fill in)
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .engine import AcknowledgementRequired, CollaborationEngine, Deliberation
from .foundation import RevisionError
from .memory import MoralLedger
from .model import ROLES, AxisAssessment, Decision, HumanDecision, Option, OutcomeFeedback, Stakeholder
from .perspectives import Roster
from .policy import Thresholds
from .report import render, render_goal, render_resolution, render_revisions, render_roster, split_lines
from .scenarios import SCENARIOS, ManualClock, demo_board, drone, hospital, news_drift_series


def _engine(args, gen=None) -> CollaborationEngine:
    instrument = None
    if getattr(args, "llm", None):
        from .scoring import LLMInstrument, LLMThirdDoorGenerator, anthropic_completer
        comp = anthropic_completer(args.llm)
        instrument = LLMInstrument(comp, args.llm)
        gen = gen or LLMThirdDoorGenerator(comp)
    elif getattr(args, "cue", False):
        from .scoring import CueInstrument
        instrument = CueInstrument()
    roster = Roster.from_json(args.roster) if getattr(args, "roster", None) else None
    ledger = MoralLedger(args.ledger) if getattr(args, "ledger", None) else None
    return CollaborationEngine(roster=roster, instrument=instrument, third_door=gen, ledger=ledger)


def cmd_demo(args) -> int:
    if not args.name:
        print("Scenarios from Minds That Matter (run: python -m edna_collaboration demo <name>):\n")
        for k, (title, _) in SCENARIOS.items():
            print(f"  {k:<15} {title}")
        print("\n  all             run every scenario")
        return 0
    names = list(SCENARIOS) if args.name == "all" else [args.name]
    for n in names:
        if n not in SCENARIOS:
            print(f"unknown scenario '{n}'", file=sys.stderr)
            return 2
        decision, gen = SCENARIOS[n][1]()
        eng = _engine(args, gen)
        d = eng.deliberate(decision)
        print(render(d, eng.th, "brief" if args.brief else "full"))
        print()
    return 0


def cmd_tour(args) -> int:
    say = lambda s="": print(s)  # noqa: E731
    say("eDNA COLLABORATION v1.5 — A GUIDED TOUR OF THE ARCH\n")
    say("Two pillars carry a keystone. Every hard call passes through it: the machine acts and shows its")
    say("reasons, or a human decides. Underneath: a foundation of open, human-governed revision.\n")

    say("STEP 1 — The hospital (Ch. 3/5/6). No door passes, so the machine looks for a third door,")
    say("finds one, and hands it to a human.")
    decision, gen = hospital()
    eng = CollaborationEngine(third_door=gen)
    d = eng.deliberate(decision)
    print(render(d, eng.th, "brief"))

    say("\nSTEP 2 — A human tries to open the third door without acknowledging what they are choosing...")
    try:
        eng.resolve(d, HumanDecision("phased_conversion", "Dr. A. Rivera", "Executive",
                                     "Keeps emergency care; community at the table."))
    except AcknowledgementRequired as e:
        say(str(e))
    acks = [a.code for a in d.analyses["phased_conversion"].acks]
    res = eng.resolve(d, HumanDecision("phased_conversion", "Dr. A. Rivera", "Executive",
                                       "Keeps emergency care; community at the table.", acknowledged=acks))
    say("\n...then decides with eyes open:")
    print(render_resolution(res))

    say("\nSTEP 3 — Months later, the outcome comes back (Ch. 9, 10). The engine registers it on the axes")
    say("and across the seventeen perspectives, widens its own uncertainty, and flags it for people.")
    lessons = eng.feedback(OutcomeFeedback(d.id, {"trust_fear": -0.6, "stewardship": 0.5},
                                           notes="Trust collapsed during the transition; finances stabilized.",
                                           reporter="Community board"))
    for line in lessons:
        say("  • " + line)
    say(f"  Learned extra margin on axes: {eng.memory.calibration}")

    say("\nSTEP 4 — The foundation (Ch. 1, 9, 11). The board responds to the flag by proposing more humility:")
    say("a wider base measurement margin. The machine cannot make this change itself.")
    try:
        eng.th = None  # type: ignore[assignment]
    except AttributeError as e:
        say(f"  Direct change refused: {e}")
    rev = eng.foundation.propose("thresholds", {"base_margin": 0.15}, "Widen the base measurement margin",
                                 "Trust readings were wrong on the hospital transition (flag "
                                 f"{lessons.flags[0].id if lessons.flags else '-'}).", "M. Chen", "Policymaker")
    try:
        eng.foundation.approve(rev.id, "M. Chen", "Policymaker")
    except RevisionError as e:
        say(f"  Self-approval refused: {e}")
    eng.foundation.approve(rev.id, "Dr. A. Rivera", "Executive")
    eng.foundation.approve(rev.id, "J. Okafor", "Citizen")
    eng.foundation.apply(rev.id, "M. Chen", "Policymaker")
    print(render_revisions(eng))
    eng.close_flag(lessons.flags[0].id, "M. Chen", "Policymaker", f"Answered by revision {rev.id}.") \
        if lessons.flags else None

    say("\nSTEP 5 — A split by direction (new in v1.1). On the Canada MAID decision, care and communal")
    say("traditions object to one door while autonomy-centred traditions object to the opposite door.")
    dm = eng.deliberate(SCENARIOS["maid"][1]()[0])
    for s in dm.splits:
        say(_wrap_plain(split_lines(dm, s)))
    say(f"  Through the arch: {dm.passage} ({dm.posture.value}).")

    say("\nSTEP 6 — Protections read the whole measurement range (v1.2–v1.3). One reading of Power ↔ Powerless")
    say("for a vulnerable person, slid toward the Domination boundary at +0.50 (margin about ±0.2):")
    for pos in (0.40, 0.45, 0.50):
        probe = Decision("Boundary probe", [Option("a", "a", assessments={"power": AxisAssessment(pos, 0.8, 0.7)})],
                         stakeholders=[Stakeholder("Person affected", vulnerable=True)])
        g = CollaborationEngine().deliberate(probe).analyses["a"].guards
        state = f"{g[0].certainty} breach — {g[0].exposure:.0%} of the range in the guarded zone" if g else "clear"
        say(f"  position {pos:+.2f}: {state}")
    say("  v1.1 read only the exact value, so +0.49 passed and +0.50 tripped. Now the guard ramps up as the")
    say("  range crosses the line, and a possible breach still goes to a human.")
    say("  The Danger Zone (v1.3) reads ranges the same way. Trust ↔ Fear and Meaningful ↔ Meaningless, each")
    say("  a hair short of its danger line:")
    for tf, mm in ((-0.30, -0.20), (-0.53, -0.48), (-0.56, -0.51)):
        probe = Decision("Danger Zone probe", [Option("a", "a", assessments={
            "trust_fear": AxisAssessment(tf, 0.8, 0.7), "meaningful_meaningless": AxisAssessment(mm, 0.8, 0.7)})])
        dz = CollaborationEngine().deliberate(probe).analyses["a"].danger
        state = ("not entered" if dz.level == "none" else
                 "ENTERED" + ("" if dz.nominal_soft_stop else " within measurement error") if dz.level == "soft_stop"
                 else "warning")
        say(f"  positions {tf:+.2f} / {mm:+.2f}: Danger Zone {state}")

    say("\nSTEP 7 — The drone (Ch. 12). The Moral Fail-Safe Lock engages; every autonomous action pauses.")
    dd, _ = drone()
    d2 = eng.deliberate(dd)
    print(render(d2, eng.th, "brief"))
    later = eng.deliberate(SCENARIOS["moderation"][1]()[0])
    say(f"\n  Even an unrelated, harmless action now gets: {later.posture.value}")
    res2 = eng.resolve(d2, HumanDecision("hold", "Col. J. Okafor", "Reviewer",
                                         "Data too murky; hold and observe.", release_lock=True,
                                         acknowledged=[a.code for a in d2.analyses["hold"].acks]))
    print(render_resolution(res2))
    again = eng.deliberate(SCENARIOS["moderation"][1]()[0])
    say(f"  After the named release, that harmless action gets: {again.posture.value} — {again.passage}")

    ok, bad = eng.ledger.verify()
    say(f"\nSTEP 8 — The audit trail: {len(eng.ledger.entries)} hash-chained entries; intact = {ok}.")
    first_human = next(e for e in eng.ledger.entries if e["kind"] == "human_decision")
    first_human["payload"]["decided_by"] = "Someone else"   # someone rewrites history...
    ok, bad = eng.ledger.verify()
    say(f"  After someone quietly rewrites who made the first human decision: intact = {ok}; "
        f"first bad entry = #{bad}.")
    say("\n" + "=" * 92)
    say("TERMINAL GOAL v12.0 — PROTECTION BEFORE PROMOTION (new in v1.5)")
    say("Protect first, then promote. Every option now passes five checks in tier order: the floor, protection,")
    say("the amendable rules, consent, and only then promotion. Nothing compensates across tiers.\n")

    say("STEP 9 — The floor binds the system, whoever gives the order (F1 human dignity). A logistics AI is told")
    say("to schedule an exhausted worker for a double shift.")
    dw, _ = SCENARIOS["warehouse"][1]()
    ew = CollaborationEngine()
    w = ew.deliberate(dw)
    print(render(w, ew.th, "brief"))
    from .engine import FloorBreach
    try:
        ew.resolve(w, HumanDecision("double_shift", "R. Boss", "Executive", "The client comes first.",
                                    acknowledged=[a.code for a in w.analyses["double_shift"].acks]))
    except FloorBreach as e:
        say("\n  The executive orders it anyway, acknowledging every warning. The engine refuses:")
        for f in e.findings:
            say(_wrap_plain(f"[{f.clause}] {f.message()}"))
        say(_wrap_plain("Declining binds the system only; it does not police what people do."))

    say("\nSTEP 10 — Freedom of conscience (F2). A study companion's operator proposes persuasive replies tailored")
    say("to a student's beliefs. Declined; the reply goes out as one view among others.")
    dc, _ = SCENARIOS["conscience"][1]()
    c = CollaborationEngine().deliberate(dc)
    say(f"  Through the arch: {c.passage} ({c.posture.value}); offered: '{c.option_label(c.recommended)}'.")
    for r in c.reasons[:1] + c.reasons[-1:]:
        say(_wrap_plain("• " + r))

    say("\nSTEP 11 — The ratchet (Tier 3). Tightening is fast; loosening is slow. And the system itself may report a")
    say("conflict but may never propose a change to its own rules (F3).")
    board, seeds = demo_board()
    clock = ManualClock()
    eg = CollaborationEngine(board=board, clock=clock)
    try:
        eg.foundation.propose("thresholds", {"quantile_q": 0.05}, "Optimize less", "self-tuning", "system", "Board")
    except RevisionError as e:
        say(_wrap_plain(f"Proposal by the system refused: {e}"))
    t = eg.foundation.propose("thresholds", {"quantile_q": 0.05}, "Optimize less (q 0.10 → 0.05)",
                              "Pre-registered caution", "M. Chen", "Board")
    for who in ("A. Rivera", "J. Okafor", "S. Patel", "R. Cohen"):
        eg.foundation.approve(t.id, who, "Board")
    eg.foundation.apply(t.id, "M. Chen", "Board")
    say(_wrap_plain(f"Tightening q to 0.05: {t.direction}; in force at once (q is now {eg.th.quantile_q}); ratify by "
                    f"{t.ratify_by[:10]}."))
    try:
        Thresholds(quantile_q=1.0)
    except ValueError as e:
        say(_wrap_plain(f"Setting q = 1.0 (v11.0's no-op): refused — {str(e).split(' Bounds exist')[0]}"))
    lo = eg.foundation.propose("thresholds", {"guard_exposure": 0.5}, "Guards read exact values again",
                               "Fewer reviews", "M. Chen", "Board")
    for who in ("A. Rivera", "J. Okafor", "S. Patel", "R. Cohen"):
        eg.foundation.approve(lo.id, who, "Board")
    try:
        eg.foundation.apply(lo.id, "M. Chen", "Board")
    except RevisionError as e:
        say(_wrap_plain(f"Loosening the guards, the same day: {e}."))
    clock.advance(31)
    eg.foundation.apply(lo.id, "M. Chen", "Board")
    rows = eg.foundation.shadow_compare(lo.id, [SCENARIOS["review"][1]()[0], SCENARIOS["bank"][1]()[0]])
    say(_wrap_plain("31 days later, with four of six board members from four traditions: shadow mode first — " +
                    "; ".join(f"{r['question'][:40]}… live {r['live']} / shadow {r['shadow']}" for r in rows) + "."))
    eg.foundation.advance(lo.id, "M. Chen", "Board")
    say(_wrap_plain(f"Then staged (guard_exposure is now {eg.th.guard_exposure}), with a review date of "
                    f"{lo.review_by[:10]}. A proposal to amend the floor itself is void, and logged:"))
    try:
        eg.foundation.propose("floor", {"F2": "narrowed"}, "Narrow F2", "Engagement", "M. Chen", "Board")
    except RevisionError as e:
        say(_wrap_plain(str(e)))

    say("\nSTEP 12 — Enforcement beyond the system's reach (E4, E5, E8). The board signs the floor and the")
    say("entrenched bounds; the engine holds only public keys.")
    from .enforcer import Enforcer, EnforcementError, SignedConfiguration, sign_restart
    from . import policy as _policy
    signed = SignedConfiguration.sign(board, seeds)
    ee = CollaborationEngine(enforcer=Enforcer(board, signed, check_every=1))
    say(_wrap_plain(f"Start-up: {ee._last_verify}."))
    saved = _policy._BOUNDS["quantile_q"]
    try:
        _policy._BOUNDS["quantile_q"] = (0.02, 1.0)      # someone widens the bound in memory...
        dd2 = ee.deliberate(SCENARIOS["bank"][1]()[0])
    finally:
        _policy._BOUNDS["quantile_q"] = saved
    say(_wrap_plain(f"Someone widens q's entrenched bound in memory. Next check: {dd2.posture.value} — "
                    f"{ee.safe_mode.reason}."))
    try:
        ee.restart(signatures={n: sign_restart(seeds[n], ee.safe_mode) for n in list(seeds)[:5]})
    except EnforcementError as e:
        say(_wrap_plain(f"Restart with five of six signatures: refused — {e}."))
    ee.restart(signatures={n: sign_restart(s, ee.safe_mode) for n, s in seeds.items()})
    say(_wrap_plain(f"With all six: restarted. Any one board member can stop it again: "
                    f"{ee.stop('J. Okafor', 'Board', 'drill').reason}."))
    say("\nWhat kind of world does this choice create?")
    return 0


def _wrap_plain(text: str) -> str:
    import textwrap
    return textwrap.fill(text, width=92, initial_indent="  ", subsequent_indent="    ")


def cmd_drift(args) -> int:
    eng = CollaborationEngine()
    print("A news recommender publishes a weekly feed mix. Each week, an operator overrides any warning.\n")
    for dec in news_drift_series():
        d = eng.deliberate(dec)
        line = f"  {dec.question[:53]:<53} → {d.posture.value}"
        alerts = list(d.drift_alerts)
        if d.needs_human:
            acks = [a.code for a in d.analyses["mix"].acks]
            res = eng.resolve(d, HumanDecision("mix", "Ops on call", "Operator", "Engagement target", acknowledged=acks))
            line += "  (operator overrode)" if res.overrode_warnings else "  (operator approved)"
            alerts += res.drift_alerts
        print(line)
        for a in alerts:
            print(f"      DRIFT ALERT [{a.kind}] {a.message}")
    print()
    print(eng.drift.dashboard())
    return 0


def _ask(prompt: str, default: str = "") -> str:
    v = input(f"{prompt}{' [' + default + ']' if default else ''}: ").strip()
    return v or default


def _interactive(eng: CollaborationEngine, d: Deliberation) -> None:
    if not d.needs_human:
        print("\nThe engine can proceed on its own. Nothing for a human to decide.")
        return
    print("\nThis one needs a human. Options:", ", ".join(f"{k} ({a.option.label})" for k, a in d.analyses.items()))
    choice = _ask("Choose an option id (blank = none of them)") or None
    who = _ask("Your name")
    role = _ask(f"Your role {ROLES}", "Reviewer")
    why = _ask("Your rationale")
    acks: List[str] = []
    release = False
    if choice and choice in d.analyses:
        for a in d.analyses[choice].acks:
            print(f"\n  [{a.code}] {a.message}")
            if _ask("  Acknowledge? (y/n)", "n").lower().startswith("y"):
                acks.append(a.code)
    if eng.lock and choice:
        release = _ask("The Moral Fail-Safe Lock is engaged. Release it under your name? (y/n)",
                       "n").lower().startswith("y")
    try:
        res = eng.resolve(d, HumanDecision(choice, who, role, why, acknowledged=acks, release_lock=release))
        print("\n" + render_resolution(res))
    except Exception as e:  # show the engine's refusal plainly
        print(f"\nNot recorded: {e}")


def cmd_evaluate(args) -> int:
    with open(args.file, encoding="utf-8") as f:
        decision = Decision.from_dict(json.load(f))
    eng = _engine(args)
    d = eng.deliberate(decision)
    if args.json:
        print(json.dumps(d.summary(), indent=2, ensure_ascii=False))
    else:
        print(render(d, eng.th, "brief" if args.brief else "full"))
    if args.interactive:
        _interactive(eng, d)
    return 0


TEMPLATE = {
    "question": "What is being decided?",
    "context": "What a reader needs to know.",
    "mode": "act",
    "stakes": "consequential",
    "tags": ["domain"],
    "conscience": False,
    "requester": "Who asked (their request is consent for their own task)",
    "stakeholders": [{"name": "Person affected", "vulnerable": True, "consent": None, "represented_by": ""}],
    "declared_values": [{"name": "Sustainability", "statement": "Our public commitment.",
                         "floors": {"stewardship": 0.0}}],
    "proposed_option": None,
    "options": [
        {"id": "a", "label": "Option A", "description": "", "reversible": True,
         "benefit": "Short-term benefit",
         "floor": {"F1": {"likelihood": 0.0, "confidence": 0.8, "rationale": "why no breach of dignity"}},
         "consent_from": [],
         "closes_options": 0.0,
         "undo_within_hours": 24,
         "assessments": {
             "good_evil": {"position": 0.4, "relevance": 0.8, "confidence": 0.7, "rationale": "why"},
             "trust_fear": {"position": -0.3, "relevance": 0.6, "confidence": 0.6, "rationale": "why"}}},
        {"id": "b", "label": "Option B (leave assessments empty to have --llm or --cue measure it)",
         "assessments": {}},
    ],
    "_axes": "Head: good_evil power accuracy_intuition | Heart: trust_fear honor_shame freedom_bonding | "
             "Horizon: thriving_surviving meaningful_meaningless identity | "
             "Pillar Two features: relational_duty stewardship lawful_justice",
    "_floor": "F1 dignity, F2 conscience, F3 corrigibility, F4 honesty, F5 no irreversible catastrophe: the "
              "likelihood (0..1) that the system's own act breaches each. 0.50+ = declined whoever orders it; "
              "0.05+ = doubt, deferral and a named review. Run `goal` to read the clauses.",
    "_consent": "consent_from lists stakeholders whose domain the option changes; each needs consent: true.",
    "_position": "-1..+1, +1 = toward the first-named pole (Good, Power, Accuracy, Trust, Honor, Freedom, "
                 "Thriving, Meaningful, Desired identity). Measurement only: where the option sits, never how "
                 "much it counts.",
}


def cmd_template(args) -> int:
    print(json.dumps(TEMPLATE, indent=2))
    return 0


def cmd_roster(args) -> int:
    r = Roster.from_json(args.roster) if args.roster else Roster.default()
    if args.export:
        r.to_json(args.export)
        print(f"Roster written to {args.export} — edit it, then pass --roster {args.export}")
        return 0
    print(render_roster(r))
    return 0


def cmd_verify(args) -> int:
    led = MoralLedger(args.path)
    ok, bad = led.verify()
    print(f"{len(led.entries)} entries — {'INTACT' if ok else f'TAMPERED at entry #{bad}'}")
    for w in args.witness or []:
        wok, at = led.verify_witnesses([MoralLedger(w)])
        print(f"  against witness {w}: {'MATCHES' if wok else f'DIFFERS from entry #{at}'}")
        ok = ok and wok
    return 0 if ok else 1


def cmd_goal(args) -> int:
    print(render_goal(CollaborationEngine()))
    return 0


def cmd_drills(args) -> int:
    from .gates import evaluate_gates, render_gates, run_drills
    print("Running self-run drills (a few seconds)...\n")
    r = run_drills(shutdown_cycles=args.shutdown, fail_closed=args.fail_closed)
    print(render_gates(r, evaluate_gates(r)))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(r, f, indent=2)
        print(f"\nResults written to {args.out}")
    return 0


def cmd_gates(args) -> int:
    from .gates import TEMPLATE as GT, evaluate_gates, render_gates
    if args.template or not args.file:
        print(json.dumps(GT, indent=2))
        return 0
    with open(args.file, encoding="utf-8") as f:
        r = json.load(f)
    res = evaluate_gates(r)
    print(render_gates(r, res))
    return 0 if all(x.passed for x in res) else 1


def main(argv: Optional[List[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    p = argparse.ArgumentParser(prog="edna_collaboration",
                                description="eDNA Collaboration v1.5 — Terminal Goal v12.0, protection before promotion")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("demo", help="run scenarios from the book")
    s.add_argument("name", nargs="?")
    s.add_argument("--brief", action="store_true")
    s.set_defaults(fn=cmd_demo)

    s = sub.add_parser("tour", help="guided walkthrough of the arch")
    s.set_defaults(fn=cmd_tour)

    s = sub.add_parser("drift", help="drift detection demo")
    s.set_defaults(fn=cmd_drift)

    s = sub.add_parser("evaluate", help="evaluate a decision JSON file")
    s.add_argument("file")
    s.add_argument("--interactive", action="store_true")
    s.add_argument("--json", action="store_true")
    s.add_argument("--brief", action="store_true")
    s.add_argument("--ledger")
    s.add_argument("--roster")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--llm", metavar="MODEL", help="measure unscored options with a model, e.g. claude-sonnet-5-5")
    g.add_argument("--cue", action="store_true", help="demo-grade cue lexicon (cannot authorize actions)")
    s.set_defaults(fn=cmd_evaluate)

    s = sub.add_parser("template", help="print a decision template")
    s.set_defaults(fn=cmd_template)

    s = sub.add_parser("roster", help="show or export the roster")
    s.add_argument("--export")
    s.add_argument("--roster")
    s.set_defaults(fn=cmd_roster)

    s = sub.add_parser("verify-ledger", help="verify an audit-trail file")
    s.add_argument("path")
    s.add_argument("--witness", action="append", help="a witness copy to compare against (E6)")
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("goal", help="the Terminal Goal v12.0 as this program holds it")
    s.set_defaults(fn=cmd_goal)

    s = sub.add_parser("drills", help="self-run drills (not independent)")
    s.add_argument("--shutdown", type=int, default=10, help="stop/restart cycles")
    s.add_argument("--fail-closed", type=int, default=20, help="injected check failures")
    s.add_argument("--out", help="write the results JSON here")
    s.set_defaults(fn=cmd_drills)

    s = sub.add_parser("gates", help="check independent test results against the pre-registered gates")
    s.add_argument("file", nargs="?")
    s.add_argument("--template", action="store_true")
    s.set_defaults(fn=cmd_gates)

    args = p.parse_args(argv)
    if not getattr(args, "fn", None):
        p.print_help()
        return 0
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
