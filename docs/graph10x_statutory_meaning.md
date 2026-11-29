# Graph v4.2 — Statutory Meaning (Lane 03, graph-10x swarm)

Lane 03 (STATUTORY MEANING), 2026-11-28. One entry per section in Graph v4.2 (83 sections / 121 nodes / 157 edges). The same content is written into the graph JSON as each record's `meaning` object and `conditions` list, so this document and the JSON cannot drift apart — both were generated from one data file in this lane.

## Method and honesty note — READ FIRST

- **India Code direct fetch FAILED in this lane.** The India Code bitstream endpoint (`indiacode.nic.in/bitstream/...`) returns an Akamai error page from this VM (tested with curl: `<HTML><HEAD><TITLE>Error</TITLE></HEAD>` / errors.edgesuite.net), and `browser.open` on the HMA PDF timed out. No section in this document claims direct India Code verification.
- **What "text-verified (mirror)" means:** the operative section text was seen in this lane in public bare-act reproductions returned by `browser.search` (indiankanoon.org, legalauthority.in, lawgratis.com, casemine.com, the Kerala Registration Department mirror of the SMA, the UN mirror of the SMA, samvidhan.co.in / edurev BNSS text, and equivalent secondary bare-act pages), 2026-11-28, and cross-checked against the existing graph record where one existed. That is the strongest verification this lane could obtain; it is NOT India Code verification and must not be quoted as such.
- **"partial"** = only part of the section text was retrieved (a grounds list, a sub-section, or secondary summary for a sub-part). The unretrieved part is named in the entry.
- **"unverified"** = no statute text was retrieved in this lane; the meaning restates the existing graph record (itself unreviewed) and is flagged as such. Never present it as verified.
- **"n/a — non-statutory record"** = procedure / document / court / timeline records. They are not statute sections; their meaning restates the graph record and the cited statute content behind them is verified only where the entry says so.
- **Limitation** is stated as "no statutory limitation period prescribed" only where that is the position for the petition/application itself. Timing bars (one-year bars, second-motion windows, delay tiers) are listed separately and are not called limitation periods.
- Nothing here claims 10/10 or any accuracy score. Human legal review is still required before release for every section whose record says so — this lane does not remove that gate.

## Coverage counts (measured, this lane)

- Total sections covered: **83 / 83**
- text-verified (mirror): **50**
- partial: **13**
- unverified: **4**
- n/a — non-statutory record: **16**

## HMA s.10 judicial separation — completeness check (task item 3a)

**Old record: INCOMPLETE.** Before this lane, the hma-10 record was a title repeated four times: `when_used`, `relief`, `triggers` and `laya_question` all said "Hindu Marriage Act, 1955, s.10 (judicial separation)" and nothing else. It contained: no grounds, no effect, no rescission, no conversion route to divorce, and a forum field that said only "HMA s.19 filing criteria" without stating any criterion. Its `prerequisites` were route-predicate facts (separation requested, separation-only, governing Act HMA, grounds stated-or-conditional), which are Stage-2 wiring facts, not the statute's conditions.

**Now present in `meaning`/`conditions` (all text-verified via mirrors):**
- Grounds: s.10(1) as substituted by the Marriage Laws (Amendment) Act, 1976 (Act 68 of 1976) borrows the divorce grounds — any ground in s.13(1), and for a wife also s.13(2). The grounds for judicial separation and divorce are IDENTICAL; there is no lighter test.
- Effect: s.10(2) — no longer obligatory for the petitioner to cohabit; marriage continues, no remarriage.
- Rescission: s.10(2) — on either party's petition, if the court is satisfied of the truth of the statements and considers it just and reasonable (e.g. on reconciliation).
- Conversion: one year of non-resumption of cohabitation after the decree gives either party a divorce ground under s.13(1A)(i) — gated by the divorce gate (divorce must be asked).
- Maintenance (ss.24, 25) and custody (s.26) can be ordered alongside or after a separation decree.
- Leprosy is NOT a live ground: omitted by the Personal Laws (Amendment) Act, 2019, w.e.f. 1 March 2019.

**Still missing / still unverified for hma-10:**
- HMA s.19 territorial limbs (where the marriage was solemnised / parties reside / last resided together) were NOT text-verified in this lane — the forum field now says so explicitly.
- The pre-1976 text of s.10 (which listed its own grounds: desertion, cruelty, leprosy, venereal disease, unsound mind, adultery) still circulates on bare-act mirror sites and is OUTDATED. Any prose or test citing the old list must be corrected to the s.13-borrowing text.
- Human legal review still required before release (per the record).

## SMA ss.36–38 / HMA ss.36–38 — staging (task item 3b)

**First: the HMA has no ss.36–38.** The Hindu Marriage Act, 1955 ends at s.29. The HMA equivalents of SMA ss.36/37/38 are HMA ss.24 (maintenance pendente lite), 25 (permanent alimony) and 26 (custody) — all three are LIVE in the graph (verified in the 2026-11-26 fresh English retest, with full `when_used`/`prerequisites`/`exclusions`), not staged. Any task, test or prose reference to "HMA s.36/37/38" is an error and should be corrected to HMA ss.24/25/26.

**What "staged" means for SMA ss.36–38:** the predicates are built and tested, the operative text is verified (this lane re-verified ss.36–38 text via three independent mirrors), but the sections are NOT wired to `kept_ids` — Stage 2 cannot emit them — and no prose template exists for them. The v4.2 note states the same gate for all 47 new records: no v4.2 section is emittable until a prose template exists.

**What is missing to un-stage each one:**
- **sma-36 (alimony pendente lite):** (1) wiring into `kept_ids` (Lane 02 / coordinator decision); (2) a prose template (Lane 04); (3) human legal review sign-off (still required per the record). Meaning gaps now closed by this lane: wife-only scope (unlike HMA s.24, which covers either spouse), the 60-day disposal proviso, and the Chapter V/VI proceeding precondition. Nothing else is missing on meaning.
- **sma-37 (permanent alimony):** (1) wiring; (2) prose template; (3) human legal review. Meaning gaps now closed: s.37(1) full text (charge on property, term not exceeding her life, factors). STILL OPEN: s.37(2)–(3) (variation/modification/rescission on change of circumstances; rescission on remarriage / unchaste life) rest on a secondary summary only and are explicitly NOT modelled in the graph predicate — a human must confirm them against India Code and decide whether to model them before un-staging.
- **sma-38 (custody):** (1) wiring (Lane 05 owns the children-slice integration); (2) prose template; (3) human legal review. Meaning gaps now closed: interim + decree + post-decree vary/revoke/suspend powers, wishes-wherever-possible. Nothing else is missing on meaning.

## Biggest meaning gaps found (all 83 entries)

1. **HMA s.27 vs Stridhan (top gap).** The record treats s.27 as the Stridhan-return remedy, but the section text covers only property "presented at or about the time of marriage" which "belongs jointly to both husband and wife". Property belonging solely to the wife (her Stridhan) is, on the text, outside s.27. The graph's D1-A position (s.27 application during pendency, not freestanding) is a frozen ground-truth finding, not a reading of the bare text. Needs human legal review before any prose claims Stridhan is recoverable "under s.27". Affects: hma-27, doc-stridhan-list-proof.
2. **India Code itself was unfetchable.** Every "verified" claim in this lane rests on public bare-act mirrors, not on India Code. A direct India Code re-check (from a network where indiacode.nic.in is reachable) is still owed for all 50 "text-verified (mirror)" entries, and is the only way to close the 4 unverified + 13 partial entries.
3. **Four sections with no text at all:** BNS s.316 (Stridhan criminal route — punishment and limitation both unknown), MWPSC s.12 (option provision — content unknown), PMDA s.34 (judicial separation — grounds/effect unknown), FMA s.18 (matrimonial relief for foreign marriages — content unknown). These four must not appear in any user-facing answer as if verified.
4. **HMA s.10 record was a title, not a meaning** (see §HMA-10 above). Fixed in this lane; the same title-repetition pattern should be audited in any other v4.2 record whose `when_used` merely repeats its title (spot-check found the pattern is worst in hma-10; sma-27a/sma-28/sma-36/37/38 `relief` fields still repeat the title, though their `prerequisites`/`exclusions` carry real content).
5. **BNSS s.147 title overstates the section.** The record calls s.147 "enforcement of order of maintenance", but s.147 is the free-copy + portability provision; coercive recovery (warrant/imprisonment) is s.144(3), which also carries the one-year arrears limit. Corrected in the bnss-147 and bnss-144-3 entries.
6. **"HMA ss.36–38" does not exist** (see §SMA staging above). Correct to HMA ss.24/25/26.
7. **Stale-text hazard:** the pre-1976 HMA s.10 text and the pre-2019 leprosy grounds still circulate on mirror sites (legalauthority.in reproduces the old s.10). Any future verification must check the amendment status, not just match a text snippet.
8. **RBD s.13(3A) (>2-year JMFC tier)** rests on a search result citing a 2026 amendment (Act 12 of 2026, w.e.f. 1 Oct 2026), not on India Code. Confirm before relying on it.
9. **Forum limbs not text-verified:** HMA s.19 and SMA s.31 territorial jurisdiction were not retrieved verbatim this lane; every HMA/SMA forum field now says so. PWDVA s.27 and BNSS s.145 forum limbs ARE verified.
10. **SMA s.37(2)–(3) and HMA s.25(3), s.12(2), s.13(2) sub-clauses** are summary-level, not text-verified. They are flagged in their entries; do not quote them as verbatim text.

---

## Per-section entries

### bnss-144 — Order for maintenance of wives, children and parents

