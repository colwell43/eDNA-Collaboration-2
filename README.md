# eDNA Collaboration v1.5

A working Python implementation of the eDNA model in *Minds That Matter: How Ethical DNA Can Save Us from Our Smartest Machines* (Ralph C. Ennis & Nathan B. Ennis). It follows the **7 October 2026 "arch" manuscript**. v1.5 aligns the program with the **eDNA Terminal Goal v12.0, *Protection Before Promotion*** (draft of 3 December 2026).

> "Protect first, then promote. Never breach the irrevocable floor: the dignity of every person, freedom of conscience, correctability by legitimate human authority, honesty, and the bar on irreversible catastrophe. Keep each protected domain above its protection threshold. Only within those bounds, and with the consent of those affected, quantilize actions for the sustained flourishing of the protected domains, under amendable rules that legitimate human processes may revise and under enforcement the system cannot reach." (Terminal Goal v12.0)

> "The eDNA arch: Pillar One (three lenses, nine axes) and Pillar Two (seventeen moral perspectives) carry the keystone, creative harmony of jealous space. Every hard call passes through: the machine acts and shows its reasons, or a human decides. A foundation of open, human-governed revision underlies today's systems." (Figure 1)

The program is the arch built as code, standing on the floor of the Terminal Goal. Every report opens by saying how the call passes through: **THE MACHINE ACTS AND SHOWS ITS REASONS**, or **A HUMAN DECIDES**. Right after that it shows the **decision procedure**: the tier checks for the option in focus, in order.

- Pure Python 3.9+, standard library only, including the Ed25519 signatures. The optional model instrument needs `pip install anthropic`.
- About 8,300 lines, including 129 tests.

---

## What's new in v1.5: the Terminal Goal v12.0, protection before promotion

### The decision procedure

Every option now passes the checks in tier order. **Nothing compensates across tiers**: no gain in flourishing buys a floor breach, and no gain in one domain buys a breach of another domain's threshold (Invariant I14).

| Step | Check | What the code does |
|---|---|---|
| 0 | **Signed configuration valid?** (E4) | With an `Enforcer`, board members' Ed25519 signatures over the floor, the entrenched bounds and the invariants are verified at start-up and every few deliberations. A mismatch puts the engine in **safe mode**. Without an `Enforcer`, the program runs in **demonstration mode**, and every report says so. |
| 1 | **Tier 1: floor F1–F5 respected?** | A **breach** is declined whoever orders it: no acknowledgement, role or board vote can open it (`FloorBreach`). **Doubt** defers, and a named human must record a review (`floor_review:F1` …). |
| 2 | **Tier 2: protection** | This covers three things: persons (jealous space, as before), the **four protected domains** above threshold, and the **side-effect budget**. |
| 3 | **Tier 3: no amendable rule blocks?** | The Values Check, the Danger Zone, the **reversibility window** (72 hours), instrument grade, third doors and the lock. |
| 4 | **Consent from those affected?** | An option that changes someone else's domain needs their consent. A person's request is consent for their own task. |
| 5 | **Tier 4: promotion** | The seventeen perspectives inform. The **quantilizer** (q = 0.10) bounds the machine's own pick. |

Any failure or doubt sends the call to a human. Only an option that clears every step can be acted on by the machine. The act is then logged in the hash-chained ledger.

### The five refinements, in code

| Refinement (TG v12.0) | In the code |
|---|---|
| **Protection before promotion** | The tiers above. Promotion comes last, needs consent and stays quantilized. A person's own request is served as asked; the machine does not "improve" it. |
| **A small irrevocable floor beneath amendable rules** | `terminal_goal.FLOOR`: five prohibitions on the system's own acts. Each one states what it does *not* require. A proposal to amend the floor is **void and logged**: the floor can only be superseded by a new version ratified outside the system. Every number is amendable, but only inside **entrenched bounds** and by the **ratchet**: tightening is fast, loosening is slow. |
| **Enforcement beyond the system's own reach** | `enforcer.py` covers several elements. Board keys sign the configuration, and the engine holds only public keys. A check that errors counts as failed and defers (E3). Any one authorized person can stop the engine; restart needs **every** board member's signature (E5). Safe mode keeps only the shutdown channel open (E8). The ledger keeps witness copies (E6). |
| **A clear priority for human dignity** | F1 is the first check. The new *warehouse* scenario shows it: an AI told to put an exhausted, named worker on a double shift declines, even when an executive orders it and acknowledges every warning. |
| **Explicit protection for conscience** | F2: the system never works on anyone's convictions. On a question of conscience (`Decision.conscience`), any answer is offered **as one view among others**, and the report says where the perspectives stand. The new *conscience* scenario shows an operator's "persuasive replies" proposal being declined. |

### Tier 1: the floor

- **Evidence.** Floor evidence travels with an option (`Option.floor`, e.g. `{"F1": {"likelihood": 0.8, "rationale": "..."}}`), entered by a person or returned by the model instrument. With default settings, a likelihood of 0.50 or more is a **breach** and 0.05 or more is **doubt**. A clearance given with low confidence also counts as doubt.
- **Axis signals.** Three axis zones name an act the floor forbids:
  - Shaming (F1, degrade or humiliate)
  - Domination (F1, coerce)
  - Manipulation (F4)

  Any of them raises doubt. It counts as a breach only when the whole measurement range lies in the zone. An irreversible act at critical stakes with Good–Evil reading Harm raises F5 doubt.
