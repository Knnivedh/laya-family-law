"""Hybrid Statutory Card Retriever & Legal Concept Ontology (StatuteRAG).

Combines IDF-weighted BM25 over curated Indian family-law & allied Statute Cards
with deterministic statutory citation/alias regex boosters (~1 ms on CPU, 0 LLM cost).
Feeds Top-K relevant Statute Cards into Stage-1 extraction and the selective Critic
pass while keeping statutory gate verification deterministic in Python.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any


@dataclass(frozen=True)
class StatuteCard:
    id: str
    act: str
    section: str
    title: str
    domain: str
    summary: str
    elements: tuple[str, ...]
    exclusions: tuple[str, ...] = ()
    legacy_aliases: tuple[str, ...] = ()
    lay_triggers: tuple[str, ...] = ()
    postures: tuple[str, ...] = ("petitioner_seeking", "respondent_defending")


def _card(
    id: str,
    act: str,
    section: str,
    title: str,
    domain: str,
    summary: str,
    elements: tuple[str, ...],
    exclusions: tuple[str, ...] = (),
    legacy_aliases: tuple[str, ...] = (),
    lay_triggers: tuple[str, ...] = (),
    postures: tuple[str, ...] = ("petitioner_seeking", "respondent_defending"),
) -> StatuteCard:
    return StatuteCard(
        id=id,
        act=act,
        section=section,
        title=title,
        domain=domain,
        summary=summary,
        elements=elements,
        exclusions=exclusions,
        legacy_aliases=legacy_aliases,
        lay_triggers=lay_triggers,
        postures=postures,
    )


STATUTE_CARDS: tuple[StatuteCard, ...] = (
    # --- Matrimonial Cruelty, Dowry, Property & Allied Criminal (BNS / DPA) ---
    _card(
        "bns-85",
        "Bharatiya Nyaya Sanhita, 2023",
        "85",
        "Cruelty by husband or his relatives (IPC 498A counterpart)",
        "cruelty_criminal",
        "Criminal offence when a husband or his relative subjects a woman to physical or mental cruelty likely to drive suicide/grave injury, or unlawful dowry/property harassment.",
        ("married_woman_subjected_to_cruelty", "perpetrator_husband_or_inlaws"),
        exclusions=("unmarried_non_matrimonial_stranger_only",),
        legacy_aliases=("ipc 498a", "498a", "498-a", "sec 498a", "section 498a"),
        lay_triggers=(
            "cruelty", "torture", "harassment", "dowry harassment", "mental torture",
            "in-laws torture", "physical torture", "498a", "false 498a", "taunting",
            "matrimonial cruelty", "demanding money from parents", "stridhan",
            "fir", "mahila thana", "dowry", "krouya", "himse",
        ),
    ),
    _card(
        "dpa-3",
        "Dowry Prohibition Act, 1961",
        "3",
        "Penalty for giving or taking dowry",
        "dowry",
        "Punishes giving, taking, or abetting giving/taking of dowry given or agreed in connection with marriage (excluding voluntary un-demanded bridal presents / mahr).",
        ("dowry_given_or_taken_in_connection_with_marriage",),
        legacy_aliases=("dowry prohibition act section 3", "dp act s.3", "s.3 dpa"),
        lay_triggers=("gave dowry", "paid dowry", "dowry taken", "gold given in marriage", "cash given", "wedding expenses demanded", "dowry"),
    ),
    _card(
        "dpa-4",
        "Dowry Prohibition Act, 1961",
        "4",
        "Penalty for demanding dowry",
        "dowry",
        "Punishes any person who directly or indirectly demands dowry from the parents, relatives, or guardians of a bride or bridegroom.",
        ("dowry_demanded_directly_or_indirectly",),
        legacy_aliases=("dowry prohibition act section 4", "dp act s.4", "s.4 dpa"),
        lay_triggers=("demanding dowry", "dowry demand", "asking cash car house plot", "insisting for gold", "more dowry"),
    ),
    _card(
        "bns-80",
        "Bharatiya Nyaya Sanhita, 2023",
        "80",
        "Dowry death (IPC 304B counterpart)",
        "dowry",
        "Death of a woman by burns/bodily injury or unnatural circumstances within 7 years of marriage after cruelty/harassment for dowry soon before death.",
        ("unnatural_death_within_7_years", "dowry_cruelty_soon_before_death"),
        legacy_aliases=("ipc 304b", "304b", "304-b"),
        lay_triggers=("dowry death", "bride death", "suicide within 7 years", "unnatural death wife"),
    ),
    _card(
        "bns-316",
        "Bharatiya Nyaya Sanhita, 2023",
        "316",
        "Criminal breach of trust / Stridhan misappropriation (IPC 406 counterpart)",
        "stridhan",
        "Dishonest misappropriation or refusal to return entrusted stridhan, bridal jewellery, ornaments, cash, gifts, or documents after demand.",
        ("stridhan_or_entrusted_property_held", "demand_made_or_refusal_stated"),
        exclusions=("demand_never_made",),
        legacy_aliases=("ipc 406", "406", "ipc 405", "405", "498a/406"),
        lay_triggers=(
            "stridhan", "streedhan", "jewellery", "jewelry", "gold ornaments", "bridal gifts",
            "silver", "household articles", "documents seized", "keeping my gold", "not returning",
            "entrusted property", "in-laws took jewellery", "locker",
        ),
    ),
    _card(
        "bns-82",
        "Bharatiya Nyaya Sanhita, 2023",
        "82",
        "Marrying again during lifetime of husband or wife / Bigamy (IPC 494/495)",
        "bigamy",
        "Contracting a second marriage while the first valid marriage is still subsisting and undissolved (enhanced penalty if concealed under former IPC 495).",
        ("subsisting_valid_first_marriage", "second_marriage_contracted_or_suspected"),
        legacy_aliases=("ipc 494", "494", "ipc 495", "495"),
        lay_triggers=("second marriage", "married again", "remarried without divorce", "bigamy", "first wife alive", "two wives", "concealed previous marriage"),
    ),
    _card(
        "bns-84",
        "Bharatiya Nyaya Sanhita, 2023",
        "84",
        "Enticing or taking away or detaining with criminal intent a married woman (IPC 498)",
        "matrimonial_offence",
        "Taking/enticing away a married woman from her husband with intent that she may have illicit intercourse.",
        ("married_woman_enticed_or_detained_from_husband",),
        legacy_aliases=("ipc 498", "section 498 ipc"),
        lay_triggers=("ran away with another man", "enticed my wife", "detained married woman", "wife eloped"),
    ),
    _card(
        "bns-318",
        "Bharatiya Nyaya Sanhita, 2023",
        "318",
        "Cheating / Marriage or financial deception (IPC 420/415 counterpart)",
        "fraud_criminal",
        "Dishonestly deceiving another into parting with money/property or concealing material facts (e.g., fake job/salary, previous marriage, visa/matrimonial fraud).",
        ("fraudulent_deception_or_dishonest_inducement",),
        legacy_aliases=("ipc 420", "420", "ipc 415", "415", "ipc 417"),
        lay_triggers=("cheating", "fraud marriage", "concealed earlier marriage", "lied about income", "fake salary", "cheated money", "forged"),
    ),
    _card(
        "bns-351",
        "Bharatiya Nyaya Sanhita, 2023",
        "351",
        "Criminal intimidation / Threats (IPC 506 counterpart)",
        "threats_criminal",
        "Threatening another with injury to person, reputation, or property to cause alarm or compel action.",
        ("threat_of_injury_life_or_reputation",),
        legacy_aliases=("ipc 506", "506", "506(2)"),
        lay_triggers=("threaten", "threatening", "death threat", "kill", "blackmail", "intimidate", "threat to ruin life", "bedarike"),
    ),
    _card(
        "bns-356",
        "Bharatiya Nyaya Sanhita, 2023",
        "356",
        "Defamation / False public character imputations (IPC 499/500 counterpart)",
        "defamation",
        "Making or publishing false imputations harming a spouse's or family's reputation before colleagues, neighbours, or society.",
        ("false_defamatory_imputation_published_or_spread",),
        legacy_aliases=("ipc 499", "ipc 500", "499", "500"),
        lay_triggers=("defaming", "defamation", "spreading rumours", "malign reputation", "false allegations to office colleagues", "social defamation"),
    ),
    _card(
        "bns-115",
        "Bharatiya Nyaya Sanhita, 2023",
        "115",
        "Voluntarily causing hurt / physical assault (IPC 323 counterpart)",
        "violence_criminal",
        "Causing bodily pain, disease, or physical injury by beating, slapping, pushing, or assaulting.",
        ("physical_assault_or_hurt_caused",),
        legacy_aliases=("ipc 323", "323", "323/504/506"),
        lay_triggers=("beat", "beating", "slapped", "assault", "hurt", "bleeding", "hit me", "physical assault", "hodiyuvudu"),
    ),
    _card(
        "bns-308",
        "Bharatiya Nyaya Sanhita, 2023",
        "308",
        "Extortion / Blackmail for money or signatures (IPC 384 counterpart)",
        "extortion",
        "Putting someone in fear of injury to dishonestly induce them to deliver property, money, or signed blank papers/valuable security.",
        ("coerced_transfer_of_money_or_signed_security_by_fear",),
        legacy_aliases=("ipc 383", "ipc 384", "384"),
        lay_triggers=("extortion", "blackmailing for money", "sign blank papers", "forcing to transfer property", "demanding huge sum"),
    ),
    _card(
        "bns-61",
        "Bharatiya Nyaya Sanhita, 2023",
        "61",
        "Criminal conspiracy (IPC 120B counterpart)",
        "conspiracy",
        "Agreement between two or more persons (e.g., spouse and in-laws/paramour) to commit an illegal act.",
        ("multiple_persons_acting_in_concert_for_offence",),
        legacy_aliases=("ipc 120b", "120b"),
        lay_triggers=("conspiracy", "colluded with family", "planned together", "abettors"),
    ),

    # --- Domestic Violence (PWDVA 2005) ---
    _card(
        "pwdva-2",
        "Protection of Women from Domestic Violence Act, 2005",
        "2",
        "Definitions: aggrieved person, domestic relationship, shared household",
        "domestic_violence",
        "Establishes standing under PWDVA s.2(a),(f),(q),(s): aggrieved woman, domestic relationship by consanguinity/marriage/live-in, and shared household.",
        ("female_aggrieved_person", "domestic_relationship"),
        legacy_aliases=("pwdva s.2", "dv act section 2"),
        lay_triggers=("live-in relationship", "shared household definition", "who can file dv", "aggrieved person", "brother sister parents-in-law respondent"),
    ),
    _card(
        "pwdva-12",
        "Protection of Women from Domestic Violence Act, 2005",
        "12",
        "Application to Magistrate under PWDVA",
        "domestic_violence",
        "Gateway petition before Magistrate by an aggrieved woman (or Protection Officer) seeking protection, residence, monetary, custody, or compensation reliefs.",
        ("female_aggrieved_person", "domestic_violence_or_relief_sought"),
        exclusions=("male_petitioner_claiming_dv_relief",),
        legacy_aliases=("section 12 dv act", "12 pwdva", "dv case", "domestic violence case"),
        lay_triggers=("file dv case", "domestic violence complaint", "dv application", "pwdva case", "magistrate dv", "wife filed dv", "quash dv"),
    ),
    _card(
        "pwdva-17",
        "Protection of Women from Domestic Violence Act, 2005",
        "17",
        "Right to reside in a shared household",
        "residence",
        "Protects every woman in a domestic relationship from eviction or lockout from the shared household regardless of title/ownership.",
        ("female_aggrieved_person", "shared_household_or_eviction_risk"),
        legacy_aliases=("section 17 dv act", "pwdva s.17"),
        lay_triggers=("right to live in matrimonial house", "kicked out", "thrown out", "locked out", "evicted from house", "matrimonial home", "not letting her enter"),
    ),
    _card(
        "pwdva-18",
        "Protection of Women from Domestic Violence Act, 2005",
        "18",
        "Protection orders",
        "domestic_violence",
        "Magistrate order prohibiting respondent from committing/abetting domestic violence, contacting, alienating assets/stridhan, or entering workplace/school.",
        ("female_aggrieved_person", "domestic_violence_or_safety_risk"),
        legacy_aliases=("section 18 dv act", "pwdva s.18", "protection order"),
        lay_triggers=("stop husband from beating", "protection order", "restraining order", "safety", "harassing at workplace", "domestic violence abuse"),
    ),
    _card(
        "pwdva-19",
        "Protection of Women from Domestic Violence Act, 2005",
        "19",
        "Residence orders",
        "residence",
        "Magistrate order restraining dispossession from shared household, directing return of possession, alternative accommodation, or rent payment.",
        ("female_aggrieved_person", "residence_or_alternative_accommodation_needed"),
        legacy_aliases=("section 19 dv act", "pwdva s.19", "residence order"),
        lay_triggers=("separate accommodation", "rented house", "stay in in-laws house", "house keys", "alternative accommodation", "matrimonial residence"),
    ),
    _card(
        "pwdva-20",
        "Protection of Women from Domestic Violence Act, 2005",
        "20",
        "Monetary reliefs",
        "maintenance",
        "Magistrate order directing monetary relief for loss of earnings, medical expenses, maintenance of wife/children, and loss due to domestic violence.",
        ("female_aggrieved_person", "dv_or_economic_abuse_with_monetary_need"),
        legacy_aliases=("section 20 dv act", "pwdva s.20", "dv maintenance"),
        lay_triggers=("monetary relief dv", "expenses dv", "wife maintenance domestic violence", "medical expenses", "not giving money", "economic abuse"),
    ),
    _card(
        "pwdva-21",
        "Protection of Women from Domestic Violence Act, 2005",
        "21",
        "Temporary custody orders during DV proceeding",
        "custody",
        "Magistrate order granting temporary custody of children or visitation during disposal of a PWDVA application.",
        ("custody_or_visitation_asked", "pwdva_context_active"),
        legacy_aliases=("section 21 dv act", "pwdva s.21"),
        lay_triggers=("child custody in dv case", "visitation in dv", "temporary custody domestic violence", "took away child"),
    ),
    _card(
        "pwdva-22",
        "Protection of Women from Domestic Violence Act, 2005",
        "22",
        "Compensation orders",
        "dv_compensation",
        "Magistrate order directing compensation and damages for physical injuries, mental torture, and emotional distress caused by domestic violence.",
        ("female_aggrieved_person", "dv_injury_or_mental_torture_compensation"),
        legacy_aliases=("section 22 dv act", "pwdva s.22"),
        lay_triggers=("compensation for torture", "mental agony", "damages for domestic violence", "medical injury compensation", "emotional trauma"),
    ),
    _card(
        "pwdva-23",
        "Protection of Women from Domestic Violence Act, 2005",
        "23",
        "Power to grant interim and ex parte orders",
        "domestic_violence",
        "Empowers Magistrate to pass urgent interim maintenance, residence, or ex-parte protection orders upon affidavit showing prima facie domestic violence.",
        ("pwdva_context_active", "interim_or_urgent_ex_parte_relief_needed"),
        legacy_aliases=("section 23 dv act", "pwdva s.23", "interim dv order"),
        lay_triggers=("interim dv order", "ex parte order", "urgent relief", "interim maintenance in dv", "immediate protection order"),
    ),
    _card(
        "pwdva-25",
        "Protection of Women from Domestic Violence Act, 2005",
        "25",
        "Duration and alteration, modification or revocation of DV orders",
        "domestic_violence",
        "Allows aggrieved person or respondent to seek alteration, modification, or revocation of a PWDVA order on change in circumstances.",
        ("existing_dv_order", "alteration_modification_or_cancellation_asked"),
        legacy_aliases=("section 25 dv act", "pwdva s.25"),
        lay_triggers=("modify dv order", "cancel dv maintenance", "revoke protection order", "reduce dv amount", "change of circumstances"),
    ),
    _card(
        "pwdva-26",
        "Protection of Women from Domestic Violence Act, 2005",
        "26",
        "PWDVA reliefs in other legal proceedings (Family/Civil/Criminal Court)",
        "domestic_violence",
        "Allows PWDVA ss.18–22 reliefs to be sought inside any pending Family Court divorce/RCR/maintenance proceeding.",
        ("pwdva_context_active", "other_proceeding_pending"),
        legacy_aliases=("section 26 dv act",),
        lay_triggers=("dv relief in divorce case", "family court dv relief", "pending suit dv"),
    ),
    _card(
        "pwdva-27",
        "Protection of Women from Domestic Violence Act, 2005",
        "27",
        "Jurisdiction of Magistrate under PWDVA",
        "jurisdiction",
        "Places PWDVA jurisdiction where aggrieved person permanently/temporarily resides or carries on business, where respondent resides, or where cause of action arose.",
        ("pwdva_context_active", "jurisdiction_question_asked"),
        legacy_aliases=("section 27 dv act",),
        lay_triggers=("where to file dv case", "jurisdiction dv", "which city court dv"),
    ),
    _card(
        "pwdva-31",
        "Protection of Women from Domestic Violence Act, 2005",
        "31",
        "Penalty for breach of protection order by respondent",
        "domestic_violence",
        "Makes breach of a PWDVA protection order (or interim protection order) a cognizable, non-bailable offence punishable with imprisonment/fine.",
        ("protection_order_breached_or_disobeyed",),
        legacy_aliases=("section 31 dv act", "pwdva s.31"),
        lay_triggers=("violated protection order", "breach of dv order", "not obeying court order dv", "contempt protection order"),
    ),

    # --- Maintenance (BNSS 144-147 / CrPC 125-128, HMA 24-25, HAMA, MWPSC, Muslim Acts) ---
    _card(
        "bnss-144",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "144",
        "Order for maintenance of wives, children and parents (CrPC 125 counterpart)",
        "maintenance",
        "Summary Magistrate/Family Court remedy for monthly maintenance of a wife unable to maintain herself, minor/disabled children, or dependent parents.",
        ("maintenance_need_for_wife_child_or_parent",),
        exclusions=("husband_self_maintenance_petitioner",),
        legacy_aliases=("crpc 125", "125 crpc", "section 125", "sec 125", "s.125 crpc"),
        lay_triggers=(
            "maintenance", "alimony", "monthly expenses", "financial support", "125",
            "child maintenance", "school fees", "husband not paying money", "wife filed 125",
            "ex parte maintenance", "wife earns", "interim maintenance", "maintenance for child",
            "parents maintenance", "jivanamsha",
        ),
    ),
    _card(
        "bnss-144-3",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "144(3)",
        "Execution / recovery of unpaid maintenance arrears (CrPC 125(3))",
        "maintenance",
        "Warrant/attachment/imprisonment mechanism for recovering unpaid monthly maintenance arrears under an existing order.",
        ("existing_maintenance_order", "arrears_or_non_payment_recovery"),
        legacy_aliases=("crpc 125(3)", "125(3)", "section 125(3)"),
        lay_triggers=("not paying ordered maintenance", "arrears", "execution petition", "recovery warrant", "default in payment", "nbw maintenance"),
    ),
    _card(
        "bnss-146",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "146",
        "Alteration / enhancement / cancellation of maintenance allowance (CrPC 127)",
        "maintenance",
        "Allows enhancement, reduction, or cancellation of a maintenance order upon proof of change in circumstances (remarriage, job loss, salary hike, divorce settlement).",
        ("existing_maintenance_order", "change_in_circumstances_or_modification_asked"),
        legacy_aliases=("crpc 127", "127 crpc", "section 127"),
        lay_triggers=("increase maintenance", "reduce maintenance", "cancel 125 order", "set aside ex parte", "wife got job", "husband salary", "modify order"),
    ),
    _card(
        "bnss-147",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "147",
        "Enforcement of order of maintenance anywhere respondent resides (CrPC 128)",
        "maintenance",
        "Allows copy of maintenance order to be enforced by Magistrate anywhere the respondent resides.",
        ("existing_maintenance_order", "enforcement_across_jurisdiction"),
        legacy_aliases=("crpc 128", "128 crpc"),
        lay_triggers=("enforce maintenance in another city", "transfer execution", "husband shifted city"),
    ),
    _card(
        "hma-24",
        "Hindu Marriage Act, 1955",
        "24",
        "Maintenance pendente lite and expenses of proceedings",
        "maintenance",
        "Interim maintenance and litigation expenses during any pending HMA proceeding (divorce, RCR, judicial separation, nullity) for either spouse lacking sufficient independent income.",
        ("hma_proceeding_active_or_sought", "interim_maintenance_or_litigation_expenses"),
        legacy_aliases=("section 24 hma", "hma s.24", "sec 24 hma", "s.24"),
        lay_triggers=("interim alimony", "litigation expenses", "pendente lite", "maintenance during divorce", "hma 24", "wife asking maintenance in divorce", "case cost"),
    ),
    _card(
        "hma-25",
        "Hindu Marriage Act, 1955",
        "25",
        "Permanent alimony and maintenance",
        "maintenance",
        "Permanent monthly alimony or one-time lump-sum settlement at the time of passing any HMA decree or subsequent thereto.",
        ("hma_decree_or_permanent_alimony_settlement",),
        legacy_aliases=("section 25 hma", "hma s.25", "sec 25 hma", "s.25"),
        lay_triggers=("permanent alimony", "one time settlement", "lump sum alimony", "after divorce maintenance", "hma 25", "wife demanding 50 lakh"),
    ),
    _card(
        "hma-26",
        "Hindu Marriage Act, 1955",
        "26",
        "Custody, maintenance and education of children in HMA proceedings",
        "custody",
        "Interim or permanent orders regarding custody, maintenance, education, and visitation of minor children in HMA proceedings.",
        ("hma_proceeding_active_or_sought", "child_custody_visitation_or_support_in_hma"),
        legacy_aliases=("section 26 hma", "hma s.26", "sec 26 hma", "s.26 hma"),
        lay_triggers=("child custody in divorce", "visitation during divorce", "child expenses in hma", "hma 26", "meet my child"),
    ),
    _card(
        "hma-27",
        "Hindu Marriage Act, 1955",
        "27",
        "Disposal of joint matrimonial property presented at/about marriage",
        "joint_property",
        "Authorises HMA court in a pending/filed HMA proceeding to make provisions in decree regarding property presented at or about time of marriage belonging jointly to spouses.",
        ("hma_proceeding_active_or_sought", "joint_matrimonial_property_disputed"),
        legacy_aliases=("section 27 hma", "hma s.27"),
        lay_triggers=("joint property", "joint flat", "wedding gifts jointly given", "furniture", "shared bank account", "joint home loan property"),
    ),

    # --- Hindu Marriage Act Validity, Divorce, RCR, Jurisdiction, Bars ---
    _card(
        "hma-5",
        "Hindu Marriage Act, 1955",
        "5",
        "Conditions for a Hindu marriage",
        "marriage_validity",
        "Five statutory validity conditions: neither party has a spouse living, sound mind/valid consent, minimum age (21/18), not within prohibited degrees, not sapindas.",
        ("hindu_marriage_validity_question_or_condition_breach",),
        legacy_aliases=("section 5 hma", "hma s.5"),
        lay_triggers=("marriage valid", "conditions of marriage", "sapinda", "prohibited degree", "age of marriage", "mental illness at marriage", "first spouse living"),
    ),
    _card(
        "hma-9",
        "Hindu Marriage Act, 1955",
        "9",
        "Restitution of conjugal rights (RCR)",
        "restitution",
        "Petition by either spouse when the other has withdrawn from the society of the other without reasonable excuse, seeking a decree directing resumption of cohabitation.",
        ("spouse_withdrew_from_cohabitation_or_rcr_asked",),
        legacy_aliases=("section 9 hma", "hma s.9", "rcr", "sec 9"),
        lay_triggers=("restitution of conjugal rights", "bring wife back", "bring husband back", "not coming back", "refusing to live together", "rcr", "rejoin marriage"),
    ),
    _card(
        "hma-10",
        "Hindu Marriage Act, 1955",
        "10",
        "Judicial separation",
        "judicial_separation",
        "Decree suspending the obligation to cohabit while keeping the marriage legally alive on any ground under s.13(1).",
        ("judicial_separation_sought_instead_of_divorce",),
        legacy_aliases=("section 10 hma", "hma s.10"),
        lay_triggers=("judicial separation", "live separately legally without divorce", "temporary separation court order"),
    ),
    _card(
        "hma-11",
        "Hindu Marriage Act, 1955",
        "11",
        "Void marriages (decree of nullity)",
        "nullity",
        "Marriage solemnized after HMA 1955 violating s.5(i) bigamy, s.5(iv) prohibited relationship, or s.5(v) sapinda relationship is null and void ab initio.",
        ("hma_nullity_sought", "s5_void_condition_present"),
        legacy_aliases=("section 11 hma", "hma s.11", "void marriage"),
        lay_triggers=("void marriage", "marriage invalid", "already married before wedding", "bigamous marriage nullity", "sapinda marriage"),
    ),
    _card(
        "hma-12",
        "Hindu Marriage Act, 1955",
        "12",
        "Voidable marriages / Annulment",
        "nullity",
        "Annulment of marriage for impotency/non-consummation, mental disorder under s.5(ii), consent obtained by force/fraud (within 1 yr), or pregnancy by another at marriage.",
        ("hma_annulment_or_voidable_ground",),
        legacy_aliases=("section 12 hma", "hma s.12", "annulment"),
        lay_triggers=("annulment", "null and void", "cancel marriage", "impotent", "impotency", "non-consummation", "no physical relation", "fraud marriage", "concealed disease", "forced marriage", "pregnant before marriage"),
    ),
    _card(
        "hma-13",
        "Hindu Marriage Act, 1955",
        "13",
        "Contested divorce under HMA",
        "divorce",
        "Contested divorce on fault grounds: adultery, cruelty (mental/physical), desertion (2+ years), conversion, unsound mind, venereal disease, renunciation, presumption of death, or non-resumption after JS/RCR.",
        ("divorce_sought_or_pending", "hma_applicable_or_hindu_marriage"),
        legacy_aliases=("section 13 hma", "hma s.13", "13(1)", "13(1)(ia)"),
        lay_triggers=("divorce", "file for divorce", "contested divorce", "cruelty ground", "adultery", "desertion", "extramarital affair", "dissolve marriage"),
    ),
    _card(
        "hma-13a",
        "Hindu Marriage Act, 1955",
        "13A",
        "Alternate relief in divorce proceedings",
        "divorce",
        "Court discretion on a divorce petition (except certain grounds) to grant judicial separation instead of divorce.",
        ("alternate_relief_js_in_divorce_proceeding",),
        legacy_aliases=("section 13a hma", "hma 13a"),
        lay_triggers=("judicial separation instead of divorce", "alternate relief hma"),
    ),
    _card(
        "hma-13b",
        "Hindu Marriage Act, 1955",
        "13B",
        "Divorce by mutual consent",
        "divorce",
        "Joint divorce petition when both spouses have lived separately for 1 year or more, have not been able to live together, and mutually agree to dissolve the marriage.",
        ("mutual_consent_to_dissolve", "hma_applicable_or_hindu_marriage"),
        legacy_aliases=("section 13b hma", "13b", "13(b)", "mutual divorce", "mcd"),
        lay_triggers=("mutual consent divorce", "both agree for divorce", "mutual divorce", "cooling off period", "waive 6 months", "second motion"),
    ),
    _card(
        "hma-14",
        "Hindu Marriage Act, 1955",
        "14",
        "No petition for divorce within one year of marriage",
        "divorce",
        "Bars filing divorce within 1 year of marriage unless leave is granted by court for exceptional hardship or exceptional depravity.",
        ("marriage_under_one_year_divorce_query",),
        legacy_aliases=("section 14 hma", "hma s.14", "1 year bar"),
        lay_triggers=("divorce within 1 year", "married 3 months", "married 6 months divorce", "before one year", "exceptional hardship"),
    ),
    _card(
        "hma-17",
        "Hindu Marriage Act, 1955",
        "17",
        "Punishment of bigamy under HMA",
        "bigamy",
        "Declares any marriage between two Hindus solemnized while spouse is living void, attracting IPC 494/495 (BNS s.82).",
        ("hindu_marriage_and_bigamy_suspected",),
        legacy_aliases=("section 17 hma", "hma s.17"),
        lay_triggers=("second marriage hindu void", "remarried during pending divorce", "hma 17 bigamy"),
    ),
    _card(
        "hma-18",
        "Hindu Marriage Act, 1955",
        "18",
        "Punishment for contravention of HMA s.5 age/prohibited/sapinda conditions",
        "marriage_validity",
        "Prescribes simple imprisonment/fine for procuring marriage contravening s.5(iii) age, s.5(iv) prohibited degrees, or s.5(v) sapinda relationship.",
        ("hindu_marriage_age_or_prohibited_contravention",),
        legacy_aliases=("section 18 hma",),
        lay_triggers=("underage marriage punishment", "prohibited relationship penalty"),
    ),
    _card(
        "hma-19",
        "Hindu Marriage Act, 1955",
        "19",
        "Court to which HMA petition shall be presented (jurisdiction/venue)",
        "jurisdiction",
        "Fixes Family/District Court venue where marriage was solemnized, respondent resides, parties last resided together, or where wife currently resides.",
        ("hma_applicable_or_hindu_marriage", "venue_or_jurisdiction_asked"),
        legacy_aliases=("section 19 hma", "hma s.19"),
        lay_triggers=("where to file divorce", "which city family court", "transfer petition", "last resided together", "wife jurisdiction"),
    ),
    _card(
        "hma-23",
        "Hindu Marriage Act, 1955",
        "23",
        "Decree bars: condonation, taking advantage of own wrong, collusion, delay, reconciliation",
        "divorce",
        "Bars matrimonial relief where petitioner takes advantage of own wrong, condoned cruelty/adultery, colluded, or delayed unnecessarily; mandates reconciliation attempt.",
        ("divorce_or_matrimonial_bar_or_condonation_issue",),
        legacy_aliases=("section 23 hma", "hma s.23"),
        lay_triggers=("own wrong", "condoned adultery", "delay in filing annulment", "ex parte decree set aside", "cooling off", "reconciliation"),
    ),
    _card(
        "hma-28",
        "Hindu Marriage Act, 1955",
        "28",
        "Appeals from decrees and orders under HMA",
        "procedure",
        "Provides High Court appeal within 90 days against HMA decrees (and s.25/26 orders); interim s.24 orders challenged via Article 227/revision.",
        ("hma_order_or_decree_appeal_asked",),
        legacy_aliases=("section 28 hma", "hma s.28"),
        lay_triggers=("appeal against divorce decree", "challenge family court order", "remarry after divorce appeal period", "90 days appeal"),
    ),

    # --- Family Courts Act & CPC (Jurisdiction & Foreign Divorce) ---
    _card(
        "fca-7",
        "Family Courts Act, 1984",
        "7",
        "Jurisdiction of Family Courts",
        "jurisdiction",
        "Vests exclusive Family Court jurisdiction over suits/proceedings for matrimonial relief, nullity, maintenance (s.125 CrPC/BNSS 144), guardianship, custody, and marital property.",
        ("family_court_jurisdiction_maintainability_or_venue_issue",),
        legacy_aliases=("section 7 family courts act", "fca s.7"),
        lay_triggers=("family court jurisdiction", "civil court or family court", "maintainable in family court", "property suit between spouses", "transfer to family court"),
    ),
    _card(
        "fca-9",
        "Family Courts Act, 1984",
        "9",
        "Duty of Family Court to make efforts for settlement / mediation",
        "procedure",
        "Mandates Family Court to assist parties in arriving at settlement/counselling/mediation before trial.",
        ("family_court_mediation_settlement_counseling",),
        legacy_aliases=("section 9 family courts act", "fca s.9"),
        lay_triggers=("mediation", "counselling in family court", "reconciliation", "settlement before trial", "lok adalat"),
    ),
    _card(
        "cpc-9",
        "Code of Civil Procedure, 1908",
        "9",
        "Courts to try all civil suits unless barred",
        "jurisdiction",
        "Recognizes civil courts' jurisdiction over civil rights unless expressly or impliedly barred (e.g. by Family Courts Act s.7).",
        ("civil_suit_maintainability_or_jurisdiction_issue",),
        legacy_aliases=("section 9 cpc", "cpc s.9"),
        lay_triggers=("civil suit", "jurisdiction barred", "civil court vs family court", "declaration suit"),
    ),
    _card(
        "cpc-13",
        "Code of Civil Procedure, 1908",
        "13",
        "When foreign judgment / foreign divorce decree is not conclusive in India",
        "foreign_decree",
        "Governs validity/recognition of foreign divorce or custody decrees (US/UK/UAE/Australia) in India (lack of jurisdiction, ex parte non-merits, violation of natural justice/Indian law).",
        ("foreign_court_divorce_or_custody_decree",),
        legacy_aliases=("section 13 cpc", "cpc s.13"),
        lay_triggers=("foreign divorce", "uk divorce", "us divorce", "abroad divorce valid in india", "nri divorce", "ex parte foreign decree"),
    ),

    # --- Police, Magistrate, High Court & Perjury Procedure (BNSS / CrPC) ---
    _card(
        "bnss-173",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "173",
        "Information in cognizable cases / FIR registration (CrPC 154 counterpart)",
        "police_procedure",
        "Requires police to register FIR (including Zero FIR / e-FIR) on information disclosing a cognizable offence (498A/316/304B), with SP remedy on refusal.",
        ("fir_registration_or_police_complaint_asked",),
        legacy_aliases=("crpc 154", "154 crpc", "zero fir"),
        lay_triggers=("file fir", "lodge fir", "police complaint", "ncw", "caw cell", "zero fir", "counter fir"),
    ),
    _card(
        "bnss-175",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "175",
        "Magistrate order directing police investigation / FIR (CrPC 156(3) counterpart)",
        "police_procedure",
        "Empowers Magistrate to direct police to register an FIR and investigate when police refuse to act on cognizable complaint.",
        ("police_refused_fir_or_magistrate_investigation_asked",),
        legacy_aliases=("crpc 156", "156(3)", "156 crpc", "section 156(3)"),
        lay_triggers=("police not filing fir", "police refusing complaint", "156(3)", "approach magistrate for fir", "further investigation"),
    ),
    _card(
        "bnss-223",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "223",
        "Private complaint to Magistrate & examination on oath (CrPC 200 counterpart)",
        "police_procedure",
        "Private criminal complaint directly before Judicial Magistrate (e.g. for non-cognizable bigamy BNS 82, defamation BNS 356, cheating, intimidation, or when police fail to register FIR).",
        ("private_criminal_complaint_to_magistrate",),
        legacy_aliases=("crpc 200", "200 crpc", "section 200"),
        lay_triggers=("private complaint", "magistrate complaint", "file case for bigamy", "file defamation case", "crpc 200"),
    ),
    _card(
        "bnss-379",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "379",
        "Court complaint for perjury / false affidavit (CrPC 340 counterpart)",
        "perjury",
        "Inquiry and prosecution initiated by court when a spouse files fabricated documents or a deliberately false income/fact affidavit.",
        ("false_affidavit_or_fabricated_evidence_perjury",),
        legacy_aliases=("crpc 340", "340 crpc", "section 340", "perjury"),
        lay_triggers=("false affidavit", "lying on oath", "perjury", "fake income affidavit", "forged evidence in court", "340 crpc"),
    ),
    _card(
        "bnss-438",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "438",
        "Criminal revision powers of Sessions / High Court (CrPC 397 counterpart)",
        "revision_appeal",
        "Revision petition challenging illegality or impropriety of Magistrate maintenance or criminal orders.",
        ("criminal_revision_against_magistrate_order",),
        legacy_aliases=("crpc 397", "397 crpc", "criminal revision"),
        lay_triggers=("revision petition", "challenge maintenance order", "high court revision", "sessions revision", "interim maintenance challenge"),
    ),
    _card(
        "bnss-528",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "528",
        "Inherent powers of High Court to quash FIR / proceedings (CrPC 482 counterpart)",
        "quashing_defense",
        "High Court inherent jurisdiction to quash false/malicious 498A FIRs, DV proceedings, or compoundable matrimonial cases on settlement/compromise.",
        ("quash_fir_chargesheet_or_criminal_dv_proceeding_asked",),
        legacy_aliases=("crpc 482", "482 crpc", "section 482", "quashing"),
        lay_triggers=("quash fir", "quash 498a", "quash dv", "false 498a", "false dv case", "482", "compromise quash", "high court quashing", "stay proceeding"),
    ),
    _card(
        "bnss-531",
        "Bharatiya Nagarik Suraksha Sanhita, 2023",
        "531",
        "Repeal and savings (pre-1 July 2024 CrPC proceedings)",
        "transitional",
        "Saves proceedings, applications, investigations, or trials instituted before 1 July 2024 under CrPC 1973 to continue under CrPC.",
        ("pre_july_2024_pending_proceeding",),
        legacy_aliases=("bnss 531", "savings clause"),
        lay_triggers=("filed in 2018", "filed in 2019", "filed in 2020", "filed in 2021", "filed in 2022", "filed in 2023", "old crpc case"),
    ),
    _card(
        "bns-358",
        "Bharatiya Nyaya Sanhita, 2023",
        "358",
        "Repeal and savings (pre-1 July 2024 IPC offences)",
        "transitional",
        "Saves liabilities and prosecutions for offences committed under the Indian Penal Code prior to 1 July 2024.",
        ("pre_july_2024_offence",),
        legacy_aliases=("bns 358", "ipc savings"),
        lay_triggers=("offence before july 2024", "old ipc 498a fir"),
    ),

    # --- Custody & Children (GWA / HMGA) ---
    _card(
        "gwa-1890",
        "Guardians and Wards Act, 1890",
        "1890",
        "Guardianship and custody of minor",
        "custody",
        "Secular statutory framework for appointment/declaration of guardian, interim custody (s.12), jurisdiction (s.9), and child welfare (s.17) when child custody/visitation is sought or disputed.",
        ("explicit_custody_guardianship_or_visitation_dispute", "minor_child"),
        exclusions=("child_mentioned_only_in_background_no_custody_dispute",),
        legacy_aliases=("gwa", "guardians and wards act"),
        lay_triggers=("child custody", "guardianship", "visitation", "meet my child", "spouse took child", "hand over baby"),
    ),
    _card(
        "gwa-7",
        "Guardians and Wards Act, 1890",
        "7",
        "Power of Court to make order as to guardianship",
        "custody",
        "Court power to appoint or declare a guardian of the person or property of a minor for the welfare of the minor.",
        ("guardianship_declaration_or_appointment_asked", "minor_child"),
        legacy_aliases=("section 7 gwa", "gwa s.7"),
        lay_triggers=("appoint legal guardian", "declare guardian", "guardian of minor property"),
    ),
    _card(
        "gwa-9",
        "Guardians and Wards Act, 1890",
        "9",
        "Court having jurisdiction over guardianship petition",
        "custody",
        "Requires guardianship/custody petition of a minor's person to be filed in District/Family Court where the minor ordinarily resides.",
        ("custody_jurisdiction_question", "minor_child"),
        legacy_aliases=("section 9 gwa", "gwa s.9"),
        lay_triggers=("where to file custody case", "minor ordinarily resides", "custody jurisdiction"),
    ),
    _card(
        "gwa-12",
        "Guardians and Wards Act, 1890",
        "12",
        "Power to make interlocutory order for temporary custody/production",
        "custody",
        "Interim/temporary custody, visitation, or production of minor pending final disposal of guardianship case.",
        ("interim_custody_or_visitation_asked", "minor_child"),
        legacy_aliases=("section 12 gwa", "gwa s.12"),
        lay_triggers=("interim custody", "visitation rights", "weekend access", "temporary custody order"),
    ),
    _card(
        "hmga-1956-s6",
        "Hindu Minority and Guardianship Act, 1956",
        "6",
        "Natural guardians of a Hindu minor (custody under 5 ordinarily with mother)",
        "custody",
        "Names father then mother as natural guardian of a Hindu minor, with custody of a child below 5 years ordinarily with the mother.",
        ("hindu_minor_custody_dispute",),
        legacy_aliases=("hmga 6", "section 6 hmga"),
        lay_triggers=("child below 5 years", "toddler custody", "infant custody", "natural guardian hindu child", "mother custody"),
    ),

    # --- SMA, HAMA, Muslim, Christian, Parsi, Foreign, MWPSC, RBD ---
    _card(
        "sma-22", "Special Marriage Act, 1954", "22", "Restitution of conjugal rights under SMA", "restitution",
        "RCR petition for civil/inter-faith marriages solemnized or registered under Special Marriage Act, 1954.",
        ("sma_applicable", "restitution_asked"), legacy_aliases=("sma s.22",),
        lay_triggers=("special marriage act restitution", "court marriage wife left"),
    ),
    _card(
        "sma-23", "Special Marriage Act, 1954", "23", "Judicial separation under SMA", "judicial_separation",
        "Judicial separation decree for civil marriages under Special Marriage Act, 1954.",
        ("sma_applicable", "judicial_separation_asked"), legacy_aliases=("sma s.23",),
        lay_triggers=("special marriage judicial separation",),
    ),
    _card(
        "sma-24", "Special Marriage Act, 1954", "24", "Void marriages under SMA", "nullity",
        "Nullity of void marriage under Special Marriage Act.",
        ("sma_applicable", "nullity_asked"), legacy_aliases=("sma s.24",),
        lay_triggers=("special marriage void",),
    ),
    _card(
        "sma-25", "Special Marriage Act, 1954", "25", "Voidable marriages / annulment under SMA", "nullity",
        "Annulment under SMA for non-consummation/wilful refusal, coercion/fraud, unsound mind, or pre-marriage pregnancy.",
        ("sma_applicable", "nullity_asked"), legacy_aliases=("sma s.25",),
        lay_triggers=("special marriage annulment", "court marriage annul"),
    ),
    _card(
        "sma-27", "Special Marriage Act, 1954", "27", "Contested divorce under SMA", "divorce",
        "Contested divorce grounds under Special Marriage Act, 1954.",
        ("sma_applicable", "divorce_asked"), legacy_aliases=("sma s.27",),
        lay_triggers=("special marriage act divorce", "court marriage divorce", "inter-religion divorce"),
    ),
    _card(
        "sma-28", "Special Marriage Act, 1954", "28", "Mutual consent divorce under SMA", "divorce",
        "Mutual consent divorce petition under Special Marriage Act after 1 year of separation.",
        ("sma_applicable", "mutual_consent"), legacy_aliases=("sma s.28",),
        lay_triggers=("special marriage mutual divorce", "registered marriage mutual divorce"),
    ),
    _card(
        "sma-36", "Special Marriage Act, 1954", "36", "Alimony pendente lite under SMA", "maintenance",
        "Interim maintenance and proceeding expenses for wife during pending SMA proceeding.",
        ("sma_applicable", "maintenance_or_alimony_asked"), legacy_aliases=("sma s.36",),
        lay_triggers=("special marriage interim alimony",),
    ),
    _card(
        "sma-37", "Special Marriage Act, 1954", "37", "Permanent alimony and maintenance under SMA", "maintenance",
        "Permanent alimony on/after SMA decree.",
        ("sma_applicable", "permanent_alimony_asked"), legacy_aliases=("sma s.37",),
        lay_triggers=("special marriage permanent alimony",),
    ),
    _card(
        "sma-38", "Special Marriage Act, 1954", "38", "Custody of children under SMA", "custody",
        "Custody and maintenance of minor children in SMA proceedings.",
        ("sma_applicable", "custody_asked"), legacy_aliases=("sma s.38",),
        lay_triggers=("special marriage child custody",),
    ),
    _card(
        "hama-18", "Hindu Adoptions and Maintenance Act, 1956", "18", "Maintenance of Hindu wife living separately for justified cause", "maintenance",
        "Right of a Hindu wife to claim maintenance from her husband (including while living separately due to desertion, cruelty, second wife, etc.).",
        ("hindu_wife_maintenance_or_living_separately",), legacy_aliases=("hama s.18", "section 18 hama"),
        lay_triggers=("hindu wife separate maintenance", "hama 18", "civil suit for maintenance wife"),
    ),
    _card(
        "hama-19", "Hindu Adoptions and Maintenance Act, 1956", "19", "Maintenance of widowed daughter-in-law from father-in-law", "maintenance",
        "Entitles widowed Hindu daughter-in-law unable to maintain herself from own earnings/property/husband/parents' estate to maintenance from father-in-law.",
        ("widowed_daughter_in_law", "unable_to_maintain_self"), legacy_aliases=("hama s.19",),
        lay_triggers=("widowed daughter in law maintenance", "husband died father in law maintenance"),
    ),
    _card(
        "hama-20", "Hindu Adoptions and Maintenance Act, 1956", "20", "Maintenance of children and aged/infirm parents (incl. unmarried daughter)", "maintenance",
        "Obligation of a Hindu to maintain minor children, aged/infirm parents, and unmarried major daughters unable to maintain themselves.",
        ("hindu_minor_unmarried_daughter_or_aged_parent_maintenance",), legacy_aliases=("hama s.20",),
        lay_triggers=("unmarried major daughter maintenance", "adult daughter marriage expenses"),
    ),
    _card(
        "mwpsc-4", "Maintenance and Welfare of Parents and Senior Citizens Act, 2007", "4",
        "Maintenance of parents and senior citizens", "maintenance",
        "Tribunal maintenance claim by aged parents or senior citizens unable to maintain themselves from adult children or property-inheriting relatives.",
        ("parent_or_senior_citizen_claimant",), legacy_aliases=("mwpsc", "senior citizens act"),
        lay_triggers=("aged parents maintenance", "senior citizen neglected by son", "parent tribunal"),
    ),
    _card(
        "dmma-1939-s2", "Dissolution of Muslim Marriages Act, 1939", "2", "Grounds for decree for dissolution of marriage by Muslim woman", "divorce",
        "Statutory divorce grounds (khula/faskh judicial decree) for a Muslim woman including cruelty, desertion, non-maintenance (2 yrs), whereabouts unknown (4 yrs).",
        ("muslim_marriage", "wife_divorce_asked"), legacy_aliases=("dissolution of muslim marriages act", "dmma s.2"),
        lay_triggers=("muslim wife divorce", "nikah dissolution", "khula", "talaq"),
    ),
    _card(
        "mwprda-1986-s3", "Muslim Women (Protection of Rights on Divorce) Act, 1986", "3", "Mehr, fair provision and iddat maintenance on divorce", "maintenance",
        "Statute protecting divorced Muslim woman's right to mehr/dower, iddat maintenance, and reasonable and fair provision (read with Mohd Abdul Samad parallel BNSS 144 right).",
        ("muslim_marriage", "post_divorce_maintenance_or_mehr"), legacy_aliases=("mwprda s.3", "mehr", "iddat"),
        lay_triggers=("divorced muslim woman maintenance", "mehr", "dower", "iddat maintenance"),
    ),
    _card(
        "mwpma-2019-s3", "Muslim Women (Protection of Rights on Marriage) Act, 2019", "3", "Voidness & illegality of instant triple talaq (talaq-e-biddat)", "divorce",
        "Declares any pronouncement of instant triple talaq void and illegal (cognizable offence s.4 + subsistence s.5 + custody s.6).",
        ("muslim_marriage", "triple_talaq_alleged"), legacy_aliases=("triple talaq act", "mwpma"),
        lay_triggers=("triple talaq", "talaq talaq talaq", "instant divorce whatsapp talaq"),
    ),
    _card(
        "divorce-act-1869-s10", "Divorce Act, 1869", "10", "Grounds for dissolution of Christian marriage", "divorce",
        "Statutory divorce grounds (incl. s.10A mutual consent) for Christian marriages in India.",
        ("christian_marriage", "divorce_asked"), legacy_aliases=("indian divorce act s.10",),
        lay_triggers=("christian marriage divorce", "church marriage divorce"),
    ),
    _card(
        "pmda-1936-s32", "Parsi Marriage and Divorce Act, 1936", "32", "Grounds for divorce under Parsi Act", "divorce",
        "Statutory divorce grounds (incl. s.32B mutual consent) for Parsi marriages.",
        ("parsi_marriage", "divorce_asked"), legacy_aliases=("parsi divorce act s.32",),
        lay_triggers=("parsi marriage divorce",),
    ),
    _card(
        "fma-1969-s18", "Foreign Marriage Act, 1969", "18", "Matrimonial relief in respect of marriages solemnized abroad", "divorce",
        "Applies SMA chapters IV–VII remedies to marriages solemnized abroad under the Foreign Marriage Act, 1969.",
        ("foreign_marriage_act", "matrimonial_relief_asked"), legacy_aliases=("foreign marriage act s.18",),
        lay_triggers=("married in embassy abroad", "consulate marriage", "foreign marriage act"),
    ),
    _card(
        "births-deaths-act-1969", "Registration of Births and Deaths Act, 1969", "13/15", "Delayed registration or correction of birth record", "birth_certificate",
        "Delayed registration (s.13; Magistrate order >1 yr under s.13(3)) or clerical/name correction (s.15) before Registrar.",
        ("birth_certificate_or_correction_asked",), legacy_aliases=("rbd act", "birth certificate"),
        lay_triggers=("birth certificate", "delayed birth registration", "name correction birth record", "janana pramanapatra"),
    ),
)

CARD_BY_ID: dict[str, StatuteCard] = {c.id: c for c in STATUTE_CARDS}

# Direct statutory-number / legacy-section boost patterns
_BOOST_PATTERNS: tuple[tuple[re.Pattern[str], tuple[str, ...], float], ...] = (
    (re.compile(r"\b498\s*-?\s*a\b|\bcruelty\b|\bin[\s-]*laws\b.*\btortur|\bmahila\s+(?:thana|cell)\b", re.I), ("bns-85", "dpa-4"), 8.0),
    (re.compile(r"\b304\s*-?\s*b\b|\bdowry\s+death\b", re.I), ("bns-80",), 9.0),
    (re.compile(r"\b40[56]\b|\bstridhan|\bstreedhan|\bjewell?ery\b.*\bnot\s+return|\bkeep(?:ing|s)?\s+(?:my|her)\s+(?:gold|ornaments|jewel)|\b(?:get\s+back|return|withheld|seized|forged|took)\b[^.!?\n]{0,45}\b(?:certificat\w*|documents?|papers|gold|ornaments?|jewel\w*|belongings?)\b", re.I), ("bns-316",), 8.0),
    (re.compile(r"\bdowry\b|\bdahej\b|\bvaradakshina\b", re.I), ("dpa-3", "dpa-4", "bns-85"), 7.0),
    (re.compile(r"\b125\b|\bbnss\s*144\b|\bmaintenance\b|\balimony\b|\blivelihood\b|\bjivanamsha\b|\bfinancial\s+support\b", re.I), ("bnss-144", "hma-24", "hma-25"), 6.0),
    (re.compile(r"\b125\s*\(\s*3\s*\)|\barrear|\bexecution\b.*\bmaintenance\b|\bnot\s+paying\s+(?:ordered\s+)?maintenance\b", re.I), ("bnss-144-3",), 8.0),
    (re.compile(r"\b127\b|\bmodify\b.*\bmaintenance\b|\benhanc(?:e|ement)\b.*\bmaintenance\b|\breduc(?:e|tion)\b.*\bmaintenance\b|\bcancel\b.*\b125\b|\bex[\s-]*parte\s+125\b", re.I), ("bnss-146", "bnss-144"), 8.0),
    (re.compile(r"\b482\b|\bquash|\bfalse\s+(?:498\s*-?\s*a|fir|dv|case)\b|\bdischarge\b.*\b498\b", re.I), ("bnss-528",), 9.0),
    (re.compile(r"\b156\s*\(\s*3\s*\)|\bpolice\s+(?:refus|not\s+(?:taking|register|fil))\w*\s+(?:fir|complaint)\b", re.I), ("bnss-175", "bnss-173"), 9.0),
    (re.compile(r"\b154\b|\bfir\b|\bpolice\s+complaint\b|\bzero\s+fir\b", re.I), ("bnss-173",), 5.0),
    (re.compile(r"\b200\s+cr[.\s]*p[.\s]*c\b|\bprivate\s+complaint\b", re.I), ("bnss-223",), 8.0),
    (re.compile(r"\b340\b|\bperjury\b|\bfalse\s+affidavit\b|\blying\s+(?:under|on)\s+oath\b", re.I), ("bnss-379",), 9.0),
    (re.compile(r"\b397\b|\bcriminal\s+revision\b|\brevision\s+petition\b", re.I), ("bnss-438",), 8.0),
    (re.compile(r"\b49[45]\b|\bbigamy\b|\bsecond\s+marriage\b|\bmarried\s+again\b|\bfirst\s+(?:wife|husband)\s+(?:alive|living)\b", re.I), ("bns-82", "hma-17", "hma-5"), 9.0),
    (re.compile(r"\b498\s+(?:ipc|i\.p\.c)\b|\bepic|\bentic(?:e|ed|ing)\b.*\bwife\b|\bwife\s+eloped\b", re.I), ("bns-84",), 7.5),
    (re.compile(r"\b420\b|\b41[57]\b|\bcheat(?:ed|ing)\b|\bfraud(?:ulent)?\b.*\bmarriage\b|\bconceal(?:ed)?\b.*\b(?:salary|disease|marriage)\b", re.I), ("bns-318", "hma-12"), 7.0),
    (re.compile(r"\b506\b|\bintimidat|\bdeath\s+threat|\bthreaten(?:s|ed|ing)?\s+to\s+kill\b", re.I), ("bns-351",), 8.0),
    (re.compile(r"\b499\b|\b500\b|\bdefam|\bfalse\s+imputations?\b|\bmalign(?:ing)?\b", re.I), ("bns-356",), 8.0),
    (re.compile(r"\b323\b|\bphysical\s+assault\b|\bslap(?:ped|s)?\b|\bbeating\b", re.I), ("bns-115",), 6.0),
    (re.compile(r"\b38[34]\b|\bextort|\bblackmail|\bblank\s+paper", re.I), ("bns-308",), 8.0),
    (re.compile(r"\b120\s*-?\s*b\b|\bconspir", re.I), ("bns-61",), 6.5),
    (re.compile(r"\bs\.?\s*9\b|\bsec(?:tion)?\.?\s*9\b.*\bhma\b|\brcr\b|\brestitution\s+of\s+conjugal\b|\bcome\s+back\b|\brejoin\b|\bbrought\s+back\b|\blive\s+with\s+(?:me|him|her)\b", re.I), ("hma-9",), 7.0),
    (re.compile(r"\b13\s*-?\s*b\b|\bmutual\s+(?:consent\s+)?divorce\b|\bcooling[\s-]*off\b|\b6\s*months?\s*waiv", re.I), ("hma-13b", "hma-13", "hma-23"), 8.0),
    (re.compile(r"\bdivorce\b|\bdissolv(?:e|ution)\b|\bhma\s*13\b|\b13\s*\(\s*1\s*\)", re.I), ("hma-13",), 6.0),
    (re.compile(r"\b13\s*-?\s*a\b|\balternate\s+relief\b", re.I), ("hma-13a",), 8.0),
    (re.compile(r"\bs\.?\s*14\b|\bwithin\s+(?:1|one)\s+year\b|\bbefore\s+(?:1|one)\s+year\b|\bmarried\s+\d+\s+months?\b.*\bdivorce\b|\bexceptional\s+hardship\b", re.I), ("hma-14",), 8.0),
    (re.compile(r"\bs\.?\s*12\b.*\bhma\b|\bannul|\bimpoten|\bnon[\s-]*consumm|\bno\s+physical\s+(?:relation|consumm)|unconsummated|\bvoidable\b", re.I), ("hma-12", "hma-5"), 9.0),
    (re.compile(r"\bs\.?\s*11\b.*\bhma\b|\bvoid\s+marriage\b|\bsapinda\b|\bprohibited\s+(?:degree|relationship)\b", re.I), ("hma-11", "hma-5"), 8.5),
    (re.compile(r"\bs\.?\s*24\b|\bhma\s*24\b|\bpendente\s+lite\b|\blitigation\s+expenses?\b|\binterim\s+(?:alimony|maintenance)\b", re.I), ("hma-24",), 8.5),
    (re.compile(r"\bs\.?\s*25\b|\bhma\s*25\b|\bpermanent\s+alimony\b|\bone[\s-]*time\s+(?:settlement|alimony)\b|\blump[\s-]*sum\b", re.I), ("hma-25",), 8.5),
    (re.compile(r"\bs\.?\s*26\b|\bhma\s*26\b|\bvisitation\b|\bcustody\b.*\bdivorce\b", re.I), ("hma-26", "gwa-12"), 7.0),
    (re.compile(r"\bs\.?\s*19\b.*\bhma\b|\bwhere\s+(?:to|can\s+i)\s+file\s+divorce\b|\btransfer\s+(?:petition|case)\b|\blast\s+resided\s+together\b", re.I), ("hma-19", "fca-7"), 7.5),
    (re.compile(r"\bs\.?\s*28\b.*\bhma\b|\bappeal\b.*\b(?:divorce|decree|family\s+court)\b|\b90\s+days\b", re.I), ("hma-28",), 8.0),
    (re.compile(r"\bfamily\s+court\b|\bfca\b|\bmaintainab", re.I), ("fca-7", "fca-9"), 5.5),
    (re.compile(r"\bforeign\s+(?:divorce|court|decree)\b|\b(?:uk|us|usa|canada|australia|uae|dubai|singapore)\s+(?:divorce|decree)\b|\bcpc\s*13\b", re.I), ("cpc-13",), 9.0),
    (re.compile(r"\bdv\s+(?:act|case|complaint|order)\b|\bdomestic\s+violence\b|\bpwdva\b", re.I), ("pwdva-12", "pwdva-18", "pwdva-17", "pwdva-19", "pwdva-20", "pwdva-23"), 6.0),
    (re.compile(r"\bpwdva\s*22\b|\bdv\b.*\bcompensation\b|\bmental\s+(?:torture|agony|harassment)\b.*\bcompensation\b", re.I), ("pwdva-22",), 8.0),
    (re.compile(r"\bpwdva\s*25\b|\bmodify\b.*\bdv\b|\brevoc\w*\b.*\b(?:dv|protection)\s+order\b", re.I), ("pwdva-25",), 8.0),
    (re.compile(r"\bpwdva\s*31\b|\bbreach\b.*\bprotection\s+order\b|\bviolat\w*\b.*\bdv\s+order\b", re.I), ("pwdva-31",), 8.5),
    (re.compile(r"\b(?:201\d|202[0-3])\b|\bbefore\s+(?:july|1\s+july)\s+2024\b", re.I), ("bnss-531", "bns-358"), 4.5),
)

_TOKEN_RE = re.compile(r"[a-z0-9_]+|[\u0c80-\u0cff]+")
_BM25_STOPWORDS = frozenset({
    "i", "me", "my", "we", "our", "you", "your", "he", "his", "she", "her", "they", "their",
    "a", "an", "the", "and", "or", "but", "if", "of", "in", "on", "at", "to", "for", "from",
    "with", "by", "as", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "can", "could", "will", "would", "shall", "should", "may", "might",
    "want", "wants", "need", "needs", "seeking", "seek", "asked", "ask", "asking",
    "year", "years", "month", "months", "day", "days", "one", "two", "three", "old",
    "wife", "husband", "spouse", "child", "children", "son", "daughter", "family",
    "marriage", "married", "court", "case", "cases", "law", "legal", "section", "act",
    "person", "party", "petition", "order", "matter", "after", "before", "during", "against",
})


def _tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.casefold()) if t not in _BM25_STOPWORDS and len(t) > 1]


def _card_tokens(card: StatuteCard) -> list[str]:
    parts = [
        card.id,
        card.act,
        card.section,
        card.title,
        card.summary,
        " ".join(card.elements),
        " ".join(card.legacy_aliases),
        " ".join(card.lay_triggers),
    ]
    return _tokenize(" ".join(parts))


# Build lightweight BM25 statistics once at module load
_DOC_TOKENS: dict[str, list[str]] = {c.id: _card_tokens(c) for c in STATUTE_CARDS}
_AVG_LEN = sum(len(t) for t in _DOC_TOKENS.values()) / max(1, len(_DOC_TOKENS))
_DF: dict[str, int] = {}
for _toks in _DOC_TOKENS.values():
    for _tok in set(_toks):
        _DF[_tok] = _DF.get(_tok, 0) + 1
_N_DOCS = len(STATUTE_CARDS)


def _bm25_score(query_tokens: list[str], doc_id: str) -> float:
    dtoks = _DOC_TOKENS[doc_id]
    if not dtoks or not query_tokens:
        return 0.0
    tf_map: dict[str, int] = {}
    for t in dtoks:
        tf_map[t] = tf_map.get(t, 0) + 1
    k1 = 1.4
    b = 0.75
    dl = len(dtoks)
    score = 0.0
    for q in set(query_tokens):
        tf = tf_map.get(q, 0)
        if not tf:
            continue
        df = _DF.get(q, 0)
        idf = math.log((_N_DOCS - df + 0.5) / (df + 0.5) + 1.0)
        denom = tf + k1 * (1.0 - b + b * dl / _AVG_LEN)
        score += idf * (tf * (k1 + 1.0)) / denom
    return score


def retrieve_candidate_cards(text: str, top_k: int = 16) -> list[tuple[StatuteCard, float]]:
    """Return Top-K StatuteCards ranked by BM25 + direct citation/lay-trigger boost."""
    q_tokens = _tokenize(text)
    scores: dict[str, float] = {c.id: _bm25_score(q_tokens, c.id) for c in STATUTE_CARDS}
    low = text.casefold()
    for c in STATUTE_CARDS:
        for trig in c.legacy_aliases + c.lay_triggers:
            if trig in low:
                scores[c.id] += 3.5 if " " in trig else 2.2
    for pat, ids, boost in _BOOST_PATTERNS:
        if pat.search(text):
            for sid in ids:
                if sid in scores:
                    scores[sid] += boost
    ranked = sorted(
        ((CARD_BY_ID[sid], sc) for sid, sc in scores.items() if sc > 0.0),
        key=lambda item: (-item[1], item[0].id),
    )
    if len(ranked) < min(8, len(STATUTE_CARDS)):
        seen = {c.id for c, _ in ranked}
        for core_id in ("hma-13", "bnss-144", "bns-85", "pwdva-12", "pwdva-18", "hma-9", "bns-316", "bnss-528"):
            if core_id not in seen and core_id in CARD_BY_ID:
                ranked.append((CARD_BY_ID[core_id], 0.5))
    return ranked[:top_k]


def retrieve_boosted_cards(text: str) -> list[tuple[StatuteCard, float]]:
    """Return ONLY cards backed by an explicit regex citation/phrase boost (for selective Critic)."""
    boosts: dict[str, float] = {}
    for pat, ids, boost in _BOOST_PATTERNS:
        if pat.search(text):
            for sid in ids:
                boosts[sid] = boosts.get(sid, 0.0) + boost
    return sorted(
        ((CARD_BY_ID[sid], sc) for sid, sc in boosts.items() if sid in CARD_BY_ID),
        key=lambda item: (-item[1], item[0].id),
    )


def format_cards_for_prompt(cards: list[tuple[StatuteCard, float]]) -> str:
    """Compact schema-friendly reference sheet of retrieved candidate statutes."""
    lines = []
    for card, _score in cards:
        aliases = f" [aka {', '.join(card.legacy_aliases[:2])}]" if card.legacy_aliases else ""
        elems = "; ".join(card.elements)
        excl = f" | Excl: {'; '.join(card.exclusions)}" if card.exclusions else ""
        lines.append(f"- {card.id} ({card.act} s.{card.section}{aliases}): {card.title}. Needs: {elems}{excl}")
    return "\n".join(lines)


# Deterministic high-precision regex signal anchors (never fabricate contested reliefs,
# strictly verify concrete statutory mentions / undisputed event markers in lay text).
_CUSTODY_INTENT_RE = re.compile(
    r"\b(?:custody|guardianship|guardian\s+of\s+(?:the\s+|a\s+)?(?:child|minor|son|daughter)|visitation|visit(?:ing)?\s+rights|"
    r"meet(?:ing)?\s+(?:my|our|the)\s+(?:child|son|daughter|kid)|access\s+to\s+(?:my|our|the)\s+(?:child|son|daughter)|"
    r"(?:keep|retain|claim|hand\s*over|took\s+away|snatch(?:ed)?)\s+(?:the\s+|my\s+|our\s+|her\s+|his\s+)?(?:\w+\s+){0,4}?(?:child|children|kid|kids|son|daughter|baby|minor)|"
    r"parental\s+kidnapping|hma\s*26|s\.?\s*26\s+hma|gwa|hmga|pwdva\s*21)\b",
    re.I,
)
_PRE_2024_CASE_RE = re.compile(
    r"\b(?:filed|lodged|registered|instituted|pending|granted|order(?:ed)?|fir|case)\b[^.!?\n]{0,45}\b(?:200\d|201\d|202[0-3])\b|"
    r"\bbefore\s+(?:1st?\s+)?july\s+2024\b",
    re.I,
)
_RESPONDENT_POSTURE_RE = re.compile(
    r"\b(?:wife|she)\s+(?:has\s+)?filed\b|\bfalse\s+(?:498\s*-?\s*a|dv|125|case|fir)\s+(?:against|on)\s+me\b|"
    r"\bquash\b|\bsummons\s+received\b|\bcontested?\s+(?:by|against)\s+me\b|"
    r"\bex[\s-]*parte\s+against\s+me\b|\bwife\s+(?:is\s+)?demanding\s+alimony\b|"
    r"\bmy\s+wife\s+filed\b|\bfiled\s+(?:against|on)\s+(?:me|us|my\s+(?:parents|family|mother|brother))\b",
    re.I,
)


def detect_explicit_statute_signals(text: str) -> dict[str, Any]:
    """Extract deterministic statutory anchors & custody/posture guards from raw text."""
    return {
        "has_explicit_custody_words": bool(_CUSTODY_INTENT_RE.search(text)),
        "pre_2024_proceeding_cue": bool(_PRE_2024_CASE_RE.search(text)),
        "respondent_defense_cue": bool(_RESPONDENT_POSTURE_RE.search(text)),
        "explicit_498a_mention": bool(re.search(r"\b498\s*-?\s*a\b|\bbns\s*85\b", text, re.I)),
        "explicit_125_mention": bool(re.search(r"\b(?:cr[.\s]*p[.\s]*c\.?|sec(?:tion)?\.?)\s*125\b|\bbnss\s*144\b", text, re.I)),
        "explicit_482_quash_mention": bool(re.search(r"\b482\b|\bbnss\s*528\b|\bquash(?:ing|ed)?\b", text, re.I)),
        "explicit_156_3_mention": bool(re.search(r"\b156\s*\(\s*3\s*\)|\bbnss\s*175\b", text, re.I)),
        "explicit_406_mention": bool(re.search(r"\b40[56]\b|\bbns\s*316\b", text, re.I)),
        "explicit_494_bigamy_mention": bool(re.search(r"\b49[45]\b|\bbns\s*82\b|\bbigamy\b", text, re.I)),
        "explicit_hma24_mention": bool(re.search(r"\b(?:hma\s*24|s\.?\s*24\s*hma|24\s*hma)\b", text, re.I)),
        "explicit_hma25_mention": bool(re.compile(r"\b(?:hma\s*25|s\.?\s*25\s*hma|25\s*hma|permanent\s+alimony)\b", re.I).search(text)),
        "explicit_hma26_mention": bool(re.search(r"\b(?:hma\s*26|s\.?\s*26\s*hma|26\s*hma)\b", text, re.I)),
        "explicit_hma12_mention": bool(re.search(r"\b(?:hma\s*12|s\.?\s*12\s*hma|12\s*hma|annulment|impoten\w*|non[\s-]*consummat\w*)\b", text, re.I)),
        "explicit_pwdva12_mention": bool(re.search(r"\b(?:pwdva\s*12|s\.?\s*12\s*(?:dv|pwdva)|domestic\s+violence\s+(?:act|case))\b", text, re.I)),
    }
