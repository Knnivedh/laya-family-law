"""Deterministic Symbolic Statute Evaluator for Expanded Family & Allied Law (v7.3).

Operates strictly alongside (never mutating) frozen v4.4 ``evaluate_stage2_v7`` rules.
When enabled in ``llm_hybrid`` / expanded chat mode:
  1. Fixes high-impact in-graph bugs (gwa-1890 background-child FPs, pwdva-12/21/22/23
     activation, hma-11/12/24/25/26, bnss-144 child & respondent posture).
  2. Evaluates ~30 additional high-frequency family & allied statutory provisions
     (BNS 85/82/84/80/318/351/356/115/308/61/358, DPA 3/4, HMA 5/13A/14/17/18/19/23/28,
      PWDVA 2/25/31, BNSS 173/175/223/379/438/528/531, FCA 7/9, CPC 9/13) strictly
     from grounded facts, verbatim-backed signals, and party posture.
"""

from __future__ import annotations

from typing import Any

from .laya_legal_authority import lookup_authority
from .laya_v7_graph import SECTION_FORUM_AUTHORITY, is_denied, proved_true


EXPANDED_SECTION_METADATA: dict[str, tuple[str, str, str, str, str]] = {
    # id -> (act, section, title, forum, authority)
    "bns-85": ("Bharatiya Nyaya Sanhita, 2023", "85", "Cruelty by husband or relative of husband (IPC 498A)", "Magistrate", "BNS s.85 / BNSS Schedule I"),
    "dpa-3": ("Dowry Prohibition Act, 1961", "3", "Penalty for giving or taking dowry", "Magistrate", "Dowry Prohibition Act s.3 / s.7"),
    "dpa-4": ("Dowry Prohibition Act, 1961", "4", "Penalty for demanding dowry", "Magistrate", "Dowry Prohibition Act s.4 / s.7"),
    "bns-80": ("Bharatiya Nyaya Sanhita, 2023", "80", "Dowry death (IPC 304B)", "Sessions Court", "BNS s.80 / BNSS Schedule I"),
    "bns-82": ("Bharatiya Nyaya Sanhita, 2023", "82", "Marrying again during lifetime of husband or wife (IPC 494/495)", "Magistrate", "BNS s.82 / BNSS s.219"),
    "bns-84": ("Bharatiya Nyaya Sanhita, 2023", "84", "Enticing or taking away or detaining with criminal intent a married woman (IPC 498)", "Magistrate", "BNS s.84"),
    "bns-318": ("Bharatiya Nyaya Sanhita, 2023", "318", "Cheating and dishonestly inducing delivery of property (IPC 420)", "Magistrate", "BNS s.318"),
    "bns-351": ("Bharatiya Nyaya Sanhita, 2023", "351", "Criminal intimidation (IPC 506)", "Magistrate", "BNS s.351"),
    "bns-356": ("Bharatiya Nyaya Sanhita, 2023", "356", "Defamation (IPC 499/500)", "Magistrate", "BNS s.356 / BNSS s.222"),
    "bns-115": ("Bharatiya Nyaya Sanhita, 2023", "115", "Voluntarily causing hurt (IPC 323)", "Magistrate", "BNS s.115"),
    "bns-308": ("Bharatiya Nyaya Sanhita, 2023", "308", "Extortion (IPC 384)", "Magistrate", "BNS s.308"),
    "bns-61": ("Bharatiya Nyaya Sanhita, 2023", "61", "Criminal conspiracy (IPC 120B)", "Magistrate", "BNS s.61"),
    "bns-358": ("Bharatiya Nyaya Sanhita, 2023", "358", "Repeal and savings of pre-1 July 2024 IPC offences", "Magistrate", "BNS s.358"),
    "hma-5": ("Hindu Marriage Act, 1955", "5", "Conditions for a Hindu marriage", "Family Court", "HMA s.5 / s.19"),
    "hma-13a": ("Hindu Marriage Act, 1955", "13A", "Alternate relief in divorce proceedings", "Family Court", "HMA s.13A / s.19"),
    "hma-14": ("Hindu Marriage Act, 1955", "14", "No petition for divorce within one year of marriage", "Family Court", "HMA s.14 / s.19"),
    "hma-17": ("Hindu Marriage Act, 1955", "17", "Punishment of bigamy", "Family Court / Magistrate", "HMA s.17 r/w BNS s.82"),
    "hma-18": ("Hindu Marriage Act, 1955", "18", "Punishment for contravention of certain HMA s.5 conditions", "Magistrate", "HMA s.18"),
    "hma-19": ("Hindu Marriage Act, 1955", "19", "Court to which petition shall be presented", "Family Court", "HMA s.19 / FCA ss.7-8"),
    "hma-23": ("Hindu Marriage Act, 1955", "23", "Decree in proceedings and statutory bars", "Family Court", "HMA s.23 / s.19"),
    "hma-28": ("Hindu Marriage Act, 1955", "28", "Appeals from decrees and orders", "High Court", "HMA s.28 / FCA s.19"),
    "pwdva-2": ("Protection of Women from Domestic Violence Act, 2005", "2", "Definitions (aggrieved person, domestic relationship, shared household)", "Magistrate", "PWDVA s.2"),
    "pwdva-25": ("Protection of Women from Domestic Violence Act, 2005", "25", "Duration and alteration of orders", "Magistrate", "PWDVA s.25"),
    "pwdva-31": ("Protection of Women from Domestic Violence Act, 2005", "31", "Penalty for breach of protection order by respondent", "Magistrate", "PWDVA s.31"),
    "fca-7": ("Family Courts Act, 1984", "7", "Jurisdiction of Family Courts", "Family Court", "FCA ss.7-8"),
    "fca-9": ("Family Courts Act, 1984", "9", "Duty of Family Court to make efforts for settlement", "Family Court", "FCA s.9"),
    "cpc-9": ("Code of Civil Procedure, 1908", "9", "Courts to try all civil suits unless barred", "Civil Court", "CPC s.9"),
    "cpc-13": ("Code of Civil Procedure, 1908", "13", "When foreign judgment not conclusive", "Family Court / Civil Court", "CPC s.13"),
    "bnss-173": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "173", "Information in cognizable cases / FIR (CrPC 154)", "Police / Magistrate", "BNSS s.173"),
    "bnss-175": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "175", "Magistrate power to order investigation / FIR (CrPC 156(3))", "Magistrate", "BNSS s.175"),
    "bnss-223": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "223", "Examination of complainant on private complaint (CrPC 200)", "Magistrate", "BNSS s.223"),
    "bnss-379": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "379", "Procedure in cases mentioned in s.215 / perjury (CrPC 340)", "Court of Record / Magistrate", "BNSS s.379"),
    "bnss-438": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "438", "Calling for records to exercise powers of revision (CrPC 397)", "Sessions / High Court", "BNSS s.438"),
    "bnss-528": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "528", "Saving of inherent powers of High Court to quash (CrPC 482)", "High Court", "BNSS s.528"),
    "bnss-531": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "531", "Repeal and savings of pre-1 July 2024 CrPC proceedings", "Competent Court", "BNSS s.531"),
}