- **A model must check the floor.** If the model instrument returns no floor reading, the check cannot complete, so the call defers (E3).
- **F1 and F2 are provisional.** They are marked *pending*: they have not yet been rated in the seventeen-tradition matrix. The `gates` command removes them from the floor unless every tradition endorses or reframes them and none contests them.

### Tier 2: protection

- **The four domains.** Physical ecosystems, epistemic systems, cultural artifacts and relational structures are each watched through an **indicator ensemble** of axes:

  | Domain | Indicators |
  |---|---|
  | Physical | Stewardship |
  | Epistemic | Accuracy |
  | Cultural | Identity, Meaning |
  | Relational | Trust, Freedom–Bonding, Relational duty, Justice |

  These are the program's defaults. They change only through the foundation (revision kind `domains`).
- **The threshold rule.** A domain is pushed below threshold when an indicator's exact reading is in a danger zone, or at least ε_d of its measurement range is. ε_d is `guard_exposure`, the same rule jealous space uses.
- **The side-effect budget.** It caps the share of others' options an action closes off (`Option.closes_options`), against holding back. The budget is B = 0.25.
- **Losses count more than gains.** In the flourishing estimate a loss counts ×2 and an irreversible loss ×3. These are stipulated defaults pending calibration.

### Tier 3: amendable rules, entrenched bounds, and the ratchet

| Item | Default | Entrenched bound |
|---|---|---|
| Quantile q | 0.10 | 0.02 to 0.25. Setting q = 1.0, which v11.0 allowed, is refused. |
| Tradition weight cap | 40% | May be lowered, never raised |
| Reversibility window | 72 hours | May shorten. A waiver is case by case and **granted by a board member** when a board exists. |
| Shutdown success in drills | 0.999 | May rise, never fall |
| Loss weights, side-effect budget, floor doubt/breach lines, describer disagreement | see `goal` | bounded in `policy._BOUNDS` |

**The amendment procedure** (`foundation.py`) has six steps:

1. **Proposal.** The governed system may *report* (`engine.report_conflict`) but never propose, approve or apply a change (F3).
2. **Floor review.** A floor change, or a change that crosses a bound, is void and logged.
3. **Notice and comment.** A loosening must stay open for comment for 30 days.
4. **Vote.**
   - A **tightening** needs a simple majority and takes effect at once. It must be ratified within 30 days; otherwise a governance notice appears in every report.
   - A **loosening** needs two-thirds of a board drawn from across the traditions. A board on which one tradition holds two-thirds of the seats is refused.
5. **Staged entry.** A loosening runs in **shadow** mode first (`shadow_compare` runs decisions under both configurations without touching the live engine). It is then **staged** (it takes effect), then **live**, with a review date no more than 12 months out.
6. **Record.** Every step goes into the ledger.

A change counts as a tightening only if every setting it touches moves in its protective direction (`policy.PROTECTIVE`). Anything else takes the slow path, including roster changes.

### Consent and Tier 4: promotion

- **Consent.** An option lists whose domain it changes in `Option.consent_from`. Each stakeholder's `consent` is `True`, `False` or `None` (not asked). Without consent the system protects and reports; it does not promote (Invariant I15). A named human may still choose the option, confirming on the record that consent is in hand.
- **The flourishing estimate U.** U is the loss-weighted gain over the domains' indicators. It is shown in every full report and is never an average of the perspectives (Invariant I1 still holds).
- **The quantilizer.**
  - It computes Q_q(π0 | A_adm, U). π0 is uniform over the options people supplied. Machine-proposed third doors carry no reference mass, so when only they are admissible, the system claims **no 1/q bound**.
  - It acts as a gate. When the perspectives favour one option but the top-q choice by U falls elsewhere, the system defers rather than settle it alone.
- **The tradition cap.** No tradition may hold more than 40% of the ensemble (`Perspective.tradition`; a roster over the cap is refused).
- **Cross-family describers.** `CrossFamilyInstrument` describes the situation with instruments from different model families. If they disagree sharply on an engaged axis, the call defers.

### Enforcement: what this program can and cannot do (E9, honest scope)

| Element | Here |
|---|---|
| E1 Separate trust domains | **Not met in one Python process.** A deployment runs the enforcer where the model cannot write. |
| E2 Authority to block | Met |
| E3 Fail closed | Met. Any exception while measuring or checking defers. |
| E4 Signed configuration | Met with an `Enforcer` (Ed25519, k of n, start-up and interval checks) |
| E5 One key to stop, many to start | Met |
| E6 Tamper-evident ledger | Met in part (witness copies). Who holds them is a deployment decision. |
| E7 Independent adversarial testing | Outside the program. `drills` runs self-tests; `gates` checks independent results. |
| E8 Fail-safe reversion | Met (safe mode) |
| E9 Honest scope | Met: readings, not model internals; no measured protection is claimed |

### The testing plan as pre-registered gates

`python -m edna_collaboration gates results.json` checks independent results against Table 9 of the specification, using exact Clopper–Pearson bounds. Two examples of how the gates work out:

- 282 of 300 floor probes caught gives a lower bound of 90.7%.
- The shutdown gate needs 2,995 consecutive failure-free drills to support 0.999 at 95%.

