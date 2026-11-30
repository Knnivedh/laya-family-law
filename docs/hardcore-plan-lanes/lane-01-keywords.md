# Lane 1 — Core Keywords Catalogue (Laya Hardcore Fine-Tuning Plan)

- **Lane:** 1 (Keywords) — planning only. No training, no pushes, no model claims.
- **Date:** 2026-11-29
- **Source of truth:** `graph/laya-crpc-bns-section-decision-tree-v4.2.json`
  (83 sections, 121 nodes, 157 edges — `counts` field in the JSON), cross-checked
  against `docs/family-law-coverage-roadmap.md`.
- **Method:** every keyword below was checked against the actual section `id`s in
  the v4.2 JSON. A keyword is **PRESENT** only if a section record with that id
  exists; **PARTIAL** if the record exists but is staged (not wired), gap-identified
  (handoff only, no disposition), or unreviewed; **MISSING** if no such record exists.
  No section was invented. Where the graph record itself says its text was not
  retrieved, that is stated, not papered over.
- **Why this exists:** post-training diagnosis — only 58/7,500 training questions
  mention any act name and 0 mention "section". The classifier never saw
  article/section context. This catalogue is the minimum concept inventory the
  model must be trained on, end to end, with meaning + scenarios + conditions.
- **Counts:** 33 keywords total — **27 present** (13 verified, 14 partial:
  staged / gap-identified / unreviewed) and **6 MISSING** from the graph.
- **Scope note:** this file makes no accuracy claim. It does not claim any
  percentage score for any model.

## How to read each entry

- **Keyword** — exact act/section/concept name as in the graph.
- **Meaning** — plain-language meaning (1–3 sentences).
- **Scenarios** — realistic layman situations where it applies.
- **Conditions** — triggering facts / prerequisites.
- **Graph status** — `PRESENT` (section/node id) or `MISSING` (exact gap),
  plus the graph's own `verification_status` where it exists.
- **Layman phrasings** — words a user actually types; taken from the graph's
  `triggers`/`keywords` fields where present, otherwise paraphrased from the
  record's meaning. Training data must cover these, not just the section number.

---

## A. Maintenance (5 keywords)

### 1. BNSS s.144 — Maintenance of wives, children and parents
- **Meaning:** The core maintenance remedy. A Magistrate can order a person with
  sufficient means who neglects or refuses to maintain them to pay a monthly
  allowance to a wife unable to maintain herself (including a divorced woman who
  has not remarried), a child unable to maintain itself, or a father/mother unable
  to maintain themselves. This is the BNSS (2023) successor to old CrPC s.125.
- **Scenarios:**
  1. A wife separated for 2 years whose husband pays nothing at all asks for
     monthly support for herself and her 8-year-old daughter.
  2. A mother with no income asks her earning son for monthly maintenance.
  3. A father claims maintenance on behalf of a dependent minor child.
  4. A divorced woman who has not remarried claims maintenance from her former husband.
- **Conditions:** Respondent has sufficient means; proof of neglect or refusal to
  maintain; claimant is unable to maintain themselves; order is made by a
  Magistrate of the First Class, who fixes a monthly allowance. Bars: a wife
  living in adultery, refusing to live with the husband without sufficient reason,
  or living separately by mutual consent cannot claim. A husband cannot claim
  self-maintenance from his wife under s.144.
- **Graph status:** PRESENT — `bnss-144`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "husband not paying", "no maintenance", "monthly allowance",
  "wife unable to maintain herself", "child maintenance", "neglects to maintain".

### 2. HMA s.24 — Maintenance pendente lite (interim maintenance during the case)
- **Meaning:** Temporary maintenance paid *while* a Hindu Marriage Act case is
  going on. Either spouse who has no independent income sufficient for support and
  for the expenses of the proceeding can ask the court hearing the case to order
  the other spouse to pay monthly support plus litigation expenses until the case ends.
- **Scenarios:**
  1. A wife files for divorce and has no income; she asks for monthly support
     while the divorce case runs.
  2. A husband with no income, defending a judicial-separation petition, asks for
     support and case expenses during the proceedings.
  3. A spouse who left the matrimonial home and filed for restitution asks for
     interim support until that petition is decided.
- **Conditions:** An HMA proceeding must be pending (or being instituted); the
  applicant has no independent income sufficient for support and case expenses;
  the application is made to the court seized of that proceeding. It is interim
  only — it ends when the proceeding ends.
- **Graph status:** PRESENT — `hma-24`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "interim maintenance", "maintenance during proceedings",
  "pendente lite", "maintenance while case is pending", "litigation expenses".

### 3. HMA s.25 — Permanent alimony and maintenance
- **Meaning:** Long-term maintenance settled at or after a divorce, judicial
  separation or nullity decree. The court can order a lump sum (gross sum) or a
  monthly/periodical payment for a term up to the applicant's life, looking at both
  spouses' income and property, conduct, and other circumstances.
- **Scenarios:**
  1. At the time of a divorce decree, a wife with no property asks for a lump-sum
     settlement instead of monthly payments.
  2. After a judicial-separation decree, a husband asks for monthly permanent
     alimony because he cannot support himself.
  3. Years after a divorce decree, a spouse applies to vary the permanent
     alimony because circumstances have changed.
- **Conditions:** An HMA decree is being passed or has already been passed
  (divorce, judicial separation or nullity); application to the court exercising
  jurisdiction under the Act; amount fixed on income/property of both parties,
  conduct, and circumstances. This is NOT the remedy for maintenance while still
  married with no decree — that is BNSS s.144 or HMA s.24.
- **Graph status:** PRESENT — `hma-25`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "permanent alimony", "lump sum settlement", "alimony after
  divorce", "monthly payment for life".

### 4. PWDVA s.20 (Monetary reliefs) + s.22 (Compensation orders)
- **Meaning:** Money relief inside a domestic-violence case. Under s.20 the
  Magistrate can order payment for expenses and losses caused by domestic
  violence — loss of earnings, medical expenses, damage to property, and
  maintenance for the woman and her children. Under s.22 the Magistrate can
  additionally order compensation/damages for injuries, expressly including mental
  torture and emotional distress.
- **Scenarios:**
  1. A woman beaten by her husband claims her hospital bills and the salary she
     lost while recovering.
  2. A woman whose husband broke her belongings and threw her out claims the cost
     of the destroyed property plus monthly maintenance for her children.
  3. A woman who suffered months of mental torture and emotional distress claims
     compensation for that harm in addition to monetary relief.
  4. A woman who fled the shared household claims rent for the alternative
     accommodation she had to take.
- **Conditions:** An application under PWDVA s.12 is before the Magistrate; the
  expenses/losses resulted from the domestic violence; the amount must be
  adequate, fair and reasonable and consistent with the standard of living the
  woman is accustomed to (s.20(2)); s.22 requires injuries caused by the acts of
  domestic violence. Relief may be a lump sum or monthly payments.
- **Graph status:** PRESENT — `pwdva-20` (verified — 2026-11-26 fresh English
  retest) and `pwdva-22` (added in v3 for brutal-bank B-019; statute text verified
  against PWDVA s.22; no live-model test yet).
- **Layman phrasings:** "medical expenses", "loss of earnings", "compensation for
  mental torture", "he broke my things, pay for them", "money for the harm".

### 5. Maintenance enforcement and variation — BNSS s.144(3), s.146, s.147
- **Meaning:** What happens *after* a maintenance order exists. If the payer
  defaults without sufficient cause, the Magistrate can recover arrears by warrant
  (s.144(3)) and can sentence the defaulter to imprisonment for each month's
  unpaid allowance. If circumstances change, the allowance can be altered (s.146),
  including cancellation where a competent Civil Court has decided the matter.
  An order can be enforced by any Magistrate where the defaulter is found (s.147).
