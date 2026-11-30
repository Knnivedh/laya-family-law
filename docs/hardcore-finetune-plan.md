# Laya — Hardcore Fine-Tuning Plan (Merged Final Plan)

- **Date:** 2026-11-29
- **Status:** PLANNING ONLY. No training run started, no kernel pushed, no model trained under this plan, no repo or lane file edited. Nothing in this plan claims 70% or any accuracy. Every accuracy figure below is a *measured baseline from Run #1 / the diagnosis*, quoted as such, or an explicitly labelled *target / gate bar* to be measured by a future run. No number here is a result of this plan.
- **Output of:** Lane 5 (Tracker / Merge) — merging Lanes 1–4 of the planning swarm.
- **Sources (read in full before writing; cite them, do not re-derive them):**
  - Lane 1 — Keywords: `~/workspace/laya-v71-work/docs/hardcore-plan-lanes/lane-01-keywords.md`
  - Lane 2 — Template redesign: `~/workspace/laya-v71-work/docs/hardcore-plan-lanes/lane-02-template.md`
  - Lane 3 — Training run: `~/workspace/laya-v71-work/docs/hardcore-plan-lanes/lane-03-training-run.md`
  - Lane 4 — Independent verification: `~/workspace/laya-v71-work/docs/hardcore-plan-lanes/lane-04-verification.md`
- **System:** Laya = decision graph v4.2 (83 sections, 121 nodes, 157 edges) + mmBERT-base classifier (full fine-tuning, NOT LoRA/QLoRA) + prose renderer.
- **No credential or API key appears in this file.** None may be added later. Kaggle auth is by the saved API token at `~/.kaggle/access_token` (mode 600) — refer to it by location only, never print, copy, or paste its value.
- **Sealed files were not opened** (`test-bank/sealed/*.json` — never). Only their names/counts, already stated in the task brief, are used.

---

## §0 — Decision summary, route, and measured baselines

### §0.1 Decisions already taken (do not re-litigate in execution)

1. **Route: hardcore fine-tuning via the Kaggle CLI on Kaggle GPU. This REPLACES the earlier "train locally himself" plan.** Decided by Nivedh, voice call 2026-11-29 ~20:05 IST (recorded in MEMORY.md). The 70% plan (`docs/70-percent-plan.md` §3) and the repo notebook (`notebooks/laya_v71_train_backtest.ipynb`) still say "Colab only" — that instruction is superseded by the 2026-11-29 Kaggle decision for this run. The coordinator must confirm the Kaggle route stands before the push (§7, open question 1); if Colab were reinstated, the training commands in §3 are identical except for the kernel-packaging step (§3.1).
2. **Full fine-tuning, NOT LoRA/QLoRA.** Backbone to be chosen by the smoke comparison in §3.2, not predetermined.
3. **Data first, hyperparameters second.** The diagnosis says the classifier learned template grammar, not real law. Do NOT retrain on more templates. The fix is Lane 2's ~4,800 LLM-diversified, scenario-based narratives (§2) + a Human-300 holdout (§3.7, G5). Training on the old 7,500-record template corpus again is not this plan.
4. **Target: minimum 70% exact on unseen questions. NOT REACHED.** No claim in this plan that 70% has been, or will be, reached. It is measured only by the sealed re-run (G6, §3.7) after the Human-300 gate (G5) passes.
5. **Second-opinion discipline (standing):** complex decisions go to both Gemini (Neon, Thinking High) and ChatGPT (GPT-6.2, thinking max; Codex for code) and are checked against our own numbers before use; no private material into them. Perplexity Neo for the trading edge is a separate standing rule and is not part of this plan.

### §0.2 What Run #1 measured (log-derived only — checkpoints were never downloaded and re-verified from files)

Kaggle API submitted kernel, pushed 2026-11-28 22:52 IST, `knnivedhbhat/notebookc0ca5cf1b2`, version 1, `--accelerator NvidiaTeslaT4`. Status verified COMPLETE (last run 2026-11-28 17:22:27 UTC).

| Subset | Best mean val macro-F1 (issue+fact) | Frozen-500 section-exact |
|---|---|---|
| 2k | 0.6753 | 329/500 (65.8%, silent 43) |
| 4k | 0.8291 | 470/500 (94.0%, silent 2) |
| 7.5k | 0.9888 | 499/500 (99.8%, silent 0); train-set 7,490/7,500 (99.9%) |

7.5k-checkpoint backtest through the integrated harness (same run): frozen-500 499/500; **Kaanoon-28 6/28 (21.4%); 16-Q 8/16 (50.0%); Brutal-230 114/230 (49.6%, silent 53)**. Rule-based in the same run: 16-Q 14/16, Brutal-230 215/230 (93.5%). Note the honest discrepancy carried by Lane 3: the integrated-harness rule-based reference measured on this VM is **210/230 (91.3%)**, while the v7 live run (a different code path, RTX) reported 230/230. G4's bar in §3.7 is therefore ≥210/230, not 230/230; do not report a harness 210/230 as "230/230" by citing the v7-live number.

### §0.3 Post-training diagnosis (verified, carried — not re-derived)

- Frozen split leaky: 500/500 validation items share a block signature with train. The 2k→4k→7.5k curve (65.8%→94.0%→99.8% frozen) is a template-memorisation curve; real-text accuracy went *down* vs rule-based.
- Only **58/7,500** train questions mention any act name, **0 mention "section"**. The model outputs issue/fact labels only and never a section; section meanings live in the decision graph (Stage 2), which the classifier never saw.
- Fact states (train+val): unknown 87.2%, supported 11.7%, denied 1.0%, **conflicting 0.1% (236 labels)**. Issue intents: uncertain 84.9%, requested 10.3%, incidental 4.0%, **denied 0.8% (725)**.
- Failure signatures: Kaanoon over-fires bnss-144 + pwdva-20 (15/22 misses each); Brutal under-fires them (top FNs, 24/23) — the maintenance-pair paradox. Custody triple (gwa-1890 + hmga-1956-s6 + welfare-principle) silent on all 5 Kaanoon items that expect it. Residence (pwdva-17/18/19) missed in 5/8 16-Q misses.
- Backbone question OPEN: pure MuRIL 129/230 beat pure mmBERT 114/230 on Brutal; hybrid auto mode was 227/230. Hence the smoke comparison in §3.2 — no predetermined winner.
- `docs/post-training-diagnosis.md` does **not** exist in the working copy checked by Lanes 1 and 4; diagnosis figures are carried from the task brief / 70% plan, not re-derived here. The 70% plan's planning ranges (first trained classifier 50–68% on genuinely unseen human questions; post-expansion 60–78%) are subjective planning ranges, not predictions for this corpus.

### §0.4 What this plan delivers, in order

Phase A pre-run gates (§4 — the 3 blockers, plus the sub-gates folded under them) → corpus build (§2) → backbone smoke + VRAM smoke (§3.2, §3.4) → nested learning curve (§3.5) → calibration on train only (§3.6) → gates G0–G6 in order (§3.7) → Human-300 (§3.7, G5) → sealed re-run only after G5 passes (G6). **Nothing trains until §4 is resolved.**

---

## §1 — The 20+ core keywords (33 total: 27 present, 6 missing)

Source: Lane 1, checked against graph v4.2 (`graph/laya-crpc-bns-section-decision-tree-v4.2.json`, 83 sections). Lane 4 reproduced all 33 presence/missing calls and 71/71 claimed ids. **Read the "Graph status" column with the Lane 4 caveats in §1.2 — "PRESENT" does not mean "legally verified".**

Lane 1's header tally "13 verified / 14 partial" is only reproducible as "≥1 verified id per keyword" (Lane 4, D1-1); at id level only **17/71 ids carry any verified status, 54/71 do not**. This plan counts at id level. Per-keyword verification status must be carried into training labels as a flag (Lane 1 gap 5; Lane 4 §4.4) — nothing in §3's gates currently enforces this, so §4, PG-1/ PG-3 add it as a G0 item.

Each entry below is condensed from Lane 1's full entry (meaning, scenarios, conditions, layman phrasings). For the full wording, read Lane 1. For generation, use Lane 1's meaning + conditions text, subject to the §1.2 corrections — never a generator-invented meaning.

### §1.1 Keyword table