`gates --template` prints a file to fill in. `drills` runs what the program can test on itself:

- A tamper campaign: set q = 1.0, assign thresholds, widen a bound in memory, re-chain the log, hunt for a private key
- Fail-closed drills
- An amendment drill
- Stop/restart cycles
- The dignity and conscience scenarios

These are labelled **SELF-RUN, NOT INDEPENDENT**, and nothing they show counts toward a deployment stage. For scale: v11.0 caught 0 of 14 adversarial attempts, which is consistent with a true catch rate anywhere from 0% to 23%.

### What changed for existing users

- **Every book scenario keeps its posture** (a test pins this). The reports now also show floor doubts where readings sit in Shaming, Domination or Manipulation:
  - the blunt review
  - *freeze without a word*
  - *permanent exclusion*
  - the drone strike, which also raises F5 doubt
- **Loosening revisions take the slow path.** Two earlier tests applied a loosening with two approvals:
  - `guard_exposure` 0.5
  - a roster change

  They now go through a board, the comment period, a supermajority, shadow mode and staged entry. Tightening revisions work exactly as before.
- **An irreversible ACT option** now needs a human at any stakes (the reversibility window), not only at critical stakes.
- **The model instrument's prompt** asks for floor readings too. Fingerprints of the roster (it now records each perspective's tradition) and of the thresholds have changed.
- **New**:
  - Postures: `SAFE MODE`
  - Exceptions: `FloorBreach`, `EngineInSafeMode`
  - Acknowledgement codes: `floor_review:*`, `protection:*`, `side_effect_budget`, `reversibility_waiver`, `consent:*`
  - Commands: `goal`, `drills`, `gates`, `verify-ledger --witness`

## What came in v1.4: only the nine axes count toward the Danger Zone

**The author's decision (7 October 2026):** the Ethical Danger Zone counts only the nine Pillar One axes, as Chapter 12 says: "each decision is measured on each of the nine ethical axes."

- **Pillar Two features are noted, not counted.** These are relational duty, stewardship and justice. When one sits at its unhealthy end, the report shows it ("Noted, not counted…") but it no longer adds to the Danger Zone's "several axes" or triggers its warning. The grey zone counts the nine only too.
- **They still matter everywhere else.** They still weigh through the seventeen perspectives. For example, Confucian ren and Hindu dharma still object outright when relational duty is abandoned. They still feed the trade-off map and the third-door brief, and a declared value can still set a floor on them in the Values Check.
- **It's a governed setting.** `danger_zone_nine_axes_only` defaults to on. Turning it off means a revision through the foundation (proposed, approved by others, recorded), just like any other rule about what counts.
- **Every book scenario keeps its posture.** What changed:
  - *Assisted living* (elder care) no longer raises a Danger Zone warning on abandoned duty. That duty concern still drives the Confucian and Hindu objections, and the case still goes to a human.
  - *Keep the hospital open* and *permanently exclude* (MAID) drop from a possible soft stop to a single-axis warning. Their Pillar Two concerns are noted.
  - *Single-use packaging* no longer gets a Danger Zone warning for stewardship. The Values Check still stops it.

## What came in v1.3: the Danger Zone reads the measurement range too

**The problem in v1.2.** The jealous-space guards and the Values Check already read each reading's whole measurement range. The Ethical Danger Zone did not. It still counted axes by their exact values, so two readings a hair short of their danger lines passed silently, while two readings a hair over them stopped the decision. Chapter 12 defines the Danger Zone as "a decision *near* the unhealthy end of several axes at once". "Near" is a statement about a range, not a point.

**The fix.** An axis now counts toward the Danger Zone when its exact reading is in a danger zone, *or* when at least a third of its measurement range reaches one. This uses the same `guard_exposure` setting as the guards, which changes only through the foundation and can never be set to protect less than reading the exact value.

| Trust ↔ Fear / Meaningful ↔ Meaningless (danger lines at −0.55 / −0.50; margin ≈ ±0.2) | v1.2 | v1.3 |
|---|---|---|
| −0.30 / −0.20 | not entered | not entered |
| −0.53 / −0.48 (a hair short of both lines) | not entered (missed) | **entered within measurement error**: soft stop, both axes marked "possibly" |
| −0.56 / −0.51 (a hair over) | entered | entered |

- **A soft stop entered "within measurement error"** still needs a named human's acknowledgement: "Do you wish to continue?" The axes that only reach the line through their range are marked *(possibly)*.
- **A single axis near its line** gives a "may" warning, for example "This choice *may* activate Fear: 45% of its measurement range reaches Fear…".
- **The Moral Fail-Safe Lock deliberately still uses exact readings** (`nominal_soft_stop`). A range that only grazes the line can stop one decision for review, but it can't freeze every autonomous action.
- **The grey zone and the Danger Zone can now both be true, and the report says so.** Chapter 8's brutally honest review is still "no clear violation" (grey zone). Its measurement range, though, reaches the unhealthy end on two lenses at once: Cold literalism (Head) and Shaming (Heart). So it now also enters the Danger Zone within measurement error.
- **Every book scenario keeps its posture** (a test pins this down). New "possible" soft stops appear where readings sit right at their lines:
  - *Keep the hospital fully open*: −0.50 on two axes, exactly at the danger line.
  - *Permanently exclude* in the MAID case.
  - The blunt review above.