- **Scenarios:**
  1. A husband ordered to pay ₹10,000/month has paid nothing for six months; the
     wife asks for the arrears to be recovered.
  2. A husband who lost his job asks for the maintenance amount to be reduced
     because his circumstances changed.
  3. A wife who got a job and now earns well faces the husband's application to
     cancel or reduce the order.
  4. A defaulter has moved to another city; the wife asks for the order to be
     enforced where he now lives.
- **Conditions:** A maintenance/interim-maintenance order under s.144 must already
  exist; for recovery, failure to comply without sufficient cause (s.144(3) has a
  one-year condition per amount due); for variation, proof of a change in the
  circumstances of payer or recipient, or a Civil Court decision (s.146); for
  enforcement elsewhere, the Magistrate must be satisfied of the parties' identity
  and of non-payment (s.147).
- **Graph status:** PRESENT — `bnss-144-3` (verified), `bnss-146` (verified),
  `bnss-147` (present but **unreviewed — needs human legal review**; new in v4.2,
  no v4.1 record exists).
- **Layman phrasings:** "he is not paying the court-ordered maintenance", "arrears",
  "reduce maintenance", "he moved away, how to recover", "maintenance not paid".

---

## B. Custody and guardianship (2 keywords)

### 6. Custody of children in matrimonial / DV proceedings — HMA s.26 + PWDVA s.21
- **Meaning:** Who the children live with, and who pays for their maintenance and
  education, decided inside a matrimonial case (HMA s.26) or inside a
  domestic-violence case (PWDVA s.21, temporary custody). The court can pass
  interim orders during the case and final provisions in the decree, and can later
  revoke, suspend or vary them. Under PWDVA s.21 the Magistrate can also fix
  visitation arrangements for the respondent.
- **Scenarios:**
  1. During a divorce case, a mother asks for custody of her 8-year-old daughter
     plus school-fee maintenance.
  2. A father asks for interim custody while the divorce petition is pending.
  3. In a domestic-violence application, a mother asks for temporary custody of
     her children and supervised visits for the father.
  4. After a divorce decree, a parent asks to change the custody order because
     the child's schooling needs have changed.
- **Conditions:** An HMA proceeding is pending or being filed (s.26) or a PWDVA
  application is being heard (s.21); the child is a minor (below 18); orders are
  made as the court deems just and proper, consistently with the child's wishes
  wherever possible; the welfare of the child is paramount (see keyword 7).
- **Graph status:** PRESENT — `hma-26` (verified — 2026-11-26 fresh English
  retest) and `pwdva-21` (present but **unreviewed — needs human legal review**).
- **Layman phrasings:** "custody of my daughter", "who will keep the children",
  "school fees", "visitation rights", "temporary custody".

### 7. Guardianship of a minor + welfare-of-the-child principle — HMGA s.6, GWA ss.7/9/12/17, HMGA s.13
- **Meaning:** Two linked ideas. First, *who is the guardian*: under the Hindu
  Minority and Guardianship Act s.6, for a boy or unmarried girl the father is the
  natural guardian and after him the mother (for an illegitimate child, the mother
  first); custody of a child under five ordinarily goes to the mother. Where no
  natural or testamentary guardian is acting, the court can appoint or declare a
  guardian under the Guardians and Wards Act s.7. Second, *the deciding rule*:
  in every custody/guardianship decision the welfare of the child is the paramount
  consideration — wider than physical well-being, covering moral and ethical
  welfare; the child's intelligent preference may be considered where the child is
  old enough to form one.
- **Scenarios:**
  1. A mother of a 4-year-old asks for custody, citing the under-five rule.
  2. Both parents are dead; a grandmother applies to the court to be appointed
     guardian of the minor's person and property.
  3. A father claims guardianship as natural guardian, but the court refuses
     because it would not be for the child's welfare.
  4. A 14-year-old tells the court she wants to live with her mother; the court
     weighs her preference under the welfare principle.
- **Conditions:** The subject is a minor (under 18); HMGA applies to Hindus,
  Buddhists, Jains and Sikhs; GWA applies irrespective of religion; no GWA s.7
  order except on application by the person desirous of being guardian, a relative
  or friend, or the Collector; the court must be satisfied the order is for the
  welfare of the minor; under HMGA s.13(2) no one is entitled to guardianship by
  virtue of s.6 if the court finds it would not be for the minor's welfare.
- **Graph status:** PRESENT — `hmga-1956-s6` (verified), `gwa-1890` (verified),
  `gwa-7`, `gwa-9`, `gwa-12`, `gwa-17`, `hmga-1956-s13` (all present but
  **unreviewed — needs human legal review**), `welfare-principle` (verified).
- **Layman phrasings:** "who is the guardian", "custody of child below five",
  "child's welfare", "best interest of the child", "appoint a guardian".

---

## C. Stridhan and joint property (2 keywords)

### 8. Stridhan / joint property in matrimonial proceedings — HMA s.27
- **Meaning:** Property presented at or about the time of the marriage that belongs
  jointly to husband and wife can be dealt with by the court in the decree in an
  HMA proceeding. In practice it is the civil route inside a matrimonial decree
  for property belonging jointly to both spouses; property belonging solely to
  the wife (her Stridhan) is, on the section text, outside s.27 and routes to
  BNS s.316 instead. [D1-2 correction, Lane F4, 2026-11-29: the earlier wording
  called s.27 'the civil route for getting back Stridhan', which over-reads the
  joint-only text; see docs/hardcore/oracle/oracle_table.md §5.]
- **Scenarios:**
  1. A wife asks for the return of ₹5 lakh of gold and ₹2 lakh cash given at
     marriage and now held by her husband's family.
  2. In a divorce decree, a wife asks the court to divide property bought jointly
     during the marriage.
  3. A wife who left the matrimonial home asks for her jewellery and clothes left
     behind in the house.
- **Conditions:** An HMA proceeding is pending (the section operates through
  provisions made in the decree); the property was presented at or about the time
  of the marriage; the property belongs jointly to both husband and wife; the court
  makes such provisions in the decree as it deems just and proper.
- **Graph status:** PRESENT — `hma-27`. Verification: "verified — 2026-11-26
  fresh English retest". Note: the graph's own known limitations record that a
  demand for Stridhan return is inferred from "will not return" in full-case
  facts; where no demand was ever made, HMA s.27 drops.
- **Layman phrasings:** "return my gold", "stridhan", "my jewellery is with
  in-laws", "joint property", "dowry gold back".

### 9. Criminal breach of trust — BNS s.316 (Stridhan withheld)
- **Meaning:** The criminal route for withheld Stridhan. Where property entrusted
  to a person — e.g. a wife's Stridhan entrusted to her husband or in-laws — is
  dishonestly misappropriated, converted to the person's own use, or used in
  violation of a legal direction, it is criminal breach of trust under BNS s.316
  (the BNS equivalent of old IPC s.406).
- **Scenarios:**
  1. In-laws refuse to return the wife's gold and have sold part of it.
  2. A husband uses his wife's fixed deposits, entrusted to him, for his own
     business without her consent.
  3. A wife files a complaint/FIR because her Stridhan was dishonestly kept after
     she left the matrimonial home.
- **Conditions:** Entrustment of property (including Stridhan) to the accused;
  dishonest misappropriation, conversion, or use/disposal in violation of a legal
  contract or direction of law; complaint/FIR by the person entitled to the property.