_HMA_DEPENDENT = frozenset({
    "hma-5", "hma-9", "hma-10", "hma-11", "hma-12", "hma-13", "hma-13a",
    "hma-13b", "hma-14", "hma-17", "hma-18", "hma-19", "hma-23", "hma-24",
    "hma-25", "hma-26", "hma-27", "hma-28",
})
_SMA_DEPENDENT = frozenset({
    "sma-22", "sma-23", "sma-24", "sma-25", "sma-27", "sma-27a",
    "sma-28", "sma-31", "sma-36", "sma-37", "sma-38",
})
_CUSTODY_SECTIONS = frozenset({"gwa-1890", "hmga-1956-s6", "welfare-principle", "gwa-7", "gwa-9", "gwa-12"})


def section_record_for_api(section_id: str) -> dict[str, Any]:
    """Build API provision metadata for any v7.3 / v7.2 / v4.4 section ID."""
    auth = lookup_authority(section_id) or {}
    if section_id in EXPANDED_SECTION_METADATA:
        act, sec, title, court, authority = EXPANDED_SECTION_METADATA[section_id]
        return {
            "id": section_id,
            "act": act,
            "section": sec,
            "title": auth.get("title") or title,
            "court": court,
            "authority": authority,
            "source_url": auth.get("source_url") or auth.get("official_text_url"),
            "official_text_url": auth.get("official_text_url"),
        }
    forum, authority = SECTION_FORUM_AUTHORITY.get(section_id, ("Competent Court", "Family Law"))
    return {
        "id": section_id,
        "act": auth.get("act_title") or section_id.split("-")[0].upper(),
        "section": auth.get("number") or section_id.split("-")[-1].upper(),
        "title": auth.get("title") or section_id,
        "court": forum or "Competent Court",
        "authority": authority or "",
        "source_url": auth.get("source_url") or auth.get("official_text_url"),
        "official_text_url": auth.get("official_text_url"),
    }