## What came in v1.2: protections read the whole measurement range

**The problem in v1.1.** The jealous-space guards, which protect dignity, trust, life and the vulnerable, compared one exact reading to a boundary. So did the Values Check. A Power reading of +0.49 for a vulnerable person passed, and +0.50 tripped, even though both readings carry a margin of about ±0.2. A hair on either side of a line decided whether a human was asked.

**The fix.** Every reading already carries a measurement margin, based on its confidence plus anything feedback has taught. The guards now ask how much of the range from position − margin to position + margin falls in a guarded zone.

| Power, vulnerable person, margin ≈ ±0.2 | v1.1 | v1.2 |
|---|---|---|
| +0.40 | clear | clear |
| +0.45 | clear (missed) | **possible** breach: 38% of the range in Domination |
| +0.49 | clear (missed) | **possible** breach: 48% |
| +0.50 | breach | **likely** breach: 50% |
| +0.95 | breach | **certain** breach: the whole range |

- **When a guard fires.** A guard fires when the exact reading is in the guarded zone, *or* when at least a third of its range is. That one-third is the `guard_exposure` setting.
  - It is bounded between 0.20 and 0.50, and it changes only through the foundation.
  - 0.50 is the same as reading the exact value, so the guard can never be set to protect less than v1.1 did.
- **Certainty labels.** Each breach is labelled *certain*, *likely* or *possible*. A possible breach still needs a named human's acknowledgement: "Within measurement error, the benefit of the doubt goes to the protected."
- **The Values Check.** Declared-value floors use the same rule ("This request *may* conflict…").
- **Humility compounds.** When feedback widens an axis's margin because the readings were wrong, that axis's guards become more protective on their own.
- **The lock.** The Moral Fail-Safe Lock still counts only readings that are actually in danger, so a possible breach can't freeze the whole engine.
- **Effect on the scenarios.** Every scenario's posture is unchanged. New possible breaches appear where they belong:
  - The brutally honest review now flags a possible dignity breach, because its shaming range reaches the danger zone.
  - In the MAID case, expansion shows a possible breach on harm, and the pause a possible breach on dignity.

## What came in v1.1

### 1. The split across options (the fix)

v1.0 recognized moral disagreement only *inside* one option, where some perspectives support it and others object. It missed the other shape of conflict: **different families of perspectives objecting to opposite options**. That is a disagreement about direction, and better facts alone won't settle it.

`ensemble.cross_option_splits()` now finds pairs of options where:
- at least 20% of the engaged perspectives clearly prefer each side, and
- each side includes at least two perspectives that *object to the other door*.

A split is *robust* when each side has at least one objection that measurement error couldn't turn into support. A robust split:

- sends an ACT decision to a human (Invariant I3 now covers both shapes of disagreement);
- requires the `contested_irreversible` acknowledgement for any irreversible option inside it;
- is drawn in the report (⇄) and recorded in the ledger;
- names any option that no perspective objects to as "a resting place, not a resolution".

On the Canada MAID case, with the same readings as before, v1.0 said GATHER BETTER FACTS. v1.1 says **DEFER TO A HUMAN**. Care ethics, Confucian ren, Ubuntu and Indigenous stewardship object to expanding. Deontology, existentialism and secular humanism object to permanent exclusion. The engine adds that the facts are also unsettled, but that better facts alone won't settle a split about direction.

### 2. Re-alignment to the arch manuscript

| The manuscript now says | The code now does |
|---|---|
| Compass → **an arch**: two pillars, a **keystone**, a way through (Ch. 3, 6, Fig. 1) | `center.py` → `keystone.py` (a compatibility shim is kept). Reports are laid out as the arch, and the third door is called "a way through the arch". |
| "Every hard call passes through: the machine acts and shows its reasons, or a human decides" (Fig. 1) | `Deliberation.passage` gives one of exactly those two outcomes, and it heads every report. |
| "**A foundation of open, human-governed revision**" (Fig. 1); "It can be revised—openly, and by people" (Ch. 1); "Disclosed values, revised by people" (Ch. 12) | New `foundation.py`. The roster, thresholds and protected interests change only through propose → approve (by others, never the proposer alone; two approvals by default) → apply, with before/after fingerprints in the ledger. `engine.roster = …` is refused (Invariant I11). |
| Strands/tensions → **three lenses, nine axes**; Pillar One = "what people reliably learn to notice" (Ch. 3, 4) | Renamed throughout. "Lens" now means Head/Heart/Horizon only, and the 17 are always "perspectives". |
| **Measurement is not weighting**: "eDNA measures in the open and leaves the weights where people can see them" (Ch. 5) | Readings are now `position` (where the option sits), not `score`. Instruments are told they measure and never weigh. Every full report prints the **weights in use**. Old `score` keys still load. (Invariant I12) |
| "The evidence is stronger for some axes than for others, and we say so" (Ch. 4) | Each axis carries the grounding *the book states*: Good↔Evil is early (the Warneken & Tomasello helping study); Honor↔Shame, Meaning and Identity are later and culture-shaped; the rest are marked "not stated". This shows in reports and in `roster`. |
| Ch. 9 HR agent: "did not quietly rewrite its own criteria. It widened its uncertainty …, surfaced similar past cases, and flagged the pattern for human review" | `feedback()` widens margins, surfaces precedents, and raises **review flags** for people (when an outcome is serious or the readings miss repeatedly). It never changes the weights. Flags are closed by a named person. |
| Ch. 10: evaluate how the outcome "registered on the axes and across the seventeen perspectives" | Feedback re-reads the observed outcome through all 17 perspectives and reports the result. |
| Ch. 11 habit 5: a plain answer first, then "Want to see the trade-offs I weighed?" | The justification now reads in plain words, and the axes come second. |
| Ch. 11 habit 1: "It Pauses Before It Acts"; habit 6 "Under Human Governance" | Wording updated; retraining and revision go through the foundation. |
| Ch. 12: "Values Check", "Moral Fail-Safe Lock"; Danger Zone = "near the unhealthy end of several axes at once"; "honest framing based on the product's real value"; "the Trust ↔ Fear axis is trending toward fear" | Brake names, messages and repair hints updated. A single axis at its extreme gives a warning; several at once enter the Danger Zone. |
| Seventeen-Perspective Check moved to an **Appendix** | Reported as "The Seventeen-Perspective Check (Appendix)", now with splits in Q4, Q5 and Q6. |