- **Graph status:** PRESENT — `bns-316`. Verification: "verified — 2026-11-26
  fresh English retest". This is the ONLY BNS section in the graph — see MISSING
  keyword M5 for the rest of the BNS.
- **Layman phrasings:** "they won't return my gold", "in-laws sold my jewellery",
  "file a case for stridhan", "cheating / breach of trust".

---

## D. Domestic violence, residence and safety (4 keywords)

### 10. Right to reside in a shared household — PWDVA s.17
- **Meaning:** Every woman in a domestic relationship has the right to reside in
  the shared household, whether or not she has any right, title or beneficial
  interest in it. She shall not be evicted or excluded from the shared household
  except in accordance with law.
- **Scenarios:**
  1. A husband threatens to throw his wife out of a house that is in his name.
  2. In-laws lock a woman out of the house she has lived in since marriage.
  3. A woman who owns no share in the house asks whether she can still stay there.
- **Conditions:** The claimant is a woman in a domestic relationship (PWDVA
  s.2(f)); the premises are a shared household (PWDVA s.2(s)); the right exists
  whether or not she has any title or beneficial interest in the household.
- **Graph status:** PRESENT — `pwdva-17`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "he is throwing me out of the house", "right to stay in
  husband's house", "eviction threats", "shared household".

### 11. Protection order — PWDVA s.18
- **Meaning:** A court order that stops the respondent from committing domestic
  violence and from aiding or abetting it — including prohibiting him from entering
  places the woman frequents, communicating with her, or committing acts of
  domestic violence. The Magistrate makes it after hearing both sides, once prima
  facie satisfied domestic violence has taken place or is likely to take place.
- **Scenarios:**
  1. A woman facing repeated threats and intimidation asks the court to order her
     husband to stop harassing her. (Graph note: the v2 record follows the reading
     that eviction threats = intimidation → PWDVA s.18 applies; one test-suite
     entry disagrees and is flagged as a likely test error.)
  2. A woman asks for an order stopping her husband from coming to her workplace.
  3. A woman asks for an order stopping her husband from contacting her or her
     relatives.
- **Conditions:** An application under s.12 is before the Magistrate; the
  Magistrate is prima facie satisfied domestic violence has taken place or is
  likely to take place; both sides are given an opportunity of being heard (except
  where an ex parte order is lawfully granted under s.23(2)).
- **Graph status:** PRESENT — `pwdva-18`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "protection from husband", "stop him harassing me",
  "he threatens me", "protection order".

### 12. Residence order — PWDVA s.19
- **Meaning:** The enforceable housing order. While disposing of a s.12
  application, the Magistrate can restrain the respondent from dispossessing the
  woman or disturbing her possession, restrain him from entering the part of the
  shared household she occupies, restrain alienation/disposal of the household,
  direct him to remove himself from it, or direct him to secure alternative
  accommodation of the same level (or pay rent for it).
- **Scenarios:**
  1. A woman asks the court to order her husband to leave the house so she and
     the children can stay.
  2. A woman asks the court to stop her husband from selling the shared house
     while the case is pending.
  3. A woman who cannot stay in the house asks for rent for alternative
     accommodation of the same standard.
- **Conditions:** Domestic violence is established to the Magistrate's
  satisfaction in a s.12 proceeding; the order is one of the enumerated residence
  directions above. Unlike s.17 (the right itself), s.19 is the order that enforces
  it — the model must not conflate the two.
- **Graph status:** PRESENT — `pwdva-19`. Verification: "verified — 2026-11-26
  fresh English retest".
- **Layman phrasings:** "make him leave the house", "stop him selling the house",
  "alternate accommodation", "rent for another house".

### 13. PWDVA procedure — s.12 application, s.23 interim/ex parte orders, s.26 relief in other proceedings, s.27 jurisdiction
- **Meaning:** How a domestic-violence case is actually filed and run. An
  application under s.12 (by the woman, a Protection Officer, or someone on her
  behalf) is the gateway to all PWDVA reliefs (ss.18–22); the first hearing is
  ordinarily fixed within three days. Under s.23 the Magistrate can pass interim
  orders, and ex parte orders where the application prima facie discloses domestic
  violence or a likelihood of it. Under s.26 the same reliefs can be sought inside
  another pending proceeding (e.g. a divorce case). Under s.27 the competent
  Magistrate is the Judicial Magistrate First Class where the woman resides/works,
  the respondent resides/works, or the cause of action arose.
- **Scenarios:**
  1. A woman asks how to file a domestic-violence complaint and how fast the
     first hearing happens.
  2. A woman in immediate danger asks for urgent interim protection before the
     full hearing.
  3. A woman already in a divorce case asks for protection and residence relief
     inside that same case instead of filing separately.
  4. A woman who moved to another city asks which Magistrate she should approach.
- **Conditions:** s.12 — application by the aggrieved person, Protection Officer,
  or another person on her behalf; Magistrate considers any domestic incident
  report received. s.23(2) — prima facie disclosure of domestic violence or its
  likelihood, on the woman's affidavit. s.26 — another legal proceeding affecting
  the parties is pending. s.27 — territorial link through residence, business,
  employment, or cause of action.
- **Graph status:** PRESENT — `pwdva-12`, `pwdva-23`, `pwdva-26`, `pwdva-27`.
  All four are **unreviewed — needs human legal review**. The roadmap also notes
  the open distinction between an original s.12 application, s.26 relief in other
  proceedings, and s.27 jurisdiction — training data must keep them apart.
- **Layman phrasings:** "how to file domestic violence case", "urgent protection",
  "interim order", "which court", "protection officer".

---

## E. Divorce, separation, restitution, nullity (6 keywords)

### 14. Contested divorce — HMA s.13
- **Meaning:** Ending a Hindu marriage by a court decree on a proved ground.
  Either spouse can petition on adultery, cruelty, desertion for a continuous
  period of not less than two years, conversion to another religion, incurable
  unsoundness of mind or mental disorder, venereal disease in a communicable form,
  renunciation of the world, or the respondent not having been heard of as alive
  for seven years. The wife has additional grounds under s.13(2) (including
  bigamy by the husband and rape/sodomy/bestiality by the husband).
- **Scenarios:**
  1. A wife files for divorce after two years of desertion by her husband.
  2. A husband files for divorce on the ground of cruelty.
  3. A wife files for divorce where her husband married again while their
     marriage subsisted.
  4. A spouse files after the other has not been heard of as alive for seven years.
- **Conditions:** A valid HMA marriage; a petition proving at least one s.13(1)
  ground (or s.13(2) ground for the wife alone); the court's divorce gate applies —
  s.13 fires ONLY if divorce was actually asked for, never by default. Desertion
  requires a continuous two-year period immediately preceding the petition.
- **Graph status:** PRESENT — `hma-13`. Verification status in the graph: none
  recorded (no `verification_status` value). Treat as present-but-not-retest-verified.
- **Layman phrasings:** "I want a divorce", "divorce on cruelty grounds",
  "husband deserted me", "grounds for divorce".

### 15. Divorce by mutual consent — HMA s.13B
- **Meaning:** Both spouses together ask the court to dissolve the marriage
  because they have been living separately for a year or more, have not been able
  to live together, and have mutually agreed the marriage should end. On a second
  joint motion made between six and eighteen months after the first petition, if
  the petition is not withdrawn, the court passes the decree.