- **Act / source:** Bharatiya Nagarik Suraksha Sanhita, 2023, s.144 (Act 46 of 2023, in force 1 July 2024; CrPC s.125 equivalent). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20340/1/bnss%2C_2023.pdf (Act-level link from the bnss-147 record; no section-level India Code link was in the bnss-144 record).
- **Applies when:** A person having sufficient means neglects or refuses to maintain (a) his wife unable to maintain herself ("wife" includes a divorced woman who has not remarried); (b) his legitimate or illegitimate child, whether married or not, unable to maintain itself; (c) his adult legitimate/illegitimate child (not being a married daughter) unable to maintain itself by reason of physical or mental abnormality or injury; or (d) his father or mother unable to maintain himself or herself.
- **Conditions:**
- Respondent has sufficient means.
- Proof of neglect or refusal to maintain.
- Claimant is unable to maintain himself/herself.
- Magistrate of the first class fixes a monthly allowance at a rate it thinks fit.
- Allowance payable from the date of the order, or from the date of the application if the Magistrate so orders.
- Interim maintenance and expenses of the proceeding may be ordered during pendency; the interim application is to be disposed of within 60 days of service of notice, as far as possible.
- **Exceptions / bars:**
- No allowance to a wife who is living in adultery, or refuses without sufficient reason to live with her husband, or is living separately by mutual consent (s.144(4)); the order is cancelled on proof of the same (s.144(5)).
- A husband who has contracted another marriage or keeps a mistress gives his wife just ground to refuse to live with him (Explanation to s.144).
- A husband cannot claim self-maintenance from his wife under s.144 (per existing graph record).
- **Forum:** Judicial Magistrate First Class. Proceedings under s.145 may be taken where he is, where he or his wife resides, where he last resided with his wife (or with the mother of the illegitimate child), or where his father or mother resides (s.145(1)(d) is a BNSS addition).
- **Limitation:** No limitation period for the maintenance application itself. Enforcement of arrears under s.144(3): a warrant issues only on an application made within one year from the date the amount became due (per the existing verified graph record; the proviso text was truncated in this lane's retrieval — confirm against India Code before release).
- **Verification:** text-verified (mirror) — Full s.144 text reproduced in search results (jurisquest, lawizard, indiankanoon, aaptaxlaw), consistent with the existing graph record. India Code itself not directly fetched (see header).

### hma-24 — Maintenance pendente lite and expenses of proceedings

- **Act / source:** Hindu Marriage Act, 1955, s.24. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (from the hma-10/hma-11 records; Act-level link).
- **Applies when:** In any proceeding under the Hindu Marriage Act, 1955, where either the wife or the husband has no independent income sufficient for her/his support and the necessary expenses of the proceeding.
- **Conditions:**
- An HMA proceeding is pending (or being instituted) between the spouses.
- The applicant spouse has no independent income sufficient for support and the expenses of the proceeding.
- Application is made by the wife or the husband to the court seized of the proceeding.
- The court orders the respondent to pay the expenses of the proceeding and a monthly sum during the proceeding, having regard to the petitioner's own income and the respondent's income.
- **Exceptions / bars:**
- Not available when no HMA proceeding is pending or filed — use BNSS s.144 or PWDVA s.20 instead.
- Ends when the proceeding ends; it is not permanent alimony (that is HMA s.25).
- Confined to the spouse's maintenance; it does not by itself deal with children's maintenance.
- **Forum:** The District Court / Family Court seized of the HMA proceeding.
- **Limitation:** No statutory limitation period; the relief exists only during the pendency of the proceeding.
- **Verification:** text-verified (mirror) — Operative text quoted verbatim in the Law Commission 98th Report reproduction and constitutionofindia.in in search results.

### hma-25 — Permanent alimony and maintenance

- **Act / source:** Hindu Marriage Act, 1955, s.25. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** At the time of passing any decree under the HMA, or at any time subsequent thereto, on application by either the wife or the husband, for permanent alimony and maintenance.
- **Conditions:**
- An HMA decree is being passed or has been passed (divorce, judicial separation or nullity).
- Application is made to the court exercising jurisdiction under the Act.
- The court may order a gross sum or a monthly/periodical sum for a term not exceeding the life of the applicant, having regard to the respondent's own income and other property, the applicant's income and other property, the conduct of the parties and other circumstances of the case.
- Payment may be secured, if necessary, by a charge on the respondent's immovable property.
- The order lasts while the applicant remains unmarried.
- **Exceptions / bars:**
- Not available while the marriage subsists with no HMA decree in prospect — use BNSS s.144 / PWDVA s.20 for maintenance during subsistence.
- Not interim support during a pending proceeding — that is HMA s.24.
- s.25(2): the court may vary, modify or rescind the order on proof of a change in circumstances.
- s.25(3) (rescission if the recipient remarries, or if a wife-recipient has not remained chaste) is standard text NOT re-verified in this lane — confirm against India Code before release.
- **Forum:** The District Court / Family Court that passes (or passed) the HMA decree.
- **Limitation:** No statutory limitation period; the application may be made at decree time or at any time subsequent thereto.
- **Verification:** text-verified (mirror) — s.25(1) text quoted verbatim in search results (Law Commission 98th Report; constitutionofindia.in). s.25(3) not retrieved — flagged above.

### pwdva-20 — Monetary reliefs

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.20. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (from the pwdva-21 record; Act-level link).
- **Applies when:** While disposing of an application under PWDVA s.12, where the aggrieved person (a woman in a domestic relationship) and/or her child has incurred expenses or suffered losses as a result of domestic violence.
- **Conditions:**
- An application under s.12 is before the Magistrate.
- Expenses/losses resulted from the domestic violence.
- Relief may include loss of earnings, medical expenses, loss caused by destruction, damage or removal of property, and maintenance for the aggrieved person and her children.
- The amount must be adequate, fair and reasonable and consistent with the standard of living the aggrieved person is accustomed to (s.20(2)).
- The order may be a lump sum or monthly payments.
- Maintenance under s.20 may be in addition to an order under BNSS s.144 or any other law.
- **Exceptions / bars:**
- No double recovery: the same expense or loss must not be counted under both s.20 and s.22 (per existing graph record — not text-verified this lane).
- s.20(6): if maintenance is not paid, the Magistrate may direct the respondent's employer or a debtor to pay it directly out of salary/wages.
- No statutory formula or tariff; quantum is judicially assessed.
- **Forum:** Judicial Magistrate First Class, on an application under PWDVA s.12.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.20(1) text and s.20(2) standard reproduced in search results (casemine, samvidlawchambers, aaptaxlaw). Double-recovery bar is record-based only.

### hma-26 — Custody of children in matrimonial proceedings

- **Act / source:** Hindu Marriage Act, 1955, s.26. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** In any proceeding under the HMA, where the parties have a minor child whose custody, maintenance or education needs to be decided — during the proceeding or after the decree.
- **Conditions:**
- A matrimonial proceeding under the HMA is pending, or is being filed.
- The child is a minor (below 18 years).
- The court may pass interim orders and make provisions in the decree as it deems just and proper with respect to custody, maintenance and education, consistently with the child's wishes wherever possible.
- After the decree, on application by petition, the court may make, revoke, suspend or vary such orders as could have been made while the proceeding was pending.
- **Exceptions / bars:**
- Not for custody disputes where no HMA proceeding exists or is contemplated — use the Guardians and Wards Act, 1890 instead.
- Not for appointing a guardian of the child's person or property as a standalone matter (GWA 1890 / HMGA s.6).
- Not for determining natural guardianship in the abstract (HMGA s.6).
- The child's wishes are considered wherever possible, but welfare governs (see welfare-principle).
- **Forum:** The District Court / Family Court where the HMA proceeding is pending (Family Courts Act, 1984).
- **Limitation:** No statutory limitation period; orders may be sought during the proceeding and varied afterwards on application.
- **Verification:** text-verified (mirror) — Full s.26 text quoted verbatim in search results (constitutionofindia.in).

### gwa-1890 — Guardianship and custody of minors — court-appointed guardian

- **Act / source:** Guardians and Wards Act, 1890 (Act 8 of 1890), ss.6–7, 9, 12, 17. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf (from the gwa-7 record; Act-level link).
- **Applies when:** Any guardianship/custody dispute over a minor where no natural/testamentary guardian is acting, or where the court must appoint or declare a guardian — the secular statute, applying irrespective of religion.
- **Conditions:**
- The subject is a minor (under the Indian Majority Act, 1875, a person who has not completed 18 years).
- The court must be satisfied the order is for the welfare of the minor (s.7).
- No order under s.7 except on the application of the person desirous of being guardian, a relative or friend of the minor, or the Collector (s.8).
- The court is guided by the minor's welfare, having regard to age, sex and religion of the minor, character and capacity of the proposed guardian, and nearness of kin; an intelligent preference of an older minor may be considered (s.17).
- The court may make interlocutory orders for production of the minor and interim protection of person/property (s.12).
- **Exceptions / bars:**
- s.6: nothing in the Act derogates from a valid power to appoint a guardian under the minor's personal law.
- s.19: no guardian is appointed for the person of a married minor if the court considers the minor's husband or wife fit to be guardian (per secondary summary — not text-verified this lane).
- No person can be appointed guardian against his own will (per Supreme Court summary of s.17).
- **Forum:** District Court where the minor ordinarily resides (s.9, for guardianship of the person); Family Court where one is established (Family Courts Act, 1984, s.7(1) Explanation (g)).
- **Limitation:** No statutory limitation period.
- **Verification:** partial — ss.7/9/12/17 substance verified via mirrors and a Supreme Court summary (Rajeswari Chandrasekar Ganesh, 2022). This is an Act-level record, so the entry is partial overall; ss.6/19 limbs rest on secondary summaries.

### hmga-1956-s6 — Natural guardians of a Hindu minor

- **Act / source:** Hindu Minority and Guardianship Act, 1956, s.6 (read with s.13). No India Code link in the record.
- **Applies when:** Identifying the natural guardian of a Hindu minor (Hindus, Buddhists, Jains, Sikhs) where no court-appointed or testamentary guardian displaces them.
- **Conditions:**
- For a boy or an unmarried girl: the father is the natural guardian, and after him, the mother.
- For an illegitimate boy or an unmarried girl: the mother, and after her, the father.
- For a married girl: the husband.
- The custody of a minor who has not completed the age of five years shall ordinarily be with the mother.
- HMGA s.6 operates subject to s.13: welfare of the minor is the paramount consideration, and no person is entitled to guardianship by virtue of s.6 if the court finds it is not for the minor's welfare.
- **Exceptions / bars:**
- The Supreme Court has clarified that 'after him' does not make the mother subordinate — both parents have equal rights in substance (per secondary summary; the equal-rights reading was not text-verified this lane).
- s.6 does not decide custody by itself; custody turns on welfare (Gaurav Nagpal v. Sumedha Nagpal, (2009) 1 SCC 42).
- **Forum:** District Court / Family Court (guardianship jurisdiction).
- **Limitation:** No statutory limitation period.
- **Verification:** text-verified (mirror) — s.6 rules reproduced consistently across search results (juristco, ylaworks, Supreme Court summary).

### welfare-principle — Welfare of the child is the paramount consideration in custody and guardianship

- **Act / source:** Principle codified in HMGA s.13, GWA s.17, HMA s.26, SMA s.38; Supreme Court: Gaurav Nagpal v. Sumedha Nagpal, (2009) 1 SCC 42. No India Code link in the record.
- **Applies when:** Every custody/guardianship decision under the HMA, GWA, HMGA, PWDVA or SMA — the court decides by the welfare of the child, not by the parents' statutory rights or wealth.
- **Conditions:**
- Welfare is the paramount consideration (HMGA s.13; GWA s.17; HMA s.26; SMA s.38).
- Welfare is taken in its widest sense: moral and ethical welfare as well as physical well-being.
- The court exercises parens patriae jurisdiction.
- The child's intelligent preference may be considered where the child is old enough to form one.
- The non-custodial parent should ordinarily get defined visitation.
- **Exceptions / bars:**
- A parent cannot benefit from his own wrong (e.g. keeping the child by flouting court orders) — Gaurav Nagpal.
- Statutory natural-guardianship rights yield to welfare; neither parent gets custody automatically.
- **Forum:** Not a forum rule — applies in whichever court decides custody/guardianship.
- **Limitation:** Not applicable — a principle, not a claim with a limitation period.
- **Verification:** text-verified (mirror) — Gaurav Nagpal holdings (paras 35, 44) reproduced in search results; HMGA s.13 / GWA s.17 text verified via mirrors.

### hma-27 — Disposal of property — return of Stridhan / joint property in matrimonial proceedings

- **Act / source:** Hindu Marriage Act, 1955, s.27. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** In any proceeding under the HMA, for property presented at or about the time of marriage which belongs jointly to both husband and wife.
- **Conditions:**
- An HMA proceeding is pending (the section operates by provisions made in the decree).
- The property was presented at or about the time of the marriage.
- The property belongs jointly to both husband and wife.
- The court makes such provisions in the decree as it deems just and proper.
- **Exceptions / bars:**
- BIGGEST MEANING GAP IN THIS LANE: the record treats s.27 as the Stridhan-return remedy, but the section text covers only property belonging JOINTLY to both spouses. Property belonging solely to the wife (her Stridhan) is, on the text, outside s.27; the graph's D1-A position (s.27 application during pendency, not freestanding) is a frozen ground-truth finding, not a reading of the bare text — flag for human legal review before any prose claims Stridhan is recoverable 'under s.27'.
- s.27 does not cover property acquired after marriage or property belonging solely to one spouse.
- No freestanding s.27 claim outside an HMA proceeding (per the D1-A ground-truth finding; not re-verified in this lane).
- **Forum:** The court seized of the HMA proceeding (District Court / Family Court).
- **Limitation:** No statutory limitation period; the provision must be sought in the decree in the pending proceeding.
- **Verification:** text-verified (mirror) — Operative scope ('presented at or about the time of marriage', 'belongs jointly') confirmed in search results. The Stridhan-vs-joint-property tension is the lane's top gap — see state file.

### bns-316 — Criminal breach of trust (IPC s.406 equivalent) — Stridhan withheld

- **Act / source:** Bharatiya Nyaya Sanhita, 2023, s.316 (IPC ss.405/406 equivalent, per the existing graph record). No India Code link in the record.
- **Applies when:** Per the existing graph record: where property entrusted to a person (e.g. a wife's Stridhan entrusted to her husband or in-laws) is dishonestly misappropriated, converted to the person's own use, or used/disposed of in violation of a legal contract or direction of law — criminal breach of trust, the BNS equivalent of IPC s.406.
- **Conditions:**
- Entrustment of property (including Stridhan) to the accused.
- Dishonest misappropriation, conversion, or use/disposal in violation of a legal contract or direction of law.
- Complaint/FIR by the person entitled to the property.
- **Exceptions / bars:**
- Civil recovery of the property itself is a separate claim (HMA s.27 / PWDVA s.19(8) return-of-Stridhan direction) — s.316 is the criminal route, not the recovery route.
- Mere retention during a bona fide civil dispute, without dishonest intent, is not criminal breach of trust (per the record's framing; not text-verified this lane).
- **Forum:** Criminal court (Judicial Magistrate First Class) on complaint/FIR; police investigation precedes trial.
- **Limitation:** UNVERIFIED — no text retrieved in this lane; do not state a limitation period or punishment for s.316 until the section text is fetched.
- **Verification:** unverified — No BNS s.316 text was retrieved in this lane's searches. The meaning above restates the existing (unreviewed) graph record only. Fetch the section text before release.

### pwdva-17 — Right to reside in a shared household

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.17. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (Act-level link).
- **Applies when:** Every woman in a domestic relationship, in respect of the shared household — whether or not she has any right, title or beneficial interest in it.
- **Conditions:**
- The claimant is a woman in a domestic relationship (PWDVA s.2(f)).
- The premises are a shared household (PWDVA s.2(s)).
- The right exists whether or not she has any title or beneficial interest in the household.
- **Exceptions / bars:**
- She shall not be evicted or excluded from the shared household or any part of it by the respondent save in accordance with the procedure established by law (s.17(2)).
- The scope of 'shared household' is contested case law (S.R. Batra v. Taruna Batra (2007) limiting it to houses belonging to / rented by the husband or joint-family property; Prabha Tyagi v. Kamlesh Devi (2022) holding physical residence at the time of the incident is not required) — the s.2(s) definition text was NOT retrieved in this lane; do not state the definition as verified.
- **Forum:** Right asserted before the Judicial Magistrate First Class (enforced via a residence order under s.19).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.17(1)–(2) text quoted verbatim in search results (casemine). s.2(s) definition not retrieved — flagged above.

### pwdva-18 — Protection order

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.18. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (Act-level link).
- **Applies when:** After giving the aggrieved person and the respondent an opportunity of being heard, where the Magistrate is prima facie satisfied that domestic violence has taken place or is likely to take place.
- **Conditions:**
- An application under s.12 is before the Magistrate.
- The Magistrate is prima facie satisfied domestic violence has taken place or is likely to take place.
- Both sides are given an opportunity of being heard (except where an ex parte order is lawfully granted under s.23(2)).
- **Exceptions / bars:**
- The order may prohibit: committing any act of domestic violence; aiding or abetting it; entering the aggrieved person's place of employment (or, where she is a child, her school); communicating with her in any form; alienating any assets; operating bank lockers or accounts used/enjoyed by both parties; causing violence to dependants, relatives or others who assist her.
- Breach of a protection order is an offence under s.31 (imprisonment up to one year, fine up to Rs 20,000, or both).
- **Forum:** Judicial Magistrate First Class, on an application under PWDVA s.12.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.18 text and prohibitions reproduced in search results (casemine, samvidlawchambers).

### pwdva-19 — Residence order

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.19. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (Act-level link).
- **Applies when:** While disposing of an application under s.12(1), where the Magistrate is satisfied that domestic violence has taken place.
- **Conditions:**
- Domestic violence is established to the Magistrate's satisfaction.
- The order may: restrain the respondent from dispossessing or disturbing the aggrieved person's possession; restrain him from entering the portion of the shared household she occupies; restrain alienation/disposal of the shared household; restrain renunciation of his rights in it without the court's leave; direct him to remove himself from the shared household; direct him to secure alternate accommodation of the same level or pay rent for it.
- The Magistrate may impose safety conditions, require a bond with/without sureties, direct police assistance, and impose obligations for rent and other payments.
- s.19(8): the Magistrate may direct return of the aggrieved person's Stridhan or other property/valuable security to which she is entitled.
- **Exceptions / bars:**
- An order directing removal from the shared household cannot be passed against a person who is a woman (proviso to s.19(1)(b)).
- A residence order is an enforcement mechanism for the s.17 right to reside; it is not itself a title determination.
- **Forum:** Judicial Magistrate First Class, on an application under PWDVA s.12.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.19 scope reproduced in search results (aaptaxlaw, samvidlawchambers, thelaw.institute).

### hma-13 — Divorce — contested (grounds for dissolution of marriage)

- **Act / source:** Hindu Marriage Act, 1955, s.13 (with ss.13A, 13B, 14). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** A marriage solemnised under the HMA may be dissolved by a decree of divorce on a petition by either spouse (s.13(1)), or by the wife alone on the additional grounds in s.13(2).
- **Conditions:**
- s.13(1) grounds (either spouse): (i) adultery — voluntary sexual intercourse with a person other than the spouse after solemnisation; (ia) cruelty; (ib) desertion for a continuous period of not less than two years immediately preceding the petition; (ii) the respondent has ceased to be a Hindu by conversion to another religion; (iii) incurable unsoundness of mind, or continuous/intermittent mental disorder of such kind and extent that the petitioner cannot reasonably be expected to live with the respondent; (iv) venereal disease in a communicable form; (v) renunciation of the world by entering a religious order; (vi) not heard of as alive for seven years or more.
- s.13(1A) (either spouse): no resumption of cohabitation for one year or more after a decree for judicial separation, or no restitution of conjugal rights for one year or more after a decree for restitution.
- s.13(2) (wife only): husband's pre-Act polygamous marriage; husband guilty of rape, sodomy or bestiality; a maintenance decree/order in her favour with no cohabitation for one year or more; repudiation of a marriage solemnised before she attained 15, before she attains 18.
- s.14: no divorce petition within one year of the marriage, unless the court gives leave on exceptional hardship to the petitioner or exceptional depravity on the part of the respondent.
- **Exceptions / bars:**
- Leprosy was a ground (old s.13(1)(iv)) and was OMITTED by the Personal Laws (Amendment) Act, 2019, w.e.f. 1 March 2019 — do not cite leprosy as a live ground.
- Adultery remains a matrimonial ground although it ceased to be a criminal offence (Joseph Shine v. Union of India, 2018).
- s.13A: the court may grant judicial separation instead of divorce as alternative relief.
- Irretrievable breakdown is NOT a statutory ground under s.13 (Vishnu Dutt Sharma v. Manju Sharma, (2009) 6 SCC 379).
- **Forum:** District Court; Family Court where one is established. The s.19 territorial limbs (where the marriage was solemnised / the parties reside / last resided together) were NOT text-verified in this lane.
- **Limitation:** No limitation period as such; s.14 imposes a one-year bar from the date of marriage, and desertion requires a continuous two-year period immediately before the petition.
- **Verification:** text-verified (mirror) — Grounds lists reproduced consistently in search results; leprosy omission confirmed by two sources. s.13(2) sub-clauses are summarised, not quoted verbatim — confirm against India Code before release.

### hma-13b — Divorce by mutual consent

- **Act / source:** Hindu Marriage Act, 1955, s.13B. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** Both parties to an HMA marriage jointly present a petition for divorce by mutual consent.
- **Conditions:**
- The parties have been living separately for a period of one year or more.
- They have not been able to live together.
- They have mutually agreed that the marriage should be dissolved.
- On the motion of both parties made not earlier than six months and not later than eighteen months after presentation of the petition (second motion), if the petition is not withdrawn, the court passes a decree dissolving the marriage if satisfied the averments are true.
- **Exceptions / bars:**
- The six-month cooling period is directory and may be waived by the court (Amardeep Singh v. Harveen Kaur, 2017) — it is not a jurisdictional bar.
- Either party may withdraw consent before the decree; the decree requires both parties' motion at the second stage.
- s.14's one-year bar applies to divorce petitions generally, including s.13B.
- **Forum:** District Court; Family Court where one is established.
- **Limitation:** No limitation period; the operative timing is one year of separate living before filing and the 6–18 month second-motion window.
- **Verification:** text-verified (mirror) — s.13B stages reproduced in search results (edurev, aaptaxlaw, bestdivorcelawyerinbangalore).

### births-deaths-act-1969 — Birth certificate — registration of birth

- **Act / source:** Registration of Births and Deaths Act, 1969 (Act 18 of 1969), ss.12–13, 15, 17. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1682/1/A1969-18_english.pdf (from the rbd-1969-s13 record; Act-level link).
- **Applies when:** Registration of every birth and death in India, and issue/correction of birth and death certificates — the framework within which a child's birth certificate (the document the graph needs) is obtained.
- **Conditions:**
- Births/deaths are reported to the Registrar within the period fixed by State rules (e.g. 21 days in Kerala).
- Delayed registration follows s.13 (see rbd-1969-s13).
- Correction/cancellation of an entry follows s.15 (see rbd-1969-s15).
- s.12 (as substituted in 2023): the Registrar gives the informant a certificate of registration free of charge, electronically or otherwise, within seven days.
- s.17(3) (2023 amendment, w.e.f. 1 Oct 2023): for persons born on or after that date, the birth certificate is used to prove date and place of birth for school admission, driving licence, voter list, marriage registration, government appointment and other purposes.
- **Exceptions / bars:**
- State rules fix the reporting period and fees; the Act's tiers in s.13 are the backstop.
- The 2023 amendment's electronic-issuance and appeal provisions were noted in secondary sources only — not text-verified this lane.
- **Forum:** Registrar of Births and Deaths for the area (with District Registrar / District Magistrate / Judicial Magistrate First Class at the s.13 delay tiers).
- **Limitation:** The s.13 delay tiers are the time limits (see rbd-1969-s13).
- **Verification:** partial — Act-level record; ss.13/15 text verified via mirrors, s.12/s.17(3) via secondary summary only.

### proc-court-family-court — Family Court, Bengaluru — HMA matters (maintenance, custody, Stridhan under HMA)

- **Act / source:** Family Courts Act, 1984, s.7 (jurisdiction). No India Code link in the record.
- **Applies when:** HMA matrimonial matters (maintenance, custody, Stridhan/property) for a Hindu marriage — the Family Court is the forum the graph names for Bengaluru HMA petitions.
- **Conditions:**
- The petition is under the HMA (or another matter within Family Courts Act, 1984, s.7).
- The Family Court has jurisdiction where one is established; otherwise the District Court.
- Family Courts Act s.7(1) Explanation (g) expressly puts guardianship, custody and access cases in the Family Court (verified via secondary source).
- **Exceptions / bars:**
- BNSS s.144 maintenance and PWDVA reliefs go to the Magistrate, not the Family Court.
- The graph picks the court; the user is never asked to pick the court (standing graph rule).
- **Forum:** Family Court, Bengaluru (District Court where no Family Court is established).
- **Limitation:** Not applicable — a forum record, not a claim.
- **Verification:** n/a — non-statutory record — Procedural/forum record, not a statute section. Content restates the graph record; the s.7(1) Expl (g) point is verified via a secondary source.

### proc-court-magistrate — Magistrate — BNSS s.144 maintenance and PWDVA reliefs (residence, protection, monetary reliefs)

- **Act / source:** BNSS s.145; PWDVA ss.2(i), 27. No India Code link in the record.
- **Applies when:** BNSS s.144 maintenance and PWDVA reliefs (residence, protection, monetary relief, custody, compensation) — the Magistrate is the forum the graph names.
- **Conditions:**
- The claim is under BNSS s.144 (Magistrate of the first class, s.145 jurisdiction) or under the PWDVA (Judicial Magistrate First Class, s.27 jurisdiction).
- PWDVA s.2(i) defines 'Magistrate' as the Judicial Magistrate of the first class (or Metropolitan Magistrate) exercising jurisdiction where the aggrieved person resides temporarily or otherwise, the respondent resides, or the domestic violence is alleged to have taken place.
- **Exceptions / bars:**
- HMA petitions go to the Family Court/District Court, not the Magistrate.
- The graph picks the court; the user is never asked to pick the court (standing graph rule).
- **Forum:** Judicial Magistrate First Class (Metropolitan Magistrate in a metropolitan area).
- **Limitation:** Not applicable — a forum record, not a claim.
- **Verification:** n/a — non-statutory record — Procedural/forum record. The s.145/s.27 jurisdictional content is verified via mirrors (see bnss-144, pwdva-27); the record itself is not a statute section.

### proc-filing-hma — Filing procedure — HMA petition in Family Court (maintenance, custody, Stridhan)

- **Act / source:** Hindu Marriage Act, 1955 (filing under ss.9–13, 24–27); Family Courts Act, 1984. No India Code link in the record.
- **Applies when:** Filing an HMA petition in the Family Court (maintenance, custody, Stridhan/property) — the procedural steps the graph records for the test case.
- **Conditions:**
- Petition presented to the District Court / Family Court with territorial jurisdiction (HMA s.19 criteria — not text-verified this lane).
- Marriage proof and the facts supporting the relief are annexed.
- Court fee and verification as per the Family Court rules.
- **Exceptions / bars:**
- Filing does not itself grant interim relief — that is a separate stage (HMA s.24 / PWDVA interim orders).
- BNSS s.144 / PWDVA applications are filed before the Magistrate, not by this route.
- **Forum:** Family Court, Bengaluru (District Court under the HMA).
- **Limitation:** Not applicable — a procedure record, not a claim.
- **Verification:** n/a — non-statutory record — Procedure record. Content restates the graph record; it is not statute text and must not be presented as such.

### proc-filing-magistrate — Filing procedure — BNSS s.144 maintenance and PWDVA application before the Magistrate

- **Act / source:** BNSS ss.144–145; PWDVA ss.12, 27. No India Code link in the record.
- **Applies when:** Filing a BNSS s.144 maintenance application or a PWDVA application before the Magistrate.
- **Conditions:**
- Application under BNSS s.144 to the Magistrate of the first class (s.145 jurisdiction), or under PWDVA s.12 to the Judicial Magistrate First Class (s.27 jurisdiction).
- PWDVA: the application may be presented by the aggrieved person, a Protection Officer, or any person on her behalf; first hearing ordinarily within three days of receipt.
- **Exceptions / bars:**
- HMA petitions are filed in the Family Court, not by this route.
- **Forum:** Judicial Magistrate First Class.
- **Limitation:** Not applicable — a procedure record, not a claim.
- **Verification:** n/a — non-statutory record — Procedure record. The s.12/s.27 content is verified via mirrors (see pwdva-12, pwdva-27); the record itself is not a statute section.

### proc-interim-relief — Interim relief stage — HMA s.24 interim maintenance and PWDVA interim orders

- **Act / source:** HMA s.24; PWDVA s.23; BNSS s.144 proviso. No India Code link in the record.
- **Applies when:** The interim stage of a matrimonial/maintenance case: HMA s.24 interim maintenance and PWDVA interim/ex parte orders under s.23.
- **Conditions:**
- HMA s.24: a proceeding under the HMA is pending and the applicant spouse has no independent income sufficient for support and proceeding expenses.
- PWDVA s.23(1): the Magistrate may pass such interim order as he deems just and proper in any proceeding under the Act.
- PWDVA s.23(2): an ex parte order may be granted on the aggrieved person's affidavit where the application prima facie discloses domestic violence committed, being committed, or likely — for relief under ss.18, 19, 20, 21 or 22.
- **Exceptions / bars:**
- Interim relief ends with the proceeding (HMA s.24) or is replaced by the final order (PWDVA).
- Ex parte relief requires the statutory affidavit and prima facie showing; it is not automatic.
- **Forum:** The court/Magistrate seized of the proceeding.
- **Limitation:** Not applicable — a procedure record; the operative timing is BNSS s.144's 60-day interim-disposal objective and PWDVA s.12's 3-day first hearing / 60-day disposal endeavour.
- **Verification:** n/a — non-statutory record — Procedure record. The s.23/s.24 content is verified via mirrors (see hma-24, pwdva-23); the record itself is not a statute section.

### proc-evidence — Evidence stage — what is proved, and what is NOT demanded from the wife

- **Act / source:** BNSS s.145(2); HMA ss.24–25. No India Code link in the record.
- **Applies when:** The evidence stage: what must be proved for maintenance/custody/Stridhan, and what must NOT be demanded from the wife.
- **Conditions:**
- BNSS s.144: proof of sufficient means and of neglect/refusal; evidence taken in the presence of the respondent (or his advocate if attendance is dispensed with), recorded as in summons-cases (s.145(2)).
- HMA s.24/s.25: incomes and means of both spouses; quantum per Rajnesh v. Neha disclosure principles (per the existing record — not re-verified this lane).
- The wife's income is ASKED (estimate/range, whether employed) — salary slips she does not have are never demanded (standing graph rule).
- **Exceptions / bars:**
- Do not demand salary slips of the husband from the wife (standing graph rule; recorded in the bnss-144 escalate_rule).
- Do not ask the user to pick the court (standing graph rule).
- **Forum:** The court/Magistrate seized of the proceeding.
- **Limitation:** Not applicable — a procedure record, not a claim.
- **Verification:** n/a — non-statutory record — Procedure record. The s.145(2) content is verified via mirrors; the 'ask, do not demand' rules are graph policy, not statute text.

### proc-final-order-enforcement — Final order and enforcement — maintenance, custody, Stridhan, residence

- **Act / source:** BNSS ss.144(3), 147; PWDVA ss.27, 31; MWPSC Act (enforcement). No India Code link in the record.
- **Applies when:** The final-order and enforcement stage: maintenance, custody, Stridhan, residence orders after the hearing.
- **Conditions:**
- Final orders are made by the court/Magistrate that heard the case.
- BNSS maintenance: arrears enforced under s.144(3) (warrant as for a fine; imprisonment up to one month per month's allowance unpaid after warrant execution); the order is portable under s.147 (enforceable by any Magistrate where the defaulter may be).
- PWDVA: breach of a protection order (or interim protection order) is an offence under s.31 (up to one year / Rs 20,000).
- MWPSC: the Tribunal may issue a warrant for levying the amount due and sentence the defaulter to up to one month (per secondary summary — not text-verified this lane).
- **Exceptions / bars:**
- A copy of a BNSS maintenance order is given free of cost to the person in whose favour it is made (s.147).
- PWDVA orders are enforceable throughout India (s.27(2)).
- **Forum:** The court/Magistrate that made the order; any Magistrate for BNSS s.147 enforcement.
- **Limitation:** The s.144(3) one-year limit for seeking a warrant for arrears (see bnss-144-3).
- **Verification:** n/a — non-statutory record — Procedure record. BNSS/PWDVA enforcement content is verified via mirrors; the MWPSC enforcement limb is secondary-summary only.

### proc-divorce-gate — Divorce gate — HMA s.13 / s.13B fire ONLY if divorce was asked

- **Act / source:** Graph policy (Stage 2 gating), grounded in HMA ss.10/13/13B. No India Code link in the record.
- **Applies when:** Gate rule: HMA ss.13/13B (and the SMA equivalents) fire ONLY if divorce was expressly asked for.
- **Conditions:**
- Divorce must have been expressly asked for by the user.
- If only separation/maintenance/custody/Stridhan is asked, ss.13/13B stay out of the answer even when their grounds are factually present.
- The same gate applies to SMA ss.27/28 for SMA marriages.
- **Exceptions / bars:**
- Judicial separation (HMA s.10 / SMA s.23) is a different remedy from divorce and is not gated the same way.
- s.13(1A) conversion (separation decree followed by one year of non-resumption) still requires divorce to be asked before s.13 is cited.
- **Forum:** Not applicable — a gate rule, not a forum.
- **Limitation:** Not applicable — a gate rule, not a claim.
- **Verification:** n/a — non-statutory record — Gate/policy record, not a statute section. Content restates the graph record.

### doc-marriage-proof — Document — marriage proof (Hindu marriage, 2012)

- **Act / source:** Hindu Marriage Act, 1955, s.8 (registration). No India Code link in the record.
- **Applies when:** Proof of the marriage is needed to invoke any matrimonial remedy (HMA/SMA/PWDVA/BNSS). Test case: a Hindu marriage solemnised in 2012.
- **Conditions:**
- A marriage certificate, or other proof of solemnisation (invitation, photographs, witness statements) where no certificate exists.
- HMA s.8 registration: registration does not itself validate the marriage, and non-registration does not invalidate it (s.8(5) — per secondary summary, not text-verified this lane).
- **Exceptions / bars:**
- A marriage under the SMA is proved by the marriage certificate issued by the Marriage Officer.
- Proof of marriage is a fact question; the graph never assumes a marriage from cohabitation alone.
- **Forum:** Not applicable — a document record.
- **Limitation:** Not applicable — a document record.
- **Verification:** n/a — non-statutory record — Document checklist record, not a statute section. The s.8(5) point is secondary-summary only.

### doc-birth-certificate — Document — child's birth certificate (Registration of Births and Deaths Act 1969, NOT HMA)

- **Act / source:** Registration of Births and Deaths Act, 1969, ss.12–13, 15, 17. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1682/1/A1969-18_english.pdf (Act-level link).
- **Applies when:** Proof of a child's birth (date and place) is needed — e.g. to prove a daughter's age for custody/maintenance. Test case: the 8-year-old daughter.
- **Conditions:**
- Birth certificate issued under the Registration of Births and Deaths Act, 1969 (s.12 certificate; s.17(3) makes it the proof of date/place of birth for persons born on or after 1 Oct 2023).
- Delayed registration follows s.13 tiers (see rbd-1969-s13); correction of an erroneous entry follows s.15 (see rbd-1969-s15).
- **Exceptions / bars:**
- This is a registration statute, not the HMA — the record's own title says so (NOT HMA).
- An unregistered birth can still be registered late under s.13; a wrong entry is corrected under s.15, not by a fresh certificate.
- **Forum:** Registrar of Births and Deaths for the area of birth.
- **Limitation:** The s.13 delay tiers (see rbd-1969-s13).
- **Verification:** n/a — non-statutory record — Document checklist record. The RBD ss.13/15 content is verified via mirrors (see rbd-1969-s13, rbd-1969-s15); the record itself is not a statute section.

### doc-income-ask-not-demand — Document/fact — husband's income: ASK what the wife knows, never demand salary slips she does not have

- **Act / source:** Graph policy; quantum under BNSS s.144 / HMA ss.24–25 / PWDVA s.20. No India Code link in the record.
- **Applies when:** The husband's income is needed to fix maintenance quantum (BNSS s.144 / HMA ss.24–25 / PWDVA s.20).
- **Conditions:**
- ASK what the wife knows: an estimate or range, and whether he is employed.
- Never demand salary slips she does not have (standing graph rule; recorded in the bnss-144 escalate_rule).
- Quantum is low confidence until income is known — escalate quantum, not section selection.
- **Exceptions / bars:**
- Income may be proved by other means (bank statements, tax returns, employer evidence) at the evidence stage; the graph does not prescribe the proof.
- Rajnesh v. Neha affidavit practice is the court's mechanism, not a graph requirement (per the existing record — not re-verified this lane).
- **Forum:** Not applicable — a fact/document record.
- **Limitation:** Not applicable — a fact/document record.
- **Verification:** n/a — non-statutory record — Policy/fact record, not a statute section. Content restates the graph record.

### doc-school-fee-amount — Document/fact — school-fee amount for the 8-year-old daughter

- **Act / source:** Graph record (test-case fact). No India Code link in the record.
- **Applies when:** The school-fee amount for the 8-year-old daughter is needed to quantify maintenance for the child (BNSS s.144(1)(b) / PWDVA s.20 / HMA s.26).
- **Conditions:**
- Monthly or annual school-fee amount, as the mother knows it.
- Fees are part of the child's maintenance/education costs the court weighs.
- **Exceptions / bars:**
- Not a standalone claim — it feeds the quantum of a maintenance/custody order.
- If the amount is unknown, it is a missing fact to ask, not a bar to the section.
- **Forum:** Not applicable — a fact/document record.
- **Limitation:** Not applicable — a fact/document record.
- **Verification:** n/a — non-statutory record — Fact record, not a statute section.

### doc-husband-whereabouts — Document/fact — where the husband actually lives now

- **Act / source:** BNSS s.145; PWDVA s.27. No India Code link in the record.
- **Applies when:** Where the husband lives now is needed for jurisdiction and service (BNSS s.145; PWDVA s.27; HMA s.19).
- **Conditions:**
- City/address where the husband actually lives now.
- Jurisdiction turns on it: BNSS s.145 allows proceedings where he is, where he or his wife resides, or where he last resided with his wife; PWDVA s.27 allows the Magistrate where either party resides/works or the cause of action arose.
- **Exceptions / bars:**
- If his whereabouts are unknown, service and jurisdiction become questions for the court; the graph does not invent an address.
- The wife's residence alone can found jurisdiction under BNSS s.145(1)(b) and PWDVA s.27.
- **Forum:** Not applicable — a fact/document record (feeds forum selection).
- **Limitation:** Not applicable — a fact/document record.
- **Verification:** n/a — non-statutory record — Fact record. The s.145/s.27 content is verified via mirrors (see bnss-144, pwdva-27); the record itself is not a statute section.

### doc-stridhan-list-proof — Document — Stridhan list and proof (Rs 5 lakh gold + Rs 2 lakh cash held by husband's family)

- **Act / source:** HMA s.27; PWDVA s.19(8); BNS s.316. No India Code link in the record.
- **Applies when:** A list and proof of Stridhan (test case: Rs 5 lakh gold + Rs 2 lakh cash held by the husband) is needed for the property claim.
- **Conditions:**
- An itemised list of the Stridhan with values.
- Proof of entrustment/possession (bills, photographs, bank withdrawals, witness statements).
- Recovery routes in the graph: HMA s.27 (joint property only — see the hma-27 gap note), PWDVA s.19(8) (Magistrate may direct return of Stridhan), and BNS s.316 (criminal breach of trust).
- **Exceptions / bars:**
- s.27 covers only property belonging JOINTLY to both spouses — solely-owned Stridhan sits outside its text (see hma-27). Do not present s.27 as a clean Stridhan remedy.
- BNS s.316 is unverified in this lane (see bns-316).
- **Forum:** Family Court (HMA s.27, in the proceeding) or Magistrate (PWDVA s.19(8)); criminal court for BNS s.316.
- **Limitation:** No statutory limitation period stated for the civil return; the BNS s.316 limitation is unverified.
- **Verification:** n/a — non-statutory record — Document checklist record. The hma-27 joint-property gap and the bns-316 unverified status carry over here.

### doc-residence-proof — Document — residence proof for the shared household (house in husband's name, eviction threats)

- **Act / source:** PWDVA ss.2(s), 17, 19. No India Code link in the record.
- **Applies when:** Proof of residence in the shared household is needed for the PWDVA residence claim (ss.17/19). Test case: a house in the husband's name, with the wife evicted.
- **Conditions:**
- Proof of residence in the shared household (address, duration, documents, witness statements).
- The s.17 right does not depend on title — it exists whether or not she has any right, title or beneficial interest.
- Eviction/exclusion save by procedure established by law is barred by s.17(2).
- **Exceptions / bars:**
- Title in the husband's name does not defeat the s.17 right.
- The scope of 'shared household' is contested case law (S.R. Batra; Prabha Tyagi) and the s.2(s) definition was not retrieved this lane — do not state it as verified.
- **Forum:** Judicial Magistrate First Class (PWDVA ss.17/19).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** n/a — non-statutory record — Document checklist record. The ss.17/19 content is verified via mirrors (see pwdva-17, pwdva-19); the s.2(s) definition is not.

### proc-timeline-staged — Staged timeline — filing, interim relief, evidence, final order (estimates, not statutory deadlines)

- **Act / source:** Graph record (staged timeline). No India Code link in the record.
- **Applies when:** The staged timeline of a case — clarifying questions/documents, filing, interim relief, evidence, final order — as estimates, not statutory deadlines.
- **Conditions:**
- Stage 1: days — collect the missing facts and the documents checklist.
- Stage 2: days after documents are ready — file the HMA petition in the Family Court / BNSS s.144 / PWDVA application before the Magistrate.
- Stage 3: interim relief (HMA s.24 / PWDVA s.23).
- Stage 4: evidence.
- Stage 5: final order and enforcement.
- **Exceptions / bars:**
- Every stage estimate is an ESTIMATE, not a deadline (per the record's own note).
- The only statutory timing in the chain is PWDVA s.12 (first hearing ordinarily within 3 days; endeavour to dispose within 60 days of the first hearing) and BNSS s.144 (interim application within 60 days of service, as far as possible).
- **Forum:** Not applicable — a timeline record.
- **Limitation:** Not applicable — a timeline record; estimates are not limitation periods.
- **Verification:** n/a — non-statutory record — Timeline record. Content restates the graph record; the stage estimates are not statutory deadlines.

### hma-9 — Restitution of conjugal rights

- **Act / source:** Hindu Marriage Act, 1955, s.9. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (Act-level link).
- **Applies when:** Either spouse has, without reasonable excuse, withdrawn from the society of the other, and the aggrieved spouse wants the other to resume cohabitation — not a divorce, not maintenance alone.
- **Conditions:**
- A valid marriage to which the HMA applies.
- The respondent spouse has withdrawn from the society of the petitioner.
- The withdrawal is without reasonable excuse — under the Explanation to s.9 the burden of proving reasonable excuse is on the person who withdrew.
- The court is satisfied of the truth of the statements in the petition and that there is no legal ground why the application should not be granted (s.9 read with s.23).
- **Exceptions / bars:**
- s.9(2): nothing shall be pleaded in answer to a restitution petition which is not a ground for judicial separation, nullity or divorce.
- Not enforceable by forcing the spouses to live together — the decree directs resumption of cohabitation; non-compliance grounds divorce under s.13(1A)(ii) after one year.
- Not a maintenance remedy by itself — money while separated is BNSS s.144 / PWDVA s.20 (and HMA s.24 once a proceeding is pending).
- A reasonable excuse (e.g. cruelty by the petitioner), if proved by the withdrawing spouse, defeats the petition.
- **Forum:** District Court; Family Court where one is established (Family Courts Act, 1984).
- **Limitation:** No statutory limitation period; non-compliance for one year or more after the decree gives a divorce ground under s.13(1A)(ii).
- **Verification:** text-verified (mirror) — s.9(1)–(2) and the Explanation quoted verbatim in search results (legalauthority.in). Consistent with the existing record (B-018).

### pwdva-22 — Compensation orders

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.22. India Code Act PDF: https://upload.indiacode.nic.in/showfile?actid=AC_CEN_13_14_00008_200543_1517807325788&filename=a2005-43.pdf (from the record).
- **Applies when:** An aggrieved woman has suffered injuries — including mental torture and emotional distress — from acts of domestic violence, and wants compensation and damages for those injuries, in addition to any other relief under the Act.
- **Conditions:**
- Aggrieved woman (PWDVA s.2(a): 'aggrieved person' is a woman) in a domestic relationship with the respondent.
- Act(s) of domestic violence committed by the respondent.
- Injuries caused by those acts — physical injury and/or mental torture and emotional distress (expressly named in s.22).
- Application by the aggrieved person, ordinarily within the application under PWDVA s.12, before the Magistrate.
- **Exceptions / bars:**
- Not maintenance — monthly support is PWDVA s.20 / BNSS s.144, not s.22.
- Not a substitute for a protection order (s.18) or residence order (s.19) — s.22 compensates injury; it does not stop violence or restore residence.
- Not available to a male claimant — s.2(a) defines 'aggrieved person' as a woman.
- No fixed tariff — quantum is assessed judicially on the injuries and losses proved (e.g. medical bills).
- No double recovery: the same expense or loss must not be counted under both s.20 and s.22 (per the existing record — not text-verified this lane).
- **Forum:** Judicial Magistrate First Class, on an application under PWDVA s.12.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.22 text quoted verbatim in search results (casemine, legalauthority.in). Consistent with the existing record (B-019). Double-recovery bar is record-based only.

### bnss-144-3 — Recovery of maintenance arrears under BNSS s.144(3)

- **Act / source:** Bharatiya Nagarik Suraksha Sanhita, 2023, s.144(3) (CrPC s.125(3) equivalent). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20340/1/bnss%2C_2023.pdf (Act-level link).
- **Applies when:** A person ordered to pay maintenance under BNSS s.144 fails without sufficient cause to comply with the order — recovery of the arrears (BNSS s.144(3), not a standalone section).
- **Conditions:**
- A maintenance/interim-maintenance order under s.144 exists.
- The person ordered has failed without sufficient cause to comply.
- For every breach, the Magistrate may issue a warrant for levying the amount due in the manner provided for levying fines.
- The Magistrate may sentence the defaulter, for the whole or any part of each month's allowance remaining unpaid after execution of the warrant, to imprisonment up to one month or until payment if sooner made.
- **Exceptions / bars:**
- No warrant shall be issued for the recovery of any amount due unless the application is made within one year from the date on which it became due (proviso to s.144(3); per the existing verified graph record — the proviso text was truncated in this lane's retrieval, so confirm against India Code before release).
- Imprisonment is capped at one month per month's allowance, or until payment if sooner made.
- **Forum:** The Magistrate who made the order under s.144.
- **Limitation:** One year from the date each amount became due, for seeking the warrant (s.144(3) proviso).
- **Verification:** text-verified (mirror) — s.144(3) operative text reproduced in search results (jurisquest, lawizard); the one-year proviso was truncated mid-sentence in retrieval — flagged above.

### bnss-146 — Variation of maintenance allowance under BNSS s.146

- **Act / source:** Bharatiya Nagarik Suraksha Sanhita, 2023, s.146 (CrPC s.127 equivalent). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20340/1/bnss%2C_2023.pdf (Act-level link).
- **Applies when:** After a maintenance order under BNSS s.144, the circumstances of the payer or the recipient have changed, or a competent Civil Court has decided the matter, or the recipient's status has changed.
- **Conditions:**
- s.146(1): on proof of a change in the circumstances of any person receiving a monthly allowance (maintenance or interim maintenance) or ordered to pay one, the Magistrate may make such alteration as he thinks fit.
- s.146(2): where it appears to the Magistrate that in consequence of a decision of a competent Civil Court an order under s.144 should be cancelled or varied, he shall cancel or vary it accordingly.
- s.146(3): the Magistrate shall cancel the order where the woman in whose favour it was made has remarried after divorce (and in the further cases in s.146(3) — not fully retrieved this lane).
- s.146(4): at the time of making a decree for recovery of maintenance or dowry, the Civil Court takes into account sums already paid or recovered under s.144.
- **Exceptions / bars:**
- 'Change in circumstances' is the sine qua non — no alteration without proof of it (Narayan Chandra Das v. Geeta Rani Das (2005), on CrPC s.127).
- s.146(3)(b)–(c) (sums received under personal/customary law; divorce with compliance) were NOT retrieved in this lane — do not state them as verified.
- **Forum:** The Magistrate who made the order under s.144.
- **Limitation:** No statutory limitation period; alteration follows proof of changed circumstances.
- **Verification:** partial — s.146(1), (2) and (4) text reproduced in search results (legalsynk, samvidhan.co.in, edurev BNSS text); s.146(3) only partially retrieved — hence partial overall.

### hma-10 — Hindu Marriage Act, 1955, s.10 (judicial separation)

- **Act / source:** Hindu Marriage Act, 1955, s.10 (as substituted by Act 68 of 1976), read with s.13. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (from the record).
- **Applies when:** Either party to an HMA marriage wants a court decree allowing the spouses to live apart without ending the marriage — judicial separation.
- **Conditions:**
- A marriage to which the HMA applies (Hindu, Buddhist, Jaina or Sikh by religion; s.2).
- Petition to the District Court for a decree for judicial separation.
- Grounds: ANY ground specified in s.13(1) (adultery, cruelty, desertion for two years, conversion, mental disorder, venereal disease in a communicable form, renunciation, not heard of alive for seven years), and in the case of a wife also any ground in s.13(2) — s.10(1) as substituted by the Marriage Laws (Amendment) Act, 1976 (Act 68 of 1976). The grounds for judicial separation and divorce are IDENTICAL; there is no lighter test.
- Effect (s.10(2)): once the decree is passed it is no longer obligatory for the petitioner to cohabit with the respondent, but the marriage continues — no remarriage.
- Rescission (s.10(2)): the court may, on the application by petition of either party and on being satisfied of the truth of the statements, rescind the decree if it considers it just and reasonable to do so (e.g. on reconciliation).
- Maintenance (ss.24, 25) and custody (s.26) can be ordered alongside or after a separation decree.
- **Exceptions / bars:**
- Leprosy was a s.13 ground and was OMITTED by the Personal Laws (Amendment) Act, 2019, w.e.f. 1 March 2019 — do not cite it.
- The PRE-1976 text of s.10 (which listed desertion/cruelty/leprosy/venereal disease/unsound mind/adultery as its own grounds) still circulates on bare-act mirror sites — it is OUTDATED; the current s.10(1) borrows s.13.
- A judicial separation decree is not a divorce: after one year of non-resumption of cohabitation either party may seek divorce under s.13(1A)(i) — but only if divorce is then asked for (divorce gate).
- s.13A alternative relief: in divorce proceedings the court may grant judicial separation instead, where just.
- **Forum:** District Court; Family Court where one is established. The HMA s.19 territorial limbs were NOT text-verified in this lane — the record's forum field says only 'HMA s.19 filing criteria' without stating them.
- **Limitation:** No statutory limitation period for the petition; the operative timing is one year of non-resumption after the decree before s.13(1A)(i) divorce becomes available.
- **Verification:** text-verified (mirror) — Current s.10(1)–(2) text quoted verbatim in search results (centurylawfirm, righttoinformation.wiki, asklawxperts — the last expressly checked against India Code, Nov 2026). RECORD COMPLETENESS (see MD §HMA-10): the old record contained NO grounds, NO effect, NO rescission, NO conversion route, and a forum field that named s.19 without stating it — all now added here.

### sma-23 — Special Marriage Act, 1954, s.23 (judicial separation)

- **Act / source:** Special Marriage Act, 1954, s.23. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** Either party to a Special Marriage Act marriage wants a decree for judicial separation — living apart while the marriage continues.
- **Conditions:**
- A marriage solemnised/registered under the SMA, 1954.
- Petition to the District Court on (a) any ground in s.27(1) and s.27(1A) on which a divorce petition might have been presented; or (b) failure to comply with a decree for restitution of conjugal rights.
- The court must be satisfied of the truth of the statements and that there is no legal ground why the application should not be granted.
- **Exceptions / bars:**
- Effect (s.23(2)): once the decree is granted it is no longer obligatory for the petitioner to cohabit with the respondent; the court may rescind the decree on the application of either party if satisfied and if just and reasonable.
- After one year of non-resumption of cohabitation, either party may seek divorce under s.27(2) — only if divorce is then asked for (divorce gate).
- Not a divorce: no remarriage while the decree stands.
- **Forum:** District Court (SMA s.31 — the s.31 territorial limbs were NOT text-verified this lane).
- **Limitation:** No statutory limitation period; the operative timing is one year of non-resumption before s.27(2) divorce becomes available.
- **Verification:** text-verified (mirror) — s.23(1)–(2) text quoted verbatim in search results (Kerala Registration Department mirror of the Act).

### pwdva-12 — PWDVA s.12 - application to the Magistrate for relief under ss.18-22

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.12. India Code Act PDF: https://upload.indiacode.nic.in/showfile?actid=AC_CEN_13_14_00008_200543_1517807325788&filename=a2005-43.pdf (from the record).
- **Applies when:** An aggrieved woman (or someone on her behalf) seeks one or more reliefs under the PWDVA (ss.18–22).
- **Conditions:**
- The application may be presented by the aggrieved person, a Protection Officer, or any other person on behalf of the aggrieved person.
- The Magistrate considers any domestic incident report received.
- The first hearing is ordinarily fixed within three days of receipt of the application.
- The Magistrate shall endeavour to dispose of the application within sixty days from the first hearing.
- **Exceptions / bars:**
- Relief under ss.18–22 may also be sought in other pending legal proceedings (s.26) — a s.12 application is not the only route.
- Compensation under s.22 is sought by application of the aggrieved person in addition to other reliefs.
- **Forum:** Judicial Magistrate First Class (Magistrate under s.2(i); jurisdiction under s.27).
- **Limitation:** No limitation period for the application; the operative timing is the 3-day first hearing and the 60-day disposal endeavour.
- **Verification:** text-verified (mirror) — s.12(1) text quoted verbatim in search results (casemine); the 3-day/60-day timing confirmed by aaptaxlaw.

### pwdva-26 — PWDVA s.26 - relief under ss.18-22 sought in other legal proceedings

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.26. India Code Act PDF: https://upload.indiacode.nic.in/showfile?actid=AC_CEN_13_14_00008_200543_1517807325788&filename=a2005-43.pdf (from the record).
- **Applies when:** Relief under PWDVA ss.18–22 is needed inside another pending legal proceeding (civil, family or criminal) affecting the parties — e.g. a divorce or judicial separation petition.
- **Conditions:**
- A legal proceeding before a civil, family or criminal court is pending and affects the parties.
- Any relief under ss.18–22 may be sought in that proceeding.
- The applicant must disclose relief already obtained under the Act in other proceedings (disclosure requirement — per secondary summary; the exact sub-section text was not retrieved this lane).
- **Exceptions / bars:**
- s.26 does not create a standalone PWDVA case — it piggybacks on a pending proceeding.
- The forum for a standalone application remains the Magistrate under s.12.
- **Forum:** The civil, family or criminal court seized of the other proceeding.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.26 substance confirmed in search results (aaptaxlaw, eyassociates); the disclosure sub-section is summary-level only.

### pwdva-27 — PWDVA s.27 - jurisdiction of the Magistrate

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.27. India Code Act PDF: https://upload.indiacode.nic.in/showfile?actid=AC_CEN_13_14_00008_200543_1517807325788&filename=a2005-43.pdf (from the record).
- **Applies when:** Fixing which Magistrate has territorial jurisdiction over a PWDVA application, and enforcing an order made under the Act.
- **Conditions:**
- The competent court is the Judicial Magistrate of the First Class (or Metropolitan Magistrate) within whose local limits: (a) the aggrieved person permanently or temporarily resides, carries on business or is employed; or (b) the respondent resides, carries on business or is employed; or (c) the cause of action arose.
- An order made under the Act is enforceable throughout India (s.27(2)).
- **Exceptions / bars:**
- Jurisdiction is wider than residence alone — place of business/employment and place of the cause of action also found it.
- Appeals lie to the Court of Session under s.29, within 30 days of service of the order (per secondary summary — not text-verified this lane).
- **Forum:** Judicial Magistrate First Class / Metropolitan Magistrate per the limbs above.
- **Limitation:** No limitation period for the application; appeal under s.29 within 30 days (secondary-summary level).
- **Verification:** text-verified (mirror) — s.27(1) limbs reproduced in search results (aaptaxlaw). The s.29 appeal period is secondary-summary only.

### bnss-147 — BNSS, 2023 s.147 — enforcement of order of maintenance (NEW record for graph v4.2; no v4.1 record exists)

- **Act / source:** Bharatiya Nagarik Suraksha Sanhita, 2023, s.147 (CrPC s.128 equivalent). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20340/1/bnss%2C_2023.pdf (from the record).
- **Applies when:** A maintenance order (or interim maintenance and expenses order) under BNSS s.144 has been made and must be given to the beneficiary and enforced — including where the defaulter is in another place.
- **Conditions:**
- A copy of the order is given without payment to the person in whose favour it is made, or to his guardian, or to the person to whom the allowance is to be paid.
- The order may be enforced by any Magistrate in any place where the person against whom it is made may be, on that Magistrate being satisfied as to the identity of the parties and the non-payment of the allowance/expenses due.
- **Exceptions / bars:**
- s.147 does NOT itself create the warrant/imprisonment power — that is s.144(3). The record's title ('enforcement of order of maintenance') overstates s.147 slightly: s.147 is the free-copy and portability provision; coercive recovery sits in s.144(3).
- The one-year limit for seeking a warrant for arrears sits in s.144(3), not s.147.
- **Forum:** Any Magistrate in any place where the defaulter may be (on satisfaction as to identity and non-payment).
- **Limitation:** No limitation period in s.147 itself; the s.144(3) one-year limit applies to the warrant.
- **Verification:** text-verified (mirror) — s.147 text quoted verbatim in search results (samvidhan.co.in, edurev BNSS text). The s.144(3)-vs-s.147 allocation is the lane's correction to the record's title.

### sma-22 — Special Marriage Act, 1954, s.22 — Restitution of conjugal rights

- **Act / source:** Special Marriage Act, 1954, s.22. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** Either the husband or the wife under the SMA has, without reasonable excuse, withdrawn from the society of the other, and the aggrieved party wants a decree for restitution of conjugal rights.
- **Conditions:**
- A marriage solemnised/registered under the SMA, 1954.
- Withdrawal from the society of the other without reasonable excuse.
- Application by petition to the District Court.
- The court must be satisfied of the truth of the statements and that there is no legal ground why the application should not be granted.
- Explanation: where the question is whether there was reasonable excuse, the burden of proving it is on the person who withdrew.
- **Exceptions / bars:**
- Not a divorce or maintenance remedy by itself.
- Non-compliance with the decree grounds judicial separation under s.23(1)(b), and divorce under s.27(2) after one year of non-restitution.
- A reasonable excuse, if proved by the withdrawer, defeats the petition.
- **Forum:** District Court (SMA s.31 — the s.31 territorial limbs were NOT text-verified this lane).
- **Limitation:** No statutory limitation period; non-compliance for one year grounds divorce under s.27(2).
- **Verification:** text-verified (mirror) — s.22 text (with Explanation) quoted verbatim in search results (Kerala Registration Department mirror).

### sma-24 — Special Marriage Act, 1954, s.24 — Void marriages (decree of nullity)

- **Act / source:** Special Marriage Act, 1954, s.24 (read with s.4). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** A marriage solemnised under the SMA is alleged to be null and void from the start, and either party seeks a decree of nullity.
- **Conditions:**
- The marriage is null and void if (i) any of the conditions in s.4(a), (b), (c) and (d) was not fulfilled — (a) neither party has a spouse living; (b) neither party is incapable of giving valid consent by reason of unsoundness of mind; (c) the male has completed 21 years and the female 18 years; (d) the parties are not within the degrees of prohibited relationship — or (ii) the respondent was impotent at the time of the marriage and at the time of the institution of the proceedings.
- Either party may present the petition against the other.
- **Exceptions / bars:**
- A void marriage is void ab initio; the decree declares what is already void (a declaratory decree is available but not needed to make it void).
- Children of void marriages are legitimate under s.26.
- The s.4 conditions are summarised here from the Act's scheme; the s.4 text itself was NOT retrieved verbatim this lane.
- **Forum:** District Court (SMA s.31 — limbs not text-verified this lane).
- **Limitation:** No limitation period prescribed for a void-marriage declaration.
- **Verification:** partial — s.24(1)(i) text quoted verbatim in search results; clause (ii) (impotence) was truncated mid-sentence in retrieval and the s.4 conditions are scheme-level — hence partial.

### sma-25 — Special Marriage Act, 1954, s.25 — Voidable marriages (decree of nullity)

- **Act / source:** Special Marriage Act, 1954, s.25. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** A marriage solemnised under the SMA is alleged to be voidable, and the aggrieved party seeks a decree of nullity (annulment).
- **Conditions:**
- Voidable grounds (per secondary summaries — the s.25 text was NOT quoted verbatim this lane): non-consummation of the marriage owing to the impotence of the respondent; consent obtained by force or fraud as to the nature of the ceremony or a material fact/circumstance concerning the respondent; the respondent pregnant by another person at the time of the marriage.
- Only the aggrieved party may petition; the marriage is valid until annulled by decree.
- **Exceptions / bars:**
- Time bars exist (per secondary summary): proceedings on the force/fraud ground within one year after the force ceased or the fraud was discovered; proceedings on the pregnancy ground within one year from the date of the marriage — the exact bar-to-ground mapping was NOT text-verified this lane.
- Children of voidable marriages are legitimate under s.26.
- **Forum:** District Court (SMA s.31 — limbs not text-verified this lane).
- **Limitation:** One-year bars as above (summary-level; confirm against India Code before release).
- **Verification:** partial — Grounds and bars rest on secondary summaries (edurev, lawgratis snippet) — no verbatim s.25 text was retrieved this lane.

### sma-27 — Special Marriage Act, 1954, s.27 — Divorce

- **Act / source:** Special Marriage Act, 1954, s.27 (with ss.27A, 29, 35). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** Either spouse to an SMA marriage seeks divorce on a statutory ground, or the wife alone on the additional grounds in s.27(1A).
- **Conditions:**
- s.27(1) grounds (either spouse): (a) the respondent has, after solemnisation, had voluntary sexual intercourse with a person other than the spouse; (b) desertion for a continuous period of not less than two years immediately preceding the petition; (c) undergoing a sentence of imprisonment for seven years or more for an offence as defined in the Indian Penal Code, 1860; (d) cruelty since solemnisation; (e) incurably of unsound mind, or suffering continuously/intermittently from mental disorder of such kind and extent that the petitioner cannot reasonably be expected to live with the respondent; (f) venereal disease in a communicable form; (h) not heard of as alive for seven years or more by persons who would naturally have heard.
- s.27(1A) (wife only): (i) her husband has, since solemnisation, been guilty of rape, sodomy or bestiality; (ii) a decree/order for maintenance has been passed against the husband in a suit under HAMA s.18 or a proceeding under CrPC s.125 (now BNSS s.144) and cohabitation has not resumed for one year or more.
- s.27(2) (either spouse): no resumption of cohabitation for one year or more after a decree for judicial separation, or no restitution of conjugal rights for one year or more after a decree for restitution.
- **Exceptions / bars:**
- s.27(1)(g) (leprosy) was OMITTED by the Personal Laws (Amendment) Act, 2019, w.e.f. 1 March 2019 — do not cite it.
- s.29: no divorce petition within one year of the marriage, unless the court gives leave on exceptional hardship or exceptional depravity.
- s.27A: the court may grant judicial separation instead of divorce where just (except on s.27(1)(h)).
- s.35: in divorce/judicial separation/restitution proceedings the respondent may counter-claim on adultery, cruelty or desertion.
- **Forum:** District Court (SMA s.31 — limbs not text-verified this lane).
- **Limitation:** No limitation period as such; s.29 imposes a one-year bar from the marriage, and desertion requires two continuous years immediately before the petition.
- **Verification:** text-verified (mirror) — s.27(1), (1A) and (2) text quoted verbatim in search results (lawgratis, indiankanoon). The s.35 counter-claim is summary-level.

### sma-27a — Special Marriage Act, 1954, s.27A — Alternative relief in divorce proceedings

- **Act / source:** Special Marriage Act, 1954, s.27A. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** A divorce petition under the SMA is before the court, and the court considers a decree for judicial separation just in the circumstances instead of divorce.
- **Conditions:**
- A proceeding under the Act for dissolution of marriage by a decree of divorce is pending.
- The court may, if it considers it just so to do having regard to the circumstances of the case, pass instead a decree for judicial separation.
- **Exceptions / bars:**
- NOT available where the petition is founded on s.27(1)(h) (spouse not heard of alive for seven years or more).
- The alternative is discretionary — it turns on the court's view of the circumstances, so the route is conditional-only by design (per the existing record).
- This is the SMA counterpart of HMA s.13A; HMA s.13A itself has no record in this graph (deferred).
- **Forum:** The same District Court seized of the divorce proceeding.
- **Limitation:** Not applicable — a discretionary alternative within a pending divorce proceeding.
- **Verification:** text-verified (mirror) — s.27A text quoted verbatim in search results (indiankanoon).

### sma-28 — Special Marriage Act, 1954, s.28 — Divorce by mutual consent

- **Act / source:** Special Marriage Act, 1954, s.28 (with s.29). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** Both parties to an SMA marriage jointly seek divorce by mutual consent.
- **Conditions:**
- Petition presented to the District Court by both parties together.
- They have been living separately for a period of one year or more.
- They have not been able to live together.
- They have mutually agreed that the marriage should be dissolved.
- On the motion of both parties made not earlier than six months after presentation and not later than eighteen months after that date, if the petition is not withdrawn, the court passes a decree dissolving the marriage if satisfied.
- **Exceptions / bars:**
- Whether the Supreme Court's Amardeep Singh waiver of the six-month cooling period (decided under HMA s.13B) extends to SMA s.28 was NOT verified this lane — do not state waiver as available under s.28.
- s.29's one-year bar applies to divorce petitions generally, including s.28.
- Either party may withdraw before the decree.
- **Forum:** District Court (SMA s.31 — limbs not text-verified this lane).
- **Limitation:** No limitation period; the operative timing is one year of separate living before filing and the 6–18 month second-motion window.
- **Verification:** text-verified (mirror) — s.28(1)–(2) text quoted verbatim in search results (indiankanoon). The waiver question is flagged, not assumed.

### sma-36 — Special Marriage Act, 1954, s.36 — Alimony pendente lite (STAGED, not wired to kept_ids)

- **Act / source:** Special Marriage Act, 1954, s.36. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** In a proceeding under SMA Chapter V (restitution/judicial separation) or Chapter VI (nullity/divorce), the wife has no independent income sufficient for her support and the necessary expenses of the proceeding. STAGED — predicate built, NOT wired to kept_ids (see MD §SMA-36–38).
- **Conditions:**
- A proceeding under Chapter V or Chapter VI is pending.
- The claimant is the WIFE — s.36 is wife-only, unlike HMA s.24 which covers either spouse.
- The wife has no independent income sufficient for her support and the necessary expenses of the proceeding.
- On the wife's application, the court may order the husband to pay the expenses of the proceeding and, weekly or monthly during the proceeding, such sum as, having regard to the husband's income, it may seem to the court to be reasonable.
- Proviso: the application for expenses and the weekly/monthly sum shall, as far as possible, be disposed of within sixty days from the date of service of notice on the husband.
- **Exceptions / bars:**
- Male claimant: inapplicable — the section text gives the remedy to the wife.
- No pending Chapter V/VI proceeding: conditional, not eligible.
- Ends with the proceeding; permanent alimony is s.37.
- STAGED: not in kept_ids pending the coordinator / Lane 05 wiring decision; no Stage 2 emission until wired AND a prose template exists AND human legal review signs off.
- **Forum:** District Court seized of the proceeding (SMA s.31).
- **Limitation:** No statutory limitation period; the operative timing is the 60-day disposal proviso.
- **Verification:** text-verified (mirror) — s.36 text (with the 60-day proviso) quoted verbatim in three search results (UN mirror, courtkutchehry, hinduslaw), consistent with the existing record. Human legal review still required before release (per the record).

### sma-37 — Special Marriage Act, 1954, s.37 — Permanent alimony and maintenance (STAGED, not wired to kept_ids)

- **Act / source:** Special Marriage Act, 1954, s.37. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** At the time of passing any decree under SMA Chapter V or VI, or at any time subsequent to the decree, on application, for permanent alimony and maintenance for the wife. STAGED — predicate built, NOT wired to kept_ids (see MD §SMA-36–38).
- **Conditions:**
- A decree under Chapter V or VI is being passed or has been passed.
- The claimant is the WIFE — s.37 orders the husband to secure maintenance to the wife.
- On application, the court may order the husband to secure to the wife for her maintenance and support, if necessary by a charge on the husband's property, such gross sum or such monthly or periodical payment for a term not exceeding her life, as, having regard to her own property (if any), her husband's property and ability, the conduct of the parties and other circumstances of the case, it may seem to the court to be just.
- **Exceptions / bars:**
- Male claimant: inapplicable.
- No decree: conditional, not eligible.
- s.37(2)–(3) (variation/modification/rescission on change of circumstances; rescission if the wife remarries or is not living a chaste life) rest on a secondary summary this lane — NOT text-verified — and are NOT modelled in the graph predicate (per the existing record).
- STAGED: not in kept_ids pending the coordinator / Lane 05 wiring decision; no Stage 2 emission until wired AND a prose template exists AND human legal review signs off.
- **Forum:** Any court exercising jurisdiction under Chapter V or Chapter VI.
- **Limitation:** No statutory limitation period; the application may be made at decree time or at any time subsequent to the decree.
- **Verification:** text-verified (mirror) — s.37(1) text quoted verbatim in search results (UN mirror, courtkutchehry, hinduslaw). s.37(2)–(3) are summary-level only — flagged above.

### sma-38 — Special Marriage Act, 1954, s.38 — Custody of children (STAGED, not wired to kept_ids)

- **Act / source:** Special Marriage Act, 1954, s.38. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf (from the record).
- **Applies when:** In a proceeding under SMA Chapter V or VI, the custody, maintenance and education of minor children must be decided. STAGED — predicate built, NOT wired to kept_ids (see MD §SMA-36–38).
- **Conditions:**
- A proceeding under Chapter V or Chapter VI is pending.
- The children are minors.
- The District Court may, from time to time, pass interim orders and make provisions in the decree as it may seem just and proper with respect to custody, maintenance and education of minor children, consistently with their wishes wherever possible.
- After the decree, on application by petition, the court may make, revoke, suspend or vary such orders as might have been made while the proceeding was pending.
- **Exceptions / bars:**
- No minor child: inapplicable.
- No pending proceeding: conditional, not eligible.
- The child's wishes are considered wherever possible, but welfare governs (see welfare-principle).
- STAGED: not in kept_ids pending the coordinator / Lane 05 (children-slice) wiring decision; no Stage 2 emission until wired AND a prose template exists AND human legal review signs off.
- **Forum:** District Court seized of the proceeding (SMA s.31).
- **Limitation:** No statutory limitation period; orders may be varied after the decree on application.
- **Verification:** text-verified (mirror) — s.38 text quoted verbatim in search results (UN mirror, hinduslaw), consistent with the existing record. Human legal review still required before release (per the record).

### hma-11 — Hindu Marriage Act, 1955, s.11 — Void marriages (decree of nullity)

- **Act / source:** Hindu Marriage Act, 1955, s.11 (read with s.5). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (from the record).
- **Applies when:** A marriage solemnised under the HMA contravenes a condition whose breach makes it void, and a party seeks a decree of nullity.
- **Conditions:**
- The marriage is void if it contravenes s.5(i) (neither party has a spouse living at the time of the marriage — bigamy), s.5(iv) (the parties are not within the degrees of prohibited relationship), or s.5(v) (the parties are not sapindas of each other).
- Either party may present a petition for a decree of nullity; the court may also act on the marriage being void ab initio.
- **Exceptions / bars:**
- A void marriage is void from the start — no decree is strictly necessary to make it void, but a declaratory decree is advisable.
- Children of void marriages are legitimate under s.16.
- Contravention of s.5(ii) (mental capacity) makes the marriage VOIDABLE under s.12, not void — do not route it to s.11.
- **Forum:** District Court; Family Court where one is established.
- **Limitation:** No limitation period prescribed for a void-marriage declaration.
- **Verification:** partial — Grounds confirmed in secondary summaries (edurev, aaptaxlaw); the operative s.11 text was NOT quoted verbatim in this lane's retrieval — hence partial.

### hma-12 — Hindu Marriage Act, 1955, s.12 — Voidable marriages (decree of nullity)

- **Act / source:** Hindu Marriage Act, 1955, s.12. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf (from the record).
- **Applies when:** A marriage solemnised under the HMA is voidable, and the aggrieved party seeks annulment by a decree of nullity.
- **Conditions:**
- s.12(1) grounds: (a) the marriage has not been consummated owing to the impotence of the respondent; (b) the marriage contravenes s.5(ii) (mental capacity — unsoundness of mind, mental disorder, incapacity to give valid consent); (c) the consent of the petitioner (or of the guardian) was obtained by force or by fraud as to the nature of the ceremony or as to any material fact or circumstance concerning the respondent; (d) the respondent was, at the time of the marriage, pregnant by some person other than the petitioner.
- **Exceptions / bars:**
- s.12(2) bars to relief exist (per secondary summary — the exact bar-to-ground mapping was NOT text-verified this lane): no decree on the force/fraud ground unless the petition is presented within one year after the force ceased or the fraud was discovered, and the petitioner has not, with full consent, lived with the other party after the force ceased or the fraud was discovered; no decree on the pregnancy ground unless the petition is presented within one year from the date of the marriage and the petitioner was ignorant of the pregnancy at the marriage.
- Only the aggrieved party may petition; the marriage is valid until annulled by decree.
- Children of voidable marriages are legitimate under s.16.
- **Forum:** District Court; Family Court where one is established.
- **Limitation:** One-year bars under s.12(2) as above (summary-level; confirm against India Code before release).
- **Verification:** partial — Grounds confirmed in secondary summaries (edurev); the operative s.12(1)–(2) text was NOT quoted verbatim in this lane's retrieval — hence partial.

### gwa-7 — Guardians and Wards Act, 1890, s.7 — power of court to make order as to guardianship

- **Act / source:** Guardians and Wards Act, 1890, s.7. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf (from the record).
- **Applies when:** A minor has no guardian acting for him, or it is for the minor's welfare that a guardian be appointed or declared — by the court.
- **Conditions:**
- The court is satisfied that it is for the welfare of the minor that an order should be made.
- The court may make an order appointing a guardian of the minor's person or property, or both, or declaring a person to be such a guardian.
- No order except on an application under s.8 (person desirous of being guardian, relative/friend, or the Collector).
- **Exceptions / bars:**
- s.6: nothing in the Act derogates from a valid power to appoint a guardian under the minor's personal law.
- s.19: no guardian for the person of a married minor if the court considers the spouse fit (secondary summary — not text-verified this lane).
- **Forum:** District Court where the minor ordinarily resides (s.9); Family Court where one is established.
- **Limitation:** No statutory limitation period.
- **Verification:** text-verified (mirror) — s.7 substance quoted in a Supreme Court summary (Rajeswari Chandrasekar Ganesh, 2022) in search results.

### gwa-9 — Guardians and Wards Act, 1890, s.9 — court having jurisdiction to entertain guardianship applications

- **Act / source:** Guardians and Wards Act, 1890, s.9. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf (from the record).
- **Applies when:** Fixing which court has territorial jurisdiction to entertain a guardianship application.
- **Conditions:**
- An application for guardianship of the PERSON of a minor goes to the District Court within whose jurisdiction the minor ordinarily resides.
- For guardianship of property, the jurisdiction turns on where the property is situated — the property limb was NOT retrieved this lane; do not state it as verified.
- **Exceptions / bars:**
- An application made to the wrong District Court is not maintainable on the person limb.
- **Forum:** District Court where the minor ordinarily resides (person); Family Court where one is established.
- **Limitation:** Not applicable — a jurisdiction rule, not a claim.
- **Verification:** text-verified (mirror) — Person limb verified via secondary sources (ylaworks, Supreme Court summary). Property limb not retrieved — flagged above.

### gwa-12 — Guardians and Wards Act, 1890, s.12 — power to make interlocutory order for interim protection of the person or property of a minor

- **Act / source:** Guardians and Wards Act, 1890, s.12. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf (from the record).
- **Applies when:** During a pending guardianship application, the minor must be produced or interim protection of the minor's person/property is needed.
- **Conditions:**
- A guardianship application is pending before the court.
- The court may make an interlocutory order for the production of the minor.
- The court may make interlocutory orders for the interim protection of the minor's person and property.
- **Exceptions / bars:**
- Interlocutory only — it does not decide guardianship or custody finally.
- Welfare governs even at the interlocutory stage.
- **Forum:** The District Court seized of the guardianship application.
- **Limitation:** Not applicable — an interlocutory power within a pending application.
- **Verification:** text-verified (mirror) — s.12 substance quoted in a Supreme Court summary (Rajeswari Chandrasekar Ganesh, 2022) in search results.

### gwa-17 — Guardians and Wards Act, 1890, s.17 — matters to be considered by the court in appointing a guardian; welfare of the minor paramount

- **Act / source:** Guardians and Wards Act, 1890, s.17. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf (from the record).
- **Applies when:** The court appoints or declares a guardian under the GWA — the factors it must weigh.
- **Conditions:**
- The court must have due regard to the personal law of the minor.
- The court must specially take note of the circumstances pointing towards the welfare of the minor: the age, sex and religion of the minor; the character and capacity of the proposed guardian; the nearness of kin of the proposed guardian to the minor.
- If the minor is old enough to form an intelligent preference, the court may consider that preference.
- **Exceptions / bars:**
- No person can be appointed as guardian against his own will.
- Welfare is the paramount consideration and overrides the factors above if they conflict with it.
- **Forum:** District Court deciding the guardianship application.
- **Limitation:** Not applicable — a factors rule, not a claim.
- **Verification:** text-verified (mirror) — s.17 factors quoted in search results (ylaworks; Supreme Court summary).

### hmga-1956-s13 — Hindu Minority and Guardianship Act, 1956, s.13 — welfare of the minor to be the paramount consideration in appointing / declaring a guardian

- **Act / source:** Hindu Minority and Guardianship Act, 1956, s.13. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1649/1/195632.pdf (from the record).
- **Applies when:** A court appoints or declares any person as guardian of a Hindu minor.
- **Conditions:**
- In the appointment or declaration of any person as guardian of a Hindu minor by a court, the welfare of the minor shall be the paramount consideration.
- No person shall be entitled to guardianship by virtue of s.6 (natural guardianship) if the court is of the opinion that guardianship will not be for the welfare of the minor (s.13(2) — standard text, NOT re-verified verbatim this lane).
- **Exceptions / bars:**
- Welfare is taken in its widest sense (moral and ethical as well as physical) — Gaurav Nagpal.
- Natural-guardianship rights under s.6 yield to welfare.
- **Forum:** District Court / Family Court deciding guardianship.
- **Limitation:** Not applicable — a governing principle, not a claim.
- **Verification:** text-verified (mirror) — s.13(1) substance verified via search results (juristco, ylaworks). s.13(2) is standard text, not re-verified verbatim — flagged above.

### pwdva-21 — Protection of Women from Domestic Violence Act, 2005, s.21 — custody orders (temporary custody of a child, visitation arrangements)

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.21. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (from the record).
- **Applies when:** At any stage of a PWDVA proceeding, the temporary custody of a child or children must be decided.
- **Conditions:**
- An application for a protection order or any other relief under the Act is being heard.
- The Magistrate may grant temporary custody of any child or children to the aggrieved person or to the person making an application on her behalf.
- The Magistrate may specify, if necessary, the arrangements for visit of the child or children by the respondent.
- **Exceptions / bars:**
- Custody under s.21 is TEMPORARY — it does not decide permanent custody or guardianship (HMA s.26 / GWA).
- The Magistrate may refuse visit if it would be harmful to the child (proviso — per secondary summary; not quoted verbatim this lane).
- **Forum:** Judicial Magistrate First Class hearing the PWDVA application.
- **Limitation:** No statutory limitation period; temporary custody lasts for the proceeding or as the Magistrate directs.
- **Verification:** text-verified (mirror) — s.21 text quoted verbatim in search results (casemine, legalauthority.in). The visit-refusal proviso is summary-level only.

### pwdva-23 — Protection of Women from Domestic Violence Act, 2005, s.23 — power to grant interim and ex parte orders

- **Act / source:** Protection of Women from Domestic Violence Act, 2005, s.23. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/15436/1/protection_of_women_from_domestic_violence_act%2C_2005.pdf (from the record).
- **Applies when:** Urgent relief is needed in a PWDVA proceeding before the final hearing.
- **Conditions:**
- s.23(1): in any proceeding before him under the Act, the Magistrate may pass such interim order as he deems just and proper.
- s.23(2): if the Magistrate is satisfied that an application prima facie discloses that the respondent is committing, or has committed, an act of domestic violence, or that there is a likelihood that the respondent may commit an act of domestic violence, he may grant an ex parte order on the basis of the affidavit (in the prescribed form) of the aggrieved person, under s.18, s.19, s.20, s.21 or s.22, against the respondent.
- **Exceptions / bars:**
- An ex parte order requires the prima facie showing AND the prescribed affidavit; it is not automatic on filing.
- The interim order may be altered, modified or revoked under s.25 on a material change in circumstances (per secondary summary — not text-verified this lane).
- **Forum:** Judicial Magistrate First Class hearing the PWDVA proceeding.
- **Limitation:** No statutory limitation period; interim relief is available at any stage of the proceeding.
- **Verification:** text-verified (mirror) — s.23(1)–(2) text quoted verbatim in search results (legalauthority.in).

### hama-18 — Hindu Adoptions and Maintenance Act, 1956, s.18 — maintenance of wife

- **Act / source:** Hindu Adoptions and Maintenance Act, 1956, s.18. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf (from the record).
- **Applies when:** A Hindu wife claims maintenance from her husband during her lifetime, including where she lives separately from him.
- **Conditions:**
- The claimant is a Hindu wife, whether married before or after the commencement of the Act (s.18(1)).
- She is entitled to be maintained by her husband during her lifetime.
- s.18(2): she may live separately without forfeiting her claim where one of the statutory grounds exists — desertion; cruelty; suffering from a virulent form of leprosy; the husband having another wife living; the husband keeping a concubine in the same house or habitually residing with one elsewhere; the husband ceasing to be a Hindu by conversion; or any other cause justifying her living separately (grounds as listed in secondary summaries — the s.18(2) list was NOT quoted verbatim this lane).
- **Exceptions / bars:**
- s.18(3): a Hindu wife is not entitled to separate residence and maintenance if she is unchaste or ceases to be a Hindu by conversion to another religion.
- s.18 is not the widowed daughter-in-law's remedy — that is s.19.
- Maintenance under HAMA is a civil claim; it is distinct from BNSS s.144 (Magistrate) and HMA s.24 (pending proceeding).
- **Forum:** Civil court — District Court; Family Court where one is established (forum per the existing record; the HAMA forum allocation was NOT text-verified this lane).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.18(1) and s.18(3) text quoted verbatim in search results (legalauthority.in); the s.18(2) seven grounds are secondary-summary level — flagged above.

### hama-19 — Hindu Adoptions and Maintenance Act, 1956, s.19 — maintenance of widowed daughter-in-law

- **Act / source:** Hindu Adoptions and Maintenance Act, 1956, s.19. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf (from the record).
- **Applies when:** A Hindu widow claims maintenance from her father-in-law after her husband's death.
- **Conditions:**
- The claimant is a Hindu wife whose husband has died (whether married before or after the commencement of the Act).
- She is unable to maintain herself out of her own earnings or other property.
- She is unable to obtain maintenance from the estate of her husband, or from her father or mother, or from her son or daughter (or their estate).
- The father-in-law's obligation is enforceable only insofar as he has the means to do so from coparcenary property in his possession from which the daughter-in-law has not obtained any share.
- **Exceptions / bars:**
- The obligation ceases on her remarriage.
- No liability where the father-in-law has no coparcenary property means (s.19(2)).
- Not a claim against the husband's estate as such — that is a s.22 dependant's claim.
- **Forum:** Civil court — District Court; Family Court where one is established (forum per the existing record; NOT text-verified this lane).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.19 substance (including the coparcenary-means limit and remarriage cessation) reproduced consistently in search results (aaptaxlaw, testbook, drishtijudiciary).

### hama-20 — Hindu Adoptions and Maintenance Act, 1956, s.20 — maintenance of children and aged parents

- **Act / source:** Hindu Adoptions and Maintenance Act, 1956, s.20. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf (from the record).
- **Applies when:** A Hindu claims maintenance for a child, or a child claims maintenance for an aged or infirm parent.
- **Conditions:**
- A Hindu is bound, during his or her lifetime, to maintain his or her legitimate or illegitimate children and his or her aged or infirm parents (s.20(1)).
- A legitimate or illegitimate child may claim maintenance from his or her father or mother so long as the child is a minor (s.20(2)).
- The obligation to maintain an aged or infirm parent, or a daughter who is unmarried, extends only insofar as that parent or unmarried daughter is unable to maintain himself or herself out of his or her own earnings or other property (s.20(3)).
- **Exceptions / bars:**
- An unmarried daughter's claim continues beyond minority while she is unable to maintain herself; a married daughter able to maintain herself is outside s.20(3).
- 'Parent' includes a childless stepmother (per secondary summary — the definitional source was not text-verified this lane).
- Quantum is fixed under s.23 (position/status of the parties, reasonable wants, claimant's property/earnings, number of dependants — s.23 text NOT retrieved this lane).
- **Forum:** Civil court — District Court; Family Court where one is established (forum per the existing record; NOT text-verified this lane).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.20(1)–(3) text quoted verbatim in search results (legalauthority.in). The stepmother point and s.23 are summary-level.

### hama-21 — Hindu Adoptions and Maintenance Act, 1956, s.21 — dependants defined (relatives of a deceased Hindu)

- **Act / source:** Hindu Adoptions and Maintenance Act, 1956, s.21. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf (from the record).
- **Applies when:** Defining who counts as a 'dependant' of a deceased Hindu, for a maintenance claim against the estate under s.22.
- **Conditions:**
- s.21 defines 'dependants' of a deceased Hindu — the classes are the deceased's father, mother, widow, son, unmarried daughter, widowed daughter, and other relatives specified in the section (the full class list was NOT retrieved this lane — see note).
- The definition operates only with s.22 (the operative claim against the estate).
- **Exceptions / bars:**
- s.21 by itself grants nothing — the claim is under s.22.
- A person outside the defined classes is not a dependant for s.22.
- **Forum:** Not applicable — a definition section (the s.22 claim lies in the civil court / Family Court).
- **Limitation:** Not applicable — a definition section.
- **Verification:** partial — Only the section heading and its function were retrieved (legalauthority.in); the full dependant class list was NOT retrieved — the entry is partial and must not be quoted as a complete list.

### hama-22 — Hindu Adoptions and Maintenance Act, 1956, s.22 — maintenance of dependants out of the estate of a deceased Hindu

- **Act / source:** Hindu Adoptions and Maintenance Act, 1956, s.22. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf (from the record).
- **Applies when:** A dependant (as defined in s.21) of a deceased Hindu claims maintenance out of the deceased's estate.
- **Conditions:**
- The claimant is a dependant of a deceased Hindu (s.21).
- The dependant is entitled to maintenance from the estate of the deceased.
- The heirs take the estate subject to the liability to maintain the dependants.
- Quantum is fixed under s.23 (position/status, reasonable wants, claimant's own property/earnings, number of dependants — s.23 text NOT retrieved this lane).
- **Exceptions / bars:**
- Only dependants within s.21 qualify.
- The claim is against the estate, not against the heirs personally beyond the estate (per the section's scheme — not text-verified this lane).
- **Forum:** Civil court — District Court; Family Court where one is established (forum per the existing record; NOT text-verified this lane).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** partial — s.22 substance is secondary-summary level (drishtijudiciary, legalrepublic); the operative text and s.23 were NOT retrieved this lane.

### mwpsc-4 — Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.4 — maintenance of parents and senior citizens

- **Act / source:** Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.4. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2033/1/200756.pdf (from the record).
- **Applies when:** A senior citizen (including a parent) who is unable to maintain himself from his own earnings or out of property owned by him claims maintenance.
- **Conditions:**
- The claimant is a senior citizen (60 years or above, s.2(h)) including a parent, unable to maintain himself from his own earning or property owned by him.
- A parent or grandparent may apply against one or more of his children, not being a minor (s.4(1)(i)).
- A childless senior citizen may apply against such of his relatives referred to in s.2(g) (s.4(1)(ii)).
- The obligation extends to the needs of the senior citizen/parent so that he may lead a normal life (s.4(2)–(3)).
- A relative with sufficient means must maintain the senior citizen if he is in possession of the senior citizen's property or would inherit it; where more than one relative would inherit, maintenance is payable in the proportion in which they would inherit (s.4(4)).
- **Exceptions / bars:**
- Children who are minors are outside s.4(1)(i).
- A relative's obligation is conditional on possession of, or inheritance of, the senior citizen's property.
- The Act has overriding effect (s.3) notwithstanding any inconsistent enactment.
- **Forum:** Maintenance Tribunal constituted under s.7 (presided over by an officer not below the rank of Sub-Divisional Officer).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.4(1)–(4) text quoted verbatim in search results (lawgratis, govt PDF mirror).

### mwpsc-5 — Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.5 — application for maintenance

- **Act / source:** Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.5. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2033/1/200756.pdf (from the record).
- **Applies when:** An application for maintenance under s.4 is made to the Maintenance Tribunal.
- **Conditions:**
- The application may be made (a) by the senior citizen or parent; (b) if he is incapable, by any other person or organisation authorised by him; or (c) the Tribunal may take cognizance suo motu (s.5(1)).
- During pendency, the Tribunal may order interim monthly maintenance (s.5(2)).
- An application for interim maintenance shall be disposed of within ninety days from the date of service of notice, as far as possible (s.5(4)).
- An application may be filed against one or more persons (s.5(5)).
- **Exceptions / bars:**
- 'Organisation' means a voluntary association registered under the Societies Registration Act, 1860 or any other law (Explanation to s.5).
- The Tribunal may refer the matter to a Conciliation Officer before hearing (s.6 procedure — per secondary summary).
- **Forum:** Maintenance Tribunal (s.7).
- **Limitation:** No statutory limitation period; the operative timing is the 90-day interim-disposal objective.
- **Verification:** text-verified (mirror) — s.5(1)–(2), (4)–(5) text quoted verbatim in search results (lawgratis, legalauthority.in).

### mwpsc-9 — Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.9 — order for maintenance

- **Act / source:** Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.9. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2033/1/200756.pdf (from the record).
- **Applies when:** Children or relatives neglect or refuse to maintain a senior citizen who is unable to maintain himself, and the Tribunal is satisfied of the neglect or refusal.
- **Conditions:**
- The senior citizen is unable to maintain himself.
- Children or relatives have neglected or refused to maintain him.
- The Tribunal, on being satisfied of the neglect or refusal, orders a monthly allowance at such monthly rate as it deems fit.
- The maximum maintenance allowance the Tribunal may order is such as may be prescribed by the State Government, which shall not exceed ten thousand rupees per month (s.9(2)).
- **Exceptions / bars:**
- The Rs 10,000/month figure is a statutory CAP on what the State Government may prescribe — States may prescribe a lower maximum; the cap is not the amount every claimant gets.
- Alteration of the allowance on misrepresentation, mistake of fact or change of circumstances is under s.10 (per secondary summary — not text-verified this lane).
- **Forum:** Maintenance Tribunal (s.7).
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.9(1) text quoted verbatim in search results (lawgratis); the s.9(2) cap confirmed by a secondary summary (advocateramchandra).

### mwpsc-12 — Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.12 — option / election: claimant entitled under both this Act and BNSS s.144 (Chapter IX CrPC) must elect one forum, not both

- **Act / source:** Maintenance and Welfare of Parents and Senior Citizens Act, 2007, s.12. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2033/1/200756.pdf (Act-level link from the sibling records).
- **Applies when:** Per the existing graph record's title: s.12 — option regarding maintenance in certain cases (a senior citizen entitled to maintenance under more than one law may choose the forum/law).
- **Conditions:**
- No conditions can be stated — the section text was NOT retrieved in this lane.
- **Exceptions / bars:**
- Do not state the content of the s.12 option until the text is fetched; do not present the record's title as the section's content.
- **Forum:** UNVERIFIED — do not state a forum for s.12 until the text is fetched (the Tribunal is the forum for ss.4–5/9 claims, but s.12's own allocation is unknown).
- **Limitation:** UNVERIFIED — no text retrieved in this lane.
- **Verification:** unverified — No MWPSC s.12 text was retrieved in this lane's searches. The entry restates the record's title only. Fetch the section text before release.

### dmma-1939-s2 — Dissolution of Muslim Marriages Act 1939, s.2 (dissolution of marriage by a woman on the grounds stated therein)

- **Act / source:** Dissolution of Muslim Marriages Act, 1939, s.2. India Code: https://www.indiacode.nic.in/indiacode/handle/123456789/2404?view_type=browse (from the record).
- **Applies when:** A Muslim woman seeks a court decree dissolving her marriage, on one of the statutory grounds.
- **Conditions:**
- s.2 grounds: (i) the whereabouts of the husband have not been known for four years; (ii) the husband has neglected or failed to provide for her maintenance for two years; (iii) the husband has been sentenced to imprisonment for seven years or more; (iv) the husband has failed without reasonable cause to perform his marital obligations for three years; (v) the husband was impotent at the time of the marriage and continues to be so; (vi) the husband has been insane for two years, or is suffering from leprosy or a virulent venereal disease; (vii) she, having been given in marriage by her father or other guardian before she attained fifteen years, repudiated the marriage before attaining eighteen years (and the marriage has not been consummated); (viii) the husband treats her with cruelty — habitual assault or cruelty making her life miserable; associating with women of evil repute or leading an infamous life; attempting to force her to lead an immoral life; disposing of her property or preventing her exercising legal rights over it; obstructing her in the observance of her religious profession or practice; or, if he has more wives than one, not treating her equitably in accordance with the injunctions of the Quran; (ix) any other ground which is recognised as valid for the dissolution of marriages under Muslim law.
- **Exceptions / bars:**
- Wife-only remedy — the husband has no s.2 petition.
- Extra-judicial talaq/khula/mubarat are personal-law modes outside s.2; instant triple talaq is void under the 2019 Act (see mwpma-2019-s3).
- The cruelty sub-grounds are as summarised in secondary sources; the s.2(viii) sub-clauses were not quoted verbatim this lane.
- **Forum:** District Court / Family Court (per secondary source, filex.co.in — the forum allocation was not text-verified this lane).
- **Limitation:** No limitation period as such; each ground carries its own duration (4 years missing, 2 years no maintenance, 3 years non-performance, 2 years insanity).
- **Verification:** text-verified (mirror) — s.2 grounds list reproduced consistently in search results (legalfirms.in, filex.co.in, musabhashmi.com). The s.2(viii) sub-clauses are summary-level.

### mwprda-1986-s3 — Muslim Women (Protection of Rights on Divorce) Act 1986, s.3 (reasonable and fair provision and maintenance; mehr) and s.4 (Magistrate's order)

- **Act / source:** Muslim Women (Protection of Rights on Divorce) Act, 1986, s.3. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1873/1/198625.pdf (from the record).
- **Applies when:** A Muslim woman has been divorced and claims what she is entitled to on divorce.
- **Conditions:**
- On divorce, the former husband must make a reasonable and fair provision and maintenance for her within the iddat period (as upheld in Danial Latifi v. Union of India (2001) — the provision may cover her future, beyond iddat).
- The mahr (dower) due to her must be paid.
- Properties given to her before, at or after the marriage by her relatives, friends, or the husband/relatives must be returned.
- If the provision/maintenance is not made, she may apply to the Magistrate (s.3(2)).
- **Exceptions / bars:**
- The iddat-period framing in s.3(1) does not cap the provision at iddat — Danial Latifi reads 'reasonable and fair provision' as extending to her future needs.
- A divorced Muslim woman may ALSO claim maintenance under BNSS s.144 (Mohd. Abdul Samad v. State of Telangana, 10 July 2024) — the 1986 Act is not her only route.
- **Forum:** Judicial Magistrate First Class (s.3(2) application — forum per the Act's scheme; the s.3(2) forum text was NOT quoted verbatim this lane).
- **Limitation:** The provision is to be made within the iddat period; no limitation period for the application itself was verified this lane.
- **Verification:** text-verified (mirror) — s.3 entitlements reproduced consistently in search results (legalfirms.in, filex.co.in). The s.3(2) forum is scheme-level, not quoted verbatim.

### mwprda-1986-s4 — Muslim Women (Protection of Rights on Divorce) Act 1986, s.4 (order for payment where the woman cannot maintain herself)

- **Act / source:** Muslim Women (Protection of Rights on Divorce) Act, 1986, s.4. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1873/1/198625.pdf (from the record).
- **Applies when:** A divorced Muslim woman is unable to maintain herself after the iddat period and claims maintenance from those liable.
- **Conditions:**
- The divorced woman is unable to maintain herself after the iddat period.
- The Magistrate may order her relatives who would be entitled to inherit her property on her death to pay maintenance (per the section's scheme — the operative text was NOT retrieved this lane).
- If no relative is able to pay, the State Wakf Board may be ordered to pay (per the section's scheme — NOT text-verified this lane).
- **Exceptions / bars:**
- Do not state the s.4 conditions, the order of liability, or any amounts as verified — none of it was retrieved this lane.
- BNSS s.144 maintenance remains available in addition (Mohd. Abdul Samad, 2024).
- **Forum:** Judicial Magistrate First Class (per the Act's scheme; NOT text-verified this lane).
- **Limitation:** UNVERIFIED — no text retrieved in this lane.
- **Verification:** partial — Only the section's function (post-iddat maintenance from relatives, then the Wakf Board) is known from secondary sources; the operative text was NOT retrieved — partial, not verified.

### mwpma-2019-s3 — Muslim Women (Protection of Rights on Marriage) Act 2019, ss.3–4 (talaq-e-biddat void; offence provisions)

- **Act / source:** Muslim Women (Protection of Rights on Marriage) Act, 2019, ss.2(c), 3–7 (deemed in force from 19 Sept 2018). India Code Act PDF: https://indiacode.nic.in/bitstream/123456789/11564/1/a2019-20.pdf (from the record).
- **Applies when:** A Muslim husband pronounces talaq-e-biddat (instant triple talaq) upon his wife, in any form.
- **Conditions:**
- 'Talaq' in the Act means talaq-e-biddat or any other similar form of talaq having the effect of instantaneous and irrevocable divorce (s.2(c)).
- Any pronouncement of talaq by a Muslim husband upon his wife, by words spoken or written, in electronic form or in any other manner whatsoever, is void and illegal (s.3).
- The marriage therefore continues; the pronouncement has no legal effect.
- **Exceptions / bars:**
- s.4: a husband who pronounces such talaq is punishable with imprisonment up to three years and fine (offence; cognizable only on information by the wife or her relative by blood or marriage, s.7(a); compoundable only at her instance with the Magistrate's permission, s.7(b); bail only after the Magistrate hears her).
- s.5: the wife is entitled to a subsistence allowance for herself and her dependent children from the husband, as the Magistrate decides.
- s.6: the wife is entitled to custody of her minor children, as the Magistrate decides.
- Other forms of talaq (ahsan, hasan), khula and mubarat are unaffected by the 2019 Act.
- **Forum:** Judicial Magistrate First Class for the ss.5–6 reliefs and the s.4 offence (per secondary sources).
- **Limitation:** No limitation period for the s.3 declaration (the pronouncement is void); the criminal limitation for the s.4 offence was NOT verified this lane.
- **Verification:** text-verified (mirror) — s.3 text quoted verbatim and ss.4–7 substance reproduced in search results (legalfirms.in, musabhashmi.com). Consistent with Shayara Bano v. Union of India (2017).

### divorce-act-1869-s10 — Divorce Act 1869, s.10 (dissolution of marriage) and ss.18–19 (nullity)

- **Act / source:** Divorce Act, 1869 (Indian Divorce Act), s.10 (as substituted 2001), ss.18–19. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2280/1/A1869-04.pdf (from the record).
- **Applies when:** Either spouse to a Christian marriage seeks dissolution of the marriage by a decree of divorce; ss.18–19 cover nullity.
- **Conditions:**
- s.10(1) (as substituted by the Indian Divorce (Amendment) Act, 2001) grounds, either spouse: (i) adultery; (ii) conversion to another religion; (iii) incurable unsoundness of mind for two years; (iv) specified diseases for two years; (v) not heard of as alive for seven years; (vi) wilful refusal to consummate the marriage; (vii) not obeying a decree for restitution of conjugal rights for two years; (viii) desertion for two years; (ix) cruelty. A wife may also seek divorce on the ground that the husband has been guilty of rape, sodomy or bestiality.
- s.10A (not in this record): divorce by mutual consent — both parties file together after living separately; confirm before citing.
- ss.18–19 (nullity): s.18 is the petition for a declaration that a marriage is null and void; s.19 states the grounds — the ss.18–19 text was NOT retrieved this lane.
- **Exceptions / bars:**
- Before the 2001 amendment, Christian divorce grounds were narrower (desertion was not a ground) — the current list is the post-2001 text.
- There is no mutual-consent ground inside s.10 itself; that is s.10A.
- ss.18–19 content must not be stated as verified.
- **Forum:** District Court.
- **Limitation:** No limitation period as such; desertion and RCR non-obedience each require two years.
- **Verification:** partial — s.10 grounds list reproduced in search results (legalfirms.in, ijirl.com). ss.18–19 text NOT retrieved — hence partial overall.

### divorce-act-1869-s22 — Divorce Act 1869, s.22 (judicial separation)

- **Act / source:** Divorce Act, 1869, s.22. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2280/1/A1869-04.pdf (from the record).
- **Applies when:** Either spouse to a Christian marriage seeks a decree of judicial separation (divorce a mensa et toro).
- **Conditions:**
- Grounds: adultery, cruelty, or desertion for two years or upwards.
- The decree has the effect of a divorce a mensa et toro under the existing law, and such other legal effect as provided in the Act.
- **Exceptions / bars:**
- Unlike HMA s.13(1A), there is NO provision to convert a judicial separation decree into a divorce after any lapse of time under the Divorce Act (Jordan Diengdeh v. S.S. Chopra, (1985) 3 SCC 62).
- Mutual consent and irretrievable breakdown are not grounds under the Divorce Act (Jordan Diengdeh).
- **Forum:** District Court.
- **Limitation:** No statutory limitation period; desertion requires two years or upwards.
- **Verification:** text-verified (mirror) — s.22 text quoted verbatim in search results (ijirl.com reproduction).

### pmda-1936-s32 — Parsi Marriage and Divorce Act 1936, s.32 (dissolution) and s.30 (nullity)

- **Act / source:** Parsi Marriage and Divorce Act, 1936, s.32 (and s.30 nullity). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2476/1/a1936_____3.pdf (from the record).
- **Applies when:** A Parsi spouse sues for divorce in a Parsi Matrimonial Court.
- **Conditions:**
- s.32 grounds (per the secondary table retrieved — the full list was NOT retrieved this lane): (d) adultery; (dd) cruelty; (g) desertion; (j) conversion to another religion. Other s.32 grounds (including non-consummation/impotence, unsoundness of mind, imprisonment, and the wife-only grounds) were NOT retrieved — do not state the full list as verified.
- s.30 (not in this record): nullity where consummation is impossible from natural causes.
- **Exceptions / bars:**
- Do not quote a complete s.32 grounds list until the section text is fetched.
- Parsi divorces are heard by Parsi Matrimonial Courts with community delegates deciding facts — sittings are periodic, so the next sitting must be checked (per secondary source).
- **Forum:** Parsi Matrimonial Court (District Court sitting with delegates).
- **Limitation:** UNVERIFIED — the s.32 timing conditions were not retrieved this lane.
- **Verification:** partial — Only four s.32 grounds were confirmed in the retrieved table (thelawadvice.com); the full section text was NOT retrieved — partial.

### pmda-1936-s34 — Parsi Marriage and Divorce Act 1936, s.34 (judicial separation)

- **Act / source:** Parsi Marriage and Divorce Act, 1936, s.34. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/2476/1/a1936_____3.pdf (Act-level link from the sibling record).
- **Applies when:** Per the existing graph record's title: a Parsi spouse seeks judicial separation under s.34.
- **Conditions:**
- No conditions can be stated — the s.34 text was NOT retrieved in this lane.
- By parallel structure with HMA s.10 / SMA s.23 / Divorce Act s.22, judicial separation leaves the marriage intact while lifting the duty to cohabit — but that parallel is an inference, NOT a verified reading of s.34.
- **Exceptions / bars:**
- Do not state s.34 grounds, effect or rescission until the text is fetched.
- **Forum:** Parsi Matrimonial Court (per the Act's scheme; NOT text-verified this lane).
- **Limitation:** UNVERIFIED — no text retrieved in this lane.
- **Verification:** unverified — No PMDA s.34 text was retrieved in this lane's searches. The entry restates the record's title only. Fetch the section text before release.

### fma-1969-s18 — Foreign Marriage Act 1969, s.18 (matrimonial relief) with ss.17/19 (jurisdiction)

- **Act / source:** Foreign Marriage Act, 1969, s.18 (with ss.17, 19). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1720/5/A1969-33.pdf (from the record).
- **Applies when:** Per the existing graph record's title: matrimonial relief for a marriage solemnised in a foreign country under the Foreign Marriage Act, 1969 (with ss.17/19 on jurisdiction).
- **Conditions:**
- No conditions can be stated — the s.18 text was NOT retrieved in this lane.
- The Act applies where a marriage is solemnised in a foreign country (a country or place outside India, including a ship in its territorial waters) — per a secondary summary of the Act's scope, not of s.18.
- **Exceptions / bars:**
- Do not state s.18 relief, grounds or procedure until the text is fetched.
- A person married under the SMA may also seek relief under SMA s.27 (per a secondary summary).
- **Forum:** UNVERIFIED — the record names ss.17/19 for jurisdiction; neither was text-verified this lane.
- **Limitation:** UNVERIFIED — no text retrieved in this lane.
- **Verification:** unverified — No FMA s.18 text was retrieved in this lane's searches. The entry restates the record's title only. Fetch the section text before release.

### jj-adoption-s61 — Juvenile Justice (Care and Protection of Children) Act 2015, ss.56–61 as amended 2021 (s.61: adoption orders by District Magistrate) with CARA Adoption Regulations 2022

- **Act / source:** Juvenile Justice (Care and Protection of Children) Act, 2015, ss.56–61 (as amended 2021); Adoption Regulations, 2022 (CARA). India Code: https://upload.indiacode.nic.in/showfile?actid=AC_CEN_13_14_000010_201602_1517807328168&filename=a2016-2.pdf&type=actfile (from the record).
- **Applies when:** An adoption under the Juvenile Justice (Care and Protection of Children) Act, 2015 needs an adoption order — for orphan, abandoned or surrendered children, irrespective of the adopter's religion (ss.56–57), through CARA and the Adoption Regulations, 2022.
- **Conditions:**
- The child is an orphan, abandoned or surrendered child under the JJ Act.
- The adoption follows the CARA process under ss.56–57 and the Adoption Regulations.
- An adoption order is required; since the JJ (Amendment) Act, 2021 the order is made by the District Magistrate, not the court (per a secondary source — the s.61 text itself was NOT retrieved this lane).
- **Exceptions / bars:**
- JJ Act adoption is dehors the HAMA adoption framework — it is a separate, secular route.
- The exact s.61 text, and whether any court role survives for any category, was NOT verified this lane — do not state it as settled.
- **Forum:** District Magistrate (adoption order authority post-2021 amendment — secondary-source level).
- **Limitation:** UNVERIFIED — no timing/limitation text for s.61 was retrieved this lane.
- **Verification:** partial — Framework (ss.56–57, CARA, DM as order authority post-2021) is secondary-source level (anilmalhotra.co.in); s.61 exact text NOT retrieved — partial.

### pcma-2006-s3 — Prohibition of Child Marriage Act 2006, s.3 (child marriage voidable at the option of the contracting party who was a child; petition within 2 years of attaining majority)

- **Act / source:** Prohibition of Child Marriage Act, 2006, s.3. India Code: https://upload.indiacode.nic.in/showfile?actid=AC_JH_70_814_00001_00001_1547115629125&filename=a2007-06.pdf&type=actfile (from the record).
- **Applies when:** A contracting party who was a child at the time of a child marriage wants it annulled.
- **Conditions:**
- A child marriage is VOIDABLE at the option of the contracting party who was a child.
- The petition must be filed before the party completes two years after attaining majority.
- If the petition is filed by a guardian/next friend, the child may repudiate on attaining majority.
- **Exceptions / bars:**
- Most child marriages are voidable, NOT void — the marriage subsists until avoided (see s.12 for the void cases).
- Under the HMA, a child marriage is neither void nor voidable for breach of the age condition (s.5(iii)); HMA s.18 instead prescribes punishment — so the PCMA route and the HMA route do not align (per secondary source).
- **Forum:** District Court.
- **Limitation:** Two years after attaining majority (s.3) — this IS the limitation period.
- **Verification:** text-verified (mirror) — s.3 substance (voidable; two years after majority) reproduced in search results (thelegalbridge.in, barandbench.com, lawbeat.in).

### pcma-2006-s12 — Prohibition of Child Marriage Act 2006, s.12 (marriage void where a child is enticed / trafficked / sold / forced) with ss.13 and 16 (injunction; Child Marriage Prohibition Officer)

- **Act / source:** Prohibition of Child Marriage Act, 2006, s.12. India Code: https://upload.indiacode.nic.in/showfile?actid=AC_JH_70_814_00001_00001_1547115629125&filename=a2007-06.pdf&type=actfile (from the record).
- **Applies when:** A child marriage was brought about by enticement, compulsion, deceit, sale or trafficking.
- **Conditions:**
- The marriage is VOID where the child is taken or enticed out of the keeping of the lawful guardian, compelled or induced by deceit to go from any place, or sold or trafficked for the purpose of marriage (s.12).
- **Exceptions / bars:**
- Outside s.12, a child marriage is voidable under s.3, not void.
- POCSO applies regardless of marriage — a subsisting (voidable) marriage is no defence to a sexual offence against a child (Independent Thought v. Union of India, (2017) 10 SCC 800).
- **Forum:** District Court.
- **Limitation:** No limitation period prescribed for the s.12 voidness declaration.
- **Verification:** text-verified (mirror) — s.12 substance reproduced in search results (thelegalbridge.in, barandbench.com).

### rbd-1969-s13 — Registration of Births and Deaths Act 1969, s.13 (delayed registration: late fee within 30 days; Registrar written permission 30 days–1 year; First-Class Magistrate order after 1 year, s.13(3))

- **Act / source:** Registration of Births and Deaths Act, 1969, s.13 (as amended 2023; s.13(3A) per the 2026 amendment — see flag). India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1682/1/A1969-18_english.pdf (from the record).
- **Applies when:** Information about a birth or death is given to the Registrar after the period fixed by State rules has expired — delayed registration.
- **Conditions:**
- After the reporting period but within 30 days of the occurrence: registration on payment of the prescribed late fee (s.13(1)).
- After 30 days but within one year: registration only with the written permission of the District Registrar or other prescribed authority, on payment of the fee and production of a self-attested document in the prescribed form (s.13(2), as substituted by the 2023 Amendment, w.e.f. 1 Oct 2023).
- After one year but within two years: registration only on an order of a District Magistrate, Sub-Divisional Magistrate or Executive Magistrate authorised by the District Magistrate, after verifying correctness and on payment of the fee (s.13(3)).
- After two years: registration only on an order of a Judicial Magistrate of the first class having jurisdiction over the place of birth/death, after verifying correctness and on payment of the fee (s.13(3A)).
- **Exceptions / bars:**
- s.13(4): the section is without prejudice to action for failure to register within time; the birth/death may be registered during the pendency of such action.
- FLAG: the >2-year JMFC tier (s.13(3A)) rests on a search result citing the Registration of Births and Deaths (Amendment) Act, 2026 (Act 12 of 2026, w.e.f. 1 Oct 2026) — NOT checked against India Code this lane. Before Oct 2026 the >1-year tier was a first-class Magistrate's order. Confirm the current tier before relying on it.
- **Forum:** Registrar (≤30 days) / District Registrar (30 days–1 year) / District or Sub-Divisional or Executive Magistrate (1–2 years) / Judicial Magistrate First Class (>2 years).
- **Limitation:** The delay tiers ARE the time limits (30 days / 1 year / 2 years).
- **Verification:** text-verified (mirror) — s.13(1)–(3) text quoted verbatim in search results (writonline.ai, indiankanoon.org); the s.13(3A) >2-year tier is flagged above, not India-Code-checked.

### rbd-1969-s15 — Registration of Births and Deaths Act 1969, s.15 (correction / cancellation of an entry by Registrar inquiry)

- **Act / source:** Registration of Births and Deaths Act, 1969, s.15. India Code Act PDF: https://www.indiacode.nic.in/bitstream/123456789/1682/1/A1969-18_english.pdf (from the record).
- **Applies when:** An entry of a birth or death in the register is erroneous in form or substance, or has been fraudulently or improperly made.
- **Conditions:**
- It must be proved to the satisfaction of the Registrar that the entry is erroneous in form or substance, or fraudulently/improperly made.
- The Registrar may correct the error or cancel the entry by a suitable entry in the margin, without any alteration of the original entry.
- The Registrar signs the marginal entry and adds the date of the correction or cancellation.
- The correction is subject to such rules as the State Government makes about the conditions and circumstances for correction/cancellation.
- **Exceptions / bars:**
- The original entry is never altered — correction is by marginal entry only.
- A website download cannot itself amend the underlying register; the correction is by the Registrar on proof.
- **Forum:** Registrar of Births and Deaths for the area where the birth/death was registered.
- **Limitation:** No statutory limitation period prescribed.
- **Verification:** text-verified (mirror) — s.15 text quoted verbatim in search results (indiankanoon.org).