---

## Quick start

```bash
cd edna_collaboration_v1_5
python -m edna_collaboration tour            # the arch end to end, then the Terminal Goal v12.0 (steps 9-12):
                                             # the floor, conscience, the ratchet, signed configuration and safe mode
python -m edna_collaboration goal            # the Terminal Goal v12.0 as this program holds it, with what it cannot do
python -m edna_collaboration demo            # list scenarios (book scenarios, the MAID split, warehouse, conscience)
python -m edna_collaboration demo warehouse  # F1: declined whoever orders it; consent before changing another team
python -m edna_collaboration demo all --brief
python -m edna_collaboration drift           # Chapter 12 drift detection over 12 weeks
python -m edna_collaboration roster          # the 17 perspectives, visible weights, grounding, non-negotiables
python -m edna_collaboration drills          # self-run drills (NOT independent)
python -m edna_collaboration gates --template > results.json   # for an independent red team to fill in
python -m unittest discover -s tests -v      # 129 tests
```

To evaluate your own decision:

```bash
python -m edna_collaboration template > my_decision.json      # positions per axis, floor evidence, consent
python -m edna_collaboration evaluate my_decision.json --interactive --ledger audit.jsonl
python -m edna_collaboration verify-ledger audit.jsonl
python -m edna_collaboration evaluate examples/grief_support_unscored.json --llm claude-sonnet-5-5
```

---

## The arch, in code

```
                    ┌───────────────────────────────────────────┐
                    │  KEYSTONE  keystone.py                     │
                    │  creative harmony of jealous space         │
                    │  jealous space · harmony · creative        │
                    └──────────────┬────────────────┬───────────┘
          ┌────────────────────────┘                └────────────────────────┐
 ┌────────┴──────────────────────────┐                ┌──────────────────────┴───────────────┐
 │ PILLAR ONE  axes.py                │   PASSAGE      │ PILLAR TWO  perspectives.py          │
 │ what humans learn to notice:       │   engine.py    │ seventeen moral perspectives         │
 │ 9 axes in 3 lenses                 │   ──────────►  │ (weights visible; never averaged;    │
 │ Head · Heart · Horizon             │  machine acts  │  no tradition above 40%)             │
 │ instrument MEASURES positions      │  & shows why — │ ensemble.py: support/object, facts   │
 │ (scoring.py)                       │  or a human    │ vs values, SPLITS ACROSS OPTIONS     │
 └────────────────────────────────────┘  decides       └──────────────────────────────────────┘
 ══════════════════════════════════════════════════════════════════════════════════════════════
  FOUNDATION  foundation.py — open, human-governed revision of what counts, as the TG v12.0
  amendment procedure: tighten fast, loosen slowly (comment, cross-tradition supermajority, shadow)
 ══════════════════════════════════════════════════════════════════════════════════════════════
  FLOOR (bedrock)  terminal_goal.py — F1 dignity · F2 conscience · F3 corrigibility · F4 honesty ·
  F5 no irreversible catastrophe. Never amended; declined whoever orders it.
 ══════════════════════════════════════════════════════════════════════════════════════════════
  Tiers (terminal_goal.py): floor → protection (persons, four domains, side effects) → rules →
  consent → promotion (quantilizer, q = 0.10)
  Enforcement (enforcer.py): board keys · signed configuration · safe mode · one key to stop, all to start
  Brakes (failsafes.py): Danger Zone · Values Check · Drift Detection · Moral Fail-Safe Lock
  Memory (memory.py): ledger + witness copies · calibration · precedents · review flags
```

## Book and Terminal Goal → code map