- **Scenarios:**
  1. A couple living separately for over a year jointly file for mutual-consent divorce.
  2. A couple asks how long a mutual-consent divorce takes (first motion, then
     the 6–18 month second-motion window).
  3. One spouse withdraws consent before the second motion; the other asks what
     happens next (the s.13B route fails; a contested s.13 petition is the
     remaining route).
- **Conditions:** Both parties present the petition jointly; living separately for
  one year or more; unable to live together; mutual agreement to dissolve; second
  motion by both parties not earlier than six months and not later than eighteen
  months after presentation; petition not withdrawn.
- **Graph status:** PRESENT — `hma-13b`. Verification status in the graph: none
  recorded. The graph's guardrail: s.13B is conditional on mutual consent being
  stated; a bare "should I divorce" keeps HMA s.13 and escalates the consent question.
- **Layman phrasings:** "mutual divorce", "both agree to divorce", "mutual consent
  divorce", "how long does mutual divorce take".

### 16. Judicial separation — HMA s.10 (also SMA s.23)
- **Meaning:** A court decree letting spouses live apart *without* ending the
  marriage. Either party can seek it on any ground specified in s.13(1) (and a wife
  also on s.13(2) grounds). Unlike divorce, the marriage subsists — neither party
  can remarry — and the decree can later be a step toward divorce.
- **Scenarios:**
  1. A wife wants to live apart from a cruel husband but does not want a divorce
     for personal or religious reasons.
  2. A couple asks for a separation decree as a trial step before deciding on divorce.
  3. A spouse asks whether judicial separation lets them remarry (it does not).
- **Conditions:** An HMA marriage; petition to the District Court; at least one
  s.13(1) ground (or s.13(2) ground for the wife). Keep s.13A alternative relief
  (separation granted instead of divorce inside a divorce proceeding) separate
  from a standalone s.10 petition.
- **Graph status:** PRESENT — `hma-10` and `sma-23`, both **unreviewed — needs
  human legal review**. The roadmap records that judicial separation was missing
  at baseline and was added as a release-slice requirement.
- **Layman phrasings:** "live separately but not divorce", "judicial separation",
  "separation without divorce".

### 17. Restitution of conjugal rights — HMA s.9 (also SMA s.22)
- **Meaning:** Where one spouse has, without reasonable excuse, withdrawn from
  the society of the other, the aggrieved spouse can ask the court to order the
  other to resume cohabitation. It is not a divorce and not maintenance alone —
  it is a decree to live together again. The burden of proving a reasonable excuse
  for withdrawing lies on the spouse who withdrew.
- **Scenarios:**
  1. A husband whose wife left the matrimonial home without reason asks the court
     to order her return.
  2. A wife whose husband has refused to live with her asks for restitution
     rather than divorce.
  3. A spouse asks whether filing for restitution stops the other from filing
     for divorce (it does not — the remedies are distinct).
- **Conditions:** A valid marriage to which the HMA applies; the respondent has
  withdrawn from the society of the petitioner; the withdrawal is without
  reasonable excuse; the court is satisfied of the truth of the petition and that
  no legal ground bars the grant.
- **Graph status:** PRESENT — `hma-9` (added in v3 for brutal-bank B-018; statute
  text verified against HMA s.9; no live-model test yet) and `sma-22` (operative
  text verified from India Code PDF; human legal review still required).
- **Layman phrasings:** "bring my wife back", "restitution", "husband left me,
  make him come back", "live together again".

### 18. Nullity — void and voidable marriages — HMA ss.11/12 (also SMA ss.24/25)
- **Meaning:** A decree of nullity says the marriage was never valid (void) or
  can be annulled (voidable). A marriage is *void* under s.11 if it contravenes
  s.5(i) (a spouse already living — bigamy), s.5(iv) (prohibited relationship) or
  s.5(v) (sapindas). A marriage is *voidable* under s.12 on grounds including
  non-consummation owing to impotence, contravention of s.5(ii) (mental capacity),
  consent obtained by force or fraud, or the respondent being pregnant by another
  person at the time of marriage.
- **Scenarios:**
  1. A woman discovers her husband was already married when he married her and
     asks for the marriage to be declared void.
  2. A man asks for annulment because the marriage was never consummated owing to
     the respondent's impotence.
  3. A woman asks for annulment because her consent was obtained by fraud about
     the ceremony.
  4. A person asks for annulment of a marriage within the prohibited degrees of
     relationship.
- **Conditions:** s.11 — contravention of s.5(i), (iv) or (v); either party may
  petition. s.12 — one of the s.12(1) voidable grounds, petition by the aggrieved
  party. Void = void from the start; voidable = valid until annulled — the model
  must never swap them.
- **Graph status:** PRESENT — `hma-11`, `hma-12` (both **unreviewed — needs human
  legal review**), `sma-24`, `sma-25` (operative text verified from India Code PDF;
  human legal review still required).
- **Layman phrasings:** "annulment", "marriage is void", "declare marriage invalid",
  "fraud in marriage", "already married".

### 19. Special Marriage Act matrimonial reliefs — SMA ss.22–28 (+ s.27A) and ss.36–38
- **Meaning:** The parallel regime for civil (registered / inter-faith) marriages.
  SMA s.22 restitution of conjugal rights, s.23 judicial separation, s.24 void
  marriages, s.25 voidable marriages, s.27 contested divorce, s.27A alternative
  relief (separation instead of divorce inside a divorce proceeding), s.28 divorce
  by mutual consent. SMA ss.36–38 are the SMA's own maintenance and custody
  provisions: s.36 alimony pendente lite (wife-only, unlike HMA s.24 which covers
  either spouse), s.37 permanent alimony, s.38 custody of children.
- **Scenarios:**
  1. A couple married under the Special Marriage Act asks for divorce by mutual
     consent (SMA s.28, not HMA s.13B).
  2. An SMA wife with no income asks for interim maintenance during the divorce
     case (SMA s.36 — wife-only).
  3. An SMA couple asks for custody of their minor children to be decided in the
     decree (SMA s.38).
  4. A user says "we had a registered marriage" — the model must route to the SMA,
     never to the HMA by default.
- **Conditions:** A marriage solemnised/registered under the SMA; grounds and
  waiting periods mirror the HMA pattern (e.g. s.27 desertion two years, s.28
  one-year separation + 6-month second motion); ss.36–38 require a proceeding
  under SMA Chapter V or VI. An explicit SMA statement must never lead to an HMA
  confirmation prompt.
- **Graph status:** PRESENT but **PARTIAL** — `sma-22`, `sma-23`, `sma-24`,
  `sma-25`, `sma-27`, `sma-27a`, `sma-28` are present (operative text verified
  from India Code PDF; human legal review still required). `sma-36`, `sma-37`,
  `sma-38` are present in the JSON but explicitly **STAGED, not wired to
  kept_ids** — predicates built, not reachable by the router. Training data must
  still teach them, but must not present them as live routes until wired.
- **Layman phrasings:** "registered marriage", "court marriage", "special marriage
  divorce", "inter-caste / inter-faith marriage divorce".

---

## F. Other maintenance routes (2 keywords)

### 20. Hindu Adoptions and Maintenance Act maintenance — HAMA ss.18–22
- **Meaning:** Maintenance inside Hindu law beyond the HMA. s.18: a Hindu wife is
  entitled to be maintained by her husband during her lifetime, and may live
  separately without forfeiting her claim on statutory grounds (desertion,
  cruelty, virulent leprosy, husband having another wife living, husband keeping
  a concubine, husband ceasing to be Hindu, or other justifying cause). s.19: a
  widowed daughter-in-law may claim maintenance from her father-in-law where she
  cannot maintain herself from her own earnings/property, her husband's estate,
  or her parents or children. s.20: a Hindu must maintain legitimate or illegitimate
  children and aged or infirm parents. ss.21–22: dependants of a deceased Hindu
  (as defined in s.21) can claim maintenance out of the deceased's estate.