def _enum(facts: dict[str, Any], key: str, default: str = "unknown") -> str:
    val = facts.get(key, default)
    if hasattr(val, "value"):
        return str(getattr(val, "value") or default).strip().lower()
    if isinstance(val, dict):
        return str(val.get("value") or default).strip().lower()
    return str(val or default).strip().lower()


def _sig(signals: dict[str, Any], key: str) -> bool:
    val = signals.get(key)
    if isinstance(val, dict):
        return bool(val.get("present") or val.get("state") == "supported")
    return bool(val)


def _issue_denied(issues: dict[str, Any], key: str) -> bool:
    issue = issues.get(key)
    intent = issue.get("intent") if isinstance(issue, dict) else getattr(issue, "intent", None)
    return intent == "denied"


def evaluate_v73_expanded(
    *,
    issues: dict[str, Any],
    facts: dict[str, Any],
    stage2_out: dict[str, Any],
    llm_meta: dict[str, Any] | None = None,
    confirmed_hma: bool | None = None,
    confirmed_sma: bool | None = None,
) -> dict[str, Any]:
    """Compute deterministically gated expanded family-law provisions + HMA/SMA holds.

    Returns:
        ``extra_sections``: list of additional statutory IDs to offer cleanly.
        ``prune_sections``: set of false-positive statutory IDs to drop (e.g. background-child gwa-1890).
        ``pending_hma_sections``: HMA sections gated behind Turn-1 confirmation when HMA is unknown.
        ``notes``: trace list explaining every deterministic rule applied.
    """
    meta = llm_meta or {}
    sigs = meta.get("statutory_signals") or {}
    explicit = meta.get("explicit_signals") or {}
    posture = str(meta.get("party_posture") or "petitioner_seeking").lower()
    is_respondent = posture == "respondent_defending" or _sig(explicit, "respondent_defense_cue")

    gov_act = _enum(facts, "governing_act", "unknown")
    sex = _enum(facts, "claimant_sex", "unknown")
    in_scope = not is_denied(facts, "in_scope")

    hma_true = confirmed_hma is True or gov_act == "hma"
    hma_false = confirmed_hma is False or gov_act in ("sma", "muslim", "christian", "parsi", "foreign")
    sma_true = confirmed_sma is True or gov_act == "sma"

    extra: list[str] = []
    prune: set[str] = set()
    pending_hma: list[str] = []
    notes: list[str] = []

    def _want(sid: str, reason: str) -> None:
        if sid in _HMA_DEPENDENT and hma_false:
            return
        if sid in _HMA_DEPENDENT and not hma_true:
            if sid not in pending_hma:
                pending_hma.append(sid)
            return
        if sid in _SMA_DEPENDENT and not sma_true:
            return
        if sid not in extra:
            extra.append(sid)
            notes.append(f"+{sid}: {reason}")

    base_kept = set(stage2_out.get("kept_statutory_ids", []))
    disps = stage2_out.get("dispositions", {}) or {}
    v72_disps = (stage2_out.get("v72") or {}).get("dispositions", {}) or {}
    pending_hma_case = proved_true(facts, "proceeding_pending_hma")
    filing_hma_case = proved_true(facts, "being_filed")
    hma_case = pending_hma_case or filing_hma_case
    maintenance_denied = _issue_denied(issues, "maintenance")

    if not in_scope:
        return {"extra_sections": [], "prune_sections": set(), "pending_hma_sections": [], "notes": ["out_of_scope"]}

    # 1. Custody FP Suppression & HMA-26 / PWDVA-21 / GWA-12 / HMGA-6 routing
    explicit_custody = (
        _sig(explicit, "has_explicit_custody_words")
        or _sig(sigs, "custody_disputed_or_asked")
    )
    custody_in_play = (
        not _issue_denied(issues, "custody")
        and (explicit_custody or proved_true(facts, "custody_claim"))
    )
    if (base_kept & _CUSTODY_SECTIONS) and not explicit_custody:
        # Check if user really had no custody/visitation ask (background child mention only)
        if not proved_true(facts, "custody_claim"):
            prune |= (base_kept & _CUSTODY_SECTIONS)
            notes.append("-gwa-1890/hmga: pruned background child mention without custody dispute")

    if custody_in_play:
        minor_ok = not is_denied(facts, "minor_child")
        standalone_custody = "hma-26" not in base_kept and (not hma_case or hma_false)
        if minor_ok and standalone_custody and "gwa-1890" not in base_kept:
            _want("gwa-1890", "explicit custody/visitation/guardianship dispute")
        if minor_ok and standalone_custody and (_sig(sigs, "interim_custody_or_visitation") or _sig(sigs, "visitation_asked")):
            _want("gwa-12", "interim custody or visitation sought")
        if minor_ok and _sig(sigs, "custody_jurisdiction_asked"):
            _want("gwa-9", "custody jurisdiction query")
        if minor_ok and hma_case and "hma-26" not in base_kept:
            _want("hma-26", "custody/visitation/child support inside pending HMA proceeding")
        if minor_ok and (proved_true(facts, "minor_child_under_five") or proved_true(facts, "guardianship_asked")) and (hma_true or proved_true(facts, "claimant_hindu")):
            _want("hmga-1956-s6", "Hindu minor custody/natural guardianship (under-5 or guardianship ask)")

    # 2. PWDVA s.12 / 21 / 22 / 23 / 25 / 31 & Constructive Desertion Guard
    pwdva_substantive = {"pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20", "pwdva-21", "pwdva-22"}
    pwdva_sub_hits = base_kept & pwdva_substantive
    pwdva_pending = proved_true(facts, "pwdva_application_pending")
    pwdva_requested = _sig(sigs, "pwdva_case_asked_or_pending")
    pwdva_case_asked = (
        pwdva_requested
        or _sig(explicit, "explicit_pwdva12_mention")
        or pwdva_pending
        or (len(pwdva_sub_hits) >= 2 and (proved_true(facts, "procedure_how_to_asked") or is_respondent))
    )
    pwdva_active = bool(pwdva_sub_hits) or pwdva_case_asked
    if pwdva_case_asked and (sex != "male" or is_respondent or _sig(explicit, "explicit_pwdva12_mention")):
        _want("pwdva-12", "PWDVA Magistrate application gateway")
    if pwdva_active and sex != "male" and not is_respondent:
        if (
            _sig(sigs, "interim_or_ex_parte_dv_asked")
            or (pwdva_pending and proved_true(facts, "ex_parte_posture"))
        ):
            _want("pwdva-23", "interim/ex-parte DV relief (s.23)")
        if not _issue_denied(issues, "dv_compensation") and (
            _sig(sigs, "dv_compensation_or_torture_damages")
            or proved_true(facts, "dv_injury_comp_asked")
        ):
            _want("pwdva-22", "DV compensation for physical/mental torture")
        if ((pwdva_pending or pwdva_requested) and custody_in_play and not is_denied(facts, "minor_child")
                and proved_true(facts, "temporary_custody_asked")):
            _want("pwdva-21", "temporary custody in PWDVA")
    if _sig(sigs, "dv_order_modification_asked"):
        _want("pwdva-25", "alteration/modification/revocation of DV order")
    if _sig(sigs, "protection_order_breached"):
        _want("pwdva-31", "breach of PWDVA protection order")

    # 3. Maintenance (BNSS 144 / 144-3 / 146 / 147) incl. Respondent Defense & Child Maintenance
    bnss_disp = disps.get("bnss-144") or {}
    bnss_reasons = set(bnss_disp.get("reason_codes", [])) if isinstance(bnss_disp, dict) else set()
    if "bnss-144" not in base_kept and not maintenance_denied:
        if "husband_self_claim_excluded_bnss144" in bnss_reasons and is_respondent:
            _want("bnss-144", "respondent spouse defending/inquiring about wife/child BNSS 144 / CrPC 125 maintenance")
        elif (
            _sig(explicit, "explicit_125_mention")
            or _sig(sigs, "maintenance_or_financial_support_asked")
            or (proved_true(facts, "child_maintenance_asked") and not is_denied(facts, "minor_child"))
        ) and not (sex == "male" and not is_respondent and not proved_true(facts, "child_maintenance_asked") and not proved_true(facts, "child_maintenance_only")):
            _want("bnss-144", "subsistence maintenance under BNSS 144")

    if _sig(sigs, "maintenance_modification_or_cancellation") or proved_true(facts, "maintenance_variation_asked"):
        _want("bnss-146", "alteration/reduction/enhancement/cancellation of maintenance (BNSS 146 / CrPC 127)")
    if _sig(sigs, "maintenance_arrears_recovery") or proved_true(facts, "arrears_recovery_asked"):
        _want("bnss-144-3", "execution/recovery of maintenance arrears (BNSS 144(3) / CrPC 125(3))")
    if _sig(sigs, "maintenance_cross_city_enforcement"):
        _want("bnss-147", "enforcement across jurisdiction (BNSS 147 / CrPC 128)")

    # 4. HMA Full Matrimonial Suite (5, 9, 10, 11, 12, 13, 13A, 13B, 14, 17, 18, 19, 23, 24, 25, 28)
    hma_proceeding = (
        bool(base_kept & {"hma-9", "hma-10", "hma-11", "hma-12", "hma-13", "hma-13b"})
        or proved_true(facts, "proceeding_pending_hma")
        or proved_true(facts, "being_filed")
        or proved_true(facts, "divorce_asked")
        or proved_true(facts, "restitution_asked")
        or _sig(sigs, "nullity_or_annulment_asked")
    )
    if _sig(sigs, "nullity_or_annulment_asked") or _sig(explicit, "explicit_hma12_mention"):
        if _sig(sigs, "void_marriage_s11_ground"):
            _want("hma-11", "void marriage decree of nullity (s.11)")
        else:
            _want("hma-12", "voidable marriage / annulment (s.12)")
    if _sig(sigs, "marriage_validity_or_s5_conditions"):
        _want("hma-5", "conditions for valid Hindu marriage (s.5)")
    if _sig(sigs, "divorce_within_one_year_bar"):
        _want("hma-14", "divorce petition within 1 year / exceptional hardship (s.14)")
    if _sig(sigs, "alternate_js_relief_asked"):
        _want("hma-13a", "alternate relief judicial separation (s.13A)")
    if _sig(sigs, "hma_venue_or_transfer_asked"):
        _want("hma-19", "territorial jurisdiction for HMA petition (s.19)")
    if _sig(sigs, "cooling_off_waiver_or_decree_bar"):
        _want("hma-23", "reconciliation / cooling-off / decree bars (s.23)")
    if _sig(sigs, "hma_appeal_or_remarriage_wait_asked"):
        _want("hma-28", "appeal from HMA decree/order (s.28)")
    interim_hma_asked = (
        _sig(sigs, "interim_alimony_or_litigation_expenses")
        or (proved_true(facts, "interim_asked") and not _sig(sigs, "interim_or_ex_parte_dv_asked"))
    )
    if (hma_case and interim_hma_asked and not maintenance_denied
            and "hma-24" not in base_kept):
        _want("hma-24", "maintenance pendente lite / litigation expenses under HMA s.24")
    if (
        (hma_proceeding and (_sig(sigs, "permanent_alimony_or_lumpsum_asked") or proved_true(facts, "lump_sum_settlement") or proved_true(facts, "decree")))
        or _sig(explicit, "explicit_hma25_mention")
    ):
        if "hma-25" not in base_kept:
            _want("hma-25", "permanent alimony / lump-sum settlement under HMA s.25")
    if _sig(sigs, "bigamy_remarriage_suspected") or _sig(explicit, "explicit_494_bigamy_mention"):
        _want("bns-82", "bigamy / marrying during subsistence of valid marriage (IPC 494/495)")
        if hma_true:
            _want("hma-17", "Hindu bigamy prohibition r/w BNS s.82")

    # 5. Surface verified v7.2 non-HMA routes cleanly when active (plus explicit SMA <1yr mutual-divorce query advisory)
    for vid, vdisp in v72_disps.items():
        status = vdisp.get("status") if isinstance(vdisp, dict) else getattr(vdisp, "status", "")
        if status == "eligible" and vid not in base_kept:
            if vid in _HMA_DEPENDENT and not hma_true:
                if vid not in pending_hma:
                    pending_hma.append(vid)
                continue
            if vid not in ("hma-10", "sma-23", "pwdva-17", "pwdva-18", "pwdva-19",
                           "pwdva-20", "pwdva-21", "pwdva-22", "pwdva-23"):
                _want(vid, "verified v7.2 eligible statutory route")
        elif (
            vid == "sma-28"
            and sma_true
            and status == "conditional"
            and proved_true(facts, "mutual_consent")
            and proved_true(facts, "divorce_asked")
            and is_denied(facts, "living_separately_one_year_or_more")
        ):
            _want("sma-28", "SMA s.28 statutory 1-year separation requirement advisory")

    # Surface SMA s.25 if nullity/annulment asked explicitly under SMA
    if sma_true and _sig(sigs, "nullity_or_annulment_asked") and "sma-25" not in base_kept and "sma-25" not in extra:
        _want("sma-25", "annulment/voidable marriage under SMA s.25")

    # 6. Matrimonial Cruelty, Dowry, Stridhan, Fraud, Threats, Defamation, Quashing, Procedure
    if _sig(sigs, "cruelty_by_husband_or_relatives") or _sig(explicit, "explicit_498a_mention"):
        _want("bns-85", "cruelty by husband or his relatives (IPC 498A / BNS 85)")
    if _sig(sigs, "dowry_given_or_taken"):
        _want("dpa-3", "giving/taking dowry (DPA s.3)")
    if _sig(sigs, "dowry_demanded"):
        _want("dpa-4", "demanding dowry (DPA s.4)")
    if _sig(sigs, "dowry_death_alleged"):
        _want("bns-80", "dowry death (BNS s.80 / IPC 304B)")
    if _sig(sigs, "wife_enticed_or_detained"):
        _want("bns-84", "enticing/detaining married woman (BNS s.84 / IPC 498)")
    if _sig(sigs, "stridhan_misappropriation_with_demand") or _sig(explicit, "explicit_406_mention"):
        if "bns-316" not in base_kept and not is_denied(facts, "demand_made"):
            _want("bns-316", "criminal breach of trust / stridhan misappropriation (BNS s.316 / IPC 406)")
    if _sig(sigs, "cheating_or_marital_fraud"):
        _want("bns-318", "cheating / marital deception (BNS s.318 / IPC 420)")
    if _sig(sigs, "criminal_intimidation_threats"):
        threat_q = str((sigs.get("criminal_intimidation_threats") or {}).get("quote") or "").lower()
        if any(tok in threat_q for tok in ("threat", "kill", "murder", "506", "intimidat", "blackmail", "harm", "acid", "burn", "suicide")):
            _want("bns-351", "criminal intimidation / threats (BNS s.351 / IPC 506)")
    if _sig(sigs, "defamation_false_imputation"):
        _want("bns-356", "defamation / maligning reputation (BNS s.356 / IPC 499-500)")
    if _sig(sigs, "physical_hurt_assault") or proved_true(facts, "harm_physical"):
        if _sig(sigs, "criminal_hurt_complaint_asked") or _sig(explicit, "explicit_498a_mention"):
            _want("bns-115", "voluntarily causing hurt (BNS s.115 / IPC 323)")
    if _sig(sigs, "extortion_or_forced_signatures"):
        _want("bns-308", "extortion / coerced signatures (BNS s.308 / IPC 384)")
    if _sig(sigs, "conspiracy_by_inlaws_or_accomplices"):
        _want("bns-61", "criminal conspiracy (BNS s.61 / IPC 120B)")

    # 7. Family Courts Act, Foreign Decrees & Criminal/HC Procedural Routes
    if _sig(sigs, "family_court_jurisdiction_asked"):
        _want("fca-7", "Family Court jurisdiction (FCA s.7)")
    if _sig(sigs, "mediation_or_settlement_asked"):
        _want("fca-9", "Family Court settlement/mediation duty (FCA s.9)")
    if _sig(sigs, "civil_court_suit_jurisdiction"):
        _want("cpc-9", "civil suit jurisdiction unless barred (CPC s.9)")
    if _sig(sigs, "foreign_divorce_or_custody_decree"):
        _want("cpc-13", "foreign divorce/judgment conclusiveness (CPC s.13)")
    if _sig(sigs, "fir_registration_asked"):
        _want("bnss-173", "cognizable FIR registration (BNSS s.173 / CrPC 154)")
    if _sig(sigs, "police_refused_fir_156_3") or _sig(explicit, "explicit_156_3_mention"):
        _want("bnss-175", "Magistrate investigation order (BNSS s.175 / CrPC 156(3))")
    if _sig(sigs, "private_magistrate_complaint_asked"):
        _want("bnss-223", "private complaint before Magistrate (BNSS s.223 / CrPC 200)")
    if _sig(sigs, "perjury_false_affidavit_asked"):
        _want("bnss-379", "court inquiry for false affidavit/perjury (BNSS s.379 / CrPC 340)")
    if _sig(sigs, "criminal_revision_asked"):
        _want("bnss-438", "criminal revision against Magistrate order (BNSS s.438 / CrPC 397)")
    if _sig(sigs, "quash_fir_or_proceedings_asked") or _sig(explicit, "explicit_482_quash_mention"):
        _want("bnss-528", "High Court quashing power (BNSS s.528 / CrPC 482)")
    if _sig(explicit, "pre_2024_proceeding_cue") and _sig(sigs, "pre_july_2024_matter"):
        if any(s.startswith("bnss-") for s in (base_kept | set(extra))):
            _want("bnss-531", "savings for pre-1 July 2024 CrPC proceedings")
        if any(s.startswith("bns-") for s in (base_kept | set(extra))):
            _want("bns-358", "savings for pre-1 July 2024 IPC offences")

    return {
        "extra_sections": extra,
        "prune_sections": prune,
        "pending_hma_sections": pending_hma,
        "party_posture": posture,
        "notes": notes,
    }