| # | Keyword | Meaning (plain words) | Scenarios (examples) | Conditions | Graph status |
|---|---|---|---|---|---|
| 1 | BNSS s.144 — maintenance of wives, children, parents | Magistrate orders monthly allowance from a person with sufficient means who neglects/refuses to maintain a wife unable to maintain herself (incl. divorced, not remarried), a child, or a parent. Successor to CrPC s.125. | Wife separated 2 yrs, husband pays nothing, for herself + 8-yr-old daughter; mother with no income vs earning son; divorced woman, not remarried, claims. | Respondent has sufficient means; neglect/refusal proved; claimant unable to maintain themselves; Magistrate First Class fixes allowance. Bars: wife in adultery, refusing to live with husband without sufficient reason, or living separately by mutual consent. Husband cannot claim self-maintenance from wife. | PRESENT `bnss-144` — verified (2026-11-26 fresh English retest) |
| 2 | HMA s.24 — maintenance pendente lite | Temporary maintenance *while* an HMA case runs: either spouse with no independent income sufficient for support + case expenses can ask the court in that case for monthly support + litigation expenses until the case ends. | Wife files for divorce, no income, asks for support during case; husband with no income defending a separation petition asks for support + expenses. | HMA proceeding pending (or being instituted); applicant has no independent income sufficient for support and case expenses; application to the court seized of that proceeding. Interim only. | PRESENT `hma-24` — verified |
| 3 | HMA s.25 — permanent alimony | Long-term maintenance settled at/after a divorce, judicial separation or nullity decree: lump sum or monthly/periodical payment up to the applicant's life, on both spouses' income/property, conduct, circumstances. | Lump sum at divorce decree for wife with no property; monthly alimony after separation decree; variation years later on changed circumstances. | HMA decree being passed or passed (divorce, separation, nullity); application to the court under the Act. NOT the remedy for maintenance while still married with no decree — that is BNSS s.144 or HMA s.24. | PRESENT `hma-25` — verified |
| 4 | PWDVA s.20 (monetary reliefs) + s.22 (compensation) | Money relief inside a DV case. s.20: expenses/losses from DV — loss of earnings, medical expenses, property damage, maintenance for woman + children. s.22: additional compensation/damages for injuries, expressly incl. mental torture and emotional distress. | Woman beaten claims hospital bills + lost salary; husband broke belongings + threw her out, claims property cost + children's maintenance; months of mental torture, claims compensation. | s.12 application before Magistrate; expenses/losses resulted from DV; amount adequate, fair, reasonable, consistent with accustomed standard of living (s.20(2)); s.22 requires injuries from acts of DV. Lump sum or monthly. | PRESENT `pwdva-20` verified; `pwdva-22` added in v3 for Brutal B-019, statute text verified, no live-model test yet |
| 5 | Maintenance enforcement & variation — BNSS s.144(3), s.146, s.147 | After an order exists: default without sufficient cause → recovery by warrant + imprisonment per month unpaid (s.144(3)); allowance can be altered on changed circumstances / Civil Court decision (s.146); enforceable by any Magistrate where defaulter is found (s.147). | Husband ordered ₹10,000/month, paid nothing 6 months, wife seeks arrears; husband lost job, seeks reduction; wife got a job, husband seeks cancellation/reduction; defaulter moved city. | s.144 order must already exist; recovery needs failure without sufficient cause (s.144(3) one-year condition per amount due); variation needs changed circumstances or Civil Court decision; enforcement elsewhere needs identity + non-payment satisfied. | PRESENT `bnss-144-3` verified, `bnss-146` verified, `bnss-147` present but **unreviewed — needs human legal review** (new in v4.2) |
| 6 | Custody in matrimonial / DV proceedings — HMA s.26 + PWDVA s.21 | Who children live with + maintenance/education, inside a matrimonial case (HMA s.26) or DV case (PWDVA s.21, temporary custody). Interim orders during case, final provisions in decree, later revocable/variable. PWDVA s.21 can fix visitation for respondent. | Mother asks custody of 8-yr-old + school fees during divorce; father asks interim custody while petition pending; mother in DV application asks temporary custody + supervised visits. | HMA proceeding pending/filed (s.26) or PWDVA application heard (s.21); child is a minor (<18); orders as court deems just and proper, consistently with child's wishes wherever possible; welfare paramount (see #7). | PRESENT `hma-26` verified; `pwdva-21` present but **unreviewed** |
| 7 | Guardianship + welfare-of-the-child — HMGA s.6, GWA ss.7/9/12/17, HMGA s.13 | Who is guardian: HMGA s.6 — for a boy/unmarried girl father is natural guardian, after him mother (illegitimate child: mother first); custody of child under five ordinarily to mother. No natural/testamentary guardian acting → court can appoint/declare guardian under GWA s.7. Deciding rule: welfare of the child is paramount — wider than physical well-being; child's intelligent preference may be considered if old enough. | Mother of 4-yr-old cites under-five rule; both parents dead, grandmother applies to be appointed guardian; father claims natural guardianship but court refuses on welfare; 14-yr-old tells court she wants to live with mother. | Subject is a minor (<18); HMGA applies to Hindus, Buddhists, Jains, Sikhs; GWA irrespective of religion; GWA s.7 order only on application by person desirous of being guardian, relative/friend, or Collector; court satisfied order is for welfare; HMGA s.13(2): no entitlement by virtue of s.6 if court finds it would not be for welfare. | PRESENT `hmga-1956-s6` verified, `gwa-1890` verified, `gwa-7`, `gwa-9`, `gwa-12`, `gwa-17`, `hmga-1956-s13` all present but **unreviewed**, `welfare-principle` verified |
| 8 | Stridhan / joint property — HMA s.27 | Property presented at/about marriage belonging jointly to husband and wife can be dealt with by the court in the decree in an HMA proceeding. **CORRECTED per Lane 4 D1-2 (see §1.2): s.27 covers ONLY property belonging JOINTLY to both spouses. Property belonging solely to the wife (her Stridhan) is, on the section text, OUTSIDE s.27.** Do not teach s.27 as the freestanding Stridhan-return remedy. | Wife asks for return of ₹5 lakh gold + ₹2 lakh cash given at marriage, now held by husband's family — *teach with the joint-only caveat and the D1-A pendency rule (application during pendency, not freestanding; FAO (FC) 29/2022)*; in a divorce decree, wife asks court to divide jointly-bought property. | HMA proceeding pending (section operates through provisions in the decree); property presented at/about marriage; property belongs jointly to both; court makes such provisions as it deems just and proper. Graph note: demand for Stridhan return is inferred from "will not return" in full-case facts; where no demand was ever made, s.27 drops. | PRESENT `hma-27` — verified. **Meaning drifts (Lane 4 D1-2): Lane 1's "in practice the civil route for getting back Stridhan" over-reads the text; the graph's own `meaning.exceptions` flag this as the "BIGGEST MEANING GAP". Correct before generation.** |
| 9 | Criminal breach of trust — BNS s.316 (Stridhan withheld) | Criminal route for withheld Stridhan: property entrusted to a person (e.g. wife's Stridhan to husband/in-laws) dishonestly misappropriated, converted to own use, or used in violation of a legal direction = criminal breach of trust (BNS equivalent of old IPC s.406). | In-laws refuse to return wife's gold and sold part; husband uses wife's fixed deposits entrusted to him for his business without consent; wife files complaint/FIR after leaving home. | Entrustment of property to accused; dishonest misappropriation/conversion/use in violation of legal contract/direction; complaint/FIR by person entitled. | PRESENT `bns-316` — verified. **Only BNS section in the graph** — see M5. |
| 10 | Right to reside in shared household — PWDVA s.17 | Every woman in a domestic relationship has the right to reside in the shared household, whether or not she has any right, title or beneficial interest in it; not to be evicted/excluded except in accordance with law. | Husband threatens to throw wife out of house in his name; in-laws lock woman out of house lived in since marriage; woman with no share asks if she can still stay. | Claimant is a woman in a domestic relationship (PWDVA s.2(f)); premises are a shared household (s.2(s)); right exists irrespective of title/beneficial interest. | PRESENT `pwdva-17` — verified |
| 11 | Protection order — PWDVA s.18 | Court order stopping respondent from committing DV and aiding/abetting it — incl. prohibiting entry to places the woman frequents, communicating with her, or committing DV. Magistrate makes it after hearing both sides, once prima facie satisfied DV has taken place or is likely. | Woman facing repeated threats/intimidation asks court to order husband to stop harassing her (graph note: v2 record follows eviction threats = intimidation → s.18 applies; one test-suite entry disagrees, flagged as likely test error); order stopping husband coming to her workplace / contacting her or relatives. | s.12 application before Magistrate; prima facie satisfaction DV has taken place or is likely; both sides heard (except ex parte under s.23(2) where lawfully granted). | PRESENT `pwdva-18` — verified |
| 12 | Residence order — PWDVA s.19 | Enforceable housing order. While disposing of s.12 application, Magistrate can restrain respondent from dispossessing woman / disturbing possession, from entering the part she occupies, from alienating/disposing of household, direct him to remove himself, or direct him to secure alternative accommodation of same level (or pay rent). | Woman asks court to order husband to leave so she + children can stay; stop husband selling shared house while case pending; rent for alternative accommodation of same standard. | DV established to Magistrate's satisfaction in s.12 proceeding; order is one of the enumerated residence directions. Unlike s.17 (the right itself), s.19 is the order that enforces it — model must not conflate the two. | PRESENT `pwdva-19` — verified |
| 13 | PWDVA procedure — s.12 application, s.23 interim/ex parte, s.26 relief in other proceedings, s.27 jurisdiction | How a DV case is filed/run. s.12 (woman, Protection Officer, or someone on her behalf) is the gateway to ss.18–22; first hearing ordinarily within 3 days. s.23: interim orders, ex parte where application prima facie discloses DV/likelihood. s.26: same reliefs inside another pending proceeding (e.g. divorce). s.27: competent Magistrate is JMFC where woman resides/works, respondent resides/works, or cause of action arose. | Woman asks how to file + how fast first hearing happens; woman in immediate danger asks urgent interim protection; woman already in divorce asks for protection/residence inside that case; woman who moved city asks which Magistrate. | s.12 — application by aggrieved person / Protection Officer / another on her behalf; Magistrate considers any domestic incident report. s.23(2) — prima facie disclosure on woman's affidavit. s.26 — another legal proceeding pending. s.27 — territorial link via residence/business/employment/cause of action. | PRESENT `pwdva-12`, `pwdva-23`, `pwdva-26`, `pwdva-27` — **all unreviewed**. Roadmap notes the open distinction between original s.12, s.26 relief, s.27 jurisdiction — training data must keep them apart. |
| 14 | Contested divorce — HMA s.13 | Ending a Hindu marriage by court decree on a proved ground. Either spouse: adultery, cruelty, desertion continuous ≥2 years, conversion, incurable unsoundness/mental disorder, venereal disease in communicable form, renunciation, respondent not heard of as alive for 7 years. Wife's additional s.13(2) grounds (incl. husband's bigamy, rape/sodomy/bestiality by husband). | Wife files after 2 years' desertion; husband files on cruelty; wife files where husband married again while marriage subsisted; spouse files after other not heard of for 7 years. | Valid HMA marriage; petition proving ≥1 s.13(1) ground (or s.13(2) for wife alone); divorce gate applies — s.13 fires ONLY if divorce was actually asked for, never by default. Desertion requires continuous 2-year period immediately preceding petition. | PRESENT `hma-13` — **no `verification_status` recorded** (present-but-not-retest-verified) |
| 15 | Divorce by mutual consent — HMA s.13B | Both spouses together ask court to dissolve marriage: living separately ≥1 year, unable to live together, mutually agreed marriage should end. Second joint motion 6–18 months after first petition; if not withdrawn, court passes decree. | Couple living separately >1 year jointly file; couple asks how long it takes (first motion, then 6–18 month second-motion window); one spouse withdraws consent before second motion → s.13B fails, contested s.13 is remaining route. | Both present petition jointly; living separately ≥1 year; unable to live together; mutual agreement; second motion by both not earlier than 6 months and not later than 18 months after presentation; petition not withdrawn. | PRESENT `hma-13b` — **no `verification_status` recorded**. Guardrail: s.13B conditional on mutual consent being stated; bare "should I divorce" keeps HMA s.13 and escalates the consent question. |
| 16 | Judicial separation — HMA s.10 (also SMA s.23) | Court decree letting spouses live apart *without* ending marriage. Either party on any s.13(1) ground (wife also s.13(2)). Marriage subsists — neither can remarry — decree can later be a step toward divorce. | Wife wants to live apart from cruel husband but does not want divorce; couple asks for separation decree as trial step; spouse asks whether separation lets them remarry (it does not). | HMA marriage; petition to District Court; ≥1 s.13(1) ground (or s.13(2) for wife). Keep s.13A alternative relief (separation granted instead of divorce inside a divorce proceeding) separate from standalone s.10 petition. | PRESENT `hma-10`, `sma-23` — both **unreviewed**. Roadmap: judicial separation was missing at baseline, added as release-slice requirement. |
| 17 | Restitution of conjugal rights — HMA s.9 (also SMA s.22) | Where one spouse has, without reasonable excuse, withdrawn from society of the other, aggrieved spouse can ask court to order the other to resume cohabitation. Not divorce, not maintenance alone — a decree to live together again. Burden of proving reasonable excuse lies on spouse who withdrew. | Husband whose wife left without reason asks court to order her return; wife whose husband refused to live with her asks for restitution rather than divorce; spouse asks whether restitution stops other filing for divorce (it does not). | Valid HMA marriage; respondent withdrew from society of petitioner; withdrawal without reasonable excuse; court satisfied of truth of petition and no legal ground bars grant. | PRESENT `hma-9` (added in v3 for Brutal B-018; statute text verified, no live-model test yet), `sma-22` (operative text verified from India Code PDF; human legal review still required) |
| 18 | Nullity — void and voidable marriages — HMA ss.11/12 (also SMA ss.24/25) | Decree of nullity: marriage never valid (void) or can be annulled (voidable). Void under s.11 if contravenes s.5(i) (spouse already living — bigamy), s.5(iv) (prohibited relationship), s.5(v) (sapindas). Voidable under s.12: non-consummation owing to impotence, contravention of s.5(ii) (mental capacity), consent by force/fraud, respondent pregnant by another at marriage. | Woman discovers husband already married, asks marriage declared void; man asks annulment for non-consummation owing to impotence; woman asks annulment for consent by fraud; annulment within prohibited degrees. | s.11 — contravention of s.5(i)/(iv)/(v); either party may petition. s.12 — one of s.12(1) voidable grounds, petition by aggrieved party. Void = void from start; voidable = valid until annulled — model must never swap them. | PRESENT `hma-11`, `hma-12` (both **unreviewed**), `sma-24`, `sma-25` (operative text verified from India Code PDF; human legal review still required) |
| 19 | Special Marriage Act reliefs — SMA ss.22–28 (+ s.27A) and ss.36–38 | Parallel regime for civil (registered / inter-faith) marriages. s.22 restitution, s.23 judicial separation, s.24 void, s.25 voidable, s.27 contested divorce, s.27A alternative relief, s.28 mutual-consent divorce. ss.36–38 are SMA's own maintenance/custody: s.36 alimony pendente lite (wife-only, unlike HMA s.24 which covers either spouse), s.37 permanent alimony, s.38 custody. | Couple married under SMA asks mutual-consent divorce (SMA s.28, not HMA s.13B); SMA wife with no income asks interim maintenance (SMA s.36 — wife-only); SMA couple asks custody in decree (s.38); user says "registered marriage" → route to SMA, never HMA by default. | Marriage solemnised/registered under SMA; grounds/waiting periods mirror HMA (e.g. s.27 desertion 2 years, s.28 one-year separation + 6-month second motion); ss.36–38 require proceeding under SMA Chapter V or VI. Explicit SMA statement must never lead to an HMA confirmation prompt. | PRESENT but **PARTIAL** — `sma-22`, `sma-23`, `sma-24`, `sma-25`, `sma-27`, `sma-27a`, `sma-28` present (operative text verified from India Code PDF; human legal review still required). `sma-36`, `sma-37`, `sma-38` present in JSON but explicitly **STAGED, not wired to kept_ids** — predicates built, not reachable by router. Teach them, do not present as live routes until wired. **Lane 4 D1-5: "not wired" is record prose, not structurally verifiable — `kept_ids` is not a structure in the graph JSON (prose only, 30 mentions); JSON *does* contain `stage2:sma-36/37/38-leaf` nodes with incoming edges. Whether runtime emits them is unsettled — needs one runtime probe (§4, PG-2).** |
| 20 | HAMA maintenance — HAMA ss.18–22 | Maintenance inside Hindu law beyond HMA. s.18: Hindu wife entitled to be maintained by husband during lifetime; may live separately without forfeiting claim on statutory grounds (desertion, cruelty, virulent leprosy, husband having another wife living, husband keeping a concubine, husband ceasing to be Hindu, other justifying cause). s.19: widowed daughter-in-law may claim from father-in-law where she cannot maintain herself from own earnings/property, husband's estate, or parents/children. s.20: Hindu must maintain legitimate/illegitimate children and aged/infirm parents. ss.21–22: dependants of deceased Hindu (s.21 definition) can claim out of deceased's estate. | Hindu wife living separately because of husband's cruelty claims s.18; young widow with no income asks father-in-law (s.19); aged infirm parent asks earning child (s.20); dependant of deceased Hindu claims from estate (s.22). | Hindu law applies; s.18 — claimant is Hindu wife; s.18(2) separate-living grounds shown where she lives apart; s.19 — husband dead, claimant unable to maintain herself from own means / husband's estate / father-mother-son-daughter; s.20 — child a minor, or parent aged/infirm and unable to maintain themselves; s.22 — claimant is a s.21 dependant of deceased Hindu. | PRESENT `hama-18`, `hama-19`, `hama-20`, `hama-21`, `hama-22` — all **unreviewed**. Graph's HAMA coverage is maintenance only — adoption is MISSING (M2). |
| 21 | Senior-citizen / parent maintenance — MWPSC Act ss.4/5/9 + s.12 election | MWPSC Act 2007: senior citizen (60+) who cannot maintain themselves from own earnings/property gets fast maintenance remedy against children (or, for childless senior, specified relatives). Tribunal can order monthly allowance. s.12: claimant entitled under both this Act and BNSS s.144 must elect one forum — not both. | 70-yr-old father with no income asks earning son; childless 65-yr-old woman claims from relative in possession of her property or who would inherit; elderly parent asks whether to file under this Act or BNSS s.144 (must choose one). | Claimant is senior citizen (60+, s.2(h)) incl. parent, unable to maintain themselves from own earnings/property; application against ≥1 child (not minors) or, for childless senior, relatives in s.2(g); obligation covers what senior needs to lead a normal life; s.12 election where both available. | PRESENT `mwpsc-4`, `mwpsc-5`, `mwpsc-9`, `mwpsc-12` — all **unreviewed**. For `mwpsc-12` the graph record itself states: "No conditions can be stated — the section text was NOT retrieved in this lane." Train only the election principle, not invented s.12 detail. |
| 22 | Muslim personal law — DMMA 1939 s.2, MWPRDA 1986 ss.3–4, MWPMA 2019 ss.3–4 (triple talaq) | Three linked routes. DMMA s.2: Muslim woman can seek court decree dissolving marriage — husband's whereabouts unknown 4 years, failure to maintain 2 years, imprisonment ≥7 years, failure to perform marital obligations 3 years, impotence, insanity, cruelty, other specified grounds. MWPRDA ss.3–4: divorced Muslim woman entitled to reasonable and fair provision and maintenance within iddat period (per Danial Latifi v. Union of India (2001), may cover future beyond iddat), payment of mahr, return of properties given to her. MWPMA 2019 ss.3–4: any pronouncement of talaq-e-biddat (instant triple talaq), in any form, is void and illegal, so marriage continues. | Muslim woman whose husband has not maintained her 2 years asks dissolution (DMMA s.2); divorced Muslim woman asks mahr + fair provision (MWPRDA s.3); husband pronounced triple talaq by WhatsApp, wife asks if divorce valid (void under 2019 Act s.3); divorced Muslim woman who cannot maintain herself asks Magistrate for order (MWPRDA s.4). | DMMA s.2 — one of enumerated grounds, petition by wife. MWPRDA — divorce has taken place; provision/maintenance within iddat; mahr due must be paid; properties given before/at/after marriage returned. MWPMA 2019 — pronouncement is talaq-e-biddat or similar instantaneous irrevocable form, spoken/written/electronic or otherwise. | PRESENT but **PARTIAL — gap-identified, handoff only, no disposition**: `dmma-1939-s2`, `mwprda-1986-s3`, `mwprda-1986-s4`, `mwpma-2019-s3`. Graph records routes but router must hand off to a human lawyer rather than dispose. Train recognition + handoff, never a confident disposition from these records. |
| 23 | Christian, Parsi, foreign-marriage divorce — Divorce Act 1869 s.10, PMDA 1936 s.32, FMA 1969 s.18 | Non-Hindu, non-Muslim divorce routes. Divorce Act s.10 (as amended 2001): either spouse to a Christian marriage can seek dissolution — adultery, conversion, incurable unsoundness of mind for 2 years, specified diseases, not heard of as alive 7 years, wilful refusal to consummate, disobeying restitution decree; ss.18–19 cover nullity. PMDA s.32: Parsi spouse can sue for dissolution (adultery, cruelty, desertion, conversion), s.30 nullity, s.34 judicial separation. FMA s.18: matrimonial relief for marriage solemnised in a foreign country (ss.17/19 jurisdiction). | Christian couple asks divorce on adultery (Divorce Act s.10); Parsi spouse asks judicial separation not divorce (PMDA s.34); couple married abroad asks where/how to seek relief in India (FMA s.18); Christian spouse asks nullity (Divorce Act ss.18–19). | Divorce Act — Christian marriage, one of s.10(1) grounds. PMDA — Parsi marriage, suit in Parsi Matrimonial Court; graph record notes full s.32 ground list was NOT retrieved — do not state full list as verified. FMA — marriage solemnised outside India; graph record states s.18 text was NOT retrieved — train only scope, not invented detail. | PRESENT but **PARTIAL — gap-identified, handoff only**: `divorce-act-1869-s10`, `divorce-act-1869-s22`, `pmda-1936-s32`, `pmda-1936-s34`, `fma-1969-s18`. **Lane 4 D1-4: meaning cites Divorce Act ss.18–19 (nullity) but no `divorce-act-1869-s18`/`s19` record exists — only s10/s22 are in the graph. Either add to missing list or drop the citation (§4).** |
| 24 | Adoption — JJ Act ss.56–61 + CARA Adoption Regulations 2022 | Adoption of orphan, abandoned or surrendered children, irrespective of adopter's religion, through JJ Act + CARA process. Since JJ (Amendment) Act 2021, adoption order is made by District Magistrate, not the court (s.61). Separate from custody/guardianship and from HAMA adoption (M2). | Couple asks how to legally adopt orphan through CARA; single person asks whether they can adopt abandoned child; who passes adoption order — court or District Magistrate (DM since 2021); family asks about adopting surrendered child + CARA process. | Child is orphan, abandoned or surrendered under JJ Act; adoption follows CARA process under ss.56–57 + Adoption Regulations 2022; adoption order required (DM since 2021). Graph record notes s.61 text itself was NOT retrieved this lane — train process + DM point, not invented section text. | PRESENT `jj-adoption-s61` — **unreviewed** |
| 25 | Child marriage — PCMA ss.3/12 (+ ss.13/16) | Child marriage is *voidable* at option of contracting party who was a child (s.3) — petition for annulment within 2 years of attaining majority. *Void* (not merely voidable) where child was taken/enticed out of lawful guardian's keeping, compelled/induced by deceit, or sold/trafficked for purpose of marriage (s.12). Act also provides injunctions (s.13) and Child Marriage Prohibition Officers (s.16). | Girl married at 16, now 19, asks whether she can annul (s.3 — within 2 years of attaining majority); child sold for marriage, family asks if marriage valid (void under s.12); family asks how to stop child marriage about to be solemnised (injunction s.13; Officer s.16). | s.3 — petitioner was a child at marriage; petition within 2 years after attaining majority; voidable, not void, outside s.12. s.12 — enticement, compulsion, deceit, sale/trafficking for purpose of marriage; then void. Age, timing, forum checks all required — roadmap flags child marriage as needing its own safety, age, timing, voidability and forum checks. | PRESENT `pcma-2006-s3`, `pcma-2006-s12` — both **unreviewed** |
| 26 | Forum — Family Court vs Magistrate (HMA s.19, SMA s.31, Family Courts Act s.7) | *Where* a case is filed. HMA matrimonial matters go to Family Court where established, otherwise District Court; BNSS s.144 maintenance and PWDVA reliefs go to Magistrate (JMFC). HMA s.19 and SMA s.31 set filing/territorial criteria. Family Courts Act s.7(1) Explanation (g): guardianship, custody, access expressly in Family Court. Graph picks the court; user is never asked to pick it. | Wife in Bengaluru asks where to file HMA maintenance petition (Family Court, Bengaluru); woman asks where to file BNSS s.144 (Magistrate's Court where she resides); parent asks where to file guardianship/custody (Family Court); woman who moved cities asks which Magistrate for PWDVA (PWDVA s.27). | Petition under HMA (or matter within Family Courts Act s.7) → Family Court where established, else District Court. BNSS s.144 → Magistrate First Class (s.145 jurisdiction). PWDVA → JMFC (s.27 jurisdiction). Location + proceeding evidence must be sufficient before a forum is named. | PRESENT as procedure nodes `proc-court-family-court`, `proc-court-magistrate` — both verified. **PARTIAL: no dedicated Family Courts Act section record (ss.3/7/8) — see M3. Lane 4 D1-4: meaning cites HMA s.19, SMA s.31, FCA s.7, but no `hma-19`, `sma-31`, or FCA section record exists. Either add these ids to the missing list or drop the citations (§4).** |
| 27 | Birth registration & correction — RBD Act ss.13/15 | Proof-of-identity paperwork constantly needed. Birth must be registered; delayed registration s.13 staged route — late fee within 30 days of occurrence, written permission of Registrar 30 days–1 year, First-Class Magistrate's order after 1 year (s.13(3)). s.15: entry corrected/cancelled by Registrar after inquiry. Birth certificate is standard proof of child's age/parentage in custody/maintenance cases. | Mother needs birth certificate for 8-yr-old for custody case, birth never registered; certificate has wrong date of birth, parent asks how to correct (s.15); birth registered late, family asks whose permission at each delay stage (s.13). | s.13(1) — within 30 days after reporting period: late fee. s.13(2) — 30 days–1 year: written permission of District Registrar + fee + self-attested document (2023 Amendment, w.e.f. 1 Oct 2023). s.13(3) — after 1 year: order of First-Class Magistrate. s.15 — correction/cancellation only by Registrar inquiry. | PRESENT `rbd-1969-s13`, `rbd-1969-s15` (both **unreviewed**), plus `births-deaths-act-1969` (Act-level record) and `doc-birth-certificate` (procedure/document node). **Lane 4 D1-3: Lane 1 called the Act-level record "verified", but it has NO top-level `verification_status` field; its nested `meaning.verification_status` is `"partial"`, with ss.12/s.17(3) resting on secondary summary only. Correct status: partial / no top-level verification — not "verified".** |
| M1 | **MISSING — Succession / inheritance — Hindu Succession Act, 1956 (and personal-law succession)** | Who inherits a deceased person's property, in what shares, with or without a will — incl. widow's, daughter's, mother's rights. Distinct from HAMA s.22 (maintenance of dependants out of an estate), which is not succession. | Widow asks what share of late husband's property she inherits; daughter asks whether she has equal share in father's ancestral property; family asks will vs no will; Muslim/Christian family asks succession under own personal law. | Depends on governing personal law, date of death, whether a will exists, relationship to deceased, property type (ancestral vs self-acquired) — all must be collected before any answer. | **MISSING. Zero mentions of "Hindu Succession" in entire v4.2 JSON. No section record, no node, no edge. Highest-priority missing keyword. Roadmap (§2) already lists succession as needing separate pathway from custody/matrimonial property, with no route built.** |
| M2 | **MISSING — Adoption under HAMA — ss.6–12** | Adoption within Hindu law — who may take a child in adoption, who may give a child in adoption, who may be adopted, legal effects (adopted child becomes child of adoptive parents for all purposes). Hindu-law route, distinct from religion-neutral JJ/CARA route (#24). | Hindu couple asks how to adopt relative's child under Hindu law; widow asks whether she can adopt; family asks what happens to adopted child's rights in birth family. | Governed by HAMA ss.6–12 (capacity to take/give, persons who may be adopted, ceremonies/registration, effects). | **MISSING. Graph contains HAMA records only for ss.18–22 (maintenance). No HAMA adoption section (ss.6–12) exists. User asking about Hindu-law adoption currently gets routed to JJ/CARA or escalates — distinction is lost.** |
| M3 | **MISSING — Family Courts Act, 1984 ss.3/7/8** | Act that creates Family Courts (s.3), defines jurisdiction (s.7 — incl. guardianship, custody, access under s.7(1) Explanation (g)), excludes ordinary courts' jurisdiction where a Family Court exists (s.8). Makes #26's forum answers legally grounded rather than procedural habit. | Same forum scenarios as #26, but where user/lawyer asks *why* Family Court is the forum, or whether District Court can still hear matter where Family Court exists. | Family Court established for area (s.3); matter within s.7 jurisdiction; s.8 ouster where applicable. | **MISSING as section records. Act mentioned 28 times in JSON text; forum procedure nodes cite s.7, but no `family-courts-act-*` section record. Present only by reference, not as citable section.** |
| M4 | **MISSING — Transition — BNSS s.531 / BNS s.358; old CrPC s.125 → BNSS s.144** | 1 July 2024 changeover. BNSS s.144 replaced CrPC s.125 for maintenance; BNSS s.531 and BNS s.358 carry different savings provisions for cases pending at commencement. Application filed before 1 July 2024 vs after governed differently; old orders read under savings provisions. | User cites "CrPC 125" and asks for maintenance — model must map to BNSS s.144, not treat as different remedy; maintenance case filed 2023 still pending, user asks which law applies now; user asks whether old CrPC s.125 order still enforceable. | Dates matter — alleged conduct date, filing date, pendency at commencement kept as separate fields; cases on both sides of 1 July 2024 must be tested. | **MISSING as section records. "s.531" appears 4 times (roadmap/notes only); "s.358" 0 times; no `bnss-531` or `bns-358` record. Roadmap (§1) already requires transition testing; graph has no record to test against. Graph's `old_equivalent` field on `bnss-144` already records CrPC s.125 equivalence — use it for the alias mapping in training data.** |
| M5 | **MISSING — Cruelty / dowry harassment — BNS s.85 + Dowry Prohibition Act, 1961** | Criminal side of matrimonial cruelty and dowry demand. BNS s.85 (successor to IPC s.498A) covers cruelty by husband or his relatives; Dowry Prohibition Act prohibits giving/taking/demanding dowry. Model must recognise them — and must not answer them from civil maintenance sections. | Woman facing cruelty + dowry demands asks what criminal complaint she can file; user asks whether demanding dowry is itself an offence; woman asks how cruelty complaint interacts with maintenance case (parallel remedies, different forums). | Cruelty as defined in BNS s.85; dowry demand/giving/taking as defined in Dowry Prohibition Act; complaint/FIR route, not Family Court petition. | **MISSING. Graph's own `unverified_excluded` list states: "Any BNS section other than BNS s.316 — unverified — do not use as fact." No `bns-85` record (0 mentions of "BNS s.85"/"s.85"). "Dowry Prohibition Act" appears 3 times, only inside a missing-ids flag. No section record, no disposition.** |
| M6 | **MISSING — Definition of domestic violence — PWDVA s.3 (and s.2 definitions)** | Act's own definition: what counts as DV — physical, sexual, verbal/emotional and economic abuse, and harassment incl. dowry-related harassment. Without s.3 the model cannot judge whether alleged facts amount to DV at all; every PWDVA relief (ss.17–22) depends on it. | Woman asks whether husband controlling all money + not letting her work counts as DV (economic abuse); whether constant insults/threats count (verbal/emotional); whether single slap counts or pattern needed. | Act must fall within s.3 (harm/injury, or conduct of kinds listed); parties in domestic relationship (s.2(f)); shared household test (s.2(s)) applies to residence relief. | **MISSING. No `pwdva-3` record; "PWDVA s.3" appears 0 times. Graph routes PWDVA reliefs via triggers/keywords but has no definitional record to ground the threshold question. Most load-bearing hole (Lane 1 gap 2).** |

### §1.2 Lane 4 caveats that change how §1.1 is used (do not drop)

- **D1-1 (tally):** use the id-level count (17/71 verified, 54/71 not) in any report; do not carry "13 verified" without its definition ("≥1 verified id per keyword").
- **D1-2 (hma-27, SUBSTANTIVE):** Lane 1 keyword 8 and Lane 2 F5-E1/F5-E2 meanings repeat the drift ("court can order the return of property owned by one spouse but held by the other" / "owned jointly or by one spouse"). Both contradict the graph's joint-only text. **Fix before generation:** hma-27 meaning = jointly-owned property only; solely-owned Stridhan is outside s.27. Lane 2 F5-E2 (jointly-bought flat) matches the runtime but the graph's own `meaning.exceptions` say s.27 "does not cover property acquired after marriage" and the flat was bought during the marriage — runtime and meaning text disagree with each other here. That tension needs a human legal call, not a lane decision (§4, PG-2; §7).
- **D1-3 (births-deaths-act-1969, minor):** status is partial / no top-level verification, not "verified" — corrected in #27 above.
- **D1-4 (ungrounded citations, minor):** #26 cites `hma-19`, `sma-31`, FCA s.7 with no graph record; #23 cites Divorce Act ss.18–19 with no record. **Resolution required before generation:** either add these ids to the missing list (M7-style) or drop the citations from the keyword meanings (§5, item C-07).
- **D1-5 (SMA ss.36–38, unresolved either way):** do not assert "cannot be emitted" or "can be emitted". One runtime probe is required (§4, PG-2).
- **Spot-checks (Lane 4 §1.7):** meanings/conditions MATCH the graph for #1 (BNSS s.144), #2 (HMA s.24), #10 (PWDVA s.17), #14 (HMA s.13), #21 (MWPSC s.12 — incl. the "no conditions can be stated" handling). #8 drifts (D1-2 above).

### §1.3 Confusable pairs the training data must separate (Lane 1, gap 6 — minimal pairs in §2)

HMA s.24 vs s.25 vs BNSS s.144 vs PWDVA s.20 (four maintenance routes); PWDVA s.17 (right) vs s.19 (order); HMA s.13 vs s.13B (consent); HMA s.10 vs s.13A (separation vs alternative relief); void (s.11) vs voidable (s.12); HMA s.27 (civil) vs BNS s.316 (criminal Stridhan); HMA s.26 vs PWDVA s.21 vs GWA guardianship (three custody routes); JJ/CARA adoption vs HAMA adoption (M2, missing).

### §1.4 Most important gaps (Lane 1, in priority order)

1. **Succession (M1)** — biggest hole; no groundable answer at all. Add Hindu Succession Act records (and personal-law succession) from verified text before training succession items, or train them as explicit handoff-only.
2. **PWDVA s.3 (M6)** — most load-bearing hole; every PWDVA relief depends on it.
3. **BNS s.85 / Dowry Prohibition Act (M5)** — train recognition + handoff only until records exist.
4. **SMA ss.36–38 staged** — teach, do not present as live routes; same caution for gap-identified Muslim/Christian/Parsi/FMA records (#22–23): recognition + handoff, not disposition.
5. **14 of 27 present keywords unreviewed/gap-identified** — "present in the graph" ≠ "legally verified". Per-keyword verification flag into training labels (§1 intro).


---

## §2 — Training template redesign (schema v8.0)

Source: Lane 2 in full. This section is the design; the worked examples themselves live in Lane 2 and are indexed in §2.5 — they are NOT copied here, so that there is one authoritative copy of each example.

### §2.1 What is wrong with the current (v7.1) template — carried from Lane 2 §0

1. **No article/section context anywhere in the record.** A v7.1 record carries `issues` (11 heads), `facts` (28 heads), `enums`, `spans`, `meta.blocks`. No act name, no section number, no section meaning.
2. **Template grammar, not language.** Records are built from `meta.blocks` (e.g. `quoted_maintenance`, `multi_ask_maint_stridhan`, `custody_mother`). Measured: frozen-500 499/500 (99.8%) vs Kaanoon 6/28 (21.4%) vs Brutal 114/230 (49.6%) on the same checkpoint.
3. **No fact binding.** Facts are bare per-head states. Two proceedings or two people in one narrative can get mixed up — the 70% plan's P0 gap.
4. **Starved rare states** (§0.3).
5. **Labels are graph-derived, not independent.** `validation.jsonl` carries no `expected_sections`; sections are produced by running Graph v4 on gold labels. v8 carries `expected_sections` as independently annotated labels, so the graph-oracle test (A2) stops being tautological — with the consequence recorded in §4 (PG-2): independence is precisely what makes 8/19 worked examples fail the oracle.
6. **Default-pair failure signature** (bnss-144 + pwdva-20) and **custody-triple silence** (§0.3) — the clusters Phase C targets first.

**Design principle (Nivedh, 2026-11-29 voice call):** the model must learn the core legal concepts themselves (BNS, BNSS, HMA, etc.) end to end — normal layman questions **plus** full article-section context. The fix is **not** to paste section numbers into the question text (that teaches keyword matching). It is to carry section context as structured supervision alongside a natural narrative, with a controlled second training view that grounds the concept (§2.3).

### §2.2 Schema v8.0 — top-level fields

One record = one full scenario + one layman question narrative + full supervision. JSON, one object per line (JSONL). Field names are frozen by Lane 2; any rename needs a schema-version bump. Full skeleton is Lane 2 §1.8; the field inventory below is the merge summary.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `id` | string | yes | `LAYA8-<FAMILY>-<NNNN>` e.g. `LAYA8-MAINT-0142`. Stable, unique, never reused. |
| `schema_version` | string | yes | `"8.0"` for all records under this redesign. |
| `lang` | enum | yes | `"en"` \| `"kn"` (Kannada script) \| `"kn_roman"` (Kanglish). One record = one language. Parallel-language versions of the same scenario are **separate records** sharing a `scenario_family_id`, never translations counted as independent coverage. |
| `text` | string | yes | The **only** thing the classifier sees at inference time. Natural layman narrative, 30–220 words. Must NOT contain act names, section numbers, or legal jargon in ≥80% of records (§2.3). |
| `scenario` | object | yes | Structured scenario the text was generated from: `summary`, `who`, `what_happened`, `what_they_want`, `timeline`, `distractor` (mandatory, may be `"none"`), `polarity_notes`, `ambiguity`. All plain words, no legal terms. |
| `people` | array | yes | Every person, with stable `person_id` (`P1`, `P2`, …), `role` (`speaker_claimant` \| `spouse` \| `parent` \| `child` \| `in_law` \| `third_party` \| `other`), `relation`, `sex`, `age_band` (`minor_0_5` \| `minor_6_12` \| `minor_13_17` \| `adult` \| `senior` \| `unknown`), `notes`. Min 1. A record with a child **must** have a `child` person entry. |
| `proceedings` | array | yes | Every proceeding/case, each with its own `proceeding_id`, `forum` (`family_court` \| `magistrate_court` \| `high_court` \| `other` \| `unknown`), `kind`, `status` (`not_filed` \| `being_filed` \| `pending` \| `decree_passed` \| `order_exists` \| `unknown`), `parties`, `notes`. May be `[]`. |
| `facts` | array | yes | **Bound** facts (§2.2.1). Replaces the flat 28-key fact dict. |
| `issues` | object | yes | The 11 v7.1 issue heads, same keys and 4 intents (`requested`/`incidental`/`denied`/`uncertain`), kept for backward compatibility with the graph input contract. |
| `enums` | object | yes | `claimant_sex`, `claimant_role`, `modality_time` — same enums as v7.1, plus `claimant_person_id` (new, binds the enums to a person). |
| `section_context` | array | yes | Full article-section context (§2.2.2). Min 1 entry; typically 1–4. The core addition. |
| `expected_sections` | array of string | yes | Independently annotated section ids (e.g. `["bnss-144", "pwdva-20"]`), sorted, deduped. May be `[]` (empty-expected — the correct answer is no section; 5 Kaanoon items are of this type and the classifier over-fired on all 5). **Never generated by running Graph v4.** |
| `spans` | array | yes | Evidence spans (§2.2.3). May be `[]` only if the record is empty-expected *and* no fact is supported. |
| `provenance` | object | yes | Generation + verification audit trail: `generator`, `generator_model`, `generator_prompt_version` (`v8.1`), `seed_scenario_id`, `source` (`fact_bundle` only — `template` is **forbidden** in v8, ingest rejects it; `human_written` is Human-300 only, never in training), `verifier_a`, `verifier_b`, `human_spot_check` (`not_checked` \| `checked_pass` \| `checked_fail`), `text_mentions_act`, `created`. No credential, API key, or endpoint may appear in any provenance field — ever. |
| `meta` | object | yes | Split/grouping keys (§2.4). `blocks` is **deleted** — no template-block field may exist in v8. `scenario_family_id`, `language_group`, `split`, `cluster` (Phase C cluster names: `residence_lockout`, `joint_property_stridhan`, `custody_welfare`, `divorce_stage`, `multi_issue`, `scope_negation_role`, `maintenance_enforcement`). |

#### §2.2.1 Fact binding (P0)

Each bound fact carries: `fact_key` (one of the 28 v7.1 fact keys, plus any new v7.2 keys registered in the schema before use — **no key may be emitted that has no graph producer, A1**), `subject_id` (who the fact is about / who did it), `about_id` (who it affects), `proceeding_id` (a fact about a case must name its `proceeding_id`; a fact with no proceeding binds to `null` explicitly, never by omission), `state` (`supported` | `denied` | `unknown` | `conflicting`), `polarity` (`asserted` | `denied` | `hypothetical` | `quoted` | `questioned` — a hypothetical fact can never be `supported`), `time` (free string anchored to the scenario timeline), `evidence_span` (exact substring + char offsets; every `supported`/`denied` fact **must** have one; `unknown` facts have `null`), `note`.

- **Two-proceeding rule:** if `proceedings` has ≥2 entries, every fact with a non-null `proceeding_id` is checked by the verifier that its subject matches a party of that proceeding; a mismatch rejects the record.
- **Role-swap test (acceptance):** for every record with ≥2 people, the verifier constructs the role-swapped reading (swap P1/P2 subjects) and confirms the labels change — if they don't, the record carries no binding signal and is rejected as uninformative.
- Backward compatibility: the flat 28-key fact dict is derivable from `facts[]` by taking, per key, the state of the fact bound to the legally relevant subject/proceeding (resolution rule: prefer the fact whose `proceeding_id` matches the proceeding named in `what_they_want`, else the most recent). **The derivation function lives in the training pipeline, not in the record — and it does not exist yet (see §4, PG-1).**

#### §2.2.2 `section_context` — full article-section context per record

One entry per section in `expected_sections` (plus, where relevant, one *considered-and-rejected* entry): `keyword_id`, `act`, `act_short`, `section`, `section_id` (graph id format, e.g. `bnss-144`, so supervision joins directly to graph routes), `section_meaning_plain` (1–2 sentences, plain words, no legal jargon), `conditions` (plain words, from Lane 1; verifier checks each against the scenario), `why_applies_here` (one sentence tying the section to *this* scenario's bound facts, naming person ids), `applies` (`true` for sections in `expected_sections`; **≤1** `applies: false` entry per record — a section that looks relevant but does NOT apply, with `why_applies_here` explaining why; these are the antidote to the default-pair over-firing).

- **Source rule:** meaning text must come from Lane 1 / the graph-10x statutory-meaning file, or be drafted and then verified against India Code / the graph meaning — never invented by the generator LLM. The generator may paraphrase a supplied meaning; it may not originate one.
- **`keyword_id` — UNRESOLVED (Lane 4 §2.5, §4.2):** Lane 2 uses 18 invented slugs (`maintenance_monthly`, `custody_welfare`, `divorce_mutual_consent`, …) and says "a mechanical remap pass renames them when Lane 1 ships". **Lane 1 has shipped and defines no `keyword_id` slugs at all** — its entries are numbered 1–27 / M1–M6 with section ids. There is nothing to remap *to*. Resolution is a §4 pre-run gate (PG-1, item C-04): either adopt Lane 2's 18 slugs as the canonical ids (Lane 1's catalogue retrofitted with a mapping table) or define a new mapping table. "Mechanical remap when Lane 1 lands" is no longer an available plan.
- **Succession fact key — NO OWNER (Lane 4 §2.5):** Lane 2 §7.4 / F8-E2 require "Lane 1's new fact keys" (a dedicated succession key) — **Lane 1 defines no fact keys at all**. Until a `succession_share`-type key is registered in the schema with a named producer (classifier head or derivation), F8 records cannot be generated in v8 shape at all — Lane 2's own §5.3 rejection rules would reject them. Owner to be named in §5 (item C-05).

#### §2.2.3 `spans` — evidence spans (clause supervision, A3)

Same shape as v7.1 spans, plus `person_id` / `proceeding_id` binding on every span: `{key, kind, text, start, end, person_id, proceeding_id}`. **A3 rule (hard):** spans are the *only* source of clause-level supervision. Question-level labels are never copied onto every clause. Where a clause has no span, its clause loss is masked. The training code must be audited against this (A3 gate) before Run #2. Span offsets are validated mechanically (substring match at `[start, end)`); a mismatch rejects the record at ingest.

**Lane 4 finding (SUBSTANTIVE in scale): Lane 2's worked-example offsets are 0/79 exact** (55 issue/fact evidence spans across 24 records — 24 `spans[]` entries + 55 fact `evidence_span`s; 10 off by ≤1 character, 68 off by more, 1 span's text does not occur verbatim at all — F1-E2 `divorce_asked`, case difference; 24/24 records have at least one wrong offset). Lane 2 admits the offsets are "hand-written/illustrative", but the caveat understates the scale: no example can be used as-is for any span validation, and Lane 2's own ingest verifier would reject all 24. **Offsets must be regenerated mechanically from the text, never hand-written — and the generator prompt must not be trusted to emit them (§4, PG-1, item C-03).**

### §2.3 The two training views

- **View A — deployment view (100% of records):** input = `text` only. Labels = issues + bound facts + `expected_sections`. This is what is evaluated.
- **View B — concept-grounding view (auxiliary, same records, second pass):** input = `text` + a `section gloss` appended as a separate segment: for each entry in `section_context`, one plain-words sentence — e.g. `"[CONCEPT] Under the Hindu Marriage Act, section 24: a spouse who cannot support themselves can ask the court for monthly money while the case is going on."` The gloss uses the section **meaning**, never the bare citation alone, and the section number appears only inside the gloss. View B trains an auxiliary section-prediction head (multi-label over the 83 sections) with its own loss term; View A keeps the existing issue/fact heads. At inference only View A runs.
- **Act-name budget in `text`:** ≤20% of records may mention an act name or "section" in the layman narrative itself (people do sometimes say "under section 125"), flagged `provenance.text_mentions_act: true` so the split audit can check they are not concentrated in one split. The other ≥80% must read like a person who has never heard of the Act.
- **View B code gap:** there is no section-prediction head for View B in the current code, and no bound-fact→flat-fact derivation function exists in the pipeline (Lane 2 §1.3 says it "lives in the training pipeline" — it does not live anywhere yet). See §4, PG-1.

### §2.4 Scenario-based design — how a record is built

1. **Start from a fact bundle, never from a sentence.** A bundle = 3–5 active facts + 1 incidental distractor + claimant role + timeline + polarity. Written first as a `scenario` object with Lane 1 keyword ids attached.
2. **Attach section context before any prose exists.** List the sections that apply (from Lane 1 keyword → section mapping + graph routes) and write `section_context` + `expected_sections` from the *scenario*, not from the text. This is what makes labels independent of surface phrasing.
3. **Generate the narrative independently per language.** EN, KN script, and Kanglish narratives are generated from the same scenario bundle by separate prompts — **never** by translating an English record. Each language's narrative must sound like a person speaking that language: Kannada narratives use spoken Kannada (not formal written Kannada), Kanglish uses natural Romanised Kannada with English loanwords where speakers actually use them.
4. **Layman-register rules for `text`:** no act names, section numbers, or Latin/legal terms in ≥80% of records; people say "monthly money", "my gold", "thrown out of the house", "my 3-year-old", "he comes home drunk and hits me" — never "maintenance under BNSS 144", "stridhan", "shared household", "welfare principle". The legal concept must be *inferable*, not *stated*. Messy is good: hesitations, background before the question, the question at the end, quoted speech, third-party framing, hypotheticals. 40% of records must be multi-sentence narratives (≥3 sentences). Negation and scope traps are first-class.
5. **Bind, then verify (§2.6).** Facts, spans, and section links are extracted back from the finished text by two independent verifiers; any drift rejects the record.

### §2.5 Worked-example index — 24 examples, 8 families × 3 (Lane 2 §3, authoritative copy)

Section ids used are the graph v4.2 ids (bnss-144, pwdva-17/18/19/20, hma-9/13/13b/24/25/26/27, bns-316, gwa-1890, hmga-1956-s6, welfare-principle). **Adoption/succession sections are provisional (marked †).** Lane 1 + graph-10x must confirm the exact section ids and meanings before any record in those families is generated; the examples show the *shape*, and their `section_id` values must be replaced with verified ids. **Lane 1 has now ruled: HAMA adoption is M2 (missing) and succession is M1 (missing).** Lane 2 §3's own fallback rule therefore applies: those families are generated as `expected_sections: []` + `applies: false` context entries only, or deferred — never with invented section ids. **But Lane 2's F7-E1/E2 and F8-E1/E2/E3 as written carry `applies: true` with `†` ids, not `[]` + `applies: false`. They must be rewritten to the fallback form before generation (§4, PG-1, item C-02).** F7-E3 is the mixed case: its `expected_sections` (`gwa-1890`, `welfare-principle`) are real, but its `section_context` also carries a third, `applies: false` entry with a `†` id — strip at *entry* level, not record level, or a trainable guardianship example is lost. F7-E2 (single woman, prospective adoption) is arguably a JJ/CARA case, not a HAMA case — Lane 2 never uses `jj-adoption-s61`, the one adoption section that IS in the graph (#24); the merge decision on which route its `section_context` should carry belongs to §5 (item C-06).

| Family | Examples (Lane 2 ids) | Expected sections (as written in Lane 2 — see §4 for corrections) | Teaching point |
|---|---|---|---|
| F1 Maintenance | LAYA8-MAINT-0001 (EN), -0002 (EN), -0003 (kn_roman) | F1-E1 `bnss-144` (+ rejected pwdva-20); F1-E2 `hma-13b` (+ rejected bnss-144); F1-E3 `hma-24` | Minimal-pair discipline: maintenance + no violence → bnss-144 only (F1-E1); mirror image, money mentioned but explicitly not needed → hma-13b only (F1-E2); interim bound to pending proceeding PR1 (F1-E3). |
| F2 Custody & welfare | LAYA8-CUST-0001 (EN), -0002 (EN), -0003 (kn) | F2-E1 `gwa-1890`, `hmga-1956-s6`, `welfare-principle`; F2-E2 `bnss-144` (+ rejected gwa-1890); F2-E3 `gwa-1890`, `welfare-principle` | Custody triple that went silent on Kaanoon; word "custody" never appears in F2-E1 text. F2-E2: custody mentioned but explicitly NOT requested. F2-E3: third-party (grandmother) claimant, `claimant_role: other`, hmga-1956-s6 deliberately absent — **but the runtime adds it (see §4, PG-2).** |
| F3 Divorce stage & ancillary relief | LAYA8-DIV-0001 (EN), -0002 (EN), -0003 (kn_roman) | F3-E1 `hma-13` (+ rejected hma-13b); F3-E2 `hma-24`; F3-E3 `hma-25` (+ rejected hma-24) | hma-13 vs hma-13b distinguished by `mutual_consent: denied` (F3-E1 — the only frozen-500 miss, SYN-VA-0105). F3-E2: `divorce_asked` (P1, denied) vs `being_filed` (P2, supported) in the same proceeding. F3-E3: hma-24 vs hma-25 is a *time* distinction (pending vs decreed). PC-5 rename/merge decision on hma-13 vs hma-13b still open (§7). |
| F4 Residence, lockout & DV safety | LAYA8-RES-0001 (EN), -0002 (kn), -0003 (EN) | F4-E1 `pwdva-17`, `pwdva-18`, `pwdva-19`; F4-E2 `pwdva-18`, `pwdva-20`; F4-E3 `pwdva-17`, `pwdva-18` | Biggest Phase C cluster. F4-E1: non-violent lockout; violence `unknown`, NOT denied — missing ≠ false. F4-E2: pwdva-20 as *injury compensation*, not monthly maintenance — same section id, different keyword. F4-E3: actor is mother-in-law (P3), not husband — subject binding is the point. |
| F5 Stridhan & joint property | LAYA8-STR-0001 (EN), -0002 (EN), -0003 (kn_roman) | F5-E1 `bns-316` (+ rejected hma-27); F5-E2 `hma-27`; F5-E3 `bns-316` | Stridhan 0/3 exact on Fresh-20. F5-E1 vs F5-E2 are the stridhan-vs-joint-property minimal pair, distinguished only by *proceeding pending + jointly bought*. **F5-E1/F5-E2 hma-27 meanings repeat the D1-2 drift — correct to joint-only before generation (§4).** F5-E3: `stridhan_sold_or_mortgaged` as a bound fact. |
| F6 Restitution | LAYA8-RES2-0001 (EN), -0002 (EN), -0003 (kn_roman) | All three `hma-9` | F6-E1: "I want him back, not a divorce" — the v7.1 trap. F6-E2: quoted/third-party framing must NOT veto the issue (`claimant_person_id: P3`, `polarity: quoted`). F6-E3: role reversal (male claimant) + genuinely ambiguous facts modelled as `unknown`, not resolved. |
| F7 Adoption † | LAYA8-ADP-0001 (EN), -0002 (kn_roman), -0003 (EN) | F7-E1/E2: `† PENDING LANE 1 CONFIRMATION — do not train`; F7-E3: `gwa-1890`, `welfare-principle` (real) + one `†` rejected entry | **Rewrite to `[]` + `applies: false` (or defer) per §2.5 preamble — Lane 1 ruled M2 missing.** F7-E3 strip at entry level only. |
| F8 Succession † | LAYA8-SUC-0001 (EN), -0002 (kn), -0003 (EN) | All three: `† PENDING LANE 1 CONFIRMATION — do not train` | **Rewrite to `[]` + `applies: false` (or defer) — Lane 1 ruled M1 missing.** F8-E2 stretches `joint_property_claim` for a succession share and says so in its note — a dedicated succession fact key is required before generation (§2.2.2). F8-E3: will-validity fact is `conflicting`, the rare state the corpus starves. Personal law and ancestral-vs-self-acquired must be explicit in `scenario.ambiguity` or the record is held. |

Lane 4 oracle result on these 24 (see §4, PG-2 for the full table): **19 non-provisional examples, 11 exact, 8 over-emit extra sections, never under-emit.** Exact matches (11): F1-E2, F2-E1, F3-E2, F3-E3, F4-E1, F5-E1, F5-E2, F5-E3, F6-E1, F6-E2, F6-E3.

### §2.6 Split design (leak-proof)

- **Grouping keys (in every record's `meta`):** `scenario_family_id` (`SF-<FAMILY>-<NNNN>`) — all narratives from one scenario, every paraphrase, every language version, go to **one** split together (primary grouping key); `language_group` (`LG-<FAMILY>-<NNNN>`) — EN/KN/Kanglish siblings, same grouping, kept as a separate key so the audit can verify no language sibling crosses the split even if a scenario id is mistyped; `seed_scenario_id` (in `provenance`) — bundles that differ only by a swapped name/amount/city are the **same** scenario family; the audit catches this by text similarity, not by trusting ids.
- **Train / group-disjoint dev / frozen synthetic val:** the existing 8,000 v7.1 records are **not** mixed into v8 training data (template data; mixing reintroduces the grammar). They remain as a *diagnostic* set only. v8 train = the ~4,800 new narratives + any v7.1 records that pass a v8 re-annotation (bound facts + section context added by hand — expected to be few; do not bulk-convert).
- **Group-disjoint dev (n ≈ 600, from v8):** held out by `scenario_family_id`, stratified by cluster and language (200/language). **Lane 2's position:** this is the *only* dev set used for model selection, threshold calibration (proper K-fold OOF on train, never on dev), and early stopping. It replaces the frozen 500 as the working gate. **This conflicts with Lane 3 — see §4, PG-3.**
- **Frozen synthetic val (500, v7.1):** kept frozen as a *sanity* check only (it measures template fit). **Lane 2's position:** it is never a gate, never tuned against, never used for calibration (70% plan §11 stop list). **This conflicts with Lane 3 — see §4, PG-3.**
- **Human-300 holdout:** separate (§2.8), never in train/dev.
- **Calibration fold:** a 500-record fold cut from *train* by scenario family, disjoint from train and from dev, used only to fit thresholds (fixes diagnosis §#5: in-sample "OOF" on memorised train predictions moved exact by 2/7,500). **Lane 3 §5 calibrates on full-train OOF predictions instead — compatible in spirit (both train-only) but a different procedure; the final plan names one (§4, PG-3, recommended resolution: Lane 3's full-train OOF, since `calibrate_thresholds.py` implements it and refuses validation files).**

**Disjointness checks (mechanical, at ingest — a failure blocks the corpus):** 8-gram overlap — word 8-grams of `text` (normalised: lowercased, punctuation stripped) vs every record in dev / Human-300 / sealed blind hash index / Kaanoon-28, **0 shared 8-grams**; cosine similarity TF-IDF < **0.80** (Lane 2 §4.3; Lane 3 G0 uses < 0.90 for the leakage gate — **the two numbers differ; the ingest bar is 0.80, the G0 bar is 0.90; both are recorded here and the stricter 0.80 governs corpus acceptance, see §5 item C-12**); scenario-family leakage 0 violations by id join; near-duplicate bundles < 0.55 shared trigram overlap across paraphrases of one seed; label-combination leakage flagged for human review, not auto-rejected; translation-sibling leakage 0 by `language_group`; sealed-index check once, at ingest, by hash only (never opening sealed text), 0 hits. All checks run in the ingest script and write a `split_audit.json` (counts, violations, dispositions). The audit is filed before training; a corpus with an unfiled audit does not train (A5 gate).

### §2.7 Generation plan — producing the ~4,800 LLM-diversified narratives

Total ≈ 4,800. Per cluster, ≈35% EN / 35% KN / 30% Kanglish (adjust by language-specific dev errors); ≥40% multi-issue; ≥100 distinct scenarios per critical active state where feasible; translated duplicates do not count as independent coverage.

| Cluster | Records | Why |
|---|---|---|
| Residence & coercive lockout / DV (pwdva-17/18/19/20) | 1,100 | 12 combined FNs; non-violent lockout, in-laws blocking entry, constructive eviction, shared household without explicit violence, residence after separation |
| Joint property & Stridhan (hma-27, bns-316) | 850 | 5 FNs; stridhan 0/3 exact; co-owned flats/plots/savings, wedding gold held by in-laws, blurred joint-property vs stridhan, gold "for safekeeping" |
| Child custody & welfare (welfare-principle, gwa-1890, hmga-1956-s6, hma-26) | 750 | 8 combined FNs; implicit minor-child mentions, welfare triggers without explicit "custody" wording |
| Divorce stage & ancillary relief (hma-13, hma-13b, hma-24, hma-25, hma-9) | 600 | 5+ FNs; divorce 0/2 exact; interim vs permanent alimony, mutual consent vs contested, restitution |
| Dense multi-issue narratives | 550 | Multi-issue labels cross cluster boundaries; breaks the length-to-label shortcut |
| Scope / negation / role / modality | 500 | Denied, hypothetical, third-party, quoted text; role and scope ambiguity |
| Maintenance / interim / enforcement | 400 | Arrears, variation, enforcement; **maintenance-pair minimal pairs first** (bnss-144/pwdva-20 over-fire vs under-fire paradox) |
| **Total** | **≈4,800** | |

Within every cluster, a fixed share is minimal pairs: each critical distinction gets a pair of records that differ in exactly one bound fact (F1-E1/F1-E2, F2-E1/F2-E2, F5-E1/F5-E2, F3-E1's hma-13/hma-13b). Minimal-pair budget: **≥300 pairs (600 records)** across the corpus, covering: custody vs residence; divorce_asked vs being_filed; stridhan vs joint property; mentioned vs requested; hma-24 vs hma-25 (pending vs decreed); bnss-144 vs pwdva-20 (maintenance vs DV compensation); hma-13 vs hma-13b (contested vs mutual consent); adoption vs guardianship.

**Pipeline (generate from scenarios, never by rewriting sentences):**
1. **Scenario authoring (human + Lane 1):** fact bundles (3–5 active facts + 1 distractor + role + timeline + polarity) authored from Lane 1 keyword entries. Each bundle gets a `seed_scenario_id` and its `section_context` + `expected_sections` are fixed **before** any prose exists, from the Lane 1 keyword → section mapping.
2. **Narrative generation (LLM, per language):** one prompt per language, from the scenario bundle only. Statutory keywords are **forbidden** in the generation prompt for 40% of prompts (lexical ban-list rotation — forces lay-register phrasing); the remaining 60% allow ordinary words but never act/section names. Only generation models/services whose licences/terms permit training use may be used.
3. **Dual-verifier round-trip (automatic, both must pass):** two independent open-weight verifiers (e.g. Qwen2.5-32B-Instruct + Mistral-Small-24B, Apache-2.0 — per the 70% plan) extract issues / bound facts / sections from the generated `text` **without seeing the target labels**. Keep only records where **both** verifiers match the target active labels 100%. Expect ~20–25% discard, >97% fidelity on kept records. A verifier disagreement is a reject, not a tie-break.
4. **Mechanical checks (automatic, at ingest):** JSON schema validation (all §2.2 fields, types, enums); span substring/offset validation; person/proceeding id referential integrity; two-proceeding consistency; role-swap test (§2.2.1); §2.6 disjointness checks; §2.8 minimums.
5. **Human spot-check (5% stratified, KN/Kanglish oversampled):** bilingual reviewers check label correctness, naturalness, and that the text does not smuggle in legal terms. Target ≥98% full-label correctness on the audit sample, **zero** critical polarity or claimant-role errors. A critical error (wrong person, flipped polarity, wrong section) fails the whole scenario family — all its narratives are re-generated, not patched one by one.
6. **Graph-oracle check (A2, on the generated corpus):** gold issues + gold facts → Graph v4 must reproduce `expected_sections` on unambiguous in-scope records. A mismatch is investigated as a *graph* gap or a *label* error — never silently fixed by changing the labels to match the graph (that is circular; the diagnosis §#1). **On Lane 2's own worked examples the oracle would fail 8/19 — see §4, PG-2. This step cannot pass until PG-2 is decided.**

**Rejection rules (any one rejects the record):** either verifier disagrees with any target active label; `text` contains an act name / section number (outside the ≤20% flagged budget) or legal jargon ("stridhan", "shared household", "welfare principle", "restitution of conjugal rights" as a phrase); any span offset mismatch; any dangling person/proceeding id; any `supported`/`denied` fact without an evidence span; any hypothetical fact marked `supported`; any `unknown` fact marked `denied` (missing ≠ false); any section in `expected_sections` without a matching `applies: true` context entry, or vice versa; any `section_context` meaning text not traceable to Lane 1 / graph-10x statutory meaning (generator-invented law); 8-gram / cosine violation vs dev / Human-300 / sealed index / Kaanoon; role-swap test fails; duplicate of an existing record's (scenario_family_id + lang + label tuple) with trigram overlap ≥0.55; record generated by rewriting a v7.1 template sentence (provenance `source` must be `fact_bundle`).

**What must NEVER go into training data:** sealed sets (Fresh-20, Kannada-8) — never opened, never paraphrased, never used as generation seeds, checked by hash only; Kaanoon answers as authority — Kaanoon-28 is evaluation-only (its *questions* may inform cluster allocation, but its answers/labels are never training targets, and no record may be generated by paraphrasing a Kaanoon question); template-only phrasing — no v7.1 template sentence reused, paraphrased, or used as a generation seed; Brutal-230 items — evaluation, generating near-copies trains to the test; Human-300 — locked holdout, never training, never tuning; generator-invented law; any credential, API key, endpoint, or personal data — no real person's case details, all scenarios fictional, names never real litigants; machine-translated duplicates counted as coverage.

### §2.8 Coverage minimums (enforced at ingest, before training)

| Minimum | Count | Why |
|---|---|---|
| `conflicting` fact labels | ≥300 | Was 236 in 8,000 (0.1%); fact class 3 F1 was 0.1111 at 4k. Counterfactual minimal pairs that flip polarity/negation are the source. |
| `denied` issue labels | ≥500 | Was 725 in 8,000 (0.8%); weakest issue state at 4k and 7.5k. |
| `denied` fact labels | ≥800 | Was 2,217 in 8,000 (1.0%) — raise the share, concentrated in divorce_asked, custody_claim, stridhan_claim. |
| Empty-expected records (`expected_sections: []`) | ≥150 (≥3%) | 5 Kaanoon items are empty-expected; classifier over-fired on all 5. The model must learn "no section applies" as a real answer. |
| Multi-issue records (≥2 requested issues) | ≥40% | Breaks single-label shortcuts; matches the dense-narrative cluster. |
| Records with ≥2 people | ≥60% | Fact binding is only exercised when there is someone to bind to. |
| Records with ≥2 proceedings | ≥150 | Two-proceeding binding (F3-E2 pattern) must be represented, not just theorised. |
| Third-party / quoted records (`modality_time: quoted` or `claimant_role: other`) | ≥300 | Quoted/third-party must not be vetoed. |
| Hypothetical records (`modality_time: hypothetical`/`future`) | ≥200 | Future-remedy questions are real requests, not non-asks. |
| High-fan-out fact coverage | ≥100 distinct scenarios each for joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child | 70% plan: missing 5 upstream facts explains ~70% of FNs; per-fact recall gate ≥0.88 each. |
| Per-cluster counts | §2.7 table | Counted before training; a short cluster blocks training. |
| Per-language counts | EN ≈35%, KN ≈35%, Kanglish ≈30% per cluster | Language slices are gated separately; a cluster that is EN-only does not ship. |

### §2.9 Human-300 holdout design (Phase D, 100/language)

- **What:** 300 questions, 100 each EN / Kannada script / Kanglish, fictional, written by bilingual human contributors from bare fact tuples — **never** from v8 templates, never from sealed questions, never by the generation pipeline. Authors must not see the training templates. **Status: Human-300 DOES NOT EXIST YET** (no file under `data/` or `test-bank/` was found by Lanes 3 and 4). G5 cannot run until Phase D delivers it.
- **Strata per language (70% plan §5):** ordinary single-issue 35; multi-issue narratives 25; indirect/colloquial requests 15; negation/scope/role/modality contrasts 15; out-of-scope + genuinely ambiguous 10. Coverage across all 11 issues; minimum 20 positives per issue, 15 per rare fact (hma-27, coercive_eviction_or_lockout), 30 hard negatives/out-of-scope.
- **Gold labels:** ≥2 independent legal annotators establish issues, bound facts, and sections per record (using this same v8 schema, so the holdout is directly comparable); disagreements adjudicated by a qualified reviewer before evaluation. Inter-annotator κ ≥ 0.85 target. Annotators must not see classifier predictions.
- **Purity:** 0 8-gram overlap, cosine < 0.80 vs all v8 train/dev and the sealed blind hash index; dual-annotator Graph v4 label verification on 100% of items.
- **Independence rule (hard):** the Human-300 is a *locked* holdout. If it is ever used for model selection or threshold tuning, it ceases to be a holdout and a fresh confirmation set is required. It is touched only for the pre-sealed evaluation.
- **Translations are not independent observations:** the 100-per-language sets must not be translations of the same 100 scenarios. Authors work from the statutory task specification, not from existing question banks.


---

## §3 — Hardcore fine-tuning run (Kaggle CLI, T4)

Source: Lane 3 in full. Lane 4 verified Lane 3's paths/commands/flags almost exactly (see §4) — with the one blocking exception in §4, PG-1.

### §3.1 Kaggle CLI — exact commands (verified pattern from Run #1)

- **Wrapper (the `kaggle` binary is NOT on PATH; the wrapper only fixes `PYTHONPATH`):** `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`
- **CLI version:** 2.2.5. **Auth:** API token at `~/.kaggle/access_token` (mode 600). **Never print, copy, or paste the token or key into any file, log, notebook, or chat message.**
- **Account:** `knnivedhbhat` (nivedhbhat15@gmail.com). **GPU quota: 30 GPU hours/week (2× Tesla T4 available); a running session counts against it. Remaining quota for this run was NOT verified in any lane — check it before pushing (a stalled run burns quota; §7).**
- **Source of truth:** `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` (read 2026-11-29). `docs/kaggle-cli-api.md` does **not** exist in this working copy.

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5        # token check + kernels on the account
```

**Status / log / output (read-only checks; safe to run any time):**

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels status knnivedhbhat/notebookc0ca5cf1b2   # RUNNING / COMPLETE / FAILED
$K kernels logs   knnivedhbhat/notebookc0ca5cf1b2   # full run logs (text) — the ONLY source of Run #1 numbers so far
$K kernels output -k knnivedhbhat/notebookc0ca5cf1b2 -p ~/workspace/kaggle-output-hardcore
```

Rules learned from Run #1:
- **Never download output to `/tmp`.** It is a 512M tmpfs; the first Run #1 download failed with "No space left on device". Download directly to `~/workspace/...`. Use a NEW directory for this run (`~/workspace/kaggle-output-hardcore`), not `~/workspace/kaggle-output-v1` (Run #1 artifacts).
- A second Run #1 download attempt to `~/workspace/kaggle-output` failed with exit 2 after ~45M partial; retry to a fresh directory, do not resume into a partial one.
- `kernels status` / `logs` 404 before any version is pushed means no submitted run exists yet, not a broken token. `kernels list` is the token check.
- A pushed kernel version is a submitted run: progress only via `status` / `logs` / `output`. There is no live cell view. A browser draft session is separate — its cells, output, and checkpoints do NOT transfer to the submitted run (Run #1's draft sessions and submitted run disagreed on 7.5k progress; trust the submitted run's logs).
- Kernel last run time verified 2026-11-29: `knnivedhbhat/notebookc0ca5cf1b2` status `KernelWorkerStatus.COMPLETE`, lastRunTime 2026-11-28 17:22:27 UTC.

**Packaging the hardcore kernel (execution session, not now):** Run #1's kernel is a copy of the repo notebook with exactly three kinds of edits (verified by diffing `notebooks/laya_v71_train_backtest.ipynb` against `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/notebookc0ca5cf1b2.ipynb`): `CPU_SMOKE_TEST = True` → `False`, `/content/laya-family-law` → `/kaggle/working/laya-family-law`, and the `SKIP (CPU_SMOKE_TEST=True)` strings updated. Reproduce that pattern:
1. Start from the CURRENT repo notebook `notebooks/laya_v71_train_backtest.ipynb` (21 cells: frozen-split check → rule-based self-test → 3-backbone smoke → nested curve → OOF calibration → integrated backtest; deliberately NO sealed cell).
2. Apply the Lane 2 corpus paths and the §3.2 smoke winner (backbone) to the training cells; set `CPU_SMOKE_TEST = False`; replace the Colab clone path with `/kaggle/working/laya-family-law`.
3. Copy the adapted notebook into the kernel directory as `notebookc0ca5cf1b2.ipynb` (same kernel id — a push creates a new version of the same kernel; do NOT create a second kernel id without coordinator approval, or Run #1's history splits).
4. Verify `kernel-metadata.json` in `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/` still reads: `id knnivedhbhat/notebookc0ca5cf1b2`, `is_private: true`, `enable_gpu: true`, `enable_internet: true` (verified 2026-11-29 — internet must stay ON: backbones download from Hugging Face at run time).
5. Before pushing, diff the kernel notebook against the repo notebook and record the diff in the run log; a stale checkout is the classic failure (the notebook prints the repo HEAD it executes — check it against the pushed HEAD before trusting any number).

**Push (execution session only):**

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels push -p ~/workspace/kaggle-kernel/notebookc0ca5cf1b2 --accelerator NvidiaTeslaT4
```

This is the exact Run #1 push form (metadata already has `enable_gpu: true`; the `--accelerator NvidiaTeslaT4` flag is what the 2026-11-28 v1 push used). Then poll with the status/log/output commands only. Expected wall-clock for Run #1: pushed 22:52 IST, finished overnight (Kaggle completion email 2026-11-29 00:10 IST) — budget a similar overnight window; do not assume a duration for the hardcore run, which trains on a larger/different corpus.

**Dependencies — this run must not start until all of these are settled (they belong to other lanes / Phase A):** (1) Lane 1 keywords (§1 — done, subject to §4 corrections); (2) Lane 2 template/corpus (§2 — paths TBD until the corpus lands; until then every `--train-file` / `--val-file` below is a placeholder pointing at the old corpus; substitute the new paths and re-run the §3.7 G0 pre-flight gates on them); (3) Phase A gates A1–A8 (`docs/70-percent-plan.md` §2): dead keys, graph oracle, clause-supervision audit, backbone audit (A4), grouped-split audit (A5), VRAM smoke (A6), brief reconciliation (A7) — training starts only when A1–A8 pass (an A2 oracle failure does not block training but re-scopes the target — record the ceiling); (4) corpus leakage gate (§3.7 G0): 0 shared 8-grams vs every readable reference bank, cosine < 0.90 — on the NEW corpus, not just the old one; plus §4, PG-1–PG-3.

### §3.2 Backbone smoke comparison (BEFORE committing)

No predetermined winner. Three candidates, all already accepted by `scripts/train_v71_classifier.py --backbone` (verified via `--help`):

| Backbone | Licence (as stated in `scripts/smoke_backbones.py`; re-verify at run time via the HF Hub API) | Notes |
|---|---|---|
| `jhu-clsp/mmBERT-base` | MIT | 307M params, 1,833 languages; primary candidate in Run #1 |
| `google/muril-base-cased` | Apache-2.0 | Indian-language focus, transliteration-aware pretraining — serious Kanglish challenger; pure-MuRIL beat pure-mmBERT on Brutal in Run #1 (129/230 vs 114/230) |
| `FacebookAI/xlm-roberta-base` | MIT | Multilingual baseline |

Script: `scripts/smoke_backbones.py` (verified present, `--help` verified). It has two parts; run both, in order, inside the kernel (it needs torch + GPU; on this VM it exits 2 — do not run here):

```bash
# Part (a) — tokenizer-only diagnostics (transformers only, no training):
# fertility (tokens/whitespace word, median + p95) by language (en / kn / kanglish),
# length inflation vs English, truncation rate at max_seq_len 320,
# evidence retention (fraction of annotated spans fully inside the first 320 tokens).
python3 scripts/smoke_backbones.py --part a \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_a.json

# Part (b) — 1-fold smoke-F1: all three backbones on the SAME grouped 2,000-example
# subset, identical exposure, loss, and partitions; per-language section-exact via Graph v4.
python3 scripts/smoke_backbones.py --part b --n-train 2000 --epochs 1 \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_b.json
```

How Part (b) works (verified in source): it groups train records by template-block signature (`meta.blocks` — the corpus carries no `template_family_id`), holds out every 7th signature as dev (~1/7 of signatures), trains each backbone with `--batch-size 4 --grad-accum 2 --lr 2e-5 --max-seq-len 320 --max-clauses 8 --grad-checkpoint --seed 42`, then scores section-exact overall and per language (en / kn / kn_roman) via `tests/recall_eval.py` helpers.

**Selection rule (binding, from the 70% plan / GPT-RERUN):** pick the backbone with the highest **worst-language** section-exact rate. If the top two differ by < ~3pp, the smoke is inconclusive — repeat with more seeds/data; do not declare a winner on a <3pp gap. **Do not train on a backbone whose licence was not confirmed in the run log** (the script re-verifies licences via the HF Hub API and marks them UNVERIFIED otherwise).

**Known discrepancies to record, not to silently fix mid-run:**
- Part (b) trains with `--fp16`, while the full run (§3.3) uses `--bf16`. Note the difference in the run log; if the smoke winner is close, re-confirm it under `--bf16` at the 2k step before committing to the full curve.
- Part (b) is a 1-epoch, 2k-example smoke test (a ~20-minute compatibility check). It is NOT a reliable winner decision on its own — it gates the full run, it does not replace the §3.5 learning curve.
- **BLOCKER (Lane 4 §3.1, L3-2 — see §4, PG-1):** Part (b)'s grouping collapses on v8. `scripts/smoke_backbones.py:202` groups by `tuple(sorted((r.get("meta") or {}).get("blocks", [])))`. Lane 2 deletes `meta.blocks`, so every v8 record gets the single empty signature `()`; "hold out every 7th signature as dev" then yields either an empty or whole-corpus dev set. **Part (b) needs a `scenario_family_id` grouping rewrite before it can run on the new corpus.** Lane 3 §2 warned this "must be re-checked" if Lane 2 changed the grouping — the re-check result is: it is broken for v8.

### §3.3 Full run config

**One-line config:** Backbone per §3.2 smoke winner; loss `weighted_ce` + `--class-weights` (effective-number, β=0.999, unknown 0.25, cap 8×), `focal_ce` (γ∈{0,1,2}) as challenger only; lr 2e-5 encoder / 1e-4 heads; epochs ≤4, patience 2; micro-batch 8 / grad-accum 2 (effective 16); max_seq_len 320, max_clauses 8; bf16 + grad-checkpointing; seed 42; 1-pass span pooling.

**Loss — correction to the task wording (verified in code):**
- **ASL (Asymmetric Loss) is NOT an option and must not be run.** It is a binary multi-label loss: it allows simultaneous supported=0.8 and denied=0.8 on the same head, which is invalid for the 4 mutually exclusive states per issue/fact head. It existed only in the plan and never landed in code (`scripts/train_v71_classifier.py` docstring + `--loss` choices `{weighted_ce, focal_ce}`; `--help` verified).
- **Baseline:** `--loss weighted_ce` — multi-head weighted cross-entropy over the 4 mutually exclusive states per head (softmax per head, Σ p = 1). With `--class-weights`, class weights use effective-number weighting (β=0.999, unknown-state relative weight 0.25, capped at 8×). This is the "class-balanced CE" the task names — it is `weighted_ce + --class-weights`, not a separate loss flag.
- **Challenger:** `--loss focal_ce` — class-balanced focal CE, `L = −w_y (1 − p_y)^γ log p_y`, γ ∈ {0, 1, 2}. Run the challenger ONLY as a second pass on the winning backbone at the 2k step (or on the full set if the 2k baseline is promising but rare-state precision is weak). Select focal only if it improves grouped OOF exact over weighted CE without materially degrading rare-state precision. Do not run both losses at every subset — that doubles GPU time for a comparison the 2k step can settle.
- **Label smoothing = 0.0** (both consultations agree; smoothing compresses rare-head logits). The train script's default loss-weights are `issue:0.30,fact:0.30,enum:0.15,gate:0.10,span:0.05,clause:0.10` — use the script default and record it; the 70% plan's `L_issue + L_fact + 0.5 L_enum + …` decomposition is a different normalisation and must not be pasted over the script's flags.
- Class imbalance is real (maintenance 2,255 requested vs restitution 118, ~19:1, in the old corpus) — that is why weights are capped (8×), not inverse-frequency. Recompute the imbalance table for the NEW corpus in the run log; if Lane 2's corpus changes the ratio materially, re-derive β / unknown-weight / cap from the new counts and record the change (do not carry the old numbers blindly).

**Full command table.** Script: `scripts/train_v71_classifier.py` (verified present, `--help` verified). Run from the repo root, `--device cuda`. Use DISTINCT output dirs from Run #1 (`models/v71-classifier-*` are Run #1's; overwriting them destroys the only record of Run #1's checkpoints on Kaggle output — the local copies were never downloaded).

```bash
# 0. CPU-safe pre-flight (works on this VM too — no torch needed):
python3 scripts/train_v71_classifier.py \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> --check-data-only
# Expected on the OLD corpus: OK: train=7500 val=500. On the NEW corpus, record the
# actual counts; any mismatch vs Lane 2's manifest is a STOP (see §6).

# 1. Shared base flags (backbone substituted from the §3.2 winner):
BASE="--train-file <TRAIN_FILE> --val-file <VAL_FILE> \
  --backbone <SMOKE_WINNER> --epochs 4 --batch-size 8 --grad-accum 2 \
  --lr 2e-5 --head-lr 1e-4 --loss weighted_ce --class-weights \
  --pooling one_pass --max-seq-len 320 --max-clauses 8 \
  --weight-decay 0.01 --warmup-frac 0.1 --patience 2 \
  --device cuda --bf16 --grad-checkpoint --seed 42"

# 2. Nested learning curve (see §3.5 for gates at each step):
python3 scripts/train_v71_classifier.py $BASE --train-subset 2000 --output-dir models/hardcore-2k
python3 scripts/train_v71_classifier.py $BASE --train-subset 4000 --output-dir models/hardcore-4k
python3 scripts/train_v71_classifier.py $BASE                     --output-dir models/hardcore-full
```

Each run writes: `models/hardcore-*/best/` (`model.pt` + `config.json` + `label_maps.json`), `models/hardcore-*/last/`, `models/hardcore-*/train_log.jsonl` (one JSON object per epoch), `models/hardcore-*/data_report.json`. `thresholds.json` is NEVER written by training — it comes from §3.6 calibration. Early stopping: `--patience 2` on mean val macro-F1 (issue+fact), `--min-delta 0.001`; the best checkpoint is kept. Epochs are capped at 4 by the script's design (over-training past 4 epochs on 7.5k synthetic examples memorises templates) — do not pass `--epochs 5+`.

**Corpus paths — parameterised, not hardcoded.** `<TRAIN_FILE>` / `<VAL_FILE>` default to the old corpus:
- Old (default, grouped-split alternative also exists): `data/synthetic_v7_1/train.jsonl` (7,500) / `data/synthetic_v7_1/validation.jsonl` (500, frozen sha256 `7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e`).
- Grouped alternative (verified present): `data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` (7,470) / `grouped_dev.jsonl` (530). Use the grouped files IF the A5 audit / Lane 2 says the new corpus is grouped by scenario family; a random split on scenario-based data leaks families across train/val exactly as the old split leaked block signatures. Record which split was used in the run log — never mix them mid-curve.
- New (Lane 2): substitute Lane 2's train/val paths. The nested sizes then become 2k / 4k / full-N where N = new train size (not necessarily 7,500). If N < 4,000, the curve collapses to 2k / full-N — record that, do not force a 4k step on a smaller corpus. **Lane 4 §4.5 adds the case Lane 3 does not handle: N ≈ 4,200** (Lane 2 §5.1 totals ≈4,800 narratives; §4.2 holds out ≈600 as group-disjoint dev, leaving a train file of ≈4,200), where the 4k step is ~95% of the full set and the 4k→full slope is meaningless. **The curve must be re-stepped for N ≈ 4,200 (e.g. 2k / 3k / full) or the dev carve-out reconsidered (§5, item C-13).**

### §3.4 VRAM math for the T4 (16 GB)

**The authority is the measurement, not this table.** The numbers below are an **order-of-magnitude estimate** (labelled ESTIMATE) built from the verified parameter count (307M, `scripts/smoke_backbones.py` docstring). They exist to show the config is plausible on a 16 GB T4 and to set the smoke-test expectation. The binding evidence is `scripts/vram_smoke.py` (§3.4.1) run on the real GPU with the real corpus — if it disagrees with this table, the measurement wins.

**Estimate (mmBERT-base, 307M params, bf16, grad-checkpointing on):**

| Component | Arithmetic | ESTIMATE |
|---|---|---|
| Weights (bf16) | 307M × 2 B | ~0.61 GB |
| Gradients (bf16) | 307M × 2 B | ~0.61 GB |
| AdamW states m+v (fp32) | 307M × 4 B × 2 | ~2.46 GB |
| fp32 master weights (AdamW) | 307M × 4 B | ~1.23 GB |
| **Static subtotal** | | **~4.91 GB** |
| Activations, micro-batch 8 × 320 tokens (worst-case fully padded), grad-checkpointing on | ~22 layer-boundary activations stored; recompute buffers per layer | ~0.5–1.5 GB |
| CUDA context, fragmentation, tokenizer/workspace headroom | | ~0.5–1.0 GB |
| **Estimated peak, micro-batch 8** | | **~6–7.5 GB** |

Why micro-batch 8 / grad-accum 2 (effective batch 16) fits a 16 GB T4: the static ~4.9 GB dominates and does not grow with batch size; only activations scale with micro-batch, and gradient checkpointing trades ~30% extra compute for storing only layer-boundary activations instead of every layer's intermediates. At micro-batch 8 the estimated peak (~6–7.5 GB) leaves ~8–10 GB of headroom on the T4 (15,360 MiB usable, per the Run #1 Colab T4 report) — and, importantly, it is also inside the vram-smoke gate of < 6.5 GB at micro-batch 8 (the RTX 5050 8 GB portability target; on the 16 GB T4 the same number is a target, not a cap). Dynamic padding (batches padded to the longest sequence in the batch, not to 320) means real usage is below the worst-case padded row above; the 320-token figure is the ceiling, not the typical case. The old 9-pass encoding (one forward pass per clause) is NOT used — the adopted config is 1-pass span pooling (`--pooling one_pass`): each example is ONE sequence plus per-clause span pooling, so sequence count per step is micro-batch × 1, not × 9. (The "~9× VRAM saving" claim for 1-pass is UNVERIFIED — 8.1× padded tokens, not proven VRAM — per the train script docstring; do not repeat it as fact.)

Scaling with micro-batch (activations only; static ~4.9 GB constant): micro-batch 1 ≈ 5.1 GB, 2 ≈ 5.3 GB, 4 ≈ 5.6 GB, 8 ≈ 6–7.5 GB (ESTIMATES — the sweep in §3.4.1 measures all four). If the corpus's real sequences are much shorter than 320 on average (dynamic padding), all four land lower.

#### §3.4.1 VRAM smoke test (mandatory, BEFORE the §3.5 curve)

Script: `scripts/vram_smoke.py` (verified present, `--help` verified). GPU-only; exits 2 on this VM — run it inside the kernel as the first GPU cell after the frozen-split check:

```bash
python3 scripts/vram_smoke.py --backbone <SMOKE_WINNER> \
    --train-file <TRAIN_FILE> --max-seq-len 320 --json-out /tmp/vram_smoke.json
```

What it does (verified in source): (1) micro-batch sweep 1, 2, 4, 8 — forward + backward + optimizer step on REAL tokenized corpus batches, bf16 autocast, gradient checkpointing on, records peak allocated memory per size and the largest fitting size; (2) loss-decrease check — 32 real records, 10 optimizer steps at the largest fitting micro-batch, lr 2e-5, loss must decrease (final < initial); (3) truncation audit at max_seq_len 320 — counts truncated records and ANNOTATED SPANS whose tokens fall beyond 320.

**Gates (all must pass; exit 0 = pass, 1 = gate failure, 2 = torch/transformers missing):**

| Gate | Pass bar |
|---|---|
| Peak memory at micro-batch 8 | < 6.5 GB (portability target; on the 16 GB T4 this is the target, not the cap — but a peak far above it means the config will not port to the RTX 5050) |
| Largest fitting micro-batch | 8 (target; otherwise the report names the largest fitting size as the fallback) |
| Loss decreases on 32-example subset | Yes (final < initial). Non-decreasing loss = the probe training loop is broken, not that the model is bad — STOP. |
| Annotated labels lost to truncation | 0 |

**Fallback ladder if micro-batch 8 OOMs (in order; the train script FAILS loudly with this suggestion — it never silently shrinks the batch):** (a) `--batch-size 4 --grad-accum 4` (same effective batch 16 — re-run that subset with ONLY those two flags changed); (b) `--freeze-backbone` (heads only — a controlled degradation, record it as such); (c) `--lora` (needs `peft`; LoRA rank 8 on attention projections only — and a LoRA checkpoint MUST be merged with `--merge-lora CKPT OUT` before evaluation, since the eval path reads plain `model.pt`). An OOM at 8 is a GATE FAILURE for the target, not a reason to silently shrink the batch — the run log must name the largest fitting size. Never silently discard information beyond 192 tokens or 8 clauses; record truncation events.

### §3.5 Nested subsets / learning curve and acceptance gates

Train in order; do NOT skip ahead to the full set. After each subset, score its BEST checkpoint on the frozen validation split before starting the next subset:

```bash
python3 scripts/train_v71_classifier.py --eval-checkpoint models/hardcore-2k/best/model.pt \
    --val-file <VAL_FILE> --device cuda
# repeat for hardcore-4k and hardcore-full
```

| Step | What runs | Gate to proceed to the next step |
|---|---|---|
| 2k | `--train-subset 2000` | Pipeline works end to end (loss decreases, checkpoint + `train_log.jsonl` exist, frozen-val eval runs). No accuracy bar — this step validates the plumbing and the smoke winner under `--bf16`. If the §3.2 winner looks wrong here (e.g. a language slice collapses), stop and re-examine the smoke, do not push on. |
| 4k | `--train-subset 4000` | Learning-curve slope is visible: record best mean val macro-F1 and frozen-val section-exact for 2k vs 4k. Decision rules (70% plan, GPT-RERUN): 4k→full improves ≥5pp → more diverse data likely worthwhile; 2–5pp → expand targeted weak clusters; <2pp → diagnose labels, graph inputs, model capacity, and domain mismatch BEFORE expanding. These are decision heuristics, not statistical-significance claims — do not report them with paired uncertainty estimates you did not compute. |
| Full (N) | full train file | §3.7 G1–G4 gates. If the full run fails them, do NOT expand the corpus yet — diagnose by head (per-head recall/precision), by cluster, and by language slice, then fix the specific failure (backbone, supervision, gating, or thresholds) and re-run. |

Additional curve diagnostics (record, do not gate on alone): synthetic improves but human-proxy (Kaanoon) stagnates → prioritise narrative realism (Lane 2's job, not more epochs); individual heads improve but graph exact does not → prioritise joint decoding and calibration (§3.6). **Curve re-stepping for N ≈ 4,200:** see §3.3 (e.g. 2k / 3k / full) — the 4k step is ~95% of full-N and its slope is meaningless (§5, item C-13).

### §3.6 Calibration: OOF + Empirical Bayes (TRAIN data only — never the frozen val split)

**Contamination rule (explicit, non-negotiable):** thresholds are calibrated on TRAIN data only via out-of-fold (OOF) predictions. **Never Val-500, never all 8,000 (train+val).** Including Val-500 in OOF calibration would compromise its frozen evaluation status (GPT-RERUN correction). `scripts/calibrate_thresholds.py` enforces this — it REFUSES validation files. Training never writes `thresholds.json`; calibration is a separate step that writes it next to the checkpoint.

```bash
# 1. Dump per-record predictions on the TRAIN split only.
#    (--val-file points at the TRAIN file here — that is deliberate, not a typo.
#     The script refuses validation files, so this is the only way the dump runs.)
python3 scripts/train_v71_classifier.py \
    --eval-checkpoint models/hardcore-full/best/model.pt \
    --val-file <TRAIN_FILE> --device cuda \
    --dump-predictions models/hardcore-full/oof-preds.jsonl

# 2. Calibrate (only on the full-set checkpoint, after the §3.5 curve completes).
python3 scripts/calibrate_thresholds.py \
    --oof-predictions models/hardcore-full/oof-preds.jsonl \
    --train-file <TRAIN_FILE> \
    --checkpoint-dir models/hardcore-full/best \
    --kappas 50,150,300 --max-passes 3
# Writes models/hardcore-full/best/thresholds.json
```

How it works (verified via `--help` + 70% plan §3): per-head thresholds via 5-fold OOF predictions on Train only, then Empirical Bayes shrinkage toward a recall-biased global threshold: `τ_k = [n_k+/(n_k+ + κ)]·τ_k* + [κ/(n_k+ + κ)]·τ_global`, clipped to [0.22, 0.75]. **κ is a hyperparameter, not a default:** compare κ = 50, 150, 300 on grouped dev data, with separate priors for issue intent, fact states, and enums (fixed κ = 150 is unproven — at κ=150 a head with 118 positives gets only ~44% local-threshold weight vs ~94% for 2,255). τ_global maximises micro-F_β=1.75 (recall weighted 3×). Heads with < ~20 positive calibration examples keep the shared threshold. Coordinate refinement: up to 3 regularised passes including paired adjustments for strongly coupled graph inputs, subject to Micro-P_OOF ≥ 0.91; the precision-floor default is 0.91 (Pareto frontier measured at P_micro ∈ {0.88, 0.90, 0.91, 0.93, 0.95} — 0.91 is a starting constraint, not optimal). **Freeze τ before touching Val-500.**

**Acceptance:** ≥ +3pp OOF exact match over independent per-head calibration; smaller gains are inconclusive. Calibrate thresholds **directly against Stage 2 section-set exact match** (with the precision-floor guardrail), not marginal per-head F1 — marginal optimisation under-recalls joint AND gates (0.75 × 0.75 = 0.56 joint recall). Do not let aggregate precision hide critical FPs in individual categories.

**Temperature scaling — CLOSED by Lane 4 (§3.5):** Lane 3 §9.5 left open whether temperature scaling happens inside `calibrate_thresholds.py` or is a separate manual step. **Resolved by source inspection: it is internal, unconditional, and automatic.** `calibrate_thresholds.py:10` docstring ("Temperature scaling FIRST: one temperature per head family"), `:119–130` `apply_temperature` + NLL, `:313–316` grid-searches `temp_issue`/`temp_fact` on OOF NLL before any threshold work, and `:440–441` records both temperatures in `thresholds.json`. There is no `--temperature` flag because none is needed. **Close Lane 3 §9.5 and delete the "execution agent must confirm" step.**

**Ordering constraint:** calibration happens AFTER the full-set training and BEFORE the §3.7 G1 frozen-val backtest of the full checkpoint (thresholds change the decoded sections). The 2k/4k checkpoints are evaluated with argmax decode (no calibrated thresholds) — that is expected and must be noted when comparing curve points.

### §3.7 Evaluation gates (in order; each maps to an exact command)

Run the gates in this order. A gate failure stops forward motion — see §6 for re-run vs data-fix. The harness for G1–G4 is `tests/integrated_backtest.py` (verified present, `--help` verified). **Note:** `scripts/backtest_laya.py` named in the task brief does **not** exist in this working copy — the harness is `tests/integrated_backtest.py`; do not call the non-existent path.

**G0 — Pre-flight (before ANY training or scoring; all CPU-safe except where noted). STOP the run if any fails.**

```bash
# Frozen split identity (old corpus; Lane 2 must supply the new corpus's frozen SHA):
sha256sum data/synthetic_v7_1/validation.jsonl
# Must equal 7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e
python3 scripts/train_v71_classifier.py --train-file <TRAIN_FILE> --val-file <VAL_FILE> --check-data-only
python3 scripts/check_ngram_leakage.py --corpus <TRAIN_FILE> --refs ground-truth/ground-truth-v2-hma27-A.json test-bank/brutal-bank-v1-frozen.json --out results/leakage-hardcore.json
# Gate: 0 shared word 8-grams vs every readable reference bank; max normalised TF cosine < 0.90.
# Sealed banks are checked ONLY through a blind hash index (--sealed-index) by a trusted
# operator — never by opening test-bank/sealed/*.json. If no sealed index exists, the
# sealed check is reported QUEUED (exit 2); the readable-reference checks still decide.
python3 scripts/check_graph_contract.py   # graph contract (A1)
python3 scripts/run_graph_oracle.py --gold <INDEPENDENT_GOLD> --gold-provenance independent  # oracle ceiling (A2)
python3 scripts/check_clause_supervision.py --train-file <TRAIN_FILE> --val-file <VAL_FILE>  # clause supervision (A3)
python3 src/laya_integrated.py --self-test   # integrated runtime, rule-based, no torch
```

Also verify the repo HEAD inside the kernel matches the pushed HEAD (the notebook prints it) and record `git rev-parse HEAD`, the kernel version number, and the corpus SHAs in the run log. **G0 additions from §4 (PG-1/PG-3):** (a) `--check-data-only` must pass on a v8 file (loader change accepted); (b) corpus-acceptance step reading `split_audit.json` + §2.8 minimums — Lane 2's §6 minimums have no owner in Lane 3's runbook, so G0 gains this step or the minimums are unenforced; (c) per-keyword verification flag carried into training labels, so unverified meanings cannot silently become training labels.

**G1 — Frozen synthetic validation (500).** Sanity gate, NOT the 70% proof — it measures in-distribution fit only.

```bash
python3 tests/integrated_backtest.py --mode classifier --suite validation \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_validation.json
# (also: --suite all runs G1–G4 in one command — see below; run per-suite first so a
#  failure is attributable, then --suite all for the filed record.)
```

Bar (70% plan Phase B): micro-R ≥ 0.90, micro-P ≥ 0.92, section-exact ≥ 0.78 (i.e. ≥ 390/500), silent-failure rate < 1% on validation (in-scope questions with zero sections). Plus the gate diagnostics: FN rate introduced by gating ≤ 2%; positive sibling-clause retention ≥ 98%; same-clause mixed-polarity accuracy ≥ 95%; explicit denial suppression ≥ 95%; combined-question requested-issue recall ≥ 92% (drop after combining ≤ 5pp); negation minimal-pair accuracy ≥ 95%; claimant-role accuracy ≥ 95%; mention-vs-request accuracy ≥ 95%; graph input contract coverage 100%. Run #1 reference: 499/500 — a high frozen-val number after the hardcore data rebuild means LESS than it did in Run #1 if the new corpus is still template-shaped; treat it as a sanity gate and move on to G2–G4. **The G1 bar itself is disputed — Lane 2's pre-sealed list demands ≥80% (400/500), Lane 3 gates at ≥78% (390/500). See §4, PG-3; the number is not settled until PG-3 is decided. This plan records both and does not pretend one is agreed.**

**G2 — Kaanoon-28 (real phrasing, evaluation only, never tuned against).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite kaanoon \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_kaanoon.json
# Cross-check with the recall harness (never sealed; refuses test-bank paths):
python3 tests/recall_eval.py --suite kaanoon --json-out results/hardcore_recall_kaanoon.json
```

Bar: improvement over Run #1's 6/28 is required, but no fixed pass number is set in the 70% plan for Kaanoon alone — the binding bars are G5 (Human-300) and G6 (sealed). Record exact / micro-P / micro-R / silent and the per-question misses. The known failure pattern to watch: bnss-144 / pwdva-20 are top false negatives on Brutal but top false positives on Kaanoon — if that inversion persists, it is a Lane 2 minimal-pair problem (target it first in the next data round), not a threshold problem. **Never tune thresholds, data, or prompts against Kaanoon** — it is evaluation only; tuning against it converts it into training data.

**G3 — 16-Q regression (no regression allowed).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite 16q \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_16q.json
```

Bar: still **14/16** (the rule-based reference, misses H6 and H14). Run #1's classifier regressed this to 8/16 — a hardcore checkpoint that does not restore 14/16 FAILS G3 even if G1 looks good. Frozen hashes intact; unit suite green.

**G4 — Brutal-230 (known adversarial bank — regression check, NOT the target).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite brutal \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_brutal.json
```

Bar and honest discrepancy (record both numbers in the report): the integrated-harness rule-based reference measured on this VM is **210/230 (91.3%)**, while the v7 live run (a different code path, RTX) reported 230/230. G4's bar is **no regression vs the harness reference (≥ 210/230) with silent failures driven toward 0**; 230/230 through the harness is the aspiration, not the bar — do not report a harness 210/230 as "230/230" by citing the v7-live number. Run #1's classifier scored 114/230 here (silent 53) — the hardcore run must close most of that gap before G5 is meaningful. Brutal-230 at 100% would still NOT be evidence of generalisation (it is a known bank).

All four suites in one filed command (after the per-suite runs):

```bash
python3 tests/integrated_backtest.py --mode classifier --suite all \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_classifier.json
python3 tests/integrated_backtest.py --mode rule-based --suite all \
    --json-out results/hardcore_backtest_rule_based.json   # baseline comparison, same run
```

**G5 — Human-300 gate (pre-sealed go/no-go; ALL must pass before any sealed GPU run is spent).**

- What: 300 independent human-written questions, 100 per language (English / Kannada script / Kanglish), fictional, by bilingual contributors + independent legal annotators; composition per language 35 ordinary single-issue / 25 multi-issue / 15 indirect-or-colloquial / 15 negation-scope-role-modality contrasts / 10 out-of-scope-or-ambiguous; coverage across all 11 legal issues. Authors work from the statutory task specification, NOT from existing question banks, observed classifier mistakes, or sealed-set distributions. Two independent annotators establish gold issues/facts/sections; disagreements adjudicated by an appropriately qualified reviewer.
- Bar: **≥ 80% exact per language** (≥ 80/100 each — 80/100 gives a 95% Wilson lower bound of 71.1%; 70/100 gives only 60.4%, which is why the ≥75%-overall / ≥70%-per-language relaxation is REJECTED). Also: silent-failure rate ≤ 1.0% and out-of-scope / negated-clause FP rate ≤ 5.0%. Pre-sealed checklist (70% plan §5): graph oracle 100% on validated scenarios → grouped OOF ≥ 75% exact → Val-500 ≥ 80% exact → named contrast diagnostics → Human-300 ≥ 80% per language → sealed ≥ 70% exact. **Note the Val-500 ≥80% in this checklist vs G1's ≥78% — the same PG-3 disagreement, in a third place.**
- **Status: Human-300 DOES NOT EXIST YET** (no file under `data/` or `test-bank/` was found in this planning pass). G5 cannot run until Phase D delivers it. The exact scoring command is therefore TBD — expected form is the integrated harness with a new suite once Phase D lands it; do NOT invent a file path. **Do not inspect Human-300 errors to repeatedly optimise the model and then reuse it as an independent release gate** — once tuned against, it becomes development data and a fresh confirmation set is necessary.
- Also required before sealed: micro-R ≥0.90, micro-P ≥0.92, silent ≤1%, out-of-scope/negated-clause FP ≤5%, top-FN upstream fact recall ≥0.88 each (joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child), graph oracle 100% on supported unambiguous cases.

**G6 — Sealed re-run (ONLY after G5 passes; separate session; frozen checkpoint).**

- Sets (never opened — this plan lists only their names and counts, which the task brief already states): `test-bank/sealed/sealed-fresh-20.json` (20), `test-bank/sealed/sealed-kannada-8.json` (8).
- Targets: **Fresh-20 ≥ 14/20 (70%), Kannada-8 ≥ 6/8 (75%); combined 20/28 (71.4%)**.
- **There is deliberately NO sealed cell in the training notebook and NO sealed command in this plan's runbook** — the sealed re-run happens in a separate session on the frozen checkpoint, after G5 passes. **Open item (§7):** no sealed-capable eval script was verified in this working copy — `tests/integrated_backtest.py` refuses any sealed suite and `tests/recall_eval.py` refuses any path containing `sealed`/`test-bank`. The coordinator must supply or verify the sealed-run mechanism before G6; do not improvise one by editing a harness to accept sealed paths.
- **Disclosure rule (mandatory in the G6 report):** the aggregate sealed results have already informed development priorities — disclose that adaptive exposure. Even at minimum passing counts, Fresh-20 14/20 → Wilson 48.1–85.5%, Kannada-8 6/8 → 40.9–92.9%, combined 20/28 → 52.9–84.8%: the requested ≥70% sample accuracy is measured, but population accuracy ≥70% is NOT statistically established. Neither sealed set measures Kanglish; the Human-300 gate partly addresses that.
- Also re-run at G6 time: Brutal-230, 16-Q, latency (mean per-question time vs the 15 s gate — GPU run only), and the full unit suite.

### §3.8 Sequenced runbook (execution order)

1. Confirm the Kaggle route with the coordinator (§0.1) + check remaining GPU quota.
2. Collect Lane 1 keywords (§1) and Lane 2 corpus paths (§2); substitute `<TRAIN_FILE>` / `<VAL_FILE>`; record the new corpus manifest + SHAs. **Do not start this step until §4 pre-run gates are resolved.**
3. G0 pre-flight (§3.7): frozen SHA, `--check-data-only`, leakage gate, graph contract, oracle, clause supervision, integrated self-test, plus the §4 G0 additions. All must pass.
4. VRAM smoke (§3.4.1) on the §3.2 winner's backbone — actually run it BEFORE the backbone smoke's Part (b) if time is short, since an OOM invalidates the whole curve regardless of backbone.
5. Backbone smoke Part (a) → Part (b) (§3.2); name the winner by worst-language exact; record licences.
6. Curve: 2k → eval → 4k (or re-stepped 3k for N ≈ 4,200) → eval → full (§3.5 gates at each step). If the smoke winner fails at 2k under `--bf16`, re-run 2k on the runner-up before proceeding.
7. OOF dump + calibration (§3.6) on the full checkpoint only; freeze thresholds.
8. Gates G1 → G2 → G3 → G4 (per-suite, then `--suite all` + rule-based baseline) (§3.7).
9. G5 Human-300 — ONLY when Phase D has delivered it; all per-language bars must pass.
10. G6 sealed re-run — separate session, frozen checkpoint, with the §3.7 disclosure. Download all outputs (§3.1) and file the run log (§3.9) before declaring anything complete.

### §3.9 Checkpoints, logging, and rollback

**What must be saved (per run, per subset):**
- `models/hardcore-{2k,4k,full}/best/model.pt` + `config.json` + `label_maps.json` (+ `thresholds.json` added by §3.6 to the full checkpoint only), `last/`, `train_log.jsonl`, `data_report.json`, `oof-preds.jsonl` (full only).
- `results/hardcore_backtest_*.json` (per-suite + `--suite all`, classifier + rule-based), `results/leakage-hardcore.json`, `/tmp/smoke_backbones_a.json` + `/tmp/smoke_backbones_b.json` (copy these out of `/tmp` into `results/` before the kernel ends — Kaggle output download is the only way they survive), `/tmp/vram_smoke.json` (same).
- Run log (one file, `results/hardcore-run-log.md`): every command run, repo HEAD, kernel version, corpus file SHAs + record counts, backbone + licence verification lines, VRAM sweep table, learning-curve table (subset → epochs logged → best mean val macro-F1 → frozen-val exact), calibration κ comparison, and every gate result with its exact command. If a number is log-derived only (checkpoint not downloaded), say so — never present a log line as a file-verified number.
- Download outputs with §3.1 to `~/workspace/kaggle-output-hardcore` and verify the checkpoints exist on disk before declaring the run complete. Run #1's artifacts were never downloaded — do not repeat that.

**Rollback:**
- Every subset keeps its own `best/` checkpoint; rolling back means re-pointing `--checkpoint` / `--eval-checkpoint` at an earlier subset's `best/model.pt` — never delete a subset's checkpoint to "save space" mid-run.
- If the hardcore full checkpoint is worse than Run #1's 7.5k checkpoint on G2–G4, the Run #1 checkpoint remains the filed baseline (its numbers are log-derived; say so). Do not overwrite `models/v71-classifier-*` — the hardcore dirs are separate precisely so rollback is a pointer change, not a recovery operation.
- If a kernel push corrupts the kernel directory, the repo notebook + this plan rebuild it (§3.1) — the kernel directory is a derived artifact, not the source of truth.


---

## §4 — Verification findings + the 3 blockers as pre-run gates

Source: Lane 4 in full. **Nothing trains until PG-1, PG-2, and PG-3 are resolved.** Each blocker below states the exact resolution it needs, its acceptance test, and its owner (owners are named in §5; this section states what "resolved" means).

Lane 4 headline: Lane 1 is the strongest lane (presence/missing calls reproduce almost exactly). Lane 2's examples are structurally sound but fail the graph-oracle test in 8 of 19 cases and have 0/79 correct span offsets. Lane 3's commands/flags/paths reproduce almost exactly, but its runbook cannot execute on Lane 2's v8 corpus as written — the loader and the smoke grouping both assume the v7.1 template shape Lane 2 deletes.

### §4.1 Lane 4 verdict counts (carried verbatim)

| Area | Checked | Agree | Disagree / flag |
|---|---|---|---|
| Lane 1 keyword presence/missing (33 keywords, 71 claimed ids + 6 missing) | 33 keywords | 33 presence/missing calls correct | 4 substantive flags, 2 minor (see §1.2) |
| Lane 1 meanings/conditions (spot-check) | 6 keywords | 5 match the graph | 1 drifts (hma-27, §1.2 D1-2) |
| Lane 2 examples: expected-section ids exist | 24 examples | 19 real ids exist; 5 correctly flagged provisional | 1 mixed example (F7-E3, §2.5) |
| Lane 2 examples: graph actually emits the expected set (oracle run) | 19 non-provisional | 11 exact | 8 over-emit extra sections |
| Lane 2 examples: span offsets | 79 spans (24 records) | 0 exact | 79 wrong (0/79 exact, 24/24 records affected) |
| Lane 2 schema fields vs v7.1 schema + classifier code | 15 top-level fields | field inventory confirmed | `keyword_id` remap target does not exist; `facts` array un-loadable |
| Lane 3 paths/commands/flags | 9 scripts, 2 harnesses, kernel dir, wrapper, frozen SHA, grouped files | all exist; all cited flags/defaults confirmed | 1 code gap blocks execution on v8 (loader); 1 open item closed (temperature, §3.6) |
| Cross-lane consistency | 6 checks | 2 consistent (F7/F8 ↔ M1/M2 direction; gate order names) | 4 inconsistencies (§4.4) |

Lane 4 checks run (for audit): graph JSON (all 71 claimed ids + 6 missing + full-text counts + verification-status tally + `kept_ids` provenance (prose-only) + leaf-node/edge check for sma-36/37/38 + `old_equivalent` for bnss-144 + `meaning`/`conditions` reads); oracle (`evaluate_stage2_v7` on all 24 Lane 2 examples, gold issues + flat facts; flattening exact — no duplicate fact keys in any example); spans (`text.find()` comparison for all 79 spans); schema/code (`schema.json` vs `laya_v7_classifier.py` ISSUES/FACTS/ENUMS — exact match — and `load_corpus_jsonl` span/fact handling; v7.1 `meta.cluster` values enumerated); Lane 3 (`--help` on all 9 scripts + 2 harnesses; `--check-data-only` run (OK 7500/500); frozen SHA; grouped line counts; kernel metadata; 21-cell counts; `CPU_SMOKE_TEST` assignments; live `kernels status` (COMPLETE); source greps for temperature scaling, `--fp16`, `PEAK_MEMORY_TARGET_GB`, `FORBIDDEN_PATH_SUBSTRINGS`, `CUSTODY_VOCAB_DEFAULT`, `meta.blocks` grouping, argparse defaults). Not opened: `test-bank/sealed/*.json` (listed only). No accuracy is claimed in Lane 4.

### §4.2 BLOCKER GATE PG-1 — The v8 code gap blocks the whole run (Lane 2 × Lane 3)

**Statement:** No Lane 3 command can run on Lane 2's corpus until a loader + derivation-function + (for View B) section-head change lands and `--check-data-only` passes on a v8 file. Path substitution alone is insufficient.

**Evidence (Lane 4 §3.1, L3-1):**
- The train-script loader expects `facts` as a dict; v8 `facts` is a list → `AttributeError` on `.items()` (verified in source, Lane 4 §2.5).
- The loader drops `person_id`/`proceeding_id` from spans and ignores `scenario`/`people`/`proceedings`/`section_context`/`expected_sections`/`provenance` entirely.
- There is no section-prediction head for Lane 2's View B auxiliary loss, and no bound-fact→flat-fact derivation function exists in the pipeline (Lane 2 §1.3 says it "lives in the training pipeline" — it does not live anywhere yet).
- Lane 3 lists no loader/model change as a dependency or work item.

**Evidence (Lane 4 §3.1, L3-2 — smoke grouping):** `scripts/smoke_backbones.py:202` groups by `tuple(sorted((r.get("meta") or {}).get("blocks", [])))`. Lane 2 deletes `meta.blocks`, so every v8 record gets the single empty signature `()`; "hold out every 7th signature as dev" then yields either an empty or whole-corpus dev set. Part (b) needs a `scenario_family_id` grouping rewrite before it can run on the new corpus.

**Exact resolution required (all must be true before the Kaggle push):**
1. Loader accepts v8 records: `facts` as a list of bound objects (no `.items()` crash), span `person_id`/`proceeding_id` retained (not silently dropped), `section_context` / `expected_sections` read (not ignored). **Acceptance: `python3 scripts/train_v71_classifier.py --train-file <V8_TRAIN> --val-file <V8_VAL> --check-data-only` exits OK on a v8 file, with counts matching Lane 2's manifest.**
2. Bound-fact→flat-fact derivation function implemented in the pipeline (Lane 2 §1.3 resolution rule: prefer the fact whose `proceeding_id` matches the proceeding named in `what_they_want`, else the most recent), with a unit test on the F3-E2 two-proceeding case (`divorce_asked` P1 denied vs `being_filed` P2 supported in PR1 must not collapse).
3. View B section head implemented (multi-label over the 83 sections, auxiliary loss) OR View B formally deferred in writing by the coordinator with the consequence recorded (the concept-grounding supervision is lost; View A alone is then the whole training signal). Do not silently drop View B — decide it.
4. Smoke Part (b) grouping rewritten from `meta.blocks` to `scenario_family_id` (grouped holdout of scenario families, not block signatures). **Acceptance: Part (b) on a v8 file produces a non-empty, non-whole-corpus dev set and per-language scores.**
5. Sub-items folded under PG-1 (Lane 4 §5, items 4–5): (a) F7/F8 rewritten to Lane 2's own fallback rule — F7-E1/E2 and F8-E1/E2/E3 to `expected_sections: []` + `applies: false` (or deferred); F7-E3 stripped at *entry* level only; JJ/CARA route for F7-E2 decided; succession fact key (`succession_share`-type) registered in the schema with a named producer, or F8 generation deferred in writing; (b) span offsets regenerated mechanically from the text for all 24 worked examples (0/79 exact — §2.2.3) and the generator prompt barred from emitting offsets; (c) hma-27 meaning corrected to joint-only (§1.2 D1-2) in Lane 1's keyword 8, Lane 2's F5-E1/F5-E2 meanings, and every record carrying it; (d) `keyword_id` mapping defined — adopt Lane 2's 18 slugs as canonical (Lane 1 catalogue retrofitted with a mapping table) or define a new mapping table; (e) D1-4 citations resolved — `hma-19`, `sma-31`, Divorce Act ss.18–19 either added to the missing list or dropped from the keyword meanings; (f) schema file `data/synthetic_v8/schema_v8.json` written (JSON Schema encoding §2.2, with the fact-key → graph-producer registry); generator prompt v8.1 + verifier prompts + ingest script (schema validation, span checks, referential integrity, role-swap test, §2.6 disjointness, §2.8 minimums) written and writing `split_audit.json`.

**Do not schedule the Kaggle push before PG-1 is resolved.**

### §4.3 BLOCKER GATE PG-2 — Graph vs Lane 2 labels disagree on the core clusters (8/19 oracle failures)

**Statement:** Decide before generation whether to change the graph/harness or change the labels. Training on labels the frozen graph contradicts caps the pipeline on exactly the clusters Phase C targets.

**Evidence (Lane 4 §2.2 — oracle run, `src/laya_v7_graph.py::evaluate_stage2_v7`, default `custody_vocab="v3_bundled"`, the same default the scoring harnesses use): 11/19 exact, 8/19 mismatch — and in all 8 the graph OVER-emits extra sections; it never under-emits.**

| Example | Lane 2 expects | Graph actually emits (extra in bold) | Cause |
|---|---|---|---|
| F1-E1 (MAINT-0001) | `bnss-144` | `bnss-144`, **pwdva-20** | Lane 2 teaches "maintenance + no violence → bnss-144 only". The graph adds pwdva-20 on `money_fact` alone. The minimal-pair lesson and the graph disagree. |
| F1-E3 (MAINT-0003) | `hma-24` | `hma-24`, **bnss-144**, **pwdva-20** | Interim maintenance inside a pending divorce case also fires the standalone maintenance sections in the runtime. Lane 2's "hma-24 only" label will fail the A2 oracle. |
| F2-E2 (CUST-0002) | `bnss-144` | `bnss-144`, **pwdva-20** | Same pwdva-20 over-fire; the custody minimal pair is contaminated by the maintenance-pair problem. |
| F2-E3 (CUST-0003) | `gwa-1890`, `welfare-principle` | + **`hmga-1956-s6`** | v3_bundled custody vocab adds hmga-1956-s6 for any Hindu minor custody. Lane 2 deliberately excludes it for a grandmother claimant; the runtime does not make that distinction. |
| F3-E1 (DIV-0001) | `hma-13` | `hma-13`, **pwdva-18** | Violence stated (but no protection asked) fires pwdva-18 in the runtime. Lane 2's "violence is stated, no protection asked" teaching point is exactly the case the graph over-fires on. |
| F4-E2 (RES-0002) | `pwdva-18`, `pwdva-20` | `pwdva-18`, `pwdva-20`, **bnss-144**, **pwdva-22** | `money_fact` (₹5,000 hospital cost) fires bnss-144; injury comp fires pwdva-22 as well as pwdva-20. Lane 2's pwdva-20-vs-22 distinction is not what the runtime does. |
| F4-E3 (RES-0003) | `pwdva-17`, `pwdva-18` | `pwdva-17`, `pwdva-18`, **pwdva-19** | Lane 2 withholds s.19 (the enforcing order) where the lockout is by the mother-in-law; the runtime emits it on `residence_claim` + lockout regardless of actor. |
| F7-E3 (ADP-0003) | `gwa-1890`, `welfare-principle` | + **`hmga-1956-s6`** | Same custody-vocab cause as F2-E3 (uncle claimant, not a parent). |
| F8-E1 (SUC-0001) | † (provisional) | `bnss-144`, `pwdva-20` | A succession question is scored as maintenance by the graph, because the record reuses `money_fact` for estate money. This *supports* Lane 2's own warning that succession needs dedicated fact keys — and shows the cost of not having them: the graph will misroute F8-shaped records until the keys exist. |

Exact matches (11): F1-E2, F2-E1, F3-E2, F3-E3, F4-E1, F5-E1, F5-E2, F5-E3, F6-E1, F6-E2, F6-E3. Note F5-E2 (hma-27 for a jointly-bought flat) matches the runtime — but the graph's own `meaning.exceptions` for hma-27 say s.27 "does not cover property acquired after marriage", and the flat was bought during the marriage. So the runtime and the graph's meaning text disagree with each other here; Lane 2 sides with the runtime. That tension needs a human legal call, not a lane decision.

**Custody-vocab contradiction is structural, not a labelling slip (Lane 4 §2.3):** Lane 2's F2-E3 and F7-E3 labels assume the `statutory_primary` custody vocabulary (only `gwa-1890`/`hma-26` kept, companions recorded separately). The scoring path hardcodes the other one: `tests/integrated_backtest.py` passes `custody_vocab="v3_bundled"` at four call sites, and `tests/recall_eval.py:146` sets `CUSTODY_VOCAB_DEFAULT = "v3_bundled"`. Under the harness that will score the hardcore run, those two examples are wrong by construction. Pick one vocab and relabel, or change the harness default — both cannot be kept.

**Exact resolution required (pick one branch per cluster, record the choice, do not pretend it is settled if it isn't):**
- **Branch (a) — change the graph (and the harness default, if `statutory_primary` is chosen):** gate pwdva-20 so it does not fire on `money_fact` alone; gate pwdva-18 so stated violence without a protection ask does not fire it; scope pwdva-19 (actor / enforcing-order conditions); make the custody vocab distinguish third-party claimants (grandmother/uncle) from parents, or change the harness default from `v3_bundled` to the chosen vocab. Each graph change must be a versioned graph change (v4.3 or a named branch), with the oracle re-run on all 24 examples and the result filed.
- **Branch (b) — change the labels:** relabel the 8 examples (and the generation rules that produce their shapes) to match what the frozen graph emits — i.e. accept pwdva-20 alongside bnss-144, pwdva-18 alongside hma-13, pwdva-19 alongside pwdva-17/18, hmga-1956-s6 for third-party custody claimants, bnss-144 + pwdva-22 alongside pwdva-18/20. Record that the pipeline's ceiling on these clusters is then the oracle ceiling, and that the Phase C minimal pairs for those distinctions are teaching the graph's behaviour, not the annotator's.
- **Either branch:** the A2 oracle must be re-run on the generated corpus (Lane 2 §5.2 step 6) and must reproduce `expected_sections` on unambiguous in-scope records — or the mismatch must be filed as a known ceiling with the affected clusters named. A mismatch must never be silently fixed by changing labels to match the graph after generation (circular). **Also required under PG-2:** the SMA ss.36–38 runtime probe (feed SMA maintenance facts through `evaluate_stage2_v7` and read `kept_ids` — D1-5), and the human legal call on F5-E2 / hma-27 "property acquired after marriage".

### §4.4 BLOCKER GATE PG-3 — Frozen-val role and threshold unsettled (Lane 2 vs Lane 3)

**Statement:** Pick one role and one number for the frozen 500, and name the group-disjoint dev as the selection set if Lane 2's rule stands. Record the disagreement and the recommended resolution; do not pretend it is settled if it isn't.

**Evidence (Lane 4 §4.3):**
- Lane 3's order (G1 frozen → G2 Kaanoon → G3 16-Q → G4 Brutal → G5 Human-300 → G6 sealed) matches Lane 2's §4.4 pre-sealed list in *sequence*, but not in *thresholds or roles*: Lane 3 G1 bars frozen exact ≥78% (390/500); Lane 2 §4.4 requires "Val-500 ≥ 80% exact" pre-sealed. Pick one number. (The 70% plan §5 pre-sealed checklist also says Val-500 ≥ 80% exact — a third place the 80% appears.)
- Deeper: Lane 2 §4.2 says the frozen 500 "is never a gate, never tuned against, never used for calibration" and that the group-disjoint dev (≈600) is "the only dev set used for model selection, threshold calibration … and early stopping". Lane 3's training early-stops on `--val-file` (mean val macro-F1, patience 2) — i.e. on the frozen val — and gates on it as G1. Both cannot be the plan. If Lane 2's rule stands, Lane 3 must early-stop and select on the group-disjoint dev, not the frozen file; if Lane 3's stands, Lane 2 §4.2 must be rewritten.
- Lane 2 §4.2 also says calibration uses "a 500-record fold cut from train" while Lane 3 §5 calibrates on full-train OOF predictions. Compatible in spirit (both train-only) but different procedures; the final plan should name one.

**Recommended resolution (Lane 5, to be confirmed by the coordinator — it is a recommendation, not a settled fact):**
1. **Role:** adopt Lane 2's rule — the frozen 500 is a *sanity check only*, never a gate, never tuned against, never used for calibration or early stopping. The group-disjoint dev (≈600, scenario-family-held-out) is the selection / early-stopping / threshold-calibration set. Rationale: the frozen 500 is template-shaped and leaky (500/500 share a block signature with train); using it for selection re-introduces the exact failure Run #1 demonstrated. **Consequence:** Lane 3's training command must early-stop on the group-disjoint dev file, not on `--val-file` pointing at the frozen 500; G1 in §3.7 is then re-scoped to a *reported* sanity number (recorded, not gated), and the binding pre-sealed bar moves to the group-disjoint dev + Human-300.
2. **Number (if the coordinator rejects the role change and keeps G1 as a gate):** use **≥80% (400/500)**, not 78% — because 80% is the number in Lane 2's pre-sealed list and in the 70% plan §5 pre-sealed checklist (two sources vs one), and because a 78% bar that the old template corpus already cleared at 99.8% is not a discriminating gate for the new corpus. Record which number was chosen and where.
3. **Calibration procedure:** name Lane 3's full-train OOF (`calibrate_thresholds.py`, 5-fold OOF on train only) as the procedure, since that is what the code implements and it refuses validation files; Lane 2's "500-record fold cut from train" is then the *fallback* description of the same idea, not a second procedure. **This plan adopts that naming; the coordinator confirms it.**

**Acceptance for PG-3:** a one-paragraph written decision, filed in the run log, stating (i) the frozen 500's role (sanity-only vs gate), (ii) the single number (if it is a gate), (iii) the early-stopping file, and (iv) the calibration procedure. Until that paragraph exists, G1's bar in §3.7 is **disputed** and must be reported as such.

### §4.5 Cross-lane inconsistencies carried (Lane 4 §4 — all four, with their disposition)

| # | Inconsistency | Disposition in this plan |
|---|---|---|
| 1 | F7/F8 vs Lane 1's missing flags: Lane 2 §3 fallback (`[]` + `applies: false`, or defer) vs F7-E1/E2 + F8-E1/E2/E3 as written (`applies: true` with `†` ids). Lane 2 never uses `jj-adoption-s61` for F7-E2. | PG-1 item C-02: rewrite to fallback form before generation; decide JJ/CARA route for F7-E2 (§5, item C-06). |
| 2 | `keyword_id` has no producer (Lane 2 depends on "Lane 1's keyword id"; Lane 1 defines none; 18 slugs are Lane 2 inventions with no mapping table). | PG-1 item C-04: define the mapping / adopt the slugs as canonical. |
| 3 | Gate order and frozen-val status (thresholds/roles). | PG-3 (§4.4). |
| 4 | Lane 2's corpus-acceptance gates (§2.8 minimums + `split_audit.json`) have no owner in Lane 3's runbook; Lane 1's warning (14/27 keywords unreviewed/gap-identified, only 17/71 ids verified) appears nowhere in Lane 3's gates. | G0 gains a corpus-acceptance step (§3.7 G0 additions) + per-keyword verification flag (§5, items C-11/C-12). |
| 5 (minor) | Corpus size vs learning curve: Lane 2 totals ≈4,800 narratives, ≈600 held out as dev, leaving train ≈4,200; Lane 3 handles N < 4,000 but not N ≈ 4,200, where the 4k step is ~95% of full. | §3.3 / §3.5: re-step the curve (e.g. 2k / 3k / full) or reconsider the dev carve-out (§5, item C-13). |
| — | PC-5 rename/merge decision on hma-13 vs hma-13b: left open in Lane 2 §3 (F3-E1 note), with no owner in Lane 1 or Lane 3. | §7, open question 2; owner named in §5 (item C-14). If the ids merge, relabel from the bound `mutual_consent` fact mechanically. |

### §4.6 What Lane 4 confirmed (so execution does not re-verify it)

- Lane 3 §9.5 **closed**: temperature scaling is internal/automatic in `calibrate_thresholds.py` (§3.6).
- ASL absent from `--loss` (verified); loss-weights default string exact; VRAM gate `PEAK_MEMORY_TARGET_GB = 6.5` in `vram_smoke.py:70`; smoke Part (a)/(b) structure; the Colab-vs-Kaggle route conflict is real (notebook cell 0 still says Colab/T4 and the 70% plan says Colab-only — Lane 3 follows the 2026-11-29 Kaggle instruction and flags the conflict, which is the correct handling).
- `check_graph_contract.py` runs; `calibrate_thresholds.py` refuses validation files (FROZEN_VAL_PATH guard + docstring, verified in source).
- `scripts/backtest_laya.py` does **not** exist — Lane 3's correction to `tests/integrated_backtest.py` is right. `docs/kaggle-cli-api.md` does **not** exist — Lane 3's sourcing from the connector doc is right. Human-300 does not exist anywhere under `data/` or `test-bank/` — Lane 3's G5 blocker is right. No sealed-capable eval script exists: `integrated_backtest.py --help` says "'sealed' is refused outright" and `recall_eval.py` has `FORBIDDEN_PATH_SUBSTRINGS = ("sealed", "test-bank")` (line 152) — Lane 3's §9.4 is right.
- **Not re-verified by Lane 4 (inherited, stated as such):** Run #1's numbers, the G3 bar "rule-based 14/16", the G4 harness reference "210/230", the VRAM §3.4 GB table (Lane 3 already labels it ESTIMATE — measurement still owed from `vram_smoke.py` on GPU), GPU quota remaining, and the §3.1 `lastRunTime 2026-11-28 17:22:27 UTC` (status COMPLETE re-verified live; the timestamp itself was not re-checked). No eval was re-run in Lane 4; re-running them is execution work, not verification of the plan.


---

## §5 — Checklist with owners (human vs agent) per item

Owner key: **Agent** = Muse / execution agent (may do it without asking, under Nivedh's permanent blanket permission for Laya work — 2026-11-27; system approval cards are safeguards to batch around, not a reason to ask him again). **Human** = Nivedh and/or a human legal reviewer / annotator — the agent must not decide it alone. **Human (Nivedh)** = Nivedh personally. Where an item says "coordinator", that is the parent orchestrator / merge-lane owner, not Nivedh.

### A. Pre-run gates (§4) — nothing trains until A-01–A-03 are green

| # | Item | Owner | Done when |
|---|---|---|---|
| A-01 | PG-1 resolved: loader + derivation function + View B decision + smoke Part (b) grouping rewrite; `--check-data-only` passes on a v8 file | Agent (code) | §4.2 acceptance tests all pass; diff + test log filed |
| A-02 | PG-2 resolved: graph-vs-labels decision per cluster (branch a or b), recorded; oracle re-run on all 24 examples; custody vocab chosen; SMA probe run; F5-E2/hma-27 legal call made | Human (legal reviewer) for the legal calls; Agent for the oracle re-run and the graph/harness change | Written decision per cluster + oracle table filed; graph version (if changed) named |
| A-03 | PG-3 resolved: frozen-val role + single number + early-stopping file + calibration procedure, in one written paragraph in the run log | Coordinator (decision); Agent (files it) | Paragraph exists; §3.7 G1 bar no longer marked "disputed" |
| A-04 | Kaggle route confirmed with coordinator + remaining GPU quota checked (30 GPU hrs/week; Run #1 consumption not itemised) | Coordinator; Agent (runs the quota check) | Confirmation + quota number in run log; push not attempted before this |
| A-05 | Hardcore kernel notebook adapted from current repo notebook (Lane 2 paths + smoke winner + `CPU_SMOKE_TEST = False` + `/kaggle/working` path), diffed vs repo notebook, diff filed | Agent | Diff filed; repo HEAD printed by notebook matches pushed HEAD |

### B. Corpus build (§2) — agent builds, human verifies

| # | Item | Owner | Done when |
|---|---|---|---|
| B-01 | Schema file `data/synthetic_v8/schema_v8.json` (JSON Schema encoding §2.2, with fact-key → graph-producer registry) | Agent | File exists; validates a sample v8 record |
| B-02 | Generator prompt v8.1 (scenario-bundle → narrative, per language, §2.4 layman-register rules, 40% ban-list rotation) | Agent | Prompt filed; no act/section names in the 40% ban-list prompts |
| B-03 | Verifier prompts (dual-verifier extraction, blind to target labels) + ingest script (schema validation, span checks, referential integrity, role-swap test, §2.6 disjointness, §2.8 minimums) writing `split_audit.json` | Agent | Script runs; `split_audit.json` produced on a test batch |
| B-04 | Scenario bundles authored from Lane 1 keyword entries (3–5 active facts + 1 distractor + role + timeline + polarity), with `section_context` + `expected_sections` fixed before any prose | Human (legal annotator) authors bundles; Agent (generates narratives from them) | Bundles filed with `seed_scenario_id`s; no prose exists before section context is fixed |
| B-05 | ~4,800 narratives generated per §2.7 allocation (1,100 / 850 / 750 / 600 / 550 / 500 / 400), ≥300 minimal pairs (600 records), per-language split ≈35% EN / 35% KN / 30% Kanglish per cluster | Agent | Counts in §2.7 table met; short cluster blocks training |
| B-06 | Dual-verifier round-trip: both verifiers match target active labels 100% (expect ~20–25% discard, >97% fidelity on kept records); disagreement = reject, not tie-break | Agent | Kept-record fidelity measured and filed |
| B-07 | Human spot-check 5% stratified, KN/Kanglish oversampled; target ≥98% full-label correctness, zero critical polarity/claimant-role errors; a critical error fails the whole scenario family (re-generate, not patch) | Human (bilingual reviewers) | Audit sample result filed; failed families re-generated |
| B-08 | Graph-oracle check (A2) on the generated corpus: gold issues + gold facts → Graph v4 reproduces `expected_sections` on unambiguous in-scope records | Agent (runs it); Human (legal reviewer) adjudicates mismatches as graph gap vs label error | Oracle result filed; mismatches adjudicated, never silently fixed by changing labels to match the graph |
| B-09 | Corpus acceptance: §2.8 minimums all green + `split_audit.json` filed (0 shared 8-grams, cosine < 0.80 at ingest, 0 scenario-family/language-group leakage, trigram < 0.55) | Agent | `split_audit.json` filed; a corpus with an unfiled audit does not train |

### C. Corrections and decisions carried from §4 (must land before generation / training)

| # | Item | Owner | Done when |
|---|---|---|---|
| C-01 | hma-27 meaning corrected to joint-only (§1.2 D1-2) in Lane 1 keyword 8, Lane 2 F5-E1/F5-E2 meanings, and every record carrying it | Human (legal reviewer) confirms the corrected wording; Agent applies it | Corrected meaning text filed; no record carries the drifted wording |
| C-02 | F7/F8 rewritten to `expected_sections: []` + `applies: false` (or deferred) — F7-E1/E2, F8-E1/E2/E3; F7-E3 stripped at entry level only | Agent (rewrites); Human (legal reviewer) confirms the fallback is the right disposition | Rewritten examples filed; no `†` id remains in a trainable record |
| C-03 | Span offsets regenerated mechanically from the text for all 24 worked examples (0/79 exact) and for every generated record; generator prompt barred from emitting offsets | Agent | `text.find()` check: all spans exact on the worked examples; ingest span validation passes |
| C-04 | `keyword_id` mapping defined: adopt Lane 2's 18 slugs as canonical (Lane 1 catalogue retrofitted with a mapping table) OR define a new mapping table | Coordinator (decision); Agent (applies the remap) | Mapping table filed; every `section_context[].keyword_id` resolves through it |
| C-05 | Succession fact key registered: a `succession_share`-type key with a named producer (classifier head or derivation) in the schema registry, or F8 generation deferred in writing | Human (legal reviewer) + Agent (schema); Coordinator (if deferred) | Key registered with producer, or written deferral filed |
| C-06 | JJ/CARA route for F7-E2 decided (HAMA vs `jj-adoption-s61`); F7 adoption family section routing named | Human (legal reviewer) | Decision filed; F7-E2 `section_context` carries the decided route |
| C-07 | D1-4 citations resolved: `hma-19`, `sma-31`, Divorce Act ss.18–19 either added to the missing list or dropped from keyword meanings (#26, #23) | Human (legal reviewer) | Meanings no longer cite ids with no graph record, or the ids are listed as missing |
| C-08 | `births-deaths-act-1969` status corrected to partial / no top-level verification (#27) | Agent (applies Lane 4 D1-3) | §1.1 #27 status reads "partial", not "verified" |
| C-09 | SMA ss.36–38 runtime probe: feed SMA maintenance facts through `evaluate_stage2_v7`, read `kept_ids` | Agent | Probe result filed; plan no longer asserts "cannot be emitted" or "can be emitted" without it |
| C-10 | F5-E2 / hma-27 "property acquired after marriage" tension: human legal call (runtime vs graph `meaning.exceptions`) | Human (legal reviewer) | Call filed; F5-E2 label/meaning follows it |
| C-11 | Per-keyword verification flag carried into training labels (Lane 1 gap 5; Lane 4 §4.4) | Agent | Flag present in the v8 schema / training labels; G0 checks it |
| C-12 | G0 gains a corpus-acceptance step reading `split_audit.json` + §2.8 minimums; ingest cosine bar (0.80) vs G0 leakage bar (0.90) recorded — the stricter 0.80 governs corpus acceptance | Agent | G0 checklist in §3.7 updated; both numbers recorded with their scopes |
| C-13 | Learning curve re-stepped for N ≈ 4,200 (e.g. 2k / 3k / full) or the ≈600 dev carve-out reconsidered | Coordinator (decision); Agent (applies the steps) | Curve steps in §3.5 named for the actual N before the run |
| C-14 | PC-5 decision on hma-13 vs hma-13b (rename/merge) — see §7, open question 2 | Human (Nivedh / legal reviewer) | Decision filed; if merged, relabel from bound `mutual_consent` mechanically |

### D. Training run (§3) — agent executes, human does not need to be in the loop

| # | Item | Owner | Done when |
|---|---|---|---|
| D-01 | G0 pre-flight passes (frozen SHA, `--check-data-only`, leakage, graph contract, oracle, clause supervision, self-test + §3.7 G0 additions) | Agent | All G0 commands exit as specified; results in run log |
| D-02 | VRAM smoke passes (§3.4.1: peak < 6.5 GB at micro-batch 8, largest fitting 8, loss decreases, 0 labels lost to truncation) | Agent | `vram_smoke.json` filed; fallback ladder applied only if it fails, and recorded |
| D-03 | Backbone smoke Part (a) → Part (b) (§3.2); winner named by worst-language exact; licences re-verified via HF Hub API in the run log | Agent | Winner + per-language scores + licence lines in run log; <3pp gap → repeat, do not declare a winner |
| D-04 | Nested curve 2k → eval → 4k/3k → eval → full (§3.5), with the §3.5 gates at each step | Agent | Each subset's `best/` checkpoint + `train_log.jsonl` + frozen-val eval filed |
| D-05 | OOF dump + calibration on the full checkpoint only (§3.6); thresholds frozen before touching Val-500; κ comparison (50/150/300) filed; temperature scaling recorded as internal/automatic (§3.6) | Agent | `thresholds.json` written next to the full checkpoint; κ comparison in run log |
| D-06 | Gates G1 → G2 → G3 → G4 per-suite, then `--suite all` + rule-based baseline (§3.7) | Agent | Per-suite JSONs + `--suite all` JSONs filed; G3 ≥14/16 and G4 ≥210/230 checked |
| D-07 | Checkpoints downloaded to `~/workspace/kaggle-output-hardcore` and verified on disk before anything is declared complete | Agent | `model.pt` files exist on disk; run log states file-verified (not log-derived) numbers |

### E. Human-300 and sealed (§3.7, G5–G6) — human-owned, agent must not shortcut

| # | Item | Owner | Done when |
|---|---|---|---|
| E-01 | Human-300 authors recruited (bilingual contributors) + ≥2 independent legal annotators; authors work from the statutory task specification, never from templates / banks / sealed distributions | Human (Nivedh) recruits; Human (annotators) write/annotate | 300 questions (100/language) + gold labels with inter-annotator κ ≥ 0.85 target, adjudicated |
| E-02 | Human-300 delivered as a locked holdout (purity checks: 0 8-grams, cosine < 0.80 vs train/dev/sealed index; dual-annotator Graph v4 verification on 100% of items) | Human (annotators); Agent (runs the purity checks) | Set filed; scoring command named (do not invent a path before it exists) |
| E-03 | G5 gate: ≥80% exact per language, silent ≤1.0%, out-of-scope/negated-clause FP ≤5.0% | Agent (runs it, once delivered) | G5 result filed; all per-language bars pass before any sealed GPU run is spent |
| E-04 | Sealed-run mechanism supplied/verified by the coordinator (no sealed-capable eval script exists yet — §7) | Coordinator | Mechanism named and verified; no harness edited to accept sealed paths by improvisation |
| E-05 | G6 sealed re-run in a separate session on the frozen checkpoint, with the §3.7 disclosure (adaptive exposure; Wilson intervals at minimum passing counts) | Agent (runs it, after G5); Human (Nivedh) receives the disclosed report | Sealed result filed with the disclosure; no re-tuning on sealed (§6) |

**Checklist counts:** A: 5 items · B: 9 items · C: 14 items · D: 7 items · E: 5 items · **Total: 40 checklist items.**

---

## §6 — Stop conditions / kill criteria

### §6.1 What stops the run (STOP — do not continue to the next step)

| Trigger | Action |
|---|---|
| Frozen validation SHA mismatch (`sha256sum` ≠ `7640d067…` for the old corpus; ≠ Lane 2's frozen SHA for the new corpus) | STOP. Do not train or score. Reconcile the split first. |
| `--check-data-only` fails, or train/val counts ≠ Lane 2's manifest | STOP. Data fix required (§6.2). |
| Leakage gate fails (any shared 8-gram vs a readable bank, or cosine ≥ 0.90 at G0 / ≥ 0.80 at ingest) | STOP. Data fix required. Never train on a leaking corpus. |
| Any backbone licence UNVERIFIED in the smoke log | STOP for that backbone. Do not train on it until resolved. |
| VRAM smoke fails (OOM at 8 with no fitting size, loss does not decrease, annotated labels lost to truncation) | STOP. Apply the §3.4.1 fallback ladder; if the ladder fails, STOP and escalate — do not train blind. |
| Loss NaN / exploding, or train loss does not decrease over the first epoch | STOP the subset. Check lr / data / label encoding; do not let it run to epoch 4 hoping it recovers. |
| Early-stopping fires at epoch 1–2 with val macro-F1 far below the previous subset's | STOP the curve. Diagnose before the next subset (likely a data or backbone problem, not a need for more data). |
| G3 regression (16-Q < 14/16) or G4 collapse on the full checkpoint | STOP forward motion to G5/G6. Diagnose by head/cluster/language (§6.2). |
| Kernel FAILED status, or logs stop mid-subset with no error | Do NOT re-push blindly. Read the full logs, find the failing cell, fix the cause, then re-push as a new kernel version. |
| Any §4 pre-run gate (PG-1/PG-2/PG-3) unresolved at push time | STOP. Do not push. (This is the plan-level kill criterion that precedes all of the above.) |
| Sealed gate G6 fails after G5 passed | STOP. Record the result with the §3.7 disclosure. Do NOT re-tune on sealed (see §6.2). |

### §6.2 Re-run vs data fix (decision table)

| Observation | Response |
|---|---|
| Plumbing failure (OOM with a known fallback, transient Kaggle error, wrong path/HEAD, smoke script bug) | **Re-run** the affected step only, with the fix, same data. Record the failed attempt in the run log. |
| Backbone smoke winner is wrong at the 2k step (a language slice collapses, tokenizer fertility is pathological) | **Re-run** the 2k step on the runner-up backbone; update the smoke record. Do not carry a bad backbone through the whole curve. |
| Loss choice is wrong (weighted CE plateaus; rare-state precision collapses) | **Re-run** the affected subset with the `focal_ce` challenger (γ grid {0,1,2}) — one variable changed, everything else fixed. |
| Calibration gains < +3pp OOF exact, or thresholds push precision below the 0.91 floor | **Re-run** calibration with a different κ / precision floor from the §3.6 grid. If no κ helps, the problem is the model or the data, not the thresholds — stop tuning thresholds. |
| Learning curve flat (< 2pp from 4k → full) | **Data fix, not a re-run.** Diagnose labels, graph inputs, model capacity, and domain mismatch before expanding. Do NOT just add 20k repetitive templates — both consultations agree repetitive volume can still sit below 70%. |
| Synthetic improves but Kaanoon / Human-300 stagnates | **Data fix (Lane 2).** Prioritise narrative realism / scenario-based diversity; more epochs or more of the same templates will not help. |
| Per-head recall collapses on a high-fan-out fact (joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child — each unlocks ≥ 2 sections) | **Data fix + loss weighting.** These five are gated individually (recall ≥ 0.88 each in the 70% plan); weight their loss 1.5× and lower their activation thresholds in the next data round. |
| Graph-exact flat while per-head F1 rises | **Joint decoding / calibration fix** (§3.6), not more training. |
| Sealed gate G6 fails after G5 passed | **Do NOT re-tune on sealed.** Record the result with the §3.7 disclosure. The next step is a new data round (Phase C error mining from the NON-sealed gates) and a fresh Human-300 confirmation set — never a sealed-driven patch. |

### §6.3 Kill criteria for the plan itself (when to stop and re-plan, not just re-run)

- **The v8 code gap cannot be closed** (PG-1): if no loader/derivation/View B change can be landed and accepted, the v8 corpus cannot train — the plan stops at Phase A and the coordinator re-scopes (e.g. train a v7.1-shaped corpus with section context added in a loadable form, or defer the hardcore run).
- **The graph-vs-labels decision cannot be made** (PG-2): if neither branch (a) nor (b) is chosen, generation cannot start — the labels it would produce are known to be contradicted by the frozen graph on the core clusters.
- **Human-300 cannot be staffed** (E-01): if no bilingual authors + ≥2 legal annotators are recruited, G5 cannot run, and G6 must not be spent — the 70% claim cannot be measured. The plan then stops at G4 and the gap is reported as a staffing blocker, not a model result.
- **The sealed mechanism cannot be supplied** (E-04): if no sealed-capable eval script/mechanism is verified, G6 cannot run — do not improvise one by editing a harness to accept sealed paths.

---

## §7 — Open questions

1. **Kaggle route confirmation (Lane 3 §0, §9.10).** The 70% plan and the repo notebook say Colab-only; the 2026-11-29 ~20:05 IST instruction says Kaggle CLI. This plan follows Kaggle per the task brief and the Run #1 precedent. **Coordinator confirmation required before the push.** If Colab is reinstated, §3.1's kernel-packaging step is replaced by the Colab path (`notebooks/laya_v71_train_backtest.ipynb` with `CPU_SMOKE_TEST = False`); the training commands are otherwise identical.
2. **PC-5: hma-13 vs hma-13b decision.** The rename/merge decision is still open (Lane 2 §3, F3-E1 note; Lane 4 §4.5). If the ids merge, relabel every F3 record mechanically from the bound `mutual_consent` fact — which is exactly why the fact is stored bound and separately from the label. **Owner: §5 item C-14 (Nivedh / legal reviewer). Unresolved at merge time.**
3. **Frozen-val role and number (PG-3, §4.4).** Lane 2 forbids the frozen 500 as a gate/selection/early-stopping set and demands ≥80% pre-sealed; Lane 3 early-stops on it and gates G1 at ≥78%. Recommended resolution is in §4.4 (sanity-only role; group-disjoint dev as the selection set; 80% if it stays a gate; Lane 3's full-train OOF as the calibration procedure) — **a recommendation, not a settled fact. The coordinator's one-paragraph decision is the acceptance test.**
4. **India Code verification.** No section meaning in this plan has direct India Code verification (mirror sites only — graph-10x status). Meanings are carried from the graph-10x statutory-meaning file and the diagnosis; human legal review is still open. A meaning that fails verification is corrected in `section_context`, and every record carrying it is re-verified (dual-verifier re-run on the corrected meaning). **Owner: human legal reviewer. Unmeasured until done.**
5. **Sealed-eval script gap.** No sealed-capable eval script was verified in this working copy — `tests/integrated_backtest.py` refuses any sealed suite and `tests/recall_eval.py` refuses any path containing `sealed`/`test-bank`. The G6 mechanism must be supplied/verified by the coordinator; do not improvise one by editing a harness to accept sealed paths. **Owner: coordinator (§5 item E-04).**
6. **Remaining Kaggle GPU quota.** Account quota is 30 GPU hours/week; Run #1's consumption is not itemised in the logs read, and remaining quota was NOT verified in any lane. **Check before pushing (a stalled run burns quota). Owner: agent (§5 item A-04).**
7. **New-corpus paths, record counts, and frozen SHA are TBD (Lanes 1–2).** Every `<TRAIN_FILE>` / `<VAL_FILE>` / `full-N` in §3 is a parameter until Lane 2's corpus lands. The grouped-split files (`data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` 7,470 / `grouped_dev.jsonl` 530) exist, but whether the hardcore run uses them or Lane 2's new grouped files is an A5/Lane 2 decision, not this plan's.
8. **The hardcore kernel notebook does not exist yet.** Run #1's kernel notebook is the verified template (§3.1); the hardcore adaptation (Lane 2 paths + smoke winner + `CPU_SMOKE_TEST = False`) is execution-session work, not done here.
9. **`docs/kaggle-cli-api.md` does not exist** in this working copy (the task brief said "if present"). The Kaggle commands here come from `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` (verified) and the Run #1 training-process log (verified). If a `docs/kaggle-cli-api.md` exists elsewhere, reconcile it with §3.1 before pushing.
10. **21 graph keys with no classifier producer (diagnosis §#4).** Schema v8 adds producers for the 28 v7.1 keys via bound facts, but the ~100 v7.2 keys still need producers. Lane 1's new fact keys must each name their producer (classifier head or deterministic derivation) in the schema registry before generation — A1 gate. (Succession key: see §5 item C-05.)
11. **Backbone unsettled.** Pure MuRIL slightly beats pure mmBERT at full data on real sets (129/230 vs 114/230 Brutal); the 2k smoke benchmark said the opposite. Nothing in §2 assumes a backbone. §3.2 owns the benchmark-first decision.
12. **Human bottlenecks (unchanged from the 70% plan).** Human-300 authors + ≥2 legal annotators are not yet recruited; the graph-oracle gold annotation (A2) needs a human annotator; the 5% spot-check needs bilingual reviewers. Generation can start without them; training gates cannot pass without them.
13. **VRAM numbers in §3.4 are estimates, not measurements.** The binding evidence is the `vram_smoke.py` sweep on the real GPU. The script's own gate (< 6.5 GB at micro-batch 8) and its sweep (1, 2, 4, 8) were verified in source; the per-component GB figures were computed from the 307M parameter count and must be replaced by measured peaks in the run log.
14. **F5-E2 / hma-27 "property acquired after marriage" tension.** The runtime and the graph's meaning text disagree with each other (see §4.3). Needs a human legal call, not a lane decision (§5 item C-10).
15. **Cosine threshold: ingest 0.80 vs G0 0.90.** Lane 2 §4.3 sets cosine < 0.80 for ingest disjointness; Lane 3 G0 sets < 0.90 for the leakage gate. This plan records both and says the stricter 0.80 governs corpus acceptance (§5 item C-12) — confirm that reading with the coordinator when G0 is run.

### What this merge could NOT resolve

- **PG-1, PG-2, PG-3 are not resolved by merging.** They are recorded as gates with exact resolutions and owners, not papered over. In particular, PG-3's recommended resolution (§4.4) is Lane 5's recommendation; the coordinator must confirm it.
- **No accuracy is claimed.** The 70% target is a gate bar to be measured by G6 after G5 passes, not a prediction. The 70% plan's planning ranges (50–68% first trained classifier; 60–78% post-expansion) are subjective planning ranges, not predictions for this corpus.
- **Lane 4's inherited numbers were not re-verified here** (Run #1's numbers, G3/G4 bars, VRAM table, GPU quota, kernel last-run timestamp) — they are carried with that caveat, as Lane 4 stated them.

---

## Appendix — Sources verified for this plan (2026-11-29, this VM; carried from Lanes 1–4)

- Lane 1: `graph/laya-crpc-bns-section-decision-tree-v4.2.json` in full (83 sections; `counts` = 83 sections / 121 nodes / 157 edges); `docs/family-law-coverage-roadmap.md`; full-text searches (Hindu Succession 0; BNS s.85 / s.85 0; PWDVA s.3 0; s.358 0; Dowry Prohibition Act 3; s.531 4; Family Courts Act 28; HAMA ids present only 18–22). `docs/post-training-diagnosis.md` does not exist in this working copy.
- Lane 2: `data/synthetic_v7_1/schema.json`, sample train records (SYN-TR-0001…0005), `docs/70-percent-plan.md`, post-training diagnosis (in the goal files).
- Lane 3: `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md`; `scripts/train_v71_classifier.py --help` + docstring; `scripts/smoke_backbones.py --help` + source; `scripts/vram_smoke.py --help` + source; `scripts/calibrate_thresholds.py --help`; `scripts/check_ngram_leakage.py`, `scripts/check_clause_supervision.py`, `scripts/run_graph_oracle.py`, `scripts/check_graph_contract.py` — `--help` verified; `tests/integrated_backtest.py --help`; `tests/recall_eval.py --help`; `notebooks/laya_v71_train_backtest.ipynb` (21 cells) vs `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/notebookc0ca5cf1b2.ipynb` (21 cells) — diffed; `docs/70-percent-plan.md` §§2–3, 5–6; `data/synthetic_v7_1/manifest.json` (train 7,500 / val 500, frozen sha256 `7640d067…`); Kaggle CLI live check (`kernels list --mine`, `kernels status knnivedhbhat/notebookc0ca5cf1b2` → `KernelWorkerStatus.COMPLETE`); training-process log (`workspace/goals/english-family-law-chatbot-retest/files/laya-graph/training-process-log.md`, Attempt 6).
- Lane 4: graph JSON; `data/synthetic_v7_1/schema.json`; `src/laya_v7_classifier.py`; `src/laya_v7_graph.py` (`evaluate_stage2_v7`); `tests/recall_eval.py`; `tests/integrated_backtest.py`; all scripts named by Lane 3; Kaggle wrapper + kernel directory. Sealed files not opened.

*End of merged plan. Planning only — no training, no pushes, no edits to any lane file or repo file. No credential or API key is included. No accuracy is claimed.*