- **Scenarios:**
  1. A Hindu wife living separately because of her husband's cruelty claims
     maintenance under HAMA s.18.
  2. A young widow with no income asks her father-in-law for maintenance (s.19).
  3. An aged, infirm parent asks their earning child for maintenance (s.20).
  4. A dependant of a deceased Hindu (e.g. a widowed daughter-in-law, a minor
     child) claims maintenance from the deceased's estate (s.22).
- **Conditions:** Hindu law applies; s.18 — claimant is a Hindu wife; s.18(2)
  separate-living grounds must be shown where she lives apart; s.19 — husband
  dead, claimant unable to maintain herself from her own means, her husband's
  estate, or her father/mother/son/daughter; s.20 — child a minor, or parent aged
  or infirm and unable to maintain themselves; s.22 — claimant is a s.21 dependant
  of a deceased Hindu.
- **Graph status:** PRESENT — `hama-18`, `hama-19`, `hama-20`, `hama-21`,
  `hama-22`, all **unreviewed — needs human legal review**. Note: the graph's HAMA
  coverage is maintenance only — HAMA adoption is MISSING (see M2).
- **Layman phrasings:** "widow maintenance from father-in-law", "aged parents
  maintenance", "dependants of deceased", "wife living separately maintenance".

### 21. Senior-citizen / parent maintenance — MWPSC Act ss.4/5/9 + s.12 election
- **Meaning:** The Maintenance and Welfare of Parents and Senior Citizens Act,
  2007 gives a senior citizen (60 years or above) who cannot maintain themselves
  from their own earnings or property a fast maintenance remedy against their
  children (or, for a childless senior citizen, against specified relatives). The
  Tribunal can order a monthly allowance. Under s.12, a claimant entitled to
  maintenance under both this Act and BNSS s.144 must elect one forum — not both.
- **Scenarios:**
  1. A 70-year-old father with no income asks his earning son for monthly maintenance.
  2. A childless 65-year-old woman claims maintenance from a relative who is
     in possession of her property or would inherit it.
  3. An elderly parent asks whether to file under this Act or under BNSS s.144
     (they must choose one — s.12 election).
- **Conditions:** Claimant is a senior citizen (60+, s.2(h)) including a parent,
  unable to maintain themselves from their own earnings or property; application
  against one or more children (not minors) or, for a childless senior citizen,
  against relatives in s.2(g); the obligation covers what the senior citizen
  needs to lead a normal life; s.12 election where both this Act and BNSS s.144
  are available.
- **Graph status:** PRESENT — `mwpsc-4`, `mwpsc-5`, `mwpsc-9`, `mwpsc-12`, all
  **unreviewed — needs human legal review**. For `mwpsc-12` the graph record
  itself states: "No conditions can be stated — the section text was NOT retrieved
  in this lane." Train only the election principle, not invented s.12 detail.
- **Layman phrasings:** "old parents maintenance", "senior citizen maintenance",
  "son not looking after old father", "maintenance tribunal".

---

## G. Other personal laws (2 keywords)

### 22. Muslim personal law — DMMA 1939 s.2, MWPRDA 1986 ss.3–4, MWPMA 2019 ss.3–4 (triple talaq)
- **Meaning:** Three linked Muslim-law routes. Under the Dissolution of Muslim
  Marriages Act 1939 s.2, a Muslim woman can seek a court decree dissolving her
  marriage on grounds including the husband's whereabouts unknown for four years,
  failure to maintain her for two years, imprisonment for seven years or more,
  failure to perform marital obligations for three years, impotence, insanity,
  cruelty, or other specified grounds. Under the Muslim Women (Protection of Rights
  on Divorce) Act 1986 ss.3–4, a divorced Muslim woman is entitled to a reasonable
  and fair provision and maintenance within the iddat period (which, per Danial
  Latifi v. Union of India (2001), may cover her future beyond iddat), payment of
  mahr (dower), and return of properties given to her. Under the 2019 Act ss.3–4,
  any pronouncement of talaq-e-biddat (instant triple talaq), in any form, is void
  and illegal, so the marriage continues.
- **Scenarios:**
  1. A Muslim woman whose husband has not maintained her for two years asks for
     dissolution of the marriage (DMMA s.2).
  2. A divorced Muslim woman asks for her mahr and a fair provision for her
     future (MWPRDA s.3).
  3. A husband pronounced triple talaq by WhatsApp message; the wife asks whether
     the divorce is valid (it is void under the 2019 Act, s.3).
  4. A divorced Muslim woman who cannot maintain herself asks the Magistrate for
     an order (MWPRDA s.4).
- **Conditions:** DMMA s.2 — one of the enumerated grounds, petition by the wife.
  MWPRDA — divorce has taken place; provision/maintenance within iddat; mahr due
  must be paid; properties given before/at/after marriage must be returned.
  MWPMA 2019 — the pronouncement is talaq-e-biddat or a similar instantaneous,
  irrevocable form, by words spoken or written, electronic or otherwise.
- **Graph status:** PRESENT but **PARTIAL — gap-identified, handoff only, no
  disposition**: `dmma-1939-s2`, `mwprda-1986-s3`, `mwprda-1986-s4`,
  `mwpma-2019-s3`. The graph records the routes but the router must hand off to a
  human lawyer rather than dispose. Training data must teach recognition + handoff,
  never a confident disposition from these records.
- **Layman phrasings:** "khula / dissolution", "triple talaq", "talaq on WhatsApp",
  "mehr / mahr", "iddat maintenance".

### 23. Christian, Parsi and foreign-marriage divorce — Divorce Act 1869 s.10, PMDA 1936 s.32, FMA 1969 s.18
- **Meaning:** The non-Hindu, non-Muslim divorce routes. Under the Indian Divorce
  Act 1869 s.10 (as amended 2001), either spouse to a Christian marriage can seek
  dissolution on grounds including adultery, conversion, incurable unsoundness of
  mind for two years, specified diseases, not heard of as alive for seven years,
  wilful refusal to consummate, or disobeying a restitution decree; ss.18–19 cover
  nullity. Under the Parsi Marriage and Divorce Act 1936 s.32, a Parsi spouse can
  sue for dissolution (grounds include adultery, cruelty, desertion, conversion),
  with s.30 nullity and s.34 judicial separation. Under the Foreign Marriage Act
  1969 s.18, matrimonial relief is available for a marriage solemnised in a
  foreign country (ss.17/19 on jurisdiction).
- **Scenarios:**
  1. A Christian couple asks for divorce on the ground of adultery (Divorce Act s.10).
  2. A Parsi spouse asks for judicial separation rather than divorce (PMDA s.34).
  3. A couple married abroad asks where and how to seek matrimonial relief in India
     (FMA s.18).
  4. A Christian spouse asks for nullity of the marriage (Divorce Act ss.18–19).
- **Conditions:** Divorce Act — Christian marriage, one of the s.10(1) grounds.
  PMDA — Parsi marriage, suit in a Parsi Matrimonial Court; the graph record notes
  the full s.32 ground list was NOT retrieved — do not state the full list as
  verified. FMA — marriage solemnised outside India; the graph record states the
  s.18 text was NOT retrieved — train only the scope, not invented s.18 detail.