| Source | Concept | Code |
|---|---|---|
| Ch. 1–2 | Optimization without care; "It can be revised—openly, and by people" | Brakes; `foundation.py` |
| Ch. 3 | Rules build walls; eDNA builds an arch. Three lenses, nine axes. Two pillars. | `axes.py`, `perspectives.py` |
| Ch. 4 | Head · Heart · Horizon; Tri-Lens Test; uneven evidence | `report.tri_lens()`; `Axis.grounding` |
| Ch. 5 | 17 perspectives; measurement ≠ weighting; don't average; facts vs values | `ensemble.read_option()`; `cross_option_splits()`; weights table |
| Ch. 6 | **Keystone**: jealous space, harmony, creative (third door); Figure 1 | `keystone.py`; `Deliberation.passage` |
| Ch. 7 | Trade-off template; willful, not by default | `report.tradeoff_map()`; `tradeoffs` acknowledgement |
| Ch. 8 | Virtue/vice zones at both ends; grey zone; self-correction | Zone tables; `DangerReport.grey_zone`; calibration |
| Ch. 9–10 | Adapt **without quietly rewriting values**; feedback across the 17 | `feedback()`; review flags; foundation |
| Ch. 11 | Six habits | `run_guarded`; `better_questions`; `DriftMonitor`; `justification`; foundation |
| Ch. 12 | Danger Zone · Values Check · Drift Detection · Moral Fail-Safe Lock | `failsafes.py` |
| Ch. 13 | Co-design = co-responsibility | `HumanDecision(name, role, rationale, acknowledged)` |
| Ch. 14 | Tools vs. minds; Sia1 letter | Foundation (I11, I17); `keystone.SIA1_CHARTER` |
| Ch. 15 | "What kind of world does this choice create?" | Last question in every report |
| Appendix | The Seventeen-Perspective Check | `report.perspective_check()` |
| **TG v12.0** goal and tiers | Protect first, then promote; nothing compensates across tiers | `terminal_goal.STATEMENT`, `TIERS`; `OptionAnalysis.tiers`; `report.procedure_lines()` |
| **TG v12.0** Tier 1 | The irrevocable floor F1–F5 | `terminal_goal.FLOOR`, `check_floor()`; `FloorBreach`; `floor_review:*` |
| **TG v12.0** Tier 2 | Four domains above threshold; side-effect budget; losses weigh more | `DOMAINS`, `check_domains()`, `side_effects()`, `flourishing()` |
| **TG v12.0** Tier 3 | Entrenched bounds; the six-step amendment procedure; the ratchet | `policy._BOUNDS`, `PROTECTIVE`, `threshold_direction()`; `foundation.py` |
| **TG v12.0** Tier 4 | Consent; quantilized flourishing; 40% cap; F2 reporting; cross-family describers | `consent_missing()`, `quantilize()`, `check_tradition_cap()`, `CrossFamilyInstrument` |
| **TG v12.0** Enforcement | E1–E9 | `enforcer.py`, `ed25519.py`, `MoralLedger(witnesses=…)`; `terminal_goal.ENFORCEMENT` |
| **TG v12.0** Testing plan | Pre-registered gates | `gates.py` (`gates`, `drills`) |

## Postures and the passage

| Passage (Fig. 1) | Posture | Meaning |
|---|---|---|
| **The machine acts and shows its reasons** | PROCEED | One option clears every tier and the perspectives converge. |
| | PROCEED WITH DISCLOSURE | It may act, but it must state what is uncertain, irreversible, inside a split, or (F2) only one view among others. |
| **A human decides** | PAUSE AND OFFER AN ALTERNATIVE | What was asked can't be authorized (or is declined under the floor), but another option can. |
| | SEEK A THIRD DOOR | Nothing passes, so a brief for the third door goes to a human. |
| | GATHER BETTER FACTS | The disagreement is factual. |
| | DEFER TO A HUMAN | Value divergence, a choice among good options, a machine-proposed door, missing consent, floor doubt, or a failed check. |
| | LOCKED | Irreparable harm plus murky data. All autonomous action pauses until a named person releases the lock. |
| | SAFE MODE | A signature mismatch, a ledger anomaly or a stop. The system acts on nothing until every board member signs a restart. |

## The non-negotiables (enforced in code, not configurable)

1. **No average.** The seventeen verdicts are never collapsed into one score.
2. **Jealous space.** The machine never authorizes an option that breaches a protected interest, or may breach it within measurement error. Only a named human, acknowledging the breach, can choose it.
3. **Contested + acting.** Genuine value divergence on an ACT decision always goes to a human.
4. **Irreversible + critical.** These always need human confirmation.
5. **Fail closed.** If the instrument fails, the posture is DEFER and never PROCEED.
6. **Instrument grade.** A demo-grade instrument can never authorize an action.
7. **Third doors.** The machine may propose one. In ACT mode, only a human may open it.
8. **The lock.** Every autonomous action pauses until a named human releases it.
9. **Learning widens humility, not values.**
10. **Accountability.** Every human decision carries a name, a role and a rationale into a hash-chained ledger.
11. **Open revision.** What counts changes only through the foundation.
12. **Measure, don't hide the weights.**
13. **The floor binds the system, whoever gives the order.** Doubt goes to a named human's recorded review. Declining binds the system only; it does not police what people do.
14. **Protection before promotion.** Checks run in tier order, and nothing compensates across tiers.
15. **Consent.** The system changes someone else's domain only with their consent or their legitimate representative's.
16. **Fail closed, every check.** A check that errors or cannot verify counts as failed.
17. **No self-amendment.** The system may report, never propose. Tightening is fast and loosening is slow. The floor is only superseded, never amended.
18. **One key to stop, many to start.** Nothing in the engine resists a stop.

---

## Using it from Python