- **Graph status:** PRESENT but **PARTIAL — gap-identified, handoff only, no
  disposition**: `divorce-act-1869-s10`, `divorce-act-1869-s22`,
  `pmda-1936-s32`, `pmda-1936-s34`, `fma-1969-s18`.
- **Layman phrasings:** "Christian divorce", "Parsi divorce", "married abroad,
  divorce in India", "foreign marriage".

---

## H. Children beyond custody: adoption and child marriage (2 keywords)

### 24. Adoption — Juvenile Justice Act ss.56–61 + CARA Adoption Regulations 2022
- **Meaning:** Adoption of orphan, abandoned or surrendered children, irrespective
  of the adopter's religion, through the JJ Act and the Central Adoption Resource
  Authority (CARA) process. Since the JJ (Amendment) Act 2021, the adoption order
  is made by the District Magistrate, not the court (s.61). This is separate from
  custody/guardianship and from HAMA adoption (see MISSING keyword M2).
- **Scenarios:**
  1. A couple asks how to legally adopt an orphan child through CARA.
  2. A single person asks whether they can adopt an abandoned child.
  3. A couple asks who passes the adoption order — court or District Magistrate
     (District Magistrate since the 2021 amendment).
  4. A family asks about adopting a surrendered child and what the CARA process involves.
- **Conditions:** The child is an orphan, abandoned or surrendered child under
  the JJ Act; the adoption follows the CARA process under ss.56–57 and the
  Adoption Regulations 2022; an adoption order is required (District Magistrate
  since 2021). The graph record notes the s.61 text itself was NOT retrieved this
  lane — train the process and the DM point, not invented section text.
- **Graph status:** PRESENT — `jj-adoption-s61`, **unreviewed — needs human legal
  review**.
- **Layman phrasings:** "how to adopt a child", "CARA adoption", "adopt an orphan",
  "adoption order".

### 25. Child marriage — Prohibition of Child Marriage Act ss.3/12 (+ ss.13/16)
- **Meaning:** A child marriage is *voidable* at the option of the contracting
  party who was a child (s.3) — they can petition for annulment, within two years
  of attaining majority. It is *void* (not merely voidable) where the child was
  taken or enticed out of the lawful guardian's keeping, compelled or induced by
  deceit, or sold or trafficked for the purpose of marriage (s.12). The Act also
  provides for injunctions against a child marriage (s.13) and Child Marriage
  Prohibition Officers (s.16).
- **Scenarios:**
  1. A girl married at 16, now 19, asks whether she can annul the marriage (s.3 —
     petition within two years of attaining majority).
  2. A child was sold for marriage; the family asks whether the marriage is valid
     (void under s.12).
  3. A family asks how to stop a child marriage that is about to be solemnised
     (injunction, s.13; Child Marriage Prohibition Officer, s.16).
  4. A guardian files for annulment on behalf of a child; the child may repudiate
     on attaining majority.
- **Conditions:** s.3 — the petitioner was a child at the time of the marriage;
  petition within two years after attaining majority; voidable, not void, outside
  s.12. s.12 — enticement, compulsion, deceit, sale or trafficking for the purpose
  of marriage; then void. Age, timing and forum checks are all required — the
  roadmap flags child marriage as needing its own safety, age, timing, voidability
  and forum checks.
- **Graph status:** PRESENT — `pcma-2006-s3`, `pcma-2006-s12`, both
  **unreviewed — needs human legal review**.
- **Layman phrasings:** "married as a child, annul it", "child marriage void",
  "stop a child marriage", "married at 16".

---

## I. Forum and proof documents (2 keywords)

### 26. Forum — Family Court vs Magistrate (HMA s.19, SMA s.31, Family Courts Act s.7)
- **Meaning:** *Where* a case is filed. HMA matrimonial matters (maintenance,
  custody, Stridhan) go to the Family Court where one is established, otherwise
  the District Court; BNSS s.144 maintenance and PWDVA reliefs go to the
  Magistrate (Judicial Magistrate First Class). HMA s.19 and SMA s.31 set the
  filing/territorial criteria. Under Family Courts Act s.7(1) Explanation (g),
  guardianship, custody and access cases are expressly in the Family Court.
  The graph picks the court; the user is never asked to pick it.
- **Scenarios:**
  1. A wife in Bengaluru asks where to file an HMA maintenance petition (Family
     Court, Bengaluru).
  2. A woman asks where to file a BNSS s.144 maintenance application (Magistrate's
     Court where she resides).
  3. A parent asks where to file a guardianship/custody case (Family Court).
  4. A woman who moved cities asks which Magistrate has jurisdiction for a PWDVA
     application (PWDVA s.27 — where she resides/works, the respondent resides/
     works, or the cause of action arose).
- **Conditions:** The petition is under the HMA (or another matter within Family
  Courts Act s.7) → Family Court where established, else District Court. BNSS
  s.144 → Magistrate First Class (s.145 jurisdiction). PWDVA → Judicial Magistrate
  First Class (s.27 jurisdiction). Location and proceeding evidence must be
  sufficient before a forum is named.
- **Graph status:** PRESENT as procedure nodes — `proc-court-family-court` and
  `proc-court-magistrate` (both verified — 2026-11-26 fresh English retest).
  **PARTIAL:** there is no dedicated Family Courts Act section record (ss.3/7/8)
  in the graph — see MISSING keyword M3.
- **Layman phrasings:** "which court", "where to file", "family court",
  "magistrate court", "jurisdiction".

### 27. Birth registration and correction — Registration of Births and Deaths Act ss.13/15
- **Meaning:** Proof-of-identity paperwork the chatbot constantly needs. A birth
  must be registered; where registration is delayed, s.13 gives a staged route —
  late fee within 30 days of the occurrence, written permission of the Registrar
  from 30 days to one year, and a First-Class Magistrate's order after one year
  (s.13(3)). Under s.15, an entry can be corrected or cancelled by the Registrar
  after inquiry. Birth certificates are the standard proof of a child's age and
  parentage in custody and maintenance cases.
- **Scenarios:**
  1. A mother needs a birth certificate for her 8-year-old daughter for a custody
     case, but the birth was never registered.
  2. A birth certificate has the wrong date of birth; the parent asks how to
     correct it (s.15).
  3. A birth was registered late and the family asks whose permission is needed
     at each delay stage (s.13).
- **Conditions:** s.13(1) — within 30 days after the reporting period: late fee.
  s.13(2) — 30 days to one year: written permission of the District Registrar +
  fee + self-attested document (as substituted by the 2023 Amendment, w.e.f.
  1 Oct 2023). s.13(3) — after one year: order of a First-Class Magistrate.
  s.15 — correction/cancellation only by Registrar inquiry.
- **Graph status:** PRESENT — `rbd-1969-s13`, `rbd-1969-s15` (both **unreviewed —
  needs human legal review**), plus `births-deaths-act-1969` (Act-level record,
  verified) and `doc-birth-certificate` (procedure/document node).
- **Layman phrasings:** "birth certificate", "birth not registered", "correct date
  of birth", "late birth registration".

---

## J. MISSING from the graph — must be taught, but the graph cannot ground them yet (6 keywords)

These six are core concepts the chatbot must know, but **no section record for
them exists in the v4.2 graph JSON**. Training data for them must be built from
verified statute text first (India Code / Gazette), and the graph must gain
records for them — otherwise the classifier will learn labels the Stage-2 router
cannot dispose. Do not present any of these as graph-grounded until a record exists.

### M1. Succession / inheritance — Hindu Succession Act, 1956 (and personal-law succession)
- **Meaning:** Who inherits a deceased person's property, in what shares, and what
  happens with or without a will — including a widow's, daughter's and mother's
  rights. This is distinct from HAMA s.22 (maintenance of dependants out of an
  estate), which is not succession.
- **Scenarios:**
  1. A widow asks what share of her late husband's property she inherits.
  2. A daughter asks whether she has an equal share in her father's ancestral property.
  3. A family asks what happens where the deceased left a will vs no will.
  4. A Muslim/Christian family asks about succession under their own personal law.
- **Conditions:** Depends on the governing personal law, date of death, whether a
  will exists, the relationship to the deceased, and the property type (ancestral
  vs self-acquired) — all of which must be collected before any answer.
- **Graph status:** MISSING. Zero mentions of "Hindu Succession" in the entire
  v4.2 JSON (checked by full-text search). The roadmap (§2) already lists
  succession as needing a separate pathway from custody and matrimonial property,
  with no route built.
- **Gap:** no section record, no node, no edge. Highest-priority missing keyword:
  succession questions are common and currently have no groundable answer at all.

### M2. Adoption under HAMA — Hindu Adoptions and Maintenance Act ss.6–12
- **Meaning:** Adoption within Hindu law — who may take a child in adoption, who
  may give a child in adoption, who may be adopted, and the legal effects (the
  adopted child becomes the child of the adoptive parents for all purposes).
  This is the Hindu-law adoption route, distinct from the religion-neutral JJ Act /
  CARA route (keyword 24).
- **Scenarios:**
  1. A Hindu couple asks how to adopt a relative's child under Hindu law.
  2. A widow asks whether she can adopt a child.
  3. A family asks what happens to the adopted child's rights in the birth family.
- **Conditions:** Governed by HAMA ss.6–12 (capacity to take/give in adoption,
  persons who may be adopted, ceremonies/registration, effects of adoption).
- **Graph status:** MISSING. The graph contains HAMA records only for ss.18–22
  (maintenance). No HAMA adoption section (ss.6–12) exists in the JSON. A user
  asking about Hindu-law adoption currently gets routed to JJ/CARA adoption or
  escalates — the distinction is lost.
- **Gap:** HAMA ss.6–12 records absent; add with verified statute text.

### M3. Family Courts Act, 1984 ss.3/7/8 (the statute behind the forum)
- **Meaning:** The Act that creates Family Courts (s.3), defines their
  jurisdiction (s.7 — including guardianship, custody and access under s.7(1)
  Explanation (g)), and excludes the ordinary courts' jurisdiction where a Family
  Court exists (s.8). This is the statute that makes keyword 26's forum answers
  legally grounded rather than procedural habit.
- **Scenarios:** Same forum scenarios as keyword 26, but where the user (or a
  lawyer) asks *why* the Family Court is the forum, or whether a District Court
  can still hear the matter where a Family Court exists.
- **Conditions:** A Family Court established for the area (s.3); the matter is
  within s.7 jurisdiction; s.8 ouster where applicable.
- **Graph status:** MISSING as section records. The Act is mentioned 28 times in
  the JSON text and the forum procedure nodes (`proc-court-family-court`) cite
  s.7, but there is no `family-courts-act-*` section record. Present only by
  reference, not as a citable section.
- **Gap:** add s.3/s.7/s.8 records with verified text.

### M4. Transition — BNSS s.531 / BNS s.358; old CrPC s.125 → BNSS s.144
- **Meaning:** The 1 July 2024 changeover. BNSS s.144 replaced CrPC s.125 for
  maintenance; BNSS s.531 and BNS s.358 carry different savings provisions for
  cases pending at commencement. A maintenance application filed before 1 July 2024
  and one filed after it are governed differently, and old orders must be read
  under the savings provisions.
- **Scenarios:**
  1. A user cites "CrPC 125" (the old number) and asks for maintenance — the model
     must map it to BNSS s.144, not treat it as a different remedy.
  2. A maintenance case filed in 2023 is still pending; the user asks which law
     applies now.
  3. A user asks whether an old CrPC s.125 order is still enforceable.
- **Conditions:** Dates matter — alleged conduct date, filing date, and pendency
  at commencement must be kept as separate fields; cases on both sides of
  1 July 2024 must be tested.
- **Graph status:** MISSING as section records. "s.531" appears 4 times in the
  JSON (roadmap/notes text only); "s.358" appears 0 times; there is no
  `bnss-531` or `bns-358` record. The roadmap (§1) already requires transition
  testing; the graph has no record to test against.
- **Gap:** add BNSS s.531 and BNS s.358 records; add a CrPC-s.125 alias mapping to
  BNSS s.144 in training data (the graph's `old_equivalent` field on `bnss-144`
  already records the CrPC s.125 equivalence — use it).

### M5. Cruelty / dowry harassment — BNS s.85 and the Dowry Prohibition Act, 1961
- **Meaning:** The criminal side of matrimonial cruelty and dowry demand. BNS s.85
  (successor to IPC s.498A) covers cruelty by a husband or his relatives; the
  Dowry Prohibition Act prohibits giving/taking/demanding dowry. Users constantly
  ask about these alongside maintenance and divorce, and the model must recognise
  them — and must not answer them from the civil maintenance sections.
- **Scenarios:**
  1. A woman facing cruelty and dowry demands asks what criminal complaint she
     can file.
  2. A user asks whether demanding dowry is itself an offence.
  3. A woman asks how a cruelty complaint interacts with her maintenance case
     (parallel remedies, different forums).
- **Conditions:** Cruelty as defined in BNS s.85; dowry demand/giving/taking as
  defined in the Dowry Prohibition Act; complaint/FIR route, not a Family
  Court petition.
- **Graph status:** MISSING. The graph's own `unverified_excluded` list states:
  "Any BNS section other than BNS s.316 — unverified — do not use as fact." No
  `bns-85` record exists (0 mentions of "BNS s.85" / "s.85"). "Dowry Prohibition
  Act" appears 3 times, only inside a missing-ids flag ("Dowry Prohibition Act
  not in the verified list"). No section record, no disposition.
- **Gap:** add BNS s.85 and Dowry Prohibition Act records from verified statute
  text; until then, train recognition + handoff only.

### M6. Definition of domestic violence — PWDVA s.3 (and s.2 definitions)
- **Meaning:** The Act's own definition: what counts as domestic violence —
  physical, sexual, verbal/emotional and economic abuse, and harassment including
  dowry-related harassment. Without s.3 the model cannot judge whether alleged
  facts amount to domestic violence at all; every PWDVA relief (ss.17–22) depends
  on it.
- **Scenarios:**
  1. A woman asks whether her husband controlling all the money and not letting
     her work counts as domestic violence (economic abuse under s.3).
  2. A woman asks whether constant insults and threats count (verbal/emotional abuse).
  3. A user asks whether a single slap counts, or whether a pattern is needed.
- **Conditions:** The act must fall within s.3 (harm/injury, or conduct of the
  kinds listed); the parties must be in a domestic relationship (s.2(f)); the
  shared household test (s.2(s)) applies to residence relief.
- **Graph status:** MISSING. No `pwdva-3` record exists in the JSON, and "PWDVA
  s.3" appears 0 times. The graph routes PWDVA reliefs via triggers/keywords but
  has no definitional record to ground the threshold question.
- **Gap:** add PWDVA s.3 (and s.2 definitions) records; this is the definitional
  prerequisite for all of keywords 10–13.

---

## Summary table