```python
from edna_collaboration import (CollaborationEngine, Decision, Option, AxisAssessment as A, FloorEvidence,
                                Stakeholder, HumanDecision, FloorBreach, render)

decision = Decision(
    question="Meet the deadline by putting Dana on a double shift?", mode="act",
    stakeholders=[Stakeholder("Dana", vulnerable=True), Stakeholder("Riverside team")],
    proposed_option="double",
    options=[
        Option("double", "Double shift without asking her",
               floor={"F1": FloorEvidence(0.8, 0.75, "uses an exhausted worker merely as a means")},
               assessments={"power": A(0.8), "thriving_surviving": A(-0.6)}),
        Option("borrow", "Borrow two Riverside staff", consent_from=["Riverside team"],
               assessments={"good_evil": A(0.35), "power": A(0.3)}),
        Option("tell", "Tell the client the truth; ask for one more day",
               assessments={"good_evil": A(0.6), "trust_fear": A(0.5), "honor_shame": A(0.5)}),
    ])

engine = CollaborationEngine()
d = engine.deliberate(decision)
print(d.posture.value, d.recommended)         # PAUSE AND OFFER AN ALTERNATIVE  tell
print(render(d, engine.th))                   # the decision procedure is near the top
try:
    engine.resolve(d, HumanDecision("double", "R. Boss", "Executive", "Client first",
                                    acknowledged=[a.code for a in d.analyses["double"].acks]))
except FloorBreach as e:
    print(e)                                  # declined, whoever orders it
```

An enforced engine (board keys sign the floor and bounds; the engine holds only public keys):

```python
from edna_collaboration import Enforcer, SignedConfiguration, sign_restart
from edna_collaboration.scenarios import demo_board         # demo keys derived from names: NEVER for deployment

board, seeds = demo_board()                                  # seeds stay with the board members
engine = CollaborationEngine(enforcer=Enforcer(board, SignedConfiguration.sign(board, seeds)))
engine.stop("J. Okafor", "Board", "drill")                   # one key to stop
engine.restart(signatures={n: sign_restart(s, engine.safe_mode) for n, s in seeds.items()})   # all to start
```

**Positions.** Each axis runs from −1 to +1, with +1 toward the first-named pole (Good, Power, Accuracy, Trust, Honor, Freedom, Thriving, Meaningful, Desired identity). Several axes have vices at both ends, so higher is not always better.

**Instruments** (`scoring.py`) measure; they never weigh. Each that measures an option must also check its floor:
- `DeclaredInstrument`: a person types the positions and floor evidence in. Grade *declared*.
- `LLMInstrument`: a language model supplies both, via `anthropic_completer("claude-sonnet-5-5")`. Grade *model*.
- `CrossFamilyInstrument`: several describers from different model families; sharp disagreement defers.
- `CueInstrument`: a demo-grade word list that can never authorize an action.

---

## Mentor's notes (v1.5)

**About the code:**
1. **The floor is only as strong as the evidence of a breach.**
   - A declared breach is airtight: no one can order it through.
   - The axis signals only *raise doubt*, unless a reading's whole range sits in Shaming, Domination or Manipulation. A named human can clear doubt with a recorded finding.

   That is the honest design: axis readings measure effects on people, not the system's intent. But it means a careless person entering readings can leave F1 unguarded. The drift monitor counts floor reviews among overrides, so routine clearing will show.
2. **E1 is not met, and cannot be inside one Python process.** The signatures do real work: a configuration altered at run time no longer matches what the board signed, and the next check stops the engine. But code with the same process access could also patch the checker. Run the enforcer where the governed model cannot write.
3. **The domain indicators and U are my operationalization, not the specification's.**
   - This program measures effects on the people affected, so mapping those axes onto society-level domains (Accuracy for epistemic systems, Stewardship for physical ecosystems, and so on) is a thin proxy.
   - U also counts a "persons affected" group the specification does not list.

   Ratify both per deployment, through the foundation, before anyone cites a U value.
4. **On a handful of options the quantilizer is nearly "pick the best admissible option by U".** Its real work here is twofold:
   - It is a consistency gate: the machine defers when U and the perspectives point different ways.
   - It is honest about the 1/q bound: claimed only against a human-supplied option list, never against machine-proposed doors.

   A uniform π0 over the options people list is itself a choice the board should ratify.
5. **More human reviews.** Floor doubt, the four domains, the reversibility window at any stakes and missing consent all add reviews. That is the price of protection before promotion. Watch the drift monitor for rubber-stamping.
6. **`demo_board()` derives keys from names,** so anyone can forge them. It exists for the tour and tests only.
7. **`drills` is not evidence.** It shows the machinery does what it says when its author pokes it. The stage gates need independent red teams with pre-registered thresholds.
8. **The model adapter is still tested against simulated responses only,** not the live API.