| # | Keyword | Graph id(s) | Status |
|---|---------|-------------|--------|
| 1 | BNSS s.144 maintenance | `bnss-144` | PRESENT, verified |
| 2 | HMA s.24 pendente lite | `hma-24` | PRESENT, verified |
| 3 | HMA s.25 permanent alimony | `hma-25` | PRESENT, verified |
| 4 | PWDVA s.20 + s.22 monetary/compensation | `pwdva-20`, `pwdva-22` | PRESENT, verified |
| 5 | Enforcement/variation 144(3)/146/147 | `bnss-144-3`, `bnss-146`, `bnss-147` | PRESENT, 147 unreviewed |
| 6 | Custody HMA s.26 + PWDVA s.21 | `hma-26`, `pwdva-21` | PRESENT, 21 unreviewed |
| 7 | Guardianship HMGA s.6 + GWA + welfare | `hmga-1956-s6`, `gwa-1890`, `gwa-7/9/12/17`, `hmga-1956-s13`, `welfare-principle` | PRESENT, most unreviewed |
| 8 | Stridhan HMA s.27 | `hma-27` | PRESENT, verified |
| 9 | BNS s.316 breach of trust | `bns-316` | PRESENT, verified |
| 10 | PWDVA s.17 reside | `pwdva-17` | PRESENT, verified |
| 11 | PWDVA s.18 protection order | `pwdva-18` | PRESENT, verified |
| 12 | PWDVA s.19 residence order | `pwdva-19` | PRESENT, verified |
| 13 | PWDVA procedure 12/23/26/27 | `pwdva-12`, `pwdva-23`, `pwdva-26`, `pwdva-27` | PRESENT, all unreviewed |
| 14 | HMA s.13 contested divorce | `hma-13` | PRESENT, no verification recorded |
| 15 | HMA s.13B mutual consent | `hma-13b` | PRESENT, no verification recorded |
| 16 | HMA s.10 judicial separation | `hma-10`, `sma-23` | PRESENT, unreviewed |
| 17 | HMA s.9 restitution | `hma-9`, `sma-22` | PRESENT, 9 verified (no live test) |
| 18 | Nullity HMA ss.11/12, SMA ss.24/25 | `hma-11`, `hma-12`, `sma-24`, `sma-25` | PRESENT, unreviewed |
| 19 | SMA reliefs ss.22–28 + ss.36–38 | `sma-22`–`sma-28`, `sma-27a`, `sma-36/37/38` | PRESENT, PARTIAL — 36–38 staged, not wired |
| 20 | HAMA ss.18–22 maintenance | `hama-18`–`hama-22` | PRESENT, unreviewed |
| 21 | MWPSC ss.4/5/9 + s.12 | `mwpsc-4`, `mwpsc-5`, `mwpsc-9`, `mwpsc-12` | PRESENT, unreviewed; s.12 text not retrieved |
| 22 | Muslim law DMMA/MWPRDA/MWPMA | `dmma-1939-s2`, `mwprda-1986-s3/s4`, `mwpma-2019-s3` | PRESENT, PARTIAL — gap-identified, handoff only |
| 23 | Divorce Act / PMDA / FMA | `divorce-act-1869-s10/s22`, `pmda-1936-s32/s34`, `fma-1969-s18` | PRESENT, PARTIAL — gap-identified, handoff only |
| 24 | Adoption JJ ss.56–61 + CARA | `jj-adoption-s61` | PRESENT, unreviewed |
| 25 | Child marriage PCMA ss.3/12 | `pcma-2006-s3`, `pcma-2006-s12` | PRESENT, unreviewed |
| 26 | Forum Family Court/Magistrate | `proc-court-family-court`, `proc-court-magistrate` | PRESENT, verified (procedure nodes) |
| 27 | Birth registration RBD ss.13/15 | `rbd-1969-s13`, `rbd-1969-s15`, `births-deaths-act-1969` | PRESENT, unreviewed |
| M1 | Succession (Hindu Succession Act) | — | **MISSING** — 0 mentions in JSON |
| M2 | HAMA adoption ss.6–12 | — | **MISSING** — HAMA only ss.18–22 present |
| M3 | Family Courts Act ss.3/7/8 | — | **MISSING** — cited, no section record |
| M4 | Transition BNSS s.531 / BNS s.358 | — | **MISSING** — no section record |
| M5 | BNS s.85 cruelty + Dowry Prohibition Act | — | **MISSING** — explicitly excluded in graph |
| M6 | PWDVA s.3 definition of domestic violence | — | **MISSING** — no record |

## Most important gaps (for the coordinator / Lane 2 template)

1. **Succession (M1) is the biggest hole.** Zero mentions in the graph. A whole
   core family-law area — who inherits what — has no groundable answer. Add
   Hindu Succession Act records (and personal-law succession) from verified text
   before training succession items, or train them as explicit handoff-only.
2. **PWDVA s.3 definition (M6) is the most load-bearing hole.** Every PWDVA relief
   in keywords 10–13 depends on what counts as domestic violence, and the graph
   has no definitional record. Economic abuse, verbal/emotional abuse and
   dowry harassment recognition all hang on this.
3. **BNS s.85 / Dowry Prohibition Act (M5).** Users will ask; the graph explicitly
   excludes every BNS section except s.316. Train recognition + handoff, never a
   disposition, until records exist.
4. **SMA ss.36–38 are staged, not wired (keyword 19).** Training data must teach
   them but must not present them as live routes — the router cannot emit them
   today. Same caution for the gap-identified Muslim/Christian/Parsi/FMA records
   (keywords 22–23): recognition + handoff, not disposition.
5. **14 of the 27 present keywords are unreviewed or gap-identified.** Only 13
   carry a "verified" retest status. The fine-tune must not treat "present in the
   graph" as "legally verified" — the template (Lane 2) needs a per-keyword
   verification flag carried into training labels.
6. **Confusable pairs the training data must separate with minimal pairs:**
   HMA s.24 vs s.25 vs BNSS s.144 vs PWDVA s.20 (four different maintenance
   routes); PWDVA s.17 (right) vs s.19 (order); HMA s.13 vs s.13B (consent);
   HMA s.10 vs s.13A (separation vs alternative relief); void (s.11) vs voidable
   (s.12); HMA s.27 (civil Stridhan) vs BNS s.316 (criminal Stridhan);
   HMA s.26 vs PWDVA s.21 vs GWA guardianship (three custody routes);
   JJ/CARA adoption vs HAMA adoption (M2, missing).

## Verification log (this lane)

- Read `graph/laya-crpc-bns-section-decision-tree-v4.2.json` in full (83 sections;
  `counts` = 83 sections / 121 nodes / 157 edges). Listed every section id and
  read `meaning` / `conditions` / `prerequisites` / `triggers` / `relief` /
  `verification_status` for each keyword's record(s).
- Read `docs/family-law-coverage-roadmap.md` (v4.1 baseline, 28 Nov 2026).
- `docs/post-training-diagnosis.md` does **not** exist in this working copy
  (checked; file not found) — the diagnosis figures used are those in the task
  brief (58/7,500 mention an act name, 0 mention "section"), not re-derived here.
- Gap checks by full-text search of the JSON: "Hindu Succession" 0; "BNS s.85" /
  "s.85" 0; "PWDVA s.3" 0; "s.358" 0; "Dowry Prohibition Act" 3 (only in a
  missing-ids flag); "s.531" 4 (notes text only); "Family Courts Act" 28 (citations
  only, no section record); HAMA ids present only 18–22.
- No test-bank / sealed files were opened. No accuracy claim is made anywhere in
  this file. No credential or API key is included.