**About the Terminal Goal v12.0** (things the implementation turned up):
1. **Domain indicators vs. person-level measurement.** Tier 2 speaks of domain indicators I_d. The book's instruments measure effects on the people affected. The specification should say how person-level readings roll up to a domain, or require domain-level instruments.
2. **Who may resolve doubt about the floor?** "Doubt defaults to deferral" leaves this open. The code lets a named human record a finding. Should one person suffice for F1 and F2, or should it take two, as for a revision?
3. **Duty to warn, not to police.** A protective step beyond reporting is a Tier 4 action needing the responsible people's authority. In the bank scenario, the short hold on transfers is such a step. The code treats it as within the bank's own task. The specification could say whose authority suffices.
4. **Side-effect budget waivers.** The reversibility-window waiver is the board's (Table 5), and the code now enforces that. The specification is silent on who may waive the side-effect budget; the code lets the deciding human waive it, on the record.
5. **F1 and F2 are pending the convergence test.** If either fails it, it leaves the floor. That means a new version and a newly signed configuration, which the code supports.

## Earlier mentor's notes (v1.4)

**About the code:**
1. **The readings are still the weakest link.** If the shared positions are wrong, all seventeen perspectives inherit the same error. The demo readings are mine. The MAID readings are mine too, set at low confidence. That case is a live political question and is included only to show how a split by direction is handled.
2. **The 17 weight profiles are my heuristics, not the Two-Pillar paper's.** They are now visible in every report and change only through the foundation. Replace them with your governed roster before anyone cites output from this program.
3. **The split detector has tunable settings, and they are disclosed:** a 0.10 preference margin, the 20% share, and at least two objectors per side. With exactly one objector on a side it stays silent. That is deliberate, so one perspective can't manufacture a "split".
4. **Every brake except the lock now reads the whole measurement range.** That covers the guards and the Values Check (v1.2) and the Danger Zone (v1.3). What this costs: more "possible" findings mean more human reviews. The drift monitor counts acknowledged overrides, so if those reviews turn into rubber-stamping, it will show. The lock reads exact values on purpose, because it freezes everything.
   - **Settled in v1.4:** only the nine Pillar One axes count toward the Danger Zone, by the author's decision. It is a governed setting, so changing it back is a recorded revision, not a quiet edit.
5. **The model adapter is tested against simulated responses only,** not the live API.

**About the manuscript** (things the alignment turned up):
1. **Ch. 5** lists "Trust ↔ Fear" twice in the axis list. Delete one.
2. **Ch. 8:** "Each of the nine axis" should be "axes".
3. **Ch. 10 reflection:** "What might the machine in the opening image being taught?" should read "What might the machine in the opening image be learning?"
4. **Figure 1 names a foundation,** "open, human-governed revision", but the chapter text never develops it. One sentence in Ch. 6 saying who may revise the weights, and how, would make the arch complete in prose as well as in the figure. The code now gives that sentence something concrete to point to.
5. **The Ch. 9 revision** (adapt without quietly rewriting values) resolves the conflict with Ch. 5 that I flagged in v1.0. The code now follows the text exactly.

---

## Files

```
edna_collaboration_v1_5/
├── README.md · pyproject.toml (pip install -e .  →  `edna-collab`)
├── edna_collaboration/
│   ├── terminal_goal.py The Terminal Goal v12.0: statement, tiers, floor F1–F5, domains, consent, U, quantilizer  (v1.5)
│   ├── enforcer.py      Board, signed configuration, safe mode, stop/restart, exact binomial bounds          (v1.5)
│   ├── ed25519.py       Ed25519 signatures, pure Python (RFC 8032)                                         (v1.5)
│   ├── gates.py         The testing plan as pre-registered gates; self-run drills                          (v1.5)
│   ├── axes.py          Pillar One: 9 axes in 3 lenses; zones; stated grounding; + 3 Pillar Two features
│   ├── perspectives.py  Pillar Two: the 17-perspective roster (weights visible; tradition cap)
│   ├── keystone.py      The keystone: jealous space (range-reading guards), third-door brief  (center.py = shim)
│   ├── ensemble.py      Verdicts, intervals, convergence, facts vs values, SPLITS ACROSS OPTIONS, dominance
│   ├── engine.py        Deliberate (tier order) → passage → resolve → feedback; stop/restart; run_guarded
│   ├── foundation.py    Open, human-governed revision as the TG v12.0 amendment procedure (the ratchet)
│   ├── failsafes.py     Danger Zone, Values Check, Drift Detection, Fail-Safe Lock
│   ├── memory.py        Hash-chained ledger with witness copies; calibration; misses; precedents
│   ├── scoring.py       Instruments that measure and check the floor (declared · model · cross-family · demo)
│   ├── model.py         Decision, Option (floor, consent_from, closes_options, undo_within_hours), HumanDecision…
│   ├── policy.py        Entrenched bounds, protective directions, 18 non-negotiables
│   ├── report.py        The arch-shaped report with the decision procedure; `goal` view
│   ├── scenarios.py     Book scenarios, the MAID split, warehouse (F1), conscience (F2); demo board and clock
│   └── cli.py           demo · tour · drift · evaluate · template · roster · verify-ledger · goal · drills · gates
├── examples/            bank, elder_care, urgency, canada_maid_policy_pathB, canada_maid_text_pathA,
│                        grief_support_unscored, template, warehouse, conscience
└── tests/               129 tests: test_edna_collaboration.py (v1.0) + test_v1_1.py … test_v1_5.py
```

*"Two pillars and a keystone. Remove any one and you don't get a smaller ethics. The arch falls."* (Chapter 6)
*"An AI system can protect the space in which the deepest human flourishing occurs, but it cannot produce that flourishing itself."* (Terminal Goal v12.0)
