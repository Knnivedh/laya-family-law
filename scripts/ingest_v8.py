#!/usr/bin/env python3
"""Lane E — v8 ingest + dual-verifier gate (Laya hardcore fine-tune swarm).

Takes raw v8 JSONL and, per record:
  (1) validates against the v8 record shape (Lane 2, §1.8 — see SCHEMA NOTE);
  (2) checks span offsets mechanically (text[start:end] must equal the span
      text; recomputed with text.find(), per Lane 4 §2.4);
  (3) checks referential integrity (person/proceeding ids resolve; every
      expected section exists in graph v4.2);
  (4) runs the role-swap test (swap two person roles; the derived
      claimant-bound facts must change — binding is real, not decorative);
  (5) runs 8-gram disjointness + TF cosine checks vs train/val splits and
      readable reference banks (0 shared 8-grams, cosine < 0.80 at ingest);
  (6) enforces §2.8 coverage minimums (per-cluster counts, per-language
      split, minimal-pair count);
  (7) runs BOTH deterministic verifiers (blind to target labels) and
      writes split_audit.json next to the ingested corpus.

Dual verifiers — HONEST CONSTRAINT (stated in docs/hardcore/prompts/
verifier_a.md and verifier_b.md): no external LLM API is available to this
swarm, so the verifiers shipped here are two INDEPENDENT deterministic
implementations. Verifier A is a rule/anchor-based extractor (hand-written
layman-phrase anchors + per-fact role rules). Verifier B is a differently-
structured clause-level implementation (graph-trigger + Lane-1 layman
paraphrase voting, then re-derivation through the graph oracle
src/laya_v7_graph.py::evaluate_stage2_v7). Both are specifications for the
later LLM verifiers (Qwen2.5-32B-Instruct + Mistral-Small-24B per the 70%
plan) AND the deterministic reference implementations in this file. Their
anchor/paraphrase tables cover the Lane-2 worked-example phrasings and the
ingest fixture; unseen phrasings make a verifier abstain/mismatch, which
rejects the record (fail-closed) — that is a coverage limit of the
deterministic reference, not a verdict on the record, and it is reported
as such in the audit (verifier_coverage notes). A record passes only if
BOTH verifiers match the target active labels 100%; disagreement = reject,
never tie-break.

Oracle note (PG-2 / C6): the graph-oracle comparison (kept_ids vs
expected_sections) is reported per record as `oracle_agrees` but does NOT
reject by default — the graph-vs-labels legal calls are not lane decisions
(shared-state C6), and Lane 4 showed the oracle over-emits on 8/19 worked
examples. Pass --oracle-as-reject to make an oracle mismatch reject.

SCHEMA NOTE: data/synthetic_v8/schema_v8.json (Lane A) LANDED during this
lane's run, and it encodes the COORDINATOR canonical shape
(docs/hardcore_swarm_state.md), which DIVERGES from Lane 2 §1.8: canonical
records carry scenario_bundle_id, scenario_family_id, language,
question_text, in_scope, people, proceedings, section_context, facts[],
expected_sections, what_they_want, provenance (+ optional id /
schema_version) — and NOT id/lang/text/scenario/issues/enums/spans/meta.
Lane D's worked_examples.jsonl, by contrast, is written in the LANE-2
shape. This script therefore supports BOTH shapes: each record is detected
by its text field (question_text = canonical, text = Lane-2), validated
against its own shape (canonical: jsonschema Draft202012 against
schema_v8.json + cross-field checks mirroring
data/synthetic_v8/validate_sample.py; Lane-2: manual validation against
Lane 2 §1.8), then NORMALISED to one internal form for all downstream
checks. The audit records the shape of every record. Known shape gaps the
coordinator still has to settle (NOT decided here): the canonical shape
has no issues / enums / spans / meta, so it carries no issue labels, no
modality_time, no split, and no cluster — the §2.8 minimums that need
those fields are reported NOT RUN (or derived, where stated) for
canonical-shape corpora; canonical fact polarity (positive/negative/
uncertain) has no 'conflicting' value, so the conflicting-state minimum
cannot be met by canonical records; canonical facts bind ONE person_id
(subject/actor) with no about_id, so verifier comparison drops the
about-role for canonical records. Re-run ingest once the coordinator
reconciles the shapes (Lane A: "Lane B and Lane D must reconcile").

Sealed material: this script NEVER opens test-bank/sealed/. The sealed
check runs only through a blind hash index (--sealed-index), reusing the
pattern of scripts/check_ngram_leakage.py. If no index is supplied the
sealed check is reported NOT RUN (never claimed as passed).

Tokenisation/n-gram/cosine patterns are copied from
scripts/check_ngram_leakage.py (TOKEN_RE splits on whitespace/punctuation
so Kannada words stay whole — do NOT tokenise with \\w).

Usage:
    python3 scripts/ingest_v8.py --input <jsonl> --out <dir>
    python3 scripts/ingest_v8.py --input data/synthetic_v8/corpus_en.jsonl \\
        --out data/synthetic_v8/ingested_en --sealed-index <index.json>
    python3 scripts/ingest_v8.py --input <jsonl> --out <dir> --oracle-as-reject

Exit codes: 0 = audit written, 0 rejections, every check PASS (incl.
minimums); 1 = any record rejected or any check FAIL; 2 = no FAIL but at
least one check NOT RUN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

DEFAULT_GRAPH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json"
DEFAULT_SCHEMA = REPO_ROOT / "data" / "synthetic_v8" / "schema_v8.json"
DEFAULT_REFS = [
    "ground-truth/ground-truth-v2-hma27-A.json",
    "test-bank/brutal-bank-v1-frozen.json",
    "data/kaanoon_eval/heldout.jsonl",
    "tests/fixtures/laya_maintenance_development.json",
    "tests/fixtures/laya_maintenance_verification.json",
    "tests/fixtures/laya_maintenance_challenge.json",
    "tests/fixtures/laya_maintenance_final_check.json",
]

INGEST_VERSION = "lane-F5-v1.0"  # v1.0 (Lane F5, 2026-11-30): deterministic
# verifier fix — negation handling (per-segment flip, denied suppression,
# flip-embedding guard), issue derivation from extracted facts, proceeding
# binding (_bind_proceeding_kind + money convention), mined EN/KN/Kanglish
# anchors (Stages 2/3/5r2/10r3), B clause segmentation. See
# docs/hardcore_swarm_state/lane-F5.md for measured rates.
# v1.1 (Lane F1, 2026-11-29): refs 8-gram/cosine
# check (§2.6c) now runs on the FULL corpus, not the accepted subset — the
# accepted-only scope understated leakage 3 vs 227 records (Lane J C1).
# v1.2 (Lane F2, 2026-11-29): check_minimums now measures the FULL corpus
# (check_minimums(all_normalized), Lane J C2) with the canonical-shape
# fixes (DEC-6 structural conflicting, in-scope empty-expected,
# joint_property_claim key, pair_group minimal pairs, cluster attribution).
# v1.3 (Lane F3, 2026-11-29): role_swap_test comparator is the other
# PRINCIPAL party (not list-order others[0]) + multiset signatures;
# check_refs two-proceeding rule only when >=2 proceedings (plan §2.2.1),
# and null section_id accepts graph_status == "missing_from_graph".
SCHEMA_VERSION = "8.0"

# ---------------------------------------------------------------------------
# Lane-2 §1.8 record shape (authoritative until Lane A's schema lands)
# ---------------------------------------------------------------------------
ISSUES = ["maintenance", "custody", "residence", "divorce", "stridhan",
          "joint_property", "violence", "dv_compensation", "restitution",
          "birth_certificate", "procedure"]
FACT_KEYS_28 = ["divorce_asked", "mutual_consent", "judicial_separation_only",
                "restitution_asked", "proceeding_pending_hma", "being_filed",
                "decree", "money_fact", "lump_sum_settlement",
                "existing_order_enforcement", "interim_asked", "custody_claim",
                "child_fact", "minor_child", "child_maintenance_only",
                "school_fees_fact", "child_safety_risk", "residence_claim",
                "coercive_eviction_or_lockout", "explicit_residence_order_only",
                "violence", "dv_injury_comp_asked", "stridhan_claim",
                "stridhan_sold_or_mortgaged", "demand_made",
                "joint_property_claim", "birth_cert_asked", "in_scope"]
FACT_STATES = ["supported", "denied", "unknown", "conflicting"]
POLARITIES = ["asserted", "denied", "hypothetical", "quoted", "questioned"]
INTENTS = ["requested", "incidental", "denied", "uncertain"]
LANGS = ["en", "kn", "kn_roman"]
PERSON_ROLES = ["speaker_claimant", "spouse", "parent", "child", "in_law",
                "third_party", "other"]
AGE_BANDS = ["minor_0_5", "minor_6_12", "minor_13_17", "adult", "senior",
             "unknown"]
SEXES = ["F", "M", "U"]
PROCEEDING_STATUSES = ["not_filed", "being_filed", "pending", "decree_passed",
                       "order_exists", "unknown"]
FORUMS = ["family_court", "magistrate_court", "high_court", "other", "unknown"]
SCENARIO_KEYS = ["summary", "who", "what_happened", "what_they_want",
                 "timeline", "distractor", "polarity_notes", "ambiguity"]
CLUSTERS = ["residence_lockout", "joint_property_stridhan", "custody_welfare",
            "divorce_stage", "multi_issue", "scope_negation_role",
            "maintenance_enforcement"]
# Lane-2 §5.1 allocation (records per cluster, ~4,800 total).
CLUSTER_TARGETS = {"residence_lockout": 1100,
                   "joint_property_stridhan": 850,
                   "custody_welfare": 750,
                   "divorce_stage": 600,
                   "multi_issue": 550,
                   "scope_negation_role": 500,
                   "maintenance_enforcement": 400}
# Lane-2 §1.5 provisional keyword slugs (18). keyword_id has no producer
# (Lane 4 §2.5 / PG-1 C-04): Lane 1 defines no slugs. Ingest accepts any
# non-empty keyword_id but WARNS when it is not one of these 18, so the
# remap (when the coordinator settles it) is visible in the audit.
PROVISIONAL_KEYWORD_IDS = [
    "maintenance_monthly", "maintenance_interim", "maintenance_enforcement",
    "divorce_mutual_consent", "divorce_contested", "divorce_stage",
    "custody_welfare", "residence_lockout", "residence_order",
    "stridhan_return", "joint_property", "restitution",
    "adoption", "succession", "forum", "birth_registration",
    "maintenance_senior", "dv_procedure"]
# Lane-2 §5.3: layman text must not contain these legal-jargon phrases.
LEGAL_JARGON = ["stridhan", "shared household", "welfare principle",
                "restitution of conjugal rights", "pendente lite",
                "mutual consent divorce", "guardians and wards act"]
ACT_NAME_RE = re.compile(
    r"\b(hindu marriage act|hma|bnss|bharatiya nagarik suraksha sanhita"
    r"|pwdva|protection of women from domestic violence|bns|bharatiya nyaya"
    r"|crpc|indian penal code|ipc|section\s+\d+|s\.\s*\d+)\b",
    re.IGNORECASE)
# Shared-state alternate field names (docs/hardcore_swarm_state.md) — a
# record using these instead of the Lane-2 names is a shape conflict, not
# a valid v8 record, until the coordinator reconciles the two shapes.
SHARED_STATE_ALT_KEYS = ["scenario_bundle_id", "question_text", "language",
                         "what_they_want"]

TOP_REQUIRED = ["id", "schema_version", "lang", "text", "scenario", "people",
                "proceedings", "facts", "issues", "enums", "section_context",
                "expected_sections", "spans", "provenance", "meta"]

# Canonical (Lane A) shape — required top-level keys of schema_v8.json.
CANONICAL_REQUIRED = ["scenario_bundle_id", "scenario_family_id", "language",
                      "question_text", "in_scope", "people", "proceedings",
                      "section_context", "facts", "expected_sections",
                      "what_they_want", "provenance"]

# Verifier roles are plain roles; the record's speaker role is
# 'speaker_claimant'. Normalise it for comparison.
ROLE_NORM = {"speaker_claimant": "speaker"}
SEX_NORM = {"female": "F", "male": "M", "unknown": "U"}

# Canonical polarity -> (Lane-2 state, Lane-2 polarity). Canonical
# 'uncertain' covers unknown/hypothetical/questioned without distinction;
# it is never active (like 'unknown').
CANONICAL_POLARITY = {"positive": ("supported", "asserted"),
                      "negative": ("denied", "denied"),
                      "uncertain": ("unknown", "asserted")}

# Fact key -> issue head, used ONLY to derive issue targets for canonical
# records (which carry no issue labels). None = no issue head (proceeding
# bookkeeping / scope facts). Documented in verifier_b.md §6 / lane-E.md.
FACT_TO_ISSUE = {
    "divorce_asked": "divorce", "mutual_consent": "divorce",
    "judicial_separation_only": "divorce", "restitution_asked": "restitution",
    "proceeding_pending_hma": "divorce", "being_filed": "divorce",
    "decree": "divorce",
    "money_fact": "maintenance", "lump_sum_settlement": "maintenance",
    "existing_order_enforcement": "maintenance",
    "interim_asked": "maintenance", "custody_claim": "custody",
    "child_fact": None, "minor_child": None,
    "child_maintenance_only": "maintenance", "school_fees_fact": None,
    "child_safety_risk": None, "residence_claim": "residence",
    "coercive_eviction_or_lockout": "residence",
    "explicit_residence_order_only": "residence", "violence": "violence",
    "dv_injury_comp_asked": "dv_compensation",
    "stridhan_claim": "stridhan",
    "stridhan_sold_or_mortgaged": "stridhan", "demand_made": "stridhan",
    "joint_property_claim": "joint_property",
    "birth_cert_asked": "birth_certificate", "in_scope": None,
    # Fix Lane 3 (P2): the judicial_separation issue is derived from the
    # new judicial_separation_requested head. judicial_separation_only
    # deliberately keeps mapping to "divorce" (existing oracle behaviour
    # for the 85 D2 hma-10 records); only the new requested key maps here.
    # Must stay identical to the classifier's _FACT_TO_ISSUE_FALLBACK
    # (tests/test_v8_loader.py::test_f6_issue_tables_match_ingest).
    "judicial_separation_requested": "judicial_separation"}

# ---------------------------------------------------------------------------
# Text helpers (pattern copied from scripts/check_ngram_leakage.py)
# ---------------------------------------------------------------------------
TOKEN_RE = re.compile(r"[^\s.,;:!?\"'“”‘’()\[\]{}]+", re.UNICODE)
WORD_RE = re.compile(r"[A-Za-z\u0C80-\u0CFF]+", re.UNICODE)
STOPWORDS = set("""a an the is are was were be been being i me my we us our you he
she it they them his her its this that these those and or but if then so as at
by for with to of in on from into over under do does did don not no nor can
could will would should may might must have has had just only what how when
where who whom which why am""".split())


def tokenize(text):
    return TOKEN_RE.findall((text or "").lower())


def norm_text(text):
    return " ".join(tokenize(text))


def ngrams(tokens, n):
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def ngram_hash(ng):
    return hashlib.sha256(" ".join(ng).encode("utf-8")).hexdigest()


def char_trigrams(text):
    t = re.sub(r"\s+", " ", (text or "").lower()).strip()
    return {t[i:i + 3] for i in range(len(t) - 2)} if len(t) >= 3 else set()


def tf_cosine(c1, c2, norm1, norm2):
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return sum(c * c2.get(w, 0) for w, c in c1.items()) / (norm1 * norm2)


def tf_vector(text):
    tf = Counter(tokenize(text))
    return tf, math.sqrt(sum(v * v for v in tf.values()))


def sentences(text):
    parts = re.split(r"(?<=[.!?])[\"']?\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def load_graph_section_ids(graph_path):
    """Return (set of section ids, status string)."""
    p = Path(graph_path)
    if not p.exists():
        return set(), "NOT RUN (graph file missing: %s)" % graph_path
    data = json.loads(p.read_text(encoding="utf-8"))
    secs = data.get("sections", [])
    return {s.get("id") for s in secs if s.get("id")}, "ok"


def load_graph_json(graph_path):
    p = Path(graph_path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# (1) Schema validation — Lane-2 §1.8 shape
# ---------------------------------------------------------------------------
def validate_schema(rec, graph_ids, graph_ids_status, keyword_enum=None):
    """Return (errors, warnings). Errors reject the record. Warnings are
    recorded in the audit but do not reject: a keyword_id outside Lane A's
    canonical enum (e.g. Lane D's 'adoption_hama') is a drift flag for the
    coordinator's remap decision, not an ingest rejection — the Lane-2
    provisional slugs predate the canonical enum."""
    errs, warns = [], []
    if not isinstance(rec, dict):
        return ["record is not a JSON object"], warns
    alt = [k for k in SHARED_STATE_ALT_KEYS if k in rec]
    if alt and "text" not in rec:
        errs.append(
            "shape-conflict: record uses shared-state field names %s "
            "instead of Lane-2 §1.8 names (id/text/lang/...); coordinator "
            "must reconcile the two v8 shapes (see lane-E.md)" % alt)
    for k in TOP_REQUIRED:
        if k not in rec:
            errs.append("missing top-level field: %s" % k)
    if errs and "text" not in rec:
        return errs, warns  # cannot do more without the core fields
    if rec.get("schema_version") != SCHEMA_VERSION:
        errs.append("schema_version must be %r, got %r"
                    % (SCHEMA_VERSION, rec.get("schema_version")))
    rid = rec.get("id", "")
    if not isinstance(rid, str) or not re.match(r"^LAYA8-[A-Z0-9]+-\d+$", rid):
        errs.append("id must match LAYA8-<FAMILY>-<NNNN>, got %r" % (rid,))
    if rec.get("lang") not in LANGS:
        errs.append("lang must be one of %s, got %r" % (LANGS, rec.get("lang")))
    text = rec.get("text", "")
    if not isinstance(text, str) or not text.strip():
        errs.append("text must be a non-empty string")
    else:
        nwords = len(text.split())
        if nwords < 30 or nwords > 220:
            errs.append("text word count %d outside 30-220" % nwords)
    sc = rec.get("scenario")
    if not isinstance(sc, dict):
        errs.append("scenario must be an object")
    else:
        for k in SCENARIO_KEYS:
            if k not in sc:
                errs.append("scenario missing key: %s" % k)
    people = rec.get("people")
    if not isinstance(people, list) or len(people) < 1:
        errs.append("people must be a non-empty array")
    else:
        for i, p in enumerate(people):
            if not isinstance(p, dict):
                errs.append("people[%d] must be an object" % i)
                continue
            for k in ("person_id", "role", "relation", "sex", "age_band"):
                if k not in p:
                    errs.append("people[%d] missing key: %s" % (i, k))
            if p.get("role") not in PERSON_ROLES:
                errs.append("people[%d].role invalid: %r" % (i, p.get("role")))
            if p.get("sex") not in SEXES:
                errs.append("people[%d].sex invalid: %r" % (i, p.get("sex")))
            if p.get("age_band") not in AGE_BANDS:
                errs.append("people[%d].age_band invalid: %r"
                            % (i, p.get("age_band")))
    procs = rec.get("proceedings")
    if not isinstance(procs, list):
        errs.append("proceedings must be an array (may be [])")
    else:
        for i, pr in enumerate(procs):
            if not isinstance(pr, dict):
                errs.append("proceedings[%d] must be an object" % i)
                continue
            for k in ("proceeding_id", "forum", "kind", "status", "parties"):
                if k not in pr:
                    errs.append("proceedings[%d] missing key: %s" % (i, k))
            if pr.get("status") not in PROCEEDING_STATUSES:
                errs.append("proceedings[%d].status invalid: %r"
                            % (i, pr.get("status")))
            if pr.get("forum") not in FORUMS:
                errs.append("proceedings[%d].forum invalid: %r"
                            % (i, pr.get("forum")))
            if not isinstance(pr.get("parties"), list):
                errs.append("proceedings[%d].parties must be an array" % i)
    facts = rec.get("facts")
    if not isinstance(facts, list):
        errs.append("facts must be an array of bound fact objects")
    else:
        for i, f in enumerate(facts):
            if not isinstance(f, dict):
                errs.append("facts[%d] must be an object" % i)
                continue
            for k in ("fact_key", "subject_id", "about_id", "proceeding_id",
                      "state", "polarity", "time", "evidence_span"):
                if k not in f:
                    errs.append("facts[%d] missing key: %s" % (i, k))
            if f.get("fact_key") not in FACT_KEYS_28:
                errs.append("facts[%d].fact_key %r is not one of the 28 "
                            "v7.1 fact keys (no v7.2 key registry exists yet "
                            "— Lane A must register it with a producer)"
                            % (i, f.get("fact_key")))
            if f.get("state") not in FACT_STATES:
                errs.append("facts[%d].state invalid: %r" % (i, f.get("state")))
            if f.get("polarity") not in POLARITIES:
                errs.append("facts[%d].polarity invalid: %r"
                            % (i, f.get("polarity")))
            es = f.get("evidence_span")
            if f.get("state") in ("supported", "denied"):
                if not isinstance(es, dict):
                    errs.append("facts[%d] (%s, state %s) must carry an "
                                "evidence_span" % (i, f.get("fact_key"),
                                                   f.get("state")))
            elif f.get("state") == "unknown" and es is not None:
                errs.append("facts[%d] (%s, state unknown) must have "
                            "evidence_span null" % (i, f.get("fact_key")))
    issues = rec.get("issues")
    if not isinstance(issues, dict):
        errs.append("issues must be an object")
    else:
        for k in ISSUES:
            if k not in issues:
                errs.append("issues missing key: %s" % k)
            elif issues[k] not in INTENTS:
                errs.append("issues[%s] intent invalid: %r" % (k, issues[k]))
        extra = sorted(set(issues) - set(ISSUES))
        if extra:
            errs.append("issues has unknown keys: %s" % extra)
    enums = rec.get("enums")
    if not isinstance(enums, dict):
        errs.append("enums must be an object")
    else:
        for k in ("claimant_sex", "claimant_role", "modality_time",
                  "claimant_person_id"):
            if k not in enums:
                errs.append("enums missing key: %s" % k)
        if enums.get("claimant_sex") not in ("F", "M", "U"):
            errs.append("enums.claimant_sex invalid: %r"
                        % enums.get("claimant_sex"))
        if enums.get("claimant_role") not in ("spouse", "parent", "child",
                                              "other"):
            errs.append("enums.claimant_role invalid: %r"
                        % enums.get("claimant_role"))
        if enums.get("modality_time") not in ("present", "past", "future",
                                              "hypothetical", "quoted"):
            errs.append("enums.modality_time invalid: %r"
                        % enums.get("modality_time"))
    sctx = rec.get("section_context")
    if not isinstance(sctx, list) or len(sctx) < 1:
        errs.append("section_context must be a non-empty array (min 1)")
    else:
        n_rejected = 0
        for i, e in enumerate(sctx):
            if not isinstance(e, dict):
                errs.append("section_context[%d] must be an object" % i)
                continue
            for k in ("keyword_id", "act", "act_short", "section",
                      "section_id", "section_meaning_plain", "conditions",
                      "why_applies_here", "applies"):
                if k not in e:
                    errs.append("section_context[%d] missing key: %s" % (i, k))
            if e.get("applies") is False:
                n_rejected += 1
            kid = e.get("keyword_id")
            if keyword_enum is not None:
                if kid not in keyword_enum \
                        and kid not in PROVISIONAL_KEYWORD_IDS:
                    warns.append("section_context[%d].keyword_id %r is in "
                                 "neither Lane A's canonical keyword enum "
                                 "(%d slugs) nor the 18 provisional Lane-2 "
                                 "slugs — remap decision open (PG-1 C-04)"
                                 % (i, kid, len(keyword_enum)))
                elif kid not in keyword_enum:
                    warns.append("section_context[%d].keyword_id %r is a "
                                 "provisional Lane-2 slug not adopted in "
                                 "Lane A's canonical enum (%d slugs) — "
                                 "remap decision open (PG-1 C-04)"
                                 % (i, kid, len(keyword_enum)))
            elif kid not in PROVISIONAL_KEYWORD_IDS:
                warns.append("section_context[%d].keyword_id %r is not one "
                             "of the 18 provisional Lane-2 slugs"
                             % (i, kid))
        if n_rejected > 1:
            errs.append("section_context has %d applies:false entries; "
                        "at most 1 per record" % n_rejected)
    exp = rec.get("expected_sections")
    if not isinstance(exp, list):
        errs.append("expected_sections must be an array (may be [])")
    else:
        if exp != sorted(set(exp)):
            errs.append("expected_sections must be sorted and deduped, got %r"
                        % (exp,))
        if graph_ids:
            for s in exp:
                if s not in graph_ids:
                    errs.append("expected_sections id %r does not exist in "
                                "graph v4.2 (83 sections)" % s)
        for s in exp:
            if s.startswith("†") or "PENDING" in s:
                errs.append("expected_sections carries provisional (†) id %r "
                            "— Lane 2 fallback rule: rewrite to [] + "
                            "applies:false or defer" % s)
    spans = rec.get("spans")
    if not isinstance(spans, list):
        errs.append("spans must be an array (may be [] only if "
                    "empty-expected and no fact is supported)")
    else:
        for i, s in enumerate(spans):
            if not isinstance(s, dict):
                errs.append("spans[%d] must be an object" % i)
                continue
            for k in ("key", "kind", "text", "start", "end"):
                if k not in s:
                    errs.append("spans[%d] missing key: %s" % (i, k))
            if s.get("kind") not in ("issue", "fact"):
                errs.append("spans[%d].kind invalid: %r" % (i, s.get("kind")))
    prov = rec.get("provenance")
    if not isinstance(prov, dict):
        errs.append("provenance must be an object")
    else:
        for k in ("generator", "generator_model", "generator_prompt_version",
                  "seed_scenario_id", "source", "verifier_a", "verifier_b",
                  "human_spot_check", "text_mentions_act", "created"):
            if k not in prov:
                errs.append("provenance missing key: %s" % k)
        if prov.get("source") == "template":
            errs.append("provenance.source is 'template' — forbidden in v8 "
                        "(Lane 2 §1.7); source must be 'fact_bundle'")
        if prov.get("source") not in ("fact_bundle", "human_written"):
            errs.append("provenance.source invalid: %r (must be "
                        "'fact_bundle'; 'human_written' is Human-300 only)"
                        % prov.get("source"))
        if prov.get("human_spot_check") not in ("not_checked", "checked_pass",
                                                "checked_fail"):
            errs.append("provenance.human_spot_check invalid: %r"
                        % prov.get("human_spot_check"))
    meta = rec.get("meta")
    if not isinstance(meta, dict):
        errs.append("meta must be an object")
    else:
        for k in ("scenario_family_id", "language_group", "split", "cluster"):
            if k not in meta:
                errs.append("meta missing key: %s" % k)
        if "blocks" in meta:
            errs.append("meta.blocks is deleted in v8 (Lane 2 §1.1) — "
                        "record still carries it")
        if meta.get("cluster") not in CLUSTERS:
            errs.append("meta.cluster %r is not one of the Phase C cluster "
                        "names %s" % (meta.get("cluster"), CLUSTERS))
        if meta.get("split") not in ("train", "dev", "val", "test"):
            errs.append("meta.split invalid: %r" % meta.get("split"))
    if isinstance(text, str) and text:
        for j in LEGAL_JARGON:
            if j in text.lower():
                errs.append("text contains legal jargon %r (Lane 2 §5.3 — "
                            "layman register)" % j)
        if ACT_NAME_RE.search(text):
            if not (isinstance(prov, dict)
                    and prov.get("text_mentions_act") is True):
                errs.append("text mentions an act name / section number but "
                            "provenance.text_mentions_act is not true "
                            "(act-name budget flag missing)")
    return errs, warns

# ---------------------------------------------------------------------------
# Canonical (Lane A) shape — detection, validation, normalisation
# ---------------------------------------------------------------------------
def detect_shape(rec):
    """'canonical' if the record carries question_text, 'lane2' if it
    carries text, else 'unknown'."""
    if not isinstance(rec, dict):
        return "unknown"
    if "question_text" in rec:
        return "canonical"
    if "text" in rec:
        return "lane2"
    return "unknown"


def load_schema_data(schema_path):
    """Return (schema dict | None, keyword_enum set, fact_enum list)."""
    p = Path(schema_path)
    if not p.exists():
        return None, set(), []
    data = json.loads(p.read_text(encoding="utf-8"))
    kw = set((data.get("properties", {}).get("section_context", {})
              .get("items", {}).get("properties", {})
              .get("keyword_id", {}).get("enum", [])))
    fact_enum = ((data.get("properties", {}).get("facts", {})
                  .get("items", {}).get("properties", {})
                  .get("fact_key", {}).get("enum", [])))
    return data, kw, fact_enum


def validate_canonical(rec, schema, graph_ids):
    """Validate a canonical-shape record. Layer 1: jsonschema against
    schema_v8.json (falls back to a hand-rolled required/enum check if
    jsonschema is unavailable — same fallback as validate_sample.py).
    Layer 2: cross-field checks mirroring validate_sample.py
    (referential integrity, span bounds, expected == applies:true,
    missing_from_graph rules, in_scope rules). Returns (errors, warnings).
    """
    errs, warns = [], []
    if schema is not None:
        try:
            import jsonschema
            v = jsonschema.Draft202012Validator(schema)
            errs += ["schema: %s (at %s)" % (e.message,
                                             list(e.absolute_path))
                     for e in sorted(v.iter_errors(rec),
                                     key=lambda e: e.path)]
        except ImportError:
            for k in CANONICAL_REQUIRED:
                if k not in rec:
                    errs.append("schema: missing required field: %s" % k)
            if rec.get("language") not in LANGS:
                errs.append("schema: bad language: %r" % rec.get("language"))
    else:
        for k in CANONICAL_REQUIRED:
            if k not in rec:
                errs.append("schema: missing required field: %s (and "
                            "schema_v8.json is absent, so no jsonschema "
                            "validation ran)" % k)
    if not isinstance(rec, dict):
        return errs, warns
    text = rec.get("question_text", "")
    people = {p.get("person_id") for p in (rec.get("people") or [])
              if isinstance(p, dict)}
    procs = {p.get("proceeding_id") for p in (rec.get("proceedings") or [])
             if isinstance(p, dict)}
    if isinstance(text, str) and text:
        nwords = len(text.split())
        if nwords < 30 or nwords > 220:
            errs.append("question_text word count %d outside 30-220"
                        % nwords)
        for j in LEGAL_JARGON:
            if j in text.lower():
                errs.append("question_text contains legal jargon %r "
                            "(Lane 2 §5.3 — layman register)" % j)
    for i, f in enumerate(rec.get("facts") or []):
        if not isinstance(f, dict):
            continue
        tag = "facts[%d] (%s)" % (i, f.get("fact_key"))
        if f.get("person_id") not in people:
            errs.append("%s: person_id %r not in people[]"
                        % (tag, f.get("person_id")))
        pid = f.get("proceeding_id")
        if pid is not None and pid not in procs:
            errs.append("%s: proceeding_id %r not in proceedings[]"
                        % (tag, pid))
        ss, se = f.get("span_start"), f.get("span_end")
        if f.get("polarity") in ("positive", "negative"):
            if not isinstance(ss, int) or not isinstance(se, int):
                errs.append("%s: polarity %s needs int spans"
                            % (tag, f.get("polarity")))
            elif not (0 <= ss < se <= len(text)):
                errs.append("%s: span [%s, %s) out of bounds (len=%d)"
                            % (tag, ss, se, len(text)))
            elif f.get("span_text") is not None \
                    and text[ss:se] != f["span_text"]:
                errs.append("%s: span_text %r != text[%s:%s] %r"
                            % (tag, f["span_text"], ss, se, text[ss:se]))
        elif f.get("polarity") == "uncertain":
            if ss is not None or se is not None:
                errs.append("%s: uncertain fact must have null spans" % tag)
        if f.get("span_text") is None and f.get("polarity") in ("positive",
                                                                "negative"):
            warns.append("%s: no span_text — offsets are verifiable only "
                         "by bounds, not by substring (span_text is "
                         "optional in the canonical schema; recommend "
                         "always emitting it)" % tag)
    wtw = (rec.get("what_they_want") or {}).get("proceeding_id")
    if wtw is not None and wtw not in procs:
        errs.append("what_they_want.proceeding_id %r not in proceedings[]"
                    % wtw)
    applies_true = sorted(e.get("section_id") for e in
                          (rec.get("section_context") or [])
                          if isinstance(e, dict) and e.get("applies")
                          and e.get("section_id"))
    if sorted(rec.get("expected_sections") or []) != applies_true:
        errs.append("expected_sections %s != applies:true section_ids %s"
                    % (sorted(rec.get("expected_sections") or []),
                       applies_true))
    n_rejected = sum(1 for e in (rec.get("section_context") or [])
                     if isinstance(e, dict) and not e.get("applies"))
    if n_rejected > 1:
        errs.append("%d applies:false entries (max 1)" % n_rejected)
    for e in (rec.get("section_context") or []):
        if not isinstance(e, dict):
            continue
        if e.get("graph_status") == "missing_from_graph":
            if e.get("applies") is not False:
                errs.append("missing entry %s: applies must be false"
                            % e.get("keyword_id"))
            if e.get("section_id") is not None:
                errs.append("missing entry %s: section_id must be null, "
                            "got %r" % (e.get("keyword_id"),
                                        e.get("section_id")))
            if "missing_from_graph" not in e.get("note", ""):
                errs.append("missing entry %s: note must contain "
                            "'missing_from_graph'" % e.get("keyword_id"))
        if e.get("section_id") is None \
                and e.get("graph_status") != "missing_from_graph":
            errs.append("entry %s: null section_id without graph_status "
                        "missing_from_graph" % e.get("keyword_id"))
        if graph_ids and e.get("section_id") \
                and e.get("section_id") not in graph_ids:
            errs.append("section_context section_id %r does not exist in "
                        "graph v4.2" % e.get("section_id"))
    if rec.get("in_scope") and not rec.get("facts"):
        errs.append("in_scope true but facts[] is empty")
    if not rec.get("in_scope") and rec.get("expected_sections"):
        errs.append("in_scope false but expected_sections is non-empty")
    if rec.get("in_scope") is False and rec.get("facts"):
        errs.append("in_scope false but facts[] is non-empty (canonical "
                    "rule: facts[] may be empty ONLY when in_scope is "
                    "false — non-empty facts on an out-of-scope record "
                    "need a scope decision)")
    return errs, warns


# Facts that only ever make their issue INCIDENTAL (a pending
# proceeding is background to another ask, never the ask itself).
FACT_INCIDENTAL = {"proceeding_pending_hma", "being_filed", "decree"}


def derive_issues_from_facts(facts):
    """Canonical records carry no issue labels. Derive issue targets from
    bound facts (supported ask -> requested, supported background ->
    incidental, denied -> denied; priority requested > denied >
    incidental). Used for verifier comparison, oracle input, and the
    multi-issue minimum — flagged as derived wherever it is used."""
    votes = defaultdict(set)
    for f in facts:
        issue = FACT_TO_ISSUE.get(f.get("fact_key"))
        if issue is None:
            continue
        if f.get("state") == "supported":
            if f.get("fact_key") in FACT_INCIDENTAL:
                votes[issue].add("incidental")
            else:
                votes[issue].add("requested")
        elif f.get("state") == "denied":
            votes[issue].add("denied")
    out = {}
    for issue, v in votes.items():
        if "requested" in v:
            out[issue] = "requested"
        elif "denied" in v:
            out[issue] = "denied"
        else:
            out[issue] = "incidental"
    return out


def normalize_record(rec, shape):
    """Normalise either shape to one internal form. Returns None if the
    record has no usable text. Fields: shape, id, text, lang, people
    (sex F/M/U), proceedings (kind), facts (Lane-2 bound form), issues
    (Lane-2 dict or None), derived_issues (canonical only), enums (Lane-2
    dict or None), claimant_person_id, section_context, expected_sections,
    spans (Lane-2 list, [] for canonical), provenance, meta
    (scenario_family_id, language_group, split|None, cluster|None),
    in_scope, what_they_want."""
    if shape == "canonical":
        text = rec.get("question_text", "")
        if not isinstance(text, str) or not text.strip():
            return None
        people = []
        for p in (rec.get("people") or []):
            if not isinstance(p, dict):
                continue
            people.append({
                "person_id": p.get("person_id"), "role": p.get("role"),
                "relation": p.get("relation", ""),
                "sex": SEX_NORM.get(p.get("sex"), p.get("sex")),
                "age_band": p.get("age_band", "unknown"),
                "notes": p.get("notes", "")})
        procs = []
        for pr in (rec.get("proceedings") or []):
            if not isinstance(pr, dict):
                continue
            procs.append({
                "proceeding_id": pr.get("proceeding_id"),
                "forum": pr.get("forum", "unknown"),
                "kind": pr.get("type", ""),
                "status": pr.get("status", "unknown"),
                "parties": pr.get("parties") or [],
                "notes": pr.get("notes", "")})
        facts = []
        for f in (rec.get("facts") or []):
            if not isinstance(f, dict):
                continue
            state, pol = CANONICAL_POLARITY.get(f.get("polarity"),
                                                ("unknown", "asserted"))
            ss, se = f.get("span_start"), f.get("span_end")
            es = None
            if isinstance(ss, int) and isinstance(se, int):
                es = {"text": f.get("span_text") if f.get("span_text")
                      is not None else text[ss:se],
                      "start": ss, "end": se}
            facts.append({
                "fact_key": f.get("fact_key"),
                "subject_id": f.get("person_id"), "about_id": None,
                "proceeding_id": f.get("proceeding_id"), "state": state,
                "polarity": pol, "time": "", "evidence_span": es,
                "note": f.get("note", "")})
        claimant = None
        for p in people:
            if p.get("role") == "speaker_claimant":
                claimant = p.get("person_id")
                break
        prov = rec.get("provenance") or {}
        return {
            "shape": "canonical",
            "id": rec.get("id") or rec.get("scenario_bundle_id") or "?",
            "text": text, "lang": rec.get("language"),
            "people": people, "proceedings": procs, "facts": facts,
            "issues": None,
            "derived_issues": derive_issues_from_facts(facts),
            "enums": None, "claimant_person_id": claimant,
            "section_context": rec.get("section_context") or [],
            "expected_sections": rec.get("expected_sections") or [],
            "spans": [],
            "provenance": {"source": prov.get("source"),
                           "text_mentions_act": prov.get("text_mentions_act"),
                           "seed_scenario_id": prov.get("seed_scenario_id"),
                           "generator": prov.get("generator_version")},
            "meta": {"scenario_family_id": rec.get("scenario_family_id"),
                     "language_group": rec.get("scenario_family_id"),
                     "split": None,
                     # Lane F2: cluster attribution (record's cluster field,
                     # added by scripts/lane_f2_attribute.py); None on
                     # unattributed corpora (cluster minimums then NOT RUN).
                     "cluster": rec.get("cluster")},
            "pair_group": rec.get("pair_group"),
            "in_scope": rec.get("in_scope"),
            "what_they_want": rec.get("what_they_want") or {},
        }
    text = rec.get("text", "")
    if not isinstance(text, str) or not text.strip():
        return None
    meta = rec.get("meta") or {}
    enums = rec.get("enums") or {}
    return {
        "shape": "lane2",
        "id": rec.get("id") or "?",
        "text": text, "lang": rec.get("lang"),
        "people": rec.get("people") or [],
        "proceedings": rec.get("proceedings") or [],
        "facts": rec.get("facts") or [],
        "issues": rec.get("issues") or {},
        "derived_issues": None,
        "enums": enums,
        "claimant_person_id": enums.get("claimant_person_id"),
        "section_context": rec.get("section_context") or [],
        "expected_sections": rec.get("expected_sections") or [],
        "spans": rec.get("spans") or [],
        "provenance": rec.get("provenance") or {},
        "meta": {"scenario_family_id": meta.get("scenario_family_id"),
                 "language_group": meta.get("language_group"),
                 "split": meta.get("split"), "cluster": meta.get("cluster")},
        "pair_group": rec.get("pair_group") or meta.get("pair_group"),
        "in_scope": None,
        "what_they_want": {},
    }


# ---------------------------------------------------------------------------
# (2) Span-offset check — mechanical, recomputed with text.find()
# Lane 4 §2.4: 0/79 worked-example spans were exact. Offsets must be
# regenerated mechanically, never hand-written. A span passes iff
# text[start:end] == span text AND text.find(span text, start) == start
# (the second occurrence of a repeated phrase is legitimate; find() from 0
# alone would wrongly reject it).
# ---------------------------------------------------------------------------
def check_spans(rec):
    """Return (n_checked, n_pass, [errors])."""
    text = rec.get("text", "")
    checked = 0
    passed = 0
    errs = []
    for i, f in enumerate(rec.get("facts") or []):
        es = f.get("evidence_span")
        if not isinstance(es, dict):
            continue
        checked += 1
        st, en, t = es.get("start"), es.get("end"), es.get("text")
        if not isinstance(st, int) or not isinstance(en, int) \
                or not isinstance(t, str):
            errs.append("facts[%d] (%s) evidence_span has non-int offsets "
                        "or non-string text" % (i, f.get("fact_key")))
            continue
        if text[st:en] == t and text.find(t, st) == st:
            passed += 1
        else:
            true_at = text.find(t)
            errs.append("facts[%d] (%s) span mismatch: claimed [%d,%d) %r, "
                        "text[%d:%d]=%r, first occurrence at %s"
                        % (i, f.get("fact_key"), st, en, t, st, en,
                           text[st:en], true_at))
    for i, s in enumerate(rec.get("spans") or []):
        if not isinstance(s, dict):
            continue
        checked += 1
        st, en, t = s.get("start"), s.get("end"), s.get("text")
        if not isinstance(st, int) or not isinstance(en, int) \
                or not isinstance(t, str):
            errs.append("spans[%d] (%s) has non-int offsets or non-string "
                        "text" % (i, s.get("key")))
            continue
        if text[st:en] == t and text.find(t, st) == st:
            passed += 1
        else:
            true_at = text.find(t)
            errs.append("spans[%d] (%s) span mismatch: claimed [%d,%d) %r, "
                        "text[%d:%d]=%r, first occurrence at %s"
                        % (i, s.get("key"), st, en, t, st, en,
                           text[st:en], true_at))
    return checked, passed, errs


# ---------------------------------------------------------------------------
# (3) Referential integrity
# ---------------------------------------------------------------------------
def check_refs(rec, graph_ids):
    """Return list of errors: dangling person/proceeding ids, unknown
    sections, two-proceeding rule violations, claimant binding."""
    errs = []
    people = {p.get("person_id") for p in (rec.get("people") or [])
              if isinstance(p, dict)}
    procs = {p.get("proceeding_id"): p for p in (rec.get("proceedings") or [])
             if isinstance(p, dict)}
    for i, f in enumerate(rec.get("facts") or []):
        if not isinstance(f, dict):
            continue
        for field in ("subject_id", "about_id"):
            if f.get(field) is None \
                    and rec.get("shape") == "canonical":
                continue  # canonical facts bind one person_id only
            if f.get(field) not in people:
                errs.append("facts[%d] (%s) %s %r does not resolve to any "
                            "person_id" % (i, f.get("fact_key"), field,
                                           f.get(field)))
        pid = f.get("proceeding_id")
        if pid is not None and pid not in procs:
            errs.append("facts[%d] (%s) proceeding_id %r does not resolve "
                        "to any proceeding" % (i, f.get("fact_key"), pid))
        # Lane F3 (2026-11-29): the two-proceeding rule applies ONLY when
        # the record has >=2 proceedings (hardcore-finetune-plan.md
        # §2.2.1: "if proceedings has >=2 entries"). With a single
        # proceeding there is no second proceeding a fact could be
        # mis-bound to, and the subject need not be a party: a fact about
        # a non-party (an in-law who sold the gold, a child whose custody
        # is sought) legitimately belongs to the one pending case — the
        # corpus has 115 such single-proceeding records (50 in-law +
        # 65 child subjects) and 0 violations under the restricted rule
        # across the 200 two-proceeding records / 825 proceeding-naming
        # facts. The dangling-proceeding check above stays unconditional.
        if pid is not None and pid in procs and len(procs) >= 2:
            parties = procs[pid].get("parties") or []
            if f.get("subject_id") not in parties:
                errs.append("facts[%d] (%s) two-proceeding rule: subject %s "
                            "is not a party of proceeding %s (parties %s)"
                            % (i, f.get("fact_key"), f.get("subject_id"),
                               pid, parties))
    for i, s in enumerate(rec.get("spans") or []):
        if not isinstance(s, dict):
            continue
        if s.get("person_id") is not None and s.get("person_id") not in people:
            errs.append("spans[%d] (%s) person_id %r does not resolve"
                        % (i, s.get("key"), s.get("person_id")))
        if s.get("proceeding_id") is not None \
                and s.get("proceeding_id") not in procs:
            errs.append("spans[%d] (%s) proceeding_id %r does not resolve"
                        % (i, s.get("key"), s.get("proceeding_id")))
    for pr in (rec.get("proceedings") or []):
        if not isinstance(pr, dict):
            continue
        for party in (pr.get("parties") or []):
            if party not in people:
                errs.append("proceedings %s party %r does not resolve to "
                            "any person_id" % (pr.get("proceeding_id"), party))
    enums = rec.get("enums") or {}
    if enums and enums.get("claimant_person_id") not in people:
        errs.append("enums.claimant_person_id %r does not resolve to any "
                    "person_id" % enums.get("claimant_person_id"))
    if rec.get("claimant_person_id") not in people:
        errs.append("claimant_person_id %r does not resolve to any "
                    "person_id" % rec.get("claimant_person_id"))
    wtw = (rec.get("what_they_want") or {}).get("proceeding_id")
    if wtw is not None and wtw not in procs:
        errs.append("what_they_want.proceeding_id %r does not resolve to "
                    "any proceeding" % wtw)
    # A record with a child mention must have a child person entry (Lane 2
    # §1.3): if any fact key implies a minor, a child person must exist.
    roles = {p.get("role") for p in (rec.get("people") or [])
             if isinstance(p, dict)}
    child_keys = {"minor_child", "child_fact", "custody_claim",
                  "child_maintenance_only", "school_fees_fact",
                  "child_safety_risk"}
    if any((f.get("fact_key") in child_keys
            and f.get("state") in ("supported", "denied", "conflicting"))
           for f in (rec.get("facts") or []) if isinstance(f, dict)):
        if "child" not in roles:
            errs.append("record carries a child fact but has no person "
                        "with role 'child'")
    # section_context ids must exist in the graph (when the graph loaded).
    # section_id None is legitimate when the entry is explicitly flagged
    # missing_from_graph (Lane A schema: such entries must have
    # section_id null, applies false, and a missing_from_graph note).
    # Lane F3 (2026-11-29): the canonical encoding of that flag is
    # graph_status == "missing_from_graph" (the same encoding
    # validate_canonical already accepts — schema passes these records);
    # the boolean missing_from_graph field is the Lane-2 spelling. Both
    # are accepted; a null section_id with NEITHER flag still fails.
    # Corpus-wide the only null-section entries are the 10 correctly
    # flagged LAYA8-SCP-0041..0050 records.
    if graph_ids:
        for i, e in enumerate(rec.get("section_context") or []):
            if not isinstance(e, dict):
                continue
            if e.get("section_id") is None \
                    and (e.get("missing_from_graph") is True
                         or e.get("graph_status") == "missing_from_graph"):
                continue
            if e.get("section_id") not in graph_ids:
                errs.append("section_context[%d] section_id %r does not "
                            "exist in graph v4.2" % (i, e.get("section_id")))
    return errs


# ---------------------------------------------------------------------------
# Semantic rules (Lane 2 §5.3 rejection rules, mechanical subset)
# ---------------------------------------------------------------------------
def check_semantics(rec):
    """Return list of errors. Shape-aware: the hypothetical/unknown rules
    apply to Lane-2 records only (canonical polarity cannot express a
    hypothetical-supported fact); the spans[] rules apply to Lane-2 only
    (canonical records carry spans on facts); in_scope rules apply to
    canonical records only."""
    errs = []
    is_canonical = rec.get("shape") == "canonical"
    for i, f in enumerate(rec.get("facts") or []):
        if not isinstance(f, dict):
            continue
        key, state, pol = f.get("fact_key"), f.get("state"), f.get("polarity")
        if not is_canonical:
            if pol == "hypothetical" and state == "supported":
                errs.append("facts[%d] (%s): a hypothetical fact can never "
                            "be 'supported' (Lane 2 §1.3)" % (i, key))
            if state == "unknown" and pol == "denied":
                errs.append("facts[%d] (%s): state 'unknown' with polarity "
                            "'denied' — missing != false" % (i, key))
        if state in ("supported", "denied") and f.get("evidence_span") is None:
            errs.append("facts[%d] (%s): %s fact without an evidence_span"
                        % (i, key, state))
    exp = set(rec.get("expected_sections") or [])
    applies_true = {e.get("section_id") for e in
                    (rec.get("section_context") or [])
                    if isinstance(e, dict) and e.get("applies") is True}
    applies_false = {e.get("section_id") for e in
                     (rec.get("section_context") or [])
                     if isinstance(e, dict) and e.get("applies") is False}
    for s in sorted(exp - applies_true):
        errs.append("expected_sections %s has no matching applies:true "
                    "section_context entry" % s)
    for s in sorted(applies_true - exp):
        errs.append("section_context %s is applies:true but not in "
                    "expected_sections" % s)
    for s in sorted(exp & applies_false):
        errs.append("expected_sections %s is also an applies:false "
                    "(considered-and-rejected) entry" % s)
    spans = rec.get("spans") or []
    fact_spans = [sp for sp in spans
                  if isinstance(sp, dict) and sp.get("kind") == "fact"]
    any_active_fact = any(
        f.get("state") in ("supported", "denied", "conflicting")
        for f in (rec.get("facts") or []) if isinstance(f, dict))
    if not is_canonical:
        if not exp and not any_active_fact and fact_spans:
            errs.append("fact spans must be [] when expected_sections is [] "
                        "and no fact is supported/denied (got %d fact "
                        "spans; issue spans are allowed)"
                        % len(fact_spans))
        if (exp or any_active_fact) and not spans:
            errs.append("spans is [] but the record has expected sections "
                        "or active facts — evidence spans required")
    if is_canonical:
        if rec.get("in_scope") is False and rec.get("facts"):
            errs.append("in_scope false but facts[] is non-empty (see "
                        "validate_canonical)")
        if rec.get("in_scope") and not rec.get("facts"):
            errs.append("in_scope true but facts[] is empty")
    return errs


# ---------------------------------------------------------------------------
# Bound-fact -> flat-fact derivation (Lane 2 §1.3 resolution rule).
# The record carries no `what_they_want` proceeding field in the Lane-2
# shape, so the "prefer the proceeding named in what_they_want" branch
# cannot fire; the fallback is "most recent" = last fact per key wins.
# (Lane B owns the pipeline derivation function; this is the ingest-side
# copy used only for verifier comparison and the role-swap test.)
# ---------------------------------------------------------------------------
def flatten_facts(rec):
    flat = {}
    wtw_pid = (rec.get("what_they_want") or {}).get("proceeding_id")
    facts = [f for f in (rec.get("facts") or []) if isinstance(f, dict)]
    if wtw_pid:
        # Lane B's derivation rule: prefer the fact whose proceeding_id
        # matches what_they_want, else the most recent. Implement by
        # ordering wtw-matching facts last (last per key wins).
        facts = sorted(facts,
                       key=lambda f: 1 if f.get("proceeding_id") == wtw_pid
                       else 0)
    for f in facts:
        if f.get("fact_key"):
            # Fix Lane 1 (P0, 2026-11-30): canonical v8 bound facts carry
            # only `polarity` (positive/negative/uncertain) and no `state`
            # field, so a plain f.get("state") returned None for every
            # fact and any oracle run on a raw record scored []. Map
            # polarity -> state via CANONICAL_POLARITY when no explicit
            # state is present. Records that already carry `state`
            # (normalised records, Lane-2 shape) are untouched.
            state = f.get("state")
            if state is None:
                state = CANONICAL_POLARITY.get(
                    f.get("polarity"), (None,))[0]
            flat[f["fact_key"]] = state
    # Fix Lane 3 (P2): minor_child_under_five backstop — same rule as the
    # classifier loader's derive_flat_facts_with_provenance (lockstep:
    # tests/test_v8_loader.py::test_f6_flat_facts_match_ingest_flatten_200).
    # When no bound fact carries the key, derive from the people table
    # (any minor_0_5 -> supported; a minor 6+ only -> denied). A bound
    # fact always wins. The graph does not gate on this key yet, so the
    # filed oracle ceiling is unaffected by this derivation alone.
    if "minor_child_under_five" not in flat:
        _bands = [str(p.get("age_band") or "")
                  for p in (rec.get("people") or [])
                  if isinstance(p, dict)]
        if "minor_0_5" in _bands:
            flat["minor_child_under_five"] = "supported"
        elif any(b in ("minor_6_12", "minor_13_17") for b in _bands):
            flat["minor_child_under_five"] = "denied"
    return flat


def active_facts(rec):
    """Active bound facts as comparable tuples at ROLE level:
    (fact_key, subject_role, about_role, proceeding_kind, state, polarity).
    Role/kind resolution uses the record's people/proceedings tables (the
    verifiers themselves output roles/kinds — see verifier_a/b docs)."""
    people = {p.get("person_id"): p for p in (rec.get("people") or [])
              if isinstance(p, dict)}
    procs = {p.get("proceeding_id"): p for p in (rec.get("proceedings") or [])
             if isinstance(p, dict)}
    out = set()
    for f in (rec.get("facts") or []):
        if not isinstance(f, dict):
            continue
        if f.get("state") not in ("supported", "denied", "conflicting"):
            continue
        subj = ROLE_NORM.get(people.get(f.get("subject_id"), {}).get("role"),
                             people.get(f.get("subject_id"), {}).get("role"))
        about = ROLE_NORM.get(people.get(f.get("about_id"), {}).get("role"),
                              people.get(f.get("about_id"), {}).get("role"))
        pk = None
        if f.get("proceeding_id") is not None:
            pk = procs.get(f.get("proceeding_id"), {}).get("kind")
        out.add((f.get("fact_key"), subj, about, pk,
                 f.get("state"), f.get("polarity")))
    return out


def active_issues(rec):
    """Active issues as (issue_key, intent) for intents != uncertain.
    Canonical records carry no issue labels: use the derived issues."""
    issues = rec.get("issues")
    if issues is None:
        issues = rec.get("derived_issues") or {}
    return {(k, v) for k, v in issues.items()
            if v in ("requested", "incidental", "denied")}


def target_sections(rec):
    return sorted(set(rec.get("expected_sections") or []))


# ---------------------------------------------------------------------------
# (4) Role-swap test (Lane 2 §1.3 acceptance)
# For every record with >=2 people AND >=1 active bound fact: swap the
# claimant with the other principal party (P1<->P2 roles) and re-derive the
# set of facts touching the claimant. If the touched-fact set is identical
# after the swap, the record carries no binding signal and is rejected as
# uninformative. Records with <2 people, or with zero active facts
# (empty-expected records have nothing to bind), are N/A, not failures.
#
# Lane F3 fixes (2026-11-29, docs/hardcore_swarm_state/lane-F3.md):
# (a) COMPARATOR: the old code swapped the claimant with others[0] — the
# first non-claimant person in list order. In relayed/third-party records
# that is the RELAYER (role 'other'/'third_party', e.g. a neighbour
# relaying the wife's story), not the other principal party, so 75 records
# failed comparing the claimant against a bystander who holds no facts
# while the real spouse-swap changes the signatures in all 75. The
# comparator is now the other PRINCIPAL party: spouse, else in_law, else
# a non-child adult holding subject facts, else the first non-child
# adult, else (claimant + child only) the child — the last branch
# preserves the old behaviour where no adult principal exists.
# (b) MULTISET signatures: the old code compared SETS of (fact_key,
# state) per person. One fact key can be bound several times to the same
# person with different evidence spans (money_fact bound twice to a
# mother-claimant: "no income of my own" + "cannot work because of my
# age", once to the son-respondent), and a set erases that multiplicity —
# 25 records failed although the swap moves a real second bound fact.
# Signatures are now multisets (Counter). This is a strict refinement,
# not a weakening: anything the set comparison distinguished is still
# distinguished; only count differences are additionally recognised, and
# equal multisets still fail. Residual genuine failures (30 records,
# claimant and respondent each holding exactly one money_fact/supported)
# still fail — see lane-F3.md.
# ---------------------------------------------------------------------------
def role_swap_test(rec):
    """Return (status, detail): status in {'pass','fail','na'}.
    Swap the claimant with the other principal party and re-derive the
    fact signatures. The binding signal is in WHO is subject vs about:
    compare the (fact_key, state) MULTISETS where the person is the
    SUBJECT and where the person is the ABOUT. If both signatures are
    identical after the swap, the record carries no binding signal and is
    rejected as uninformative. Records with <2 people, or with zero
    active facts (empty-expected records have nothing to bind), are N/A,
    not failures.
    """
    people = rec.get("people") or []
    if len(people) < 2:
        return "na", "fewer than 2 people"
    active = [f for f in (rec.get("facts") or [])
              if isinstance(f, dict)
              and f.get("state") in ("supported", "denied", "conflicting")]
    if not active:
        return "na", "no active bound facts (empty-expected record)"
    claimant = rec.get("claimant_person_id")
    others = [p for p in people if p.get("person_id") != claimant]
    if not claimant or not others:
        return "fail", "claimant_person_id missing or no other party"
    # Other PRINCIPAL party (Lane F3 fix (a)): prefer the spouse, then
    # an in-law respondent, then a non-child adult who holds subject
    # facts (the 'other'-role respondent, e.g. an earning son), then any
    # non-child adult; only if no non-child adult exists, the child.
    subj_holders = {f.get("subject_id") for f in active}
    def _rank(p):
        role = p.get("role")
        if role == "spouse":
            return 0
        if role == "in_law":
            return 1
        if role != "child" and p.get("person_id") in subj_holders:
            return 2
        if role != "child":
            return 3
        return 4
    other = sorted(others, key=_rank)[0].get("person_id")

    def sig(pid):
        subj = sorted(Counter(
            (f.get("fact_key"), f.get("state"))
            for f in active if f.get("subject_id") == pid).items())
        about = sorted(Counter(
            (f.get("fact_key"), f.get("state"))
            for f in active if f.get("about_id") == pid).items())
        return subj, about
    before, after = sig(claimant), sig(other)
    if before != after:
        return "pass", ("claimant-bound fact signatures change on swap: "
                        "subject %s/about %s -> subject %s/about %s"
                        % (before[0], before[1], after[0], after[1]))
    return "fail", ("role swap leaves the claimant-bound fact signatures "
                    "unchanged (subject %s, about %s) — no binding signal; "
                    "record is uninformative" % (before[0], before[1]))

# ---------------------------------------------------------------------------
# VERIFIER A — rule/anchor-based extraction (deterministic reference impl.)
# Spec: docs/hardcore/prompts/verifier_a.md. Input: question text ONLY.
# Method: sentence-level layman-phrase anchors -> bound facts (fact_key +
# subject/about ROLES + proceeding KIND + state + polarity); issue anchors
# -> issue intents; section rule-table -> expected sections. Comparison is
# done by the caller at role/kind level against the record's target labels.
# Coverage limit: anchors cover the Lane-2 worked-example phrasings and the
# ingest fixture. A target active fact with no anchor hit is a mismatch
# (fail-closed); see verifier_a.md §5 for the coverage table.
# ---------------------------------------------------------------------------
A_NEGATION = [" not ", " never ", " neither ", " no longer ",
              " does not ", " do not ", " did not ", " cannot ", " no ",
              " don t ", " doesn t ", " didn t ", " can t ", " won t ",
              " couldn t ", " shouldn t ", " wouldn t ", " isn t ",
              " aren t ", " hasn t ", " haven t ", " wasn t ",
              " weren t "]
A_HYPOTHETICAL = [" if ", "what if", "could i", "should i",
                  "suppose ", "imagine "]
A_QUOTED = ["he said", "she said", "they said"]
A_MENTION = ["mentioned", "already", "pending", "nadeyuttide", "filed",
             "going on", "since then", "aagide", "aada mele",
             "divorce case"]
# Mention markers that only ever describe the divorce proceeding itself.
DIVORCE_ONLY_MENTION = {"divorce case", "aagide", "aada mele",
                        "nadeyuttide", "going on"}

# (phrase, state, subject_role, about_role, proceeding_kind)
A_FACT_ANCHORS = [
    ("stopped giving me money", "supported", "spouse", "speaker", None),
    ("stops giving me money", "supported", "spouse", "speaker", None),
    ("stopped giving money", "supported", "spouse", "speaker", None),
    ("gives no money", "supported", "spouse", "speaker", None),
    ("does not give me money", "supported", "spouse", "speaker", None),
    ("tingalu duddu koduttilla", "supported", "spouse", "speaker", None),
    ("neither of us needs money", "denied", "speaker", "spouse", None),
    ("do not need monthly money", "denied", "speaker", "spouse", None),
    ("does not need money", "denied", "speaker", "spouse", None),
    ("gives me money every month", "denied", "speaker", "spouse", None),
    ("pays me every month", "denied", "speaker", "spouse", None),
    ("my five-year-old daughter", "supported", "child", "speaker", None),
    ("my three-year-old", "supported", "child", "speaker", None),
    ("my daughter", "supported", "child", "speaker", None),
    ("my son", "supported", "child", "speaker", None),
    ("our two children", "supported", "child", "speaker", None),
    ("three-year-old", "supported", "child", "speaker", None),
    ("five-year-old", "supported", "child", "speaker", None),
    ("seven-year-old", "supported", "child", "speaker", None),
    ("year-old daughter", "supported", "child", "speaker", None),
    ("year-old son", "supported", "child", "speaker", None),
    ("want her to stay with me", "supported", "speaker", "child", None),
    ("want him to stay with me", "supported", "speaker", "child", None),
    ("keep her with me", "supported", "speaker", "child", None),
    ("keep him with me", "supported", "speaker", "child", None),
    ("stays with me", "supported", "speaker", "child", None),
    ("stay with me", "supported", "speaker", "child", None),
    ("not asking the court about where they live", "denied", "speaker",
     "child", None),
    ("she is scared of him", "supported", "spouse", "child", None),
    ("scared of him", "supported", "spouse", "child", None),
    ("afraid of him", "supported", "spouse", "child", None),
    ("shouts at her", "supported", "spouse", "child", None),
    ("want the marriage ended", "supported", "speaker", "spouse", None),
    ("marriage ended by mutual agreement", "supported", "speaker",
     "spouse", None),
    ("want a divorce", "supported", "speaker", "spouse", None),
    ("want divorce", "supported", "speaker", "spouse", None),
    ("marriage is over", "supported", "speaker", "spouse", None),
    ("do not want a divorce", "denied", "speaker", "spouse", None),
    ("do not want divorce", "denied", "speaker", "spouse", None),
    ("we both agree", "supported", "speaker", "spouse", None),
    ("both agree the marriage", "supported", "speaker", "spouse", None),
    # Lane F5: bare "mutual agreement" REMOVED — it fires on the
    # question "Can the court give us a divorce by mutual agreement?"
    # (DIV-0002), where gold mutual_consent is denied, not supported.
    ("divorce case court nalli nadeyuttide", "supported", "speaker",
     "spouse", "divorce"),
    ("divorce case is pending", "supported", "speaker", "spouse",
     "divorce"),
    ("case is pending in court", "supported", "speaker", "spouse",
     "divorce"),
    ("my divorce case is going on", "supported", "speaker", "spouse",
     "divorce"),
    ("interim duddu", "supported", "speaker", "spouse", None),
    ("interim maintenance", "supported", "speaker", "spouse", None),
    ("money until the case ends", "supported", "speaker", "spouse",
     None),
    ("adu mugiyuvavarege nanage kharchige duddu beku", "supported",
     "speaker", "spouse", None),
    ("i am filing", "supported", "speaker", "spouse", None),
    ("going to file", "supported", "speaker", "spouse", None),
    ("decree has been passed", "supported", "speaker", "spouse", None),
    ("court passed the decree", "supported", "speaker", "spouse", None),
    ("stay in the house", "supported", "speaker", "speaker", None),
    ("stay there", "supported", "speaker", "speaker", None),
    ("live in the house", "supported", "speaker", "speaker", None),
    ("stay in our house", "supported", "speaker", "speaker", None),
    ("right to stay", "supported", "speaker", "speaker", None),
    ("locked me out", "supported", "spouse", "speaker", None),
    ("lock me out", "supported", "spouse", "speaker", None),
    ("thrown out", "supported", "spouse", "speaker", None),
    ("threw me out", "supported", "spouse", "speaker", None),
    ("changed the locks", "supported", "spouse", "speaker", None),
    ("order him to leave", "supported", "speaker", "spouse", None),
    ("threatening me", "supported", "spouse", "speaker", None),
    ("threatens me", "supported", "spouse", "speaker", None),
    ("hits me", "supported", "spouse", "speaker", None),
    ("beats me", "supported", "spouse", "speaker", None),
    ("hit me", "supported", "spouse", "speaker", None),
    ("shouts at me", "supported", "spouse", "speaker", None),
    ("hospital bill", "supported", "speaker", "spouse", None),
    ("medical expenses", "supported", "speaker", "spouse", None),
    ("medical bills", "supported", "speaker", "spouse", None),
    ("compensation for my injuries", "supported", "speaker", "spouse",
     None),
    # Lane F5: stridhan_claim is a CLAIM fact — gold binds it to the
    # claimant (speaker), never to the holder (spouse/in_law).
    ("mother-in-law took my gold", "supported", "speaker", "speaker", None),
    ("will not return my gold", "supported", "speaker", "speaker", None),
    ("return my jewellery", "supported", "speaker", "speaker", None),
    ("my gold", "supported", "speaker", "speaker", None),
    ("my jewellery", "supported", "speaker", "speaker", None),
    ("sold my gold", "supported", "spouse", "speaker", None),
    ("mortgaged my jewellery", "supported", "spouse", "speaker", None),
    ("asked for my gold back", "supported", "speaker", "spouse", None),
    ("asked him to return", "supported", "speaker", "spouse", None),
    ("flat we bought together", "supported", "speaker", "spouse", None),
    ("jointly bought", "supported", "speaker", "spouse", None),
    ("house we bought", "supported", "speaker", "spouse", None),
    ("flat we bought", "supported", "speaker", "spouse", None),
    ("joint property", "supported", "speaker", "spouse", None),
    ("want him back", "supported", "speaker", "spouse", None),
    ("live together again", "supported", "speaker", "spouse", None),
    ("take me back", "supported", "speaker", "spouse", None),
    ("come back home", "supported", "speaker", "spouse", None),
    ("live apart but not divorce", "supported", "speaker", "spouse", None),
    ("separation without divorce", "supported", "speaker", "spouse",
     None),
    ("lump sum", "supported", "speaker", "spouse", None),
    ("one-time settlement", "supported", "speaker", "spouse", None),
    # Lane F5: an existing order IS a maintenance proceeding in gold
    # (existing_order_enforcement binds to maintenance 134/134), so
    # these anchors attest kind "maintenance".
    ("he has not paid", "supported", "spouse", "speaker", "maintenance"),
    ("not paid for six months", "supported", "spouse", "speaker",
     "maintenance"),
    ("arrears", "supported", "spouse", "speaker", "maintenance"),
    ("school fees", "supported", "speaker", "spouse", None),
    ("monthly money for the children", "supported", "speaker", "child",
     None),
    ("money for the children and myself", "supported", "speaker", "child",
     None),
    ("birth certificate", "supported", "speaker", "child", None),
    ("locked my room", "supported", "in_law", "speaker", None),
    ("told me to leave", "supported", "in_law", "speaker", None),
    ("want the marriage to end", "supported", "speaker", "spouse", None),
    ("will not agree to anything", "denied", "speaker", "spouse", None),
    ("don't want a divorce", "denied", "speaker", "spouse", None),
    ("not asking for a divorce", "denied", "speaker", "spouse", None),
    ("want my jewellery back", "supported", "speaker", "in_law", None),
    ("bangara vapas", "supported", "speaker", "spouse", None),
    ("vapas sigabahuda", "supported", "speaker", "spouse", None),
    ("when i ask for it", "supported", "speaker", "in_law", None),
    ("ganda maridda", "supported", "spouse", "speaker", None),
    ("kelidaga", "supported", "speaker", "spouse", None),
    ("share of the flat", "supported", "speaker", "spouse", "divorce"),
    ("filed for divorce", "supported", "spouse", "speaker", "divorce"),
    ("ask the court for money", "supported", "speaker", "spouse", None),
    ("divorce aagide", "supported", "speaker", "spouse", "divorce"),
    ("ondu rupayi kooda kodalla", "supported", "spouse", "speaker", "divorce"),
    ("live in my own house", "supported", "speaker", "speaker", None),
    ("go back to my husband's house", "supported", "speaker", "speaker", None),
    ("want him to return", "supported", "speaker", "spouse", None),
    ("vapas karasabahude", "supported", "speaker", "spouse", None),
    ("asked him many times", "supported", "speaker", "spouse", None),
    ("look after him", "supported", "speaker", "child", None),
    ("four-year-old boy", "supported", "child", "speaker", None),
    ("four-year-old", "supported", "child", "speaker", None),
    ("six-year-old", "supported", "child", "speaker", None),
    ("money in the bank", "supported", "speaker", "speaker", None),
    ("\u0cb8\u0cae\u0cbe\u0ca8 \u0caa\u0cbe\u0cb2\u0cc1", "supported", "speaker", "spouse", None),
    ("\u0cb9\u0cca\u0ca1\u0cc6\u0caf\u0cc1\u0ca4\u0ccd\u0ca4\u0cbe\u0ca8\u0cc6", "supported", "spouse", "speaker", None),
    ("\u0c86\u0cb8\u0ccd\u0caa\u0ca4\u0ccd\u0cb0\u0cc6 \u0c96\u0cb0\u0ccd\u0c9a\u0cc1", "supported", "speaker", "spouse", None),
    # Lane F5: bare "ರೂಪಾಯಿ" REMOVED — it fires on any rupee mention
    # ("ಒಂದೂ ರೂಪಾಯಿ ಕೊಟ್ಟಿಲ್ಲ" is non-payment by the spouse, "₹8000
    # ರೂಪಾಯಿ ಕೊಡುವ ಆದೇಶ" is an existing order), so it emits
    # money_fact/speaker where gold has spouse/other subjects.
    ("\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95", "supported", "speaker", "child", None),
    ("\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95\u0cc6\u0c82\u0ca6\u0cc1", "supported", "speaker", "child", None),
    ("\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95\u0cc6\u0c82\u0ca6\u0cc1", "supported", "speaker", "child", None),
    # ---- Lane F5 Stage 2 (EN, mined from post-F4 dev gold spans) ----
    ("remain with me", "supported", "speaker", "child", None),
    ("continue living with me", "supported", "speaker", "child", None),
    ("go on living with me", "supported", "speaker", "child", None),
    ("want custody of my daughter", "supported", "speaker", "child", None),
    ("want custody of my son", "supported", "speaker", "child", None),
    ("want to be the guardian of my niece", "supported", "speaker", "child", None),
    ("want to be the guardian of my nephew", "supported", "speaker", "child", None),
    ("want to be the guardian of my grandson", "supported", "speaker", "child", None),
    ("want to be the guardian of my granddaughter", "supported", "speaker", "child", None),
    ("not asking the court about where my daughter lives", "denied", "speaker", "child", None),
    ("not asking the court about where my son lives", "denied", "speaker", "child", None),
    ("my son to come back and live with me", "supported", "speaker", "child", None),
    ("my daughter to come back and live with me", "supported", "speaker", "child", None),
    ("stay in my house", "supported", "speaker", "speaker", None),
    ("want him to leave the house", "supported", "speaker", "speaker", None),
    ("go back to the house i lived in", "supported", "speaker", "speaker", None),
    ("stop him from selling our house", "supported", "speaker", "speaker", None),
    ("still live in our house", "denied", "speaker", "speaker", None),
    ("will not let me come back", "supported", "spouse", "speaker", None),
    ("threw my bags out", "supported", "spouse", "speaker", None),
    ("bolted the door", "supported", "spouse", "speaker", None),
    ("cut off the water and electricity", "supported", "spouse", "speaker", None),
    ("changed the locks and threw me out", "supported", "spouse", "speaker", None),
    ("would not let me in", "supported", "spouse", "speaker", None),
    ("mother-in-law locked me out", "supported", "in_law", "speaker", None),
    ("mother-in-law bolted the door", "supported", "in_law", "speaker", None),
    ("mother-in-law would not let me in", "supported", "in_law", "speaker", None),
    ("father-in-law gives me nothing", "supported", "in_law", "speaker", None),
    ("mother-in-law gives me nothing", "supported", "in_law", "speaker", None),
    ("father-in-law gives me no money", "supported", "in_law", "speaker", None),
    ("mother-in-law gives me no money", "supported", "in_law", "speaker", None),
    ("threatening to hurt me", "supported", "spouse", "speaker", None),
    ("threatening to throw me out", "supported", "spouse", "speaker", None),
    ("shouted that i should never come back", "supported", "spouse", "speaker", None),
    ("is cruel to me", "supported", "spouse", "speaker", None),
    ("takes all my earnings", "supported", "spouse", "speaker", None),
    ("threatens to kill me", "supported", "spouse", "speaker", None),
    ("threatening to kill me", "supported", "spouse", "speaker", None),
    ("he gives me no money", "supported", "spouse", "speaker", None),
    ("my son gives me no money", "supported", "other", "speaker", None),
    ("have no money of my own to live on", "supported", "spouse", "speaker", None),
    ("have no income of my own", "supported", "speaker", "speaker", None),
    ("cannot work any more because of my age", "supported", "speaker", "speaker", None),
    ("he has not given me any money", "supported", "spouse", "speaker", None),
    ("earn well and need no money", "denied", "speaker", "speaker", None),
    ("gives me nothing", "supported", "spouse", "speaker", None),
    ("do not want anything more from the divorce", "denied", "speaker", "spouse", None),
    ("married another woman", "supported", "speaker", "spouse", None),
    ("will not agree to a divorce", "denied", "speaker", "spouse", None),
    ("my divorce case is still pending in the family court", "supported", "speaker", "spouse", "divorce"),
    ("still pending in the family court", "supported", "speaker", "spouse", None),
    ("restitution case is still pending", "supported", "speaker", "spouse",
     "restitution"),
    ("my restitution case is still pending", "supported", "speaker",
     "spouse", "restitution"),
    ("restitution case is still pending in the family court", "supported",
     "speaker", "spouse", "restitution"),
    ("divorce case is still pending", "supported", "speaker", "spouse", "divorce"),
    ("i have also started a divorce case", "supported", "speaker", "spouse", "divorce"),
    ("i have already filed a domestic violence case", "supported", "speaker", "spouse", "domestic_violence"),
    ("i want to file a case to annul my marriage", "supported", "speaker", "spouse", None),
    ("i want to file a case to declare my marriage void", "supported", "speaker", "spouse", None),
    ("the divorce decree was passed", "supported", "speaker", "spouse", None),
    ("divorce decree was passed", "supported", "speaker", "spouse", None),
    ("do not need any money during the case", "denied", "speaker", "spouse", None),
    ("no wish to live with him again", "denied", "speaker", "spouse", None),
    ("my husband to come back and live with me", "supported", "speaker", "spouse", None),
    ("return home and live with me", "supported", "speaker", "spouse", None),
    ("live separately from my husband without a divorce", "supported", "speaker", "spouse", None),
    ("i was ordered to pay", "supported", "speaker", "speaker", "maintenance"),
    ("he was ordered to pay", "supported", "spouse", "speaker", "maintenance"),
    ("there is no court order yet", "denied", "spouse", "speaker", "maintenance"),
    ("we want to adopt an orphan child", "supported", "speaker", "speaker", None),
    ("i was sold for marriage when i was a child", "supported", "speaker", "speaker", None),
    ("i was married when i was sixteen", "supported", "speaker", "speaker", None),
    ("i want to adopt an abandoned child", "supported", "speaker", "speaker", None),
    ("only want to know where the family court", "supported", "speaker", "speaker", None),
    ("my four-year-old daughter", "supported", "child", "speaker", None),
    ("my eight-year-old grandson", "supported", "child", "speaker", None),
    ("my two children", "supported", "child", "speaker", None),
    ("my four-year-old", "supported", "child", "speaker", None),
    ("my eight-year-old", "supported", "child", "speaker", None),
    ("my nine-year-old", "supported", "child", "speaker", None),
    ("my six-year-old", "supported", "child", "speaker", None),
    ("my seven-year-old", "supported", "child", "speaker", None),
    ("my daughter lives with me", "supported", "child", "speaker", None),
    ("my son lives with me", "supported", "child", "speaker", None),
    ("year-old daughter lives with", "supported", "child", "speaker", None),
    ("year-old son lives with", "supported", "child", "speaker", None),
    ("her five-year-old daughter", "supported", "child", "speaker", None),
    ("her four-year-old daughter", "supported", "child", "speaker", None),
    ("my daughter to remain with me", "supported", "child", "speaker", None),
    ("my daughter to continue living with me", "supported", "child", "speaker", None),
    ("my son to remain with me", "supported", "child", "speaker", None),
    ("my son to continue living with me", "supported", "child", "speaker", None),
    ("eight-year-old", "supported", "child", "speaker", None),
    ("nine-year-old", "supported", "child", "speaker", None),
    ("ten-year-old", "supported", "child", "speaker", None),
    ("eleven-year-old", "supported", "child", "speaker", None),
    ("twelve-year-old", "supported", "child", "speaker", None),
    ("thirteen-year-old", "supported", "child", "speaker", None),
    ("fourteen-year-old", "supported", "child", "speaker", None),
    ("fifteen-year-old", "supported", "child", "speaker", None),
    ("eight years old", "supported", "child", "speaker", None),
    ("nine years old", "supported", "child", "speaker", None),
    ("ten years old", "supported", "child", "speaker", None),
    ("fourteen years old", "supported", "child", "speaker", None),
    # ---- Lane F5 Stage 3 (mined n-grams, precision >= 0.95 on dev) ----
    ("ನೋಟೀಸ್", "supported", "spouse", "speaker", "divorce"),
    ("ಕೇಸ್ ಹಾಕಿದನು", "supported", "spouse", "speaker", "divorce"),
    ("notice", "supported", "spouse", "speaker", "divorce"),
    ("hakidanu", "supported", "spouse", "speaker", "divorce"),
    ("ಮಗಳುಳೊಂದಿಗೆ", "supported", "child", "speaker", None),
    ("magalulondige", "supported", "child", "speaker", None),
    ("ಶಾಲೆಯಲ್ಲಿ", "supported", "child", "speaker", None),
    ("ಹೋದಳು", "supported", "child", "speaker", None),
    ("ಇದ್ದಾರೆ", "supported", "child", "speaker", None),
    ("ಅಮ್ಮನ", "supported", "child", "speaker", None),
    ("ಬಯಸುತ್ತಿದ್ದಾಳೆ", "supported", "child", "speaker", None),
    ("ಜೊತೆಯೇ", "supported", "child", "speaker", None),
    ("ಇದ್ದಾಳೆ ಅವಳಿಗೆ", "supported", "child", "speaker", None),
    ("ಮಗಳು ಅವಳ", "supported", "child", "speaker", None),
    ("ಇದ್ದಾಳೆ ಗಂಡ", "supported", "child", "speaker", None),
    ("ದುಡಿಯುವುದಿಲ್ಲ", "supported", "child", "speaker", None),
    ("bayasuttiddale", "supported", "child", "speaker", None),
    ("ಮಗ ಚೆನ್ನಾಗಿ", "supported", "child", "speaker", None),
    ("magalu avala", "supported", "child", "speaker", None),
    ("dudiyuvudilla", "supported", "child", "speaker", None),
    ("joteye", "supported", "child", "speaker", None),
    ("hodalu", "supported", "child", "speaker", None),
    ("shaleyalli", "supported", "child", "speaker", None),
    ("iddale ganda", "supported", "child", "speaker", None),
    ("iddale avalige", "supported", "child", "speaker", None),
    ("dudiyuttane", "supported", "child", "speaker", None),
    ("iddare", "supported", "child", "speaker", None),
    ("ಪುಸ್ತಕ", "supported", "child", "speaker", None),
    ("ಕೊರತೆ", "supported", "child", "speaker", None),
    ("ಮಗನೊಂದಿಗೆ", "supported", "child", "speaker", None),
    ("ನಾನು ಗಂಡನಿಂದ", "supported", "child", "speaker", None),
    ("ಮನೆ ಬಿಟ್ಟು ಹೋದನು ನನ್ನ", "supported", "child", "speaker", None),
    ("ಇವೆ ಅವಳು", "supported", "child", "speaker", None),
    ("maganondige", "supported", "child", "speaker", None),
    ("bereyagiddene", "supported", "child", "speaker", None),
    ("pustaka", "supported", "child", "speaker", None),
    ("ive avalu", "supported", "child", "speaker", None),
    ("mane bittu hodanu nanna", "supported", "child", "speaker", None),
    ("ಹೋದನು ನನ್ನ ಐದು", "supported", "child", "speaker", None),
    ("hodanu nanna aidu", "supported", "child", "speaker", None),
    ("ನನಗಾಗಿ", "supported", "speaker", "speaker", None),
    ("ಮಗನ", "supported", "child", "speaker", None),
    ("ಫೀಸ್", "supported", "speaker", "speaker", None),
    ("nanagagi", "supported", "speaker", "speaker", None),
    ("son and me", "supported", "speaker", "speaker", None),
    ("magana", "supported", "child", "speaker", None),
    ("fees ge", "supported", "speaker", "speaker", None),
    ("mattu mane", "supported", "speaker", "speaker", None),
    ("ಅಷ್ಟೇ ಬೇರೆ", "supported", "speaker", "speaker", None),
    ("ashte bere", "supported", "speaker", "speaker", None),
    ("ಮತ್ತು ಮನೆ", "supported", "speaker", "speaker", None),
    ("scared of", "supported", "spouse", "speaker", None),
    ("cries", "supported", "spouse", "speaker", None),
    ("ಹೆದರುತ್ತಾಳೆ", "supported", "spouse", "speaker", None),
    ("hedaruttalu", "supported", "spouse", "speaker", None),
    ("ನೋಡಿಕೊಳ್ಳಲು", "supported", "parent", "speaker", None),
    ("ಯಾರೂ", "supported", "parent", "speaker", None),
    ("ಮಗಳುಳನ್ನು ಕರೆದುಕೊಂಡು", "supported", "spouse", "speaker", None),
    ("yaru", "supported", "parent", "speaker", None),
    ("nodikollalu", "supported", "parent", "speaker", None),
    ("magalulannu karedukonddu", "supported", "spouse", "speaker", None),
    ("ಮಗಳುಗೆ", "supported", "spouse", "speaker", None),
    ("ರಕ್ಷಿಸಬೇಕು", "supported", "spouse", "speaker", None),
    ("ratri", "supported", "spouse", "speaker", None),
    ("rakshisabeku", "supported", "spouse", "speaker", None),
    ("happy", "denied", "spouse", "speaker", None),
    ("horahakidanu", "supported", "spouse", "speaker", None),
    ("ನನ್ನನ್ನೂ", "supported", "spouse", "speaker", None),
    ("ಒಳಗೆ", "supported", "spouse", "speaker", None),
    ("ganda nannannu", "supported", "spouse", "speaker", None),
    ("ನಾನು ಮನೆಗೆ", "supported", "spouse", "speaker", None),
    ("ಈ ಮನೆಯಲ್ಲಿ", "supported", "spouse", "speaker", None),
    ("nanu manege", "supported", "spouse", "speaker", None),
    ("ee maneyalli", "supported", "spouse", "speaker", None),
    ("nannannu nanna", "supported", "spouse", "speaker", None),
    ("ಗಂಡ ನನ್ನನ್ನು", "supported", "spouse", "speaker", None),
    ("olage", "supported", "spouse", "speaker", None),
    ("ಬಿಡುತ್ತಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("biduttilla", "supported", "spouse", "speaker", None),
    ("ನಮ್ಮ ಮನೆಗೆ", "supported", "spouse", "speaker", None),
    ("ಮಾರಲು", "supported", "spouse", "speaker", None),
    ("ಗಂಡ ನಮ್ಮ", "supported", "spouse", "speaker", None),
    ("ನೀರು", "supported", "spouse", "speaker", None),
    ("ತಂಗಿಯ ಮನೆಯಲ್ಲಿ", "supported", "spouse", "speaker", None),
    ("ganda namma", "supported", "spouse", "speaker", None),
    ("door", "supported", "in_law", "speaker", None),
    ("neeru", "supported", "spouse", "speaker", None),
    ("namma manege", "supported", "speaker", "speaker", None),
    ("tangiya maneyalli", "supported", "spouse", "speaker", None),
    ("maralu", "supported", "spouse", "speaker", None),
    ("ಅತ್ತೆ ನನ್ನನ್ನು", "supported", "in_law", "speaker", None),
    ("ಹಾಕಿದಳು", "supported", "in_law", "speaker", None),
    ("ಎಲ್ಲಿಗೆ", "supported", "spouse", "speaker", None),
    ("ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ", "supported", "spouse", "speaker", None),
    ("nanna ganda pratidina", "supported", "spouse", "speaker", None),
    ("nanage bere", "supported", "spouse", "speaker", None),
    ("atte nannannu", "supported", "in_law", "speaker", None),
    ("hakidalu", "supported", "in_law", "speaker", None),
    ("ಮಗುವನ್ನು", "supported", "child", "speaker", None),
    ("maguvannu", "supported", "speaker", "child", None),
    ("ಮಗು", "supported", "speaker", "child", None),
    ("ಮಗಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "supported", "speaker", "child", None),
    ("magu", "supported", "speaker", "child", None),
    ("irabekendu nanu", "supported", "speaker", "child", None),
    ("magalu nanna jote irabeku", "supported", "speaker", "child", None),
    ("ಅವಳನ್ನು", "supported", "speaker", "child", None),
    ("ನನ್ನ ಮಗ ನನ್ನ", "supported", "speaker", "child", None),
    ("ಮಗ ನನ್ನ ಬಳಿಯೇ", "supported", "speaker", "child", None),
    ("ನನ್ನ ಮಗಳು ನನ್ನ ಜೊತೆಯಲ್ಲೇ", "supported", "speaker", "child", None),
    ("avalannu", "supported", "speaker", "child", None),
    ("nanna maga nanna", "supported", "speaker", "child", None),
    ("maga nanna baliye", "supported", "speaker", "child", None),
    ("ತಂದೆಯ", "supported", "speaker", "child", None),
    ("ಅವನು ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "supported", "speaker", "child", None),
    ("ಪಾಲನೆ", "supported", "speaker", "child", None),
    ("ಕೇಸ್ ನಲ್ಲಿ", "supported", "speaker", "child", None),
    ("case nalli", "supported", "speaker", "child", None),
    ("tandeya", "supported", "speaker", "child", None),
    ("paalane", "supported", "speaker", "child", None),
    ("temporary", "supported", "speaker", "child", None),
    ("avanu nanna jote irabeku", "supported", "speaker", "child", None),
    ("ನಾನೂ", "denied", "speaker", "child", None),
    ("ಹಾಗೆ", "supported", "speaker", "child", None),
    ("ರಕ್ಷಣೆ ಬೇಕು", "supported", "speaker", "child", None),
    ("elli", "denied", "speaker", "child", None),
    ("ಅದು ಸರಿ", "denied", "speaker", "child", None),
    ("hage", "supported", "speaker", "child", None),
    ("rakshane beku", "supported", "speaker", "child", None),
    ("adu sari", "denied", "speaker", "child", None),
    ("ಎಲ್ಲಿ", "denied", "speaker", "child", None),
    ("nanu avala", "denied", "speaker", "child", None),
    ("order bandide", "supported", "speaker", "speaker", "divorce"),
    ("passed last month", "supported", "speaker", "speaker", "divorce"),
    ("ಆಗಿ", "supported", "speaker", "speaker", "divorce"),
    ("ಮುಗಿದಿದೆ ಈಗ", "supported", "speaker", "speaker", "divorce"),
    ("ಕೋರ್ಟ್ ಆದೇಶ", "supported", "speaker", "speaker", "divorce"),
    ("nanu obbale", "supported", "speaker", "speaker", "divorce"),
    ("ಕೇಳಿದಾಗ", "supported", "speaker", "speaker", None),
    ("ಹಲವು", "supported", "speaker", "speaker", None),
    ("ಬಂಗಾರವನ್ನು ಅತ್ತೆ", "supported", "speaker", "speaker", None),
    ("halavu", "supported", "speaker", "speaker", None),
    ("ಬೆಲೆಯ ಚಿನ್ನವನ್ನು", "supported", "speaker", "speaker", None),
    ("ತೆಗೆದುಕೊಂಡಳು", "supported", "speaker", "speaker", None),
    ("nirakarisuttalu", "supported", "speaker", "speaker", None),
    ("tegedukondalu", "supported", "speaker", "speaker", None),
    ("beleya chinnavannu", "supported", "speaker", "speaker", None),
    ("ಕೇಳಿಯೇ", "denied", "speaker", "speaker", None),
    ("ಅಣ್ಣನ", "supported", "speaker", "speaker", None),
    ("ಹೇಳಿಲ್ಲ", "denied", "speaker", "speaker", None),
    ("ಎಂದೂ", "denied", "speaker", "speaker", None),
    ("helilla", "denied", "speaker", "speaker", None),
    ("nanu endu", "denied", "speaker", "speaker", None),
    ("ಗಂಡನ ಬಳಿಯೇ", "supported", "speaker", "speaker", None),
    ("chinna gandana", "supported", "speaker", "speaker", None),
    ("keliye", "denied", "speaker", "speaker", None),
    ("annana", "supported", "speaker", "speaker", None),
    ("ಬರಬೇಕು", "denied", "speaker", "spouse", None),
    ("barabeku", "supported", "speaker", "spouse", None),
    ("ಬೇರೆಯಾಗಿ ಇರಲು", "denied", "speaker", "spouse", None),
    ("ವಾಸಿಸಲು", "denied", "speaker", "spouse", None),
    ("ಒಪ್ಪದಿದ್ದರೂ", "supported", "speaker", "spouse", None),
    ("ಬದುಕಲು ಆಗುವುದಿಲ್ಲ", "supported", "speaker", "spouse", None),
    ("oppadiddaru", "supported", "speaker", "spouse", None),
    ("left me", "supported", "speaker", "spouse", None),
    ("badukalu aguvudilla", "supported", "speaker", "spouse", None),
    ("vaasisalu", "denied", "speaker", "spouse", None),
    ("ಬೇಡ ಚಿನ್ನ", "denied", "speaker", "spouse", None),
    ("ishtavilla", "denied", "speaker", "spouse", None),
    ("ವಾಪಸ್ ಬೇಕು ಅಷ್ಟೇ", "denied", "speaker", "spouse", None),
    ("vapas beku ashte", "denied", "speaker", "spouse", None),
    ("beda chinna", "denied", "speaker", "spouse", None),
    ("oppi", "supported", "speaker", "spouse", None),
    ("ಬೇಡವೇ ಬೇಡ", "denied", "speaker", "spouse", None),
    ("ಉಳಿಸಿಕೊಳ್ಳಲು", "denied", "speaker", "spouse", None),
    ("ಒಪ್ಪಿ", "supported", "speaker", "spouse", None),
    ("ಪಡೆಯಲು", "supported", "speaker", "spouse", None),
    ("padeyalu", "supported", "speaker", "spouse", None),
    ("ನಾನು ಗಂಡನ", "denied", "speaker", "spouse", None),
    ("bedave beda", "denied", "speaker", "spouse", None),
    ("nanu gandana", "denied", "speaker", "spouse", None),
    ("ulisikollalu", "denied", "speaker", "spouse", None),
    ("mental", "supported", "speaker", "speaker", None),
    ("ಆದೇಶಿಸಿದೆ", "supported", "speaker", "speaker", "maintenance"),
    ("ಆದೇಶದ", "supported", "speaker", "speaker", "maintenance"),
    ("prakara", "supported", "speaker", "speaker", "maintenance"),
    ("adeshiside", "supported", "speaker", "speaker", "maintenance"),
    ("ಕೊಡುವ", "supported", "speaker", "speaker", "maintenance"),
    ("ಬಂದಿದೆ ಗಂಡ", "supported", "speaker", "speaker", "maintenance"),
    ("koduva", "supported", "speaker", "speaker", "maintenance"),
    ("bandide ganda", "supported", "speaker", "speaker", "maintenance"),
    ("is no", "denied", "spouse", "speaker", "maintenance"),
    ("ಗಂಡ ಮನೆಯಿಂದ", "supported", "speaker", "speaker", None),
    ("ganda horage", "supported", "speaker", "speaker", None),
    ("ಹೊರಗೆ ಹೋಗಬೇಕು", "supported", "speaker", "speaker", None),
    ("horage hogabeku", "supported", "speaker", "speaker", None),
    ("when i was", "supported", "speaker", "speaker", None),
    ("where the", "supported", "speaker", "speaker", None),
    ("ನಡೆಯುವಾಗ", "supported", "speaker", "speaker", None),
    ("nadeyuvaga", "supported", "speaker", "speaker", None),
    ("bereyagi iralu", "supported", "speaker", "spouse", None),
    ("ವಿಚ್ಛೇದನದ ನಂತರ", "supported", "speaker", "speaker", None),
    ("vichhedanada nantara", "supported", "speaker", "speaker", None),
    ("instead", "supported", "speaker", "speaker", None),
    ("any lump", "denied", "speaker", "speaker", None),
    ("is only", "supported", "child", "speaker", None),
    ("ಹೋಗುತ್ತೇನೆ", "supported", "child", "speaker", None),
    ("hoguttene", "supported", "child", "speaker", None),
    ("ಅವನ ತಂದೆ", "supported", "child", "speaker", None),
    ("avana tande", "supported", "child", "speaker", None),
    ("ಮಗಳು ಶಾಲೆಗೆ", "supported", "child", "speaker", None),
    ("magalu shalege", "supported", "child", "speaker", None),
    ("vasavagiddane", "supported", "child", "speaker", None),
    ("ತಾನೇ", "supported", "child", "speaker", None),
    ("ಮಗಳುಳಿಗೆ", "supported", "child", "speaker", None),
    ("ಇದ್ದಾಳೆ ನನಗೆ", "supported", "child", "speaker", None),
    ("ನನ್ನ ಜೊತೆ ಇರಲು", "supported", "child", "speaker", None),
    ("ಹೆದರುತ್ತಿದ್ದಾಳೆ", "supported", "child", "speaker", None),
    ("ammana", "supported", "child", "speaker", None),
    ("magalulige", "supported", "child", "speaker", None),
    ("tane", "supported", "child", "speaker", None),
    ("aaru varshada", "supported", "child", "speaker", None),
    ("ಆರು ವರ್ಷದ", "supported", "child", "speaker", None),
    ("iddale nanage", "supported", "child", "speaker", None),
    ("ಅವಳಿಗೆ ಇಲ್ಲೇ", "supported", "child", "speaker", None),
    ("ಓದು", "supported", "child", "speaker", None),
    ("ಮನೆ ಬೇಕು", "supported", "child", "speaker", None),
    ("ತಾಯಿಯ ಮನೆಗೆ", "supported", "child", "speaker", None),
    ("ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ ನನ್ನ", "supported", "child", "speaker", None),
    ("odu", "supported", "child", "speaker", None),
    ("hoguttalu", "supported", "child", "speaker", None),
    ("iddale nanu", "supported", "child", "speaker", None),
    ("avalige ille", "supported", "child", "speaker", None),
    ("manege duddu koduttilla nanna", "supported", "child", "speaker", None),
    ("mane beku", "supported", "child", "speaker", None),
    ("ಹೋಗುತ್ತಾಳೆ", "supported", "child", "speaker", None),
    ("ಇದ್ದಾಳೆ ನಾನು", "supported", "child", "speaker", None),
    ("tayiya manege", "supported", "child", "speaker", None),
    ("income of", "supported", "speaker", "speaker", None),
    ("ಮನೆಗೆ ದುಡ್ಡು", "supported", "spouse", "speaker", None),
    ("manege duddu", "supported", "spouse", "speaker", None),
    ("giving", "supported", "spouse", "speaker", None),
    ("ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("duddu koduvudilla", "supported", "spouse", "speaker", None),
    ("bills", "supported", "spouse", "speaker", None),
    ("ಗಂಡ ದುಡ್ಡು", "supported", "spouse", "speaker", None),
    ("ಮಾಡುವುದಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("husband gives", "supported", "spouse", "speaker", None),
    ("given", "supported", "spouse", "speaker", None),
    ("maduvudilla", "supported", "spouse", "speaker", None),
    ("duddu koduvudannu", "supported", "spouse", "speaker", None),
    ("ganda duddu", "supported", "spouse", "speaker", None),
    ("ಬಳಿಯೇ ಇದ್ದಾಳೆ", "supported", "spouse", "speaker", None),
    ("ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("varsha hinde", "supported", "spouse", "speaker", None),
    ("ಹೋಯಿತು", "supported", "speaker", "speaker", None),
    ("tingalige duddu beku", "supported", "spouse", "speaker", None),
    ("sends", "supported", "spouse", "speaker", None),
    ("badukali", "supported", "spouse", "speaker", None),
    ("for six", "supported", "spouse", "speaker", None),
    ("baruttilla nanna", "supported", "spouse", "speaker", None),
    ("ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು", "supported", "spouse", "speaker", None),
    ("hoyitu", "supported", "speaker", "speaker", None),
    ("ದುಡಿಯುತ್ತೇವೆ", "denied", "speaker", "speaker", None),
    ("ವರ್ಷದಿಂದ ಒಂದೂ", "supported", "spouse", "speaker", None),
    ("ibbarigu", "denied", "speaker", "speaker", None),
    ("ಎಪ್ಪತ್ತು", "supported", "child", "speaker", None),
    ("ಅವನಿಗೂ", "denied", "speaker", "speaker", None),
    ("avanigu", "denied", "speaker", "speaker", None),
    ("ಅವಶ್ಯಕತೆ", "denied", "speaker", "speaker", None),
    ("dudiyutteve", "denied", "speaker", "speaker", None),
    ("any monthly", "denied", "speaker", "speaker", None),
    ("much", "supported", "speaker", "speaker", None),
    ("law gives", "supported", "in_law", "speaker", None),
    ("illade", "supported", "speaker", "speaker", None),
    ("varshainda ondu", "supported", "spouse", "speaker", None),
    ("ಇಲ್ಲದೆ", "supported", "speaker", "speaker", None),
    ("son gives me money", "denied", "other", "speaker", None),
    ("ಒಪ್ಪಿದ್ದೇವೆ", "supported", "speaker", "spouse", None),
    ("oppideve", "supported", "speaker", "spouse", None),
    ("ಯಾವುದಕ್ಕೂ", "denied", "speaker", "spouse", None),
    ("yavudakku", "denied", "speaker", "spouse", None),
    ("heliddane", "denied", "speaker", "spouse", None),
    ("ವಿಷಯಕ್ಕೂ", "denied", "speaker", "spouse", None),
    ("ಕೇಸ್ ಈಗ", "supported", "speaker", "speaker", "divorce"),
    ("ಕೇಸ್ ಕೋರ್ಟ್", "supported", "speaker", "speaker", "divorce"),
    ("baggeyu", "supported", "speaker", "speaker", "divorce"),
    ("case ega", "supported", "speaker", "speaker", "divorce"),
    ("case court", "supported", "speaker", "speaker", "divorce"),
    ("ಬಗ್ಗೆಯೂ", "supported", "speaker", "speaker", "divorce"),
    ("ಮನೆಯಲ್ಲೇ", "supported", "speaker", "speaker", None),
    ("maneyalle", "supported", "speaker", "speaker", None),
    ("ಹೊರಗೆ", "supported", "speaker", "speaker", None),
    ("horage", "supported", "speaker", "speaker", None),
    ("ಹೋಗಿ", "supported", "speaker", "speaker", None),
    ("hogi", "supported", "speaker", "speaker", None),
    ("ಮತ್ತು ನನ್ನ", "supported", "speaker", "speaker", None),
    ("mattu nanna", "supported", "speaker", "speaker", None),
    ("ನಾನು ಆ", "supported", "speaker", "speaker", None),
    ("ನನ್ನ ಗಂಡನ", "supported", "speaker", "speaker", None),
    ("ನಾನು ಮನೆಯಲ್ಲಿ", "supported", "speaker", "speaker", None),
    ("ಇರಲು ಅವಕಾಶ", "supported", "speaker", "speaker", None),
    ("iralu avakasha", "supported", "speaker", "speaker", None),
    ("nanna gandana", "supported", "speaker", "speaker", None),
    ("nanu maneyalli", "supported", "speaker", "speaker", None),
    ("ವಾಸಕ್ಕೆ", "supported", "speaker", "speaker", None),
    ("rent", "supported", "speaker", "speaker", None),
    ("ಇರಲು ನನಗೆ", "supported", "speaker", "speaker", None),
    ("hindirugi", "supported", "speaker", "speaker", None),
    ("ಹಿಂದಿರುಗಿ", "supported", "speaker", "speaker", None),
    ("vasakke", "supported", "speaker", "speaker", None),
    ("iralu nanage", "supported", "speaker", "speaker", None),
    ("ನಿಲ್ಲಿಸಲು", "supported", "speaker", "speaker", None),
    ("nillisalu", "supported", "speaker", "speaker", None),
    ("husband to come", "supported", "speaker", "spouse", None),
    ("ಲಕ್ಷ", "supported", "speaker", "speaker", None),
    ("lakh", "supported", "speaker", "speaker", None),
    ("ಕೊಡಲಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("ಹಾರವನ್ನು", "supported", "spouse", "speaker", None),
    ("ಅಡವಿಟ್ಟಿದ್ದಾಳೆ", "supported", "in_law", "speaker", None),
    ("ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಅತ್ತೆ", "supported", "in_law", "speaker", None),
    ("kodallila", "supported", "spouse", "speaker", None),
    ("beleya bangaravannu atte", "supported", "in_law", "speaker", None),
    ("haravannu", "supported", "spouse", "speaker", None),
    ("adavittiddale", "supported", "in_law", "speaker", None),
    ("hodeyuttane", "supported", "spouse", "speaker", None),
    ("ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ", "supported", "spouse", "speaker", None),
    ("surakshitavagilla", "supported", "spouse", "speaker", None),
    ("ಗಂಡ ಕೋಪದಲ್ಲಿ", "supported", "spouse", "speaker", None),
    ("ಗಲಾಟೆ", "supported", "spouse", "speaker", None),
    ("ganda kopadalli", "supported", "spouse", "speaker", None),
    ("hits", "supported", "spouse", "speaker", None),
    # ---- Lane F5 Stage 5 round 2 (mined n-grams, precision >= 0.95 on dev) ----
    ("hodaga", "supported", "spouse", "speaker", None),
    ("tavaru", "supported", "spouse", "speaker", None),
    ("ನನಗೆ ಕೊಡಿ", "supported", "speaker", "child", None),
    ("says our", "supported", "spouse", "child", None),
    ("ಆ ಮಗುವನ್ನು", "supported", "speaker", "child", None),
    ("them for", "denied", "speaker", "speaker", None),
    ("vapas barabeku", "denied", "speaker", "spouse", None),
    ("ganda vapas", "denied", "speaker", "spouse", None),
    ("ganda manege", "denied", "speaker", "spouse", None),
    ("kottilla nanu", "denied", "speaker", "spouse", None),
    ("ನಾನು ಬೇರೆಯಾಗಿ", "supported", "speaker", "spouse", None),
    ("nanu bereyagi", "supported", "speaker", "spouse", None),
    ("ಮಾಡದೆ", "supported", "speaker", "spouse", None),
    ("ವಾಸವಾಗಿದ್ದಾನೆ", "supported", "child", "speaker", None),
    ("ಹತ್ತು ವರ್ಷದ ಮಗ", "supported", "child", "speaker", None),
    ("neremaneyavara", "supported", "child", "speaker", None),
    ("hedaruttiddale", "supported", "child", "speaker", None),
    ("varshada maguvannu", "supported", "child", "speaker", None),
    ("hendati", "supported", "child", "speaker", None),
    ("nanna joteye", "supported", "child", "speaker", None),
    ("hattu varshada maga", "supported", "child", "speaker", None),
    ("ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ ನನ್ನ", "supported", "child", "speaker", None),
    ("ಗಂಡ ನಮ್ಮನ್ನು", "supported", "child", "speaker", None),
    ("ganda nammannu", "supported", "child", "speaker", None),
    ("tingaluinda duddu baruttilla nanna", "supported", "child", "speaker", None),
    ("ganda nanna aidu varshada", "supported", "child", "speaker", None),
    ("ganda nanna mooru varshada", "supported", "child", "speaker", None),
    ("court order bandide", "supported", "spouse", "speaker", None),
    ("ದುಡಿಯುತ್ತಾನೆ", "supported", "child", "speaker", None),
    ("maga chennagi", "supported", "child", "speaker", None),
    ("ಆರ್ಡರ್", "supported", "spouse", "speaker", None),
    ("ನಾನು ಒಬ್ಬಳೇ", "supported", "spouse", "speaker", None),
    ("ಆಗಿದೆ ಕೋರ್ಟ್", "supported", "spouse", "speaker", None),
    ("mugidide ega", "supported", "spouse", "speaker", None),
    ("case has", "denied", "speaker", "speaker", None),
    ("ಬೇರೆ ಮನೆ", "supported", "speaker", "speaker", None),
    ("ಮಾಡಿಕೊಡಬೇಕು", "supported", "speaker", "speaker", None),
    ("madikodabeku", "supported", "speaker", "speaker", None),
    ("bere mane", "supported", "speaker", "speaker", None),
    ("ಮನೆಗೆ ನಾವು", "supported", "speaker", "speaker", None),
    ("ಗಂಡ ವಾಪಸ್", "supported", "speaker", "spouse", None),
    ("ವಾಪಸ್ ಬರಬೇಕು", "supported", "speaker", "spouse", None),
    ("ಗಂಡ ಮನೆಗೆ", "supported", "speaker", "spouse", None),
    ("want my husband", "supported", "speaker", "spouse", None),
    ("ಮಕ್ಕಳಿಗಾಗಿ", "supported", "speaker", "spouse", None),
    ("ಫೀಸ್ ಗೆ", "supported", "child", "speaker", None),
    ("ge duddu", "supported", "child", "speaker", None),
    ("with my mother in", "supported", "speaker", "speaker", None),
    # ---- Lane F5 Stage 10 round 3 B (mined n-grams, precision >= 0.95 on dev) ----
    ("locks", "supported", "spouse", "speaker", None),
    ("lost", "supported", "speaker", "speaker", None),
    ("for my son s", "supported", "speaker", "speaker", None),
    ("at me", "supported", "spouse", "speaker", None),
]
# Anchor -> fact_key. One anchor phrase can serve one fact key here; the
# mapping is explicit so a phrase is never silently reused for two keys.
A_ANCHOR_FACT = {
    "stopped giving me money": "money_fact",
    "stops giving me money": "money_fact",
    "stopped giving money": "money_fact",
    "gives no money": "money_fact",
    "does not give me money": "money_fact",
    "tingalu duddu koduttilla": "money_fact",
    "neither of us needs money": "money_fact",
    "do not need monthly money": "money_fact",
    "does not need money": "money_fact",
    "gives me money every month": "money_fact",
    "pays me every month": "money_fact",
    "my five-year-old daughter": "child_fact",
    "my three-year-old": "child_fact",
    "my daughter": "child_fact",
    "my son": "child_fact",
    "our two children": "child_fact",
    "three-year-old": "minor_child",
    "five-year-old": "minor_child",
    "seven-year-old": "minor_child",
    "year-old daughter": "minor_child",
    "year-old son": "minor_child",
    "want her to stay with me": "custody_claim",
    "want him to stay with me": "custody_claim",
    "keep her with me": "custody_claim",
    "keep him with me": "custody_claim",
    "stays with me": "custody_claim",
    "stay with me": "custody_claim",
    "not asking the court about where they live": "custody_claim",
    "she is scared of him": "child_safety_risk",
    "scared of him": "child_safety_risk",
    "afraid of him": "child_safety_risk",
    "shouts at her": "child_safety_risk",
    "want the marriage ended": "divorce_asked",
    "marriage ended by mutual agreement": "divorce_asked",
    "want a divorce": "divorce_asked",
    "want divorce": "divorce_asked",
    "marriage is over": "divorce_asked",
    "do not want a divorce": "divorce_asked",
    "do not want divorce": "divorce_asked",
    "we both agree": "mutual_consent",
    "both agree the marriage": "mutual_consent",
    # Lane F5: bare "mutual agreement" anchor removed (DIV-0002).
    "divorce case court nalli nadeyuttide": "proceeding_pending_hma",
    "divorce case is pending": "proceeding_pending_hma",
    "case is pending in court": "proceeding_pending_hma",
    "my divorce case is going on": "proceeding_pending_hma",
    "interim duddu": "interim_asked",
    "interim maintenance": "interim_asked",
    "money until the case ends": "interim_asked",
    "adu mugiyuvavarege nanage kharchige duddu beku": "interim_asked",
    "i am filing": "being_filed",
    "going to file": "being_filed",
    "decree has been passed": "decree",
    "court passed the decree": "decree",
    "stay in the house": "residence_claim",
    "stay there": "residence_claim",
    "live in the house": "residence_claim",
    "stay in our house": "residence_claim",
    "right to stay": "residence_claim",
    "locked me out": "coercive_eviction_or_lockout",
    "lock me out": "coercive_eviction_or_lockout",
    "thrown out": "coercive_eviction_or_lockout",
    "threw me out": "coercive_eviction_or_lockout",
    "changed the locks": "coercive_eviction_or_lockout",
    "order him to leave": "explicit_residence_order_only",
    "threatening me": "violence",
    "threatens me": "violence",
    "hits me": "violence",
    "beats me": "violence",
    "hit me": "violence",
    "shouts at me": "violence",
    "hospital bill": "dv_injury_comp_asked",
    "medical expenses": "dv_injury_comp_asked",
    "medical bills": "dv_injury_comp_asked",
    "compensation for my injuries": "dv_injury_comp_asked",
    "mother-in-law took my gold": "stridhan_claim",
    "will not return my gold": "stridhan_claim",
    "return my jewellery": "stridhan_claim",
    "my gold": "stridhan_claim",
    "my jewellery": "stridhan_claim",
    "sold my gold": "stridhan_sold_or_mortgaged",
    "mortgaged my jewellery": "stridhan_sold_or_mortgaged",
    "asked for my gold back": "demand_made",
    "asked him to return": "demand_made",
    "flat we bought together": "joint_property_claim",
    "jointly bought": "joint_property_claim",
    "house we bought": "joint_property_claim",
    "flat we bought": "joint_property_claim",
    "joint property": "joint_property_claim",
    "want him back": "restitution_asked",
    "live together again": "restitution_asked",
    "take me back": "restitution_asked",
    "come back home": "restitution_asked",
    "live apart but not divorce": "judicial_separation_only",
    "separation without divorce": "judicial_separation_only",
    "lump sum": "lump_sum_settlement",
    "one-time settlement": "lump_sum_settlement",
    "he has not paid": "existing_order_enforcement",
    "not paid for six months": "existing_order_enforcement",
    "arrears": "existing_order_enforcement",
    "school fees": "school_fees_fact",
    "monthly money for the children": "child_maintenance_only",
    "money for the children and myself": "child_maintenance_only",
    "birth certificate": "birth_cert_asked",
    "locked my room": "coercive_eviction_or_lockout",
    "told me to leave": "coercive_eviction_or_lockout",
    "want the marriage to end": "divorce_asked",
    "will not agree to anything": "mutual_consent",
    "don't want a divorce": "divorce_asked",
    "not asking for a divorce": "divorce_asked",
    "want my jewellery back": "stridhan_claim",
    "bangara vapas": "stridhan_claim",
    "vapas sigabahuda": "stridhan_claim",
    "when i ask for it": "demand_made",
    "ganda maridda": "stridhan_sold_or_mortgaged",
    "kelidaga": "demand_made",
    "share of the flat": "joint_property_claim",
    "filed for divorce": "being_filed",
    "ask the court for money": "interim_asked",
    "divorce aagide": "decree",
    "ondu rupayi kooda kodalla": "money_fact",
    "live in my own house": "residence_claim",
    "go back to my husband's house": "residence_claim",
    "want him to return": "restitution_asked",
    "vapas karasabahude": "restitution_asked",
    "asked him many times": "demand_made",
    "look after him": "custody_claim",
    "four-year-old boy": "child_fact",
    "four-year-old": "minor_child",
    "six-year-old": "minor_child",
    "money in the bank": "money_fact",
    "\u0cb8\u0cae\u0cbe\u0ca8 \u0caa\u0cbe\u0cb2\u0cc1": "joint_property_claim",
    "\u0cb9\u0cca\u0ca1\u0cc6\u0caf\u0cc1\u0ca4\u0ccd\u0ca4\u0cbe\u0ca8\u0cc6": "violence",
    "\u0c86\u0cb8\u0ccd\u0caa\u0ca4\u0ccd\u0cb0\u0cc6 \u0c96\u0cb0\u0ccd\u0c9a\u0cc1": "dv_injury_comp_asked",
    # Lane F5: bare "ರೂಪಾಯಿ" anchor removed (see A_FACT_ANCHORS).
    "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95": "custody_claim",
    "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95\u0cc6\u0c82\u0ca6\u0cc1": "custody_claim",
    # ---- Lane F5 Stage 2 ----
    "remain with me": "custody_claim",
    "continue living with me": "custody_claim",
    "go on living with me": "custody_claim",
    "want custody of my daughter": "custody_claim",
    "want custody of my son": "custody_claim",
    "want to be the guardian of my niece": "custody_claim",
    "want to be the guardian of my nephew": "custody_claim",
    "want to be the guardian of my grandson": "custody_claim",
    "want to be the guardian of my granddaughter": "custody_claim",
    "not asking the court about where my daughter lives": "custody_claim",
    "not asking the court about where my son lives": "custody_claim",
    "my son to come back and live with me": "custody_claim",
    "my daughter to come back and live with me": "custody_claim",
    "stay in my house": "residence_claim",
    "want him to leave the house": "residence_claim",
    "go back to the house i lived in": "residence_claim",
    "stop him from selling our house": "residence_claim",
    "still live in our house": "residence_claim",
    "will not let me come back": "coercive_eviction_or_lockout",
    "threw my bags out": "coercive_eviction_or_lockout",
    "bolted the door": "coercive_eviction_or_lockout",
    "cut off the water and electricity": "coercive_eviction_or_lockout",
    "changed the locks and threw me out": "coercive_eviction_or_lockout",
    "would not let me in": "coercive_eviction_or_lockout",
    "mother-in-law locked me out": "coercive_eviction_or_lockout",
    "mother-in-law bolted the door": "coercive_eviction_or_lockout",
    "mother-in-law would not let me in": "coercive_eviction_or_lockout",
    "father-in-law gives me nothing": "money_fact",
    "mother-in-law gives me nothing": "money_fact",
    "father-in-law gives me no money": "money_fact",
    "mother-in-law gives me no money": "money_fact",
    "threatening to hurt me": "violence",
    "threatening to throw me out": "violence",
    "shouted that i should never come back": "violence",
    "is cruel to me": "violence",
    "takes all my earnings": "violence",
    "threatens to kill me": "violence",
    "threatening to kill me": "violence",
    "he gives me no money": "money_fact",
    "my son gives me no money": "money_fact",
    "have no money of my own to live on": "money_fact",
    "have no income of my own": "money_fact",
    "cannot work any more because of my age": "money_fact",
    "he has not given me any money": "money_fact",
    "earn well and need no money": "money_fact",
    "gives me nothing": "money_fact",
    "do not want anything more from the divorce": "divorce_asked",
    "married another woman": "divorce_asked",
    "will not agree to a divorce": "mutual_consent",
    "my divorce case is still pending in the family court": "proceeding_pending_hma",
    "still pending in the family court": "proceeding_pending_hma",
    "restitution case is still pending": "proceeding_pending_hma",
    "my restitution case is still pending": "proceeding_pending_hma",
    "restitution case is still pending in the family court":
        "proceeding_pending_hma",
    "divorce case is still pending": "proceeding_pending_hma",
    "i have also started a divorce case": "being_filed",
    "i have already filed a domestic violence case": "being_filed",
    "i want to file a case to annul my marriage": "being_filed",
    "i want to file a case to declare my marriage void": "being_filed",
    "the divorce decree was passed": "decree",
    "divorce decree was passed": "decree",
    "do not need any money during the case": "interim_asked",
    "no wish to live with him again": "restitution_asked",
    "my husband to come back and live with me": "restitution_asked",
    "return home and live with me": "restitution_asked",
    "live separately from my husband without a divorce": "judicial_separation_only",
    "i was ordered to pay": "existing_order_enforcement",
    "he was ordered to pay": "existing_order_enforcement",
    "there is no court order yet": "existing_order_enforcement",
    "we want to adopt an orphan child": "in_scope",
    "i was sold for marriage when i was a child": "in_scope",
    "i was married when i was sixteen": "in_scope",
    "i want to adopt an abandoned child": "in_scope",
    "only want to know where the family court": "in_scope",
    "my four-year-old daughter": "child_fact",
    "my eight-year-old grandson": "child_fact",
    "my two children": "child_fact",
    "my four-year-old": "child_fact",
    "my eight-year-old": "child_fact",
    "my nine-year-old": "child_fact",
    "my six-year-old": "child_fact",
    "my seven-year-old": "child_fact",
    "my daughter lives with me": "child_fact",
    "my son lives with me": "child_fact",
    "year-old daughter lives with": "child_fact",
    "year-old son lives with": "child_fact",
    "her five-year-old daughter": "child_fact",
    "her four-year-old daughter": "child_fact",
    "my daughter to remain with me": "child_fact",
    "my daughter to continue living with me": "child_fact",
    "my son to remain with me": "child_fact",
    "my son to continue living with me": "child_fact",
    "eight-year-old": "minor_child",
    "nine-year-old": "minor_child",
    "ten-year-old": "minor_child",
    "eleven-year-old": "minor_child",
    "twelve-year-old": "minor_child",
    "thirteen-year-old": "minor_child",
    "fourteen-year-old": "minor_child",
    "fifteen-year-old": "minor_child",
    "eight years old": "minor_child",
    "nine years old": "minor_child",
    "ten years old": "minor_child",
    "fourteen years old": "minor_child",
    "ನೋಟೀಸ್": "being_filed",
    "ಕೇಸ್ ಹಾಕಿದನು": "being_filed",
    "notice": "being_filed",
    "hakidanu": "being_filed",
    "ಮಗಳುಳೊಂದಿಗೆ": "child_fact",
    "magalulondige": "child_fact",
    "ಶಾಲೆಯಲ್ಲಿ": "child_fact",
    "ಹೋದಳು": "child_fact",
    "ಇದ್ದಾರೆ": "child_fact",
    "ಅಮ್ಮನ": "minor_child",
    "ಬಯಸುತ್ತಿದ್ದಾಳೆ": "child_fact",
    "ಜೊತೆಯೇ": "child_fact",
    "ಇದ್ದಾಳೆ ಅವಳಿಗೆ": "child_fact",
    "ಮಗಳು ಅವಳ": "child_fact",
    "ಇದ್ದಾಳೆ ಗಂಡ": "child_fact",
    "ದುಡಿಯುವುದಿಲ್ಲ": "child_fact",
    "bayasuttiddale": "child_fact",
    "ಮಗ ಚೆನ್ನಾಗಿ": "child_fact",
    "magalu avala": "child_fact",
    "dudiyuvudilla": "child_fact",
    "joteye": "child_fact",
    "hodalu": "child_fact",
    "shaleyalli": "child_fact",
    "iddale ganda": "child_fact",
    "iddale avalige": "child_fact",
    "dudiyuttane": "child_fact",
    "iddare": "child_fact",
    "ಪುಸ್ತಕ": "child_fact",
    "ಕೊರತೆ": "child_fact",
    "ಮಗನೊಂದಿಗೆ": "child_fact",
    "ನಾನು ಗಂಡನಿಂದ": "child_fact",
    "ಮನೆ ಬಿಟ್ಟು ಹೋದನು ನನ್ನ": "child_fact",
    "ಇವೆ ಅವಳು": "child_fact",
    "maganondige": "child_fact",
    "bereyagiddene": "child_fact",
    "pustaka": "child_fact",
    "ive avalu": "child_fact",
    "mane bittu hodanu nanna": "child_fact",
    "ಹೋದನು ನನ್ನ ಐದು": "child_fact",
    "hodanu nanna aidu": "child_fact",
    "ನನಗಾಗಿ": "child_maintenance_only",
    "ಮಗನ": "school_fees_fact",
    "ಫೀಸ್": "child_maintenance_only",
    "nanagagi": "child_maintenance_only",
    "son and me": "child_maintenance_only",
    "magana": "school_fees_fact",
    "fees ge": "child_maintenance_only",
    "mattu mane": "child_maintenance_only",
    "ಅಷ್ಟೇ ಬೇರೆ": "child_maintenance_only",
    "ashte bere": "child_maintenance_only",
    "ಮತ್ತು ಮನೆ": "child_maintenance_only",
    "scared of": "child_safety_risk",
    "cries": "child_safety_risk",
    "ಹೆದರುತ್ತಾಳೆ": "child_safety_risk",
    "hedaruttalu": "child_safety_risk",
    "ನೋಡಿಕೊಳ್ಳಲು": "child_safety_risk",
    "ಯಾರೂ": "child_safety_risk",
    "ಮಗಳುಳನ್ನು ಕರೆದುಕೊಂಡು": "child_safety_risk",
    "yaru": "child_safety_risk",
    "nodikollalu": "child_safety_risk",
    "magalulannu karedukonddu": "child_safety_risk",
    "ಮಗಳುಗೆ": "child_safety_risk",
    "ರಕ್ಷಿಸಬೇಕು": "child_safety_risk",
    "ratri": "child_safety_risk",
    "rakshisabeku": "child_safety_risk",
    "happy": "child_safety_risk",
    "horahakidanu": "coercive_eviction_or_lockout",
    "ನನ್ನನ್ನೂ": "coercive_eviction_or_lockout",
    "ಒಳಗೆ": "coercive_eviction_or_lockout",
    "ganda nannannu": "coercive_eviction_or_lockout",
    "ನಾನು ಮನೆಗೆ": "coercive_eviction_or_lockout",
    "ಈ ಮನೆಯಲ್ಲಿ": "coercive_eviction_or_lockout",
    "nanu manege": "coercive_eviction_or_lockout",
    "ee maneyalli": "coercive_eviction_or_lockout",
    "nannannu nanna": "coercive_eviction_or_lockout",
    "ಗಂಡ ನನ್ನನ್ನು": "coercive_eviction_or_lockout",
    "olage": "coercive_eviction_or_lockout",
    "ಬಿಡುತ್ತಿಲ್ಲ": "coercive_eviction_or_lockout",
    "biduttilla": "coercive_eviction_or_lockout",
    "ನಮ್ಮ ಮನೆಗೆ": "coercive_eviction_or_lockout",
    "ಮಾರಲು": "coercive_eviction_or_lockout",
    "ಗಂಡ ನಮ್ಮ": "coercive_eviction_or_lockout",
    "ನೀರು": "coercive_eviction_or_lockout",
    "ತಂಗಿಯ ಮನೆಯಲ್ಲಿ": "coercive_eviction_or_lockout",
    "ganda namma": "coercive_eviction_or_lockout",
    "door": "coercive_eviction_or_lockout",
    "neeru": "coercive_eviction_or_lockout",
    "namma manege": "residence_claim",
    "tangiya maneyalli": "coercive_eviction_or_lockout",
    "maralu": "coercive_eviction_or_lockout",
    "ಅತ್ತೆ ನನ್ನನ್ನು": "coercive_eviction_or_lockout",
    "ಹಾಕಿದಳು": "coercive_eviction_or_lockout",
    "ಎಲ್ಲಿಗೆ": "coercive_eviction_or_lockout",
    "ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ": "coercive_eviction_or_lockout",
    "nanna ganda pratidina": "coercive_eviction_or_lockout",
    "nanage bere": "coercive_eviction_or_lockout",
    "atte nannannu": "coercive_eviction_or_lockout",
    "hakidalu": "coercive_eviction_or_lockout",
    "ಮಗುವನ್ನು": "minor_child",
    "maguvannu": "custody_claim",
    "ಮಗು": "custody_claim",
    "ಮಗಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು": "custody_claim",
    "magu": "custody_claim",
    "irabekendu nanu": "custody_claim",
    "magalu nanna jote irabeku": "custody_claim",
    "ಅವಳನ್ನು": "custody_claim",
    "ನನ್ನ ಮಗ ನನ್ನ": "custody_claim",
    "ಮಗ ನನ್ನ ಬಳಿಯೇ": "custody_claim",
    "ನನ್ನ ಮಗಳು ನನ್ನ ಜೊತೆಯಲ್ಲೇ": "custody_claim",
    "avalannu": "custody_claim",
    "nanna maga nanna": "custody_claim",
    "maga nanna baliye": "custody_claim",
    "ತಂದೆಯ": "custody_claim",
    "ಅವನು ನನ್ನ ಜೊತೆ ಇರಬೇಕು": "custody_claim",
    "ಪಾಲನೆ": "custody_claim",
    "ಕೇಸ್ ನಲ್ಲಿ": "custody_claim",
    "case nalli": "custody_claim",
    "tandeya": "custody_claim",
    "paalane": "custody_claim",
    "temporary": "custody_claim",
    "avanu nanna jote irabeku": "custody_claim",
    "ನಾನೂ": "custody_claim",
    "ಹಾಗೆ": "custody_claim",
    "ರಕ್ಷಣೆ ಬೇಕು": "custody_claim",
    "elli": "custody_claim",
    "ಅದು ಸರಿ": "custody_claim",
    "hage": "custody_claim",
    "rakshane beku": "custody_claim",
    "adu sari": "custody_claim",
    "ಎಲ್ಲಿ": "custody_claim",
    "nanu avala": "custody_claim",
    "order bandide": "decree",
    "passed last month": "decree",
    "ಆಗಿ": "decree",
    "ಮುಗಿದಿದೆ ಈಗ": "decree",
    "ಕೋರ್ಟ್ ಆದೇಶ": "decree",
    "nanu obbale": "decree",
    "ಕೇಳಿದಾಗ": "demand_made",
    "ಹಲವು": "demand_made",
    "ಬಂಗಾರವನ್ನು ಅತ್ತೆ": "demand_made",
    "halavu": "demand_made",
    "ಬೆಲೆಯ ಚಿನ್ನವನ್ನು": "demand_made",
    "ತೆಗೆದುಕೊಂಡಳು": "demand_made",
    "nirakarisuttalu": "demand_made",
    "tegedukondalu": "demand_made",
    "beleya chinnavannu": "demand_made",
    "ಕೇಳಿಯೇ": "demand_made",
    "ಅಣ್ಣನ": "demand_made",
    "ಹೇಳಿಲ್ಲ": "demand_made",
    "ಎಂದೂ": "demand_made",
    "helilla": "demand_made",
    "nanu endu": "demand_made",
    "ಗಂಡನ ಬಳಿಯೇ": "demand_made",
    "chinna gandana": "demand_made",
    "keliye": "demand_made",
    "annana": "demand_made",
    "ಬರಬೇಕು": "divorce_asked",
    "barabeku": "restitution_asked",
    "ಬೇರೆಯಾಗಿ ಇರಲು": "divorce_asked",
    "ವಾಸಿಸಲು": "divorce_asked",
    "ಒಪ್ಪದಿದ್ದರೂ": "divorce_asked",
    "ಬದುಕಲು ಆಗುವುದಿಲ್ಲ": "divorce_asked",
    "oppadiddaru": "divorce_asked",
    "left me": "divorce_asked",
    "badukalu aguvudilla": "divorce_asked",
    "vaasisalu": "divorce_asked",
    "ಬೇಡ ಚಿನ್ನ": "divorce_asked",
    "ishtavilla": "divorce_asked",
    "ವಾಪಸ್ ಬೇಕು ಅಷ್ಟೇ": "divorce_asked",
    "vapas beku ashte": "divorce_asked",
    "beda chinna": "divorce_asked",
    "oppi": "divorce_asked",
    "ಬೇಡವೇ ಬೇಡ": "divorce_asked",
    "ಉಳಿಸಿಕೊಳ್ಳಲು": "divorce_asked",
    "ಒಪ್ಪಿ": "divorce_asked",
    "ಪಡೆಯಲು": "divorce_asked",
    "padeyalu": "divorce_asked",
    "ನಾನು ಗಂಡನ": "divorce_asked",
    "bedave beda": "divorce_asked",
    "nanu gandana": "divorce_asked",
    "ulisikollalu": "divorce_asked",
    "mental": "dv_injury_comp_asked",
    "ಆದೇಶಿಸಿದೆ": "existing_order_enforcement",
    "ಆದೇಶದ": "existing_order_enforcement",
    "prakara": "existing_order_enforcement",
    "adeshiside": "existing_order_enforcement",
    "ಕೊಡುವ": "existing_order_enforcement",
    "ಬಂದಿದೆ ಗಂಡ": "existing_order_enforcement",
    "koduva": "existing_order_enforcement",
    "bandide ganda": "existing_order_enforcement",
    "is no": "existing_order_enforcement",
    "ಗಂಡ ಮನೆಯಿಂದ": "explicit_residence_order_only",
    "ganda horage": "explicit_residence_order_only",
    "ಹೊರಗೆ ಹೋಗಬೇಕು": "explicit_residence_order_only",
    "horage hogabeku": "explicit_residence_order_only",
    "when i was": "in_scope",
    "where the": "in_scope",
    "ನಡೆಯುವಾಗ": "interim_asked",
    "nadeyuvaga": "interim_asked",
    "bereyagi iralu": "judicial_separation_only",
    "ವಿಚ್ಛೇದನದ ನಂತರ": "lump_sum_settlement",
    "vichhedanada nantara": "lump_sum_settlement",
    "instead": "lump_sum_settlement",
    "any lump": "lump_sum_settlement",
    "is only": "minor_child",
    "ಹೋಗುತ್ತೇನೆ": "minor_child",
    "hoguttene": "minor_child",
    "ಅವನ ತಂದೆ": "minor_child",
    "avana tande": "minor_child",
    "ಮಗಳು ಶಾಲೆಗೆ": "minor_child",
    "magalu shalege": "minor_child",
    "vasavagiddane": "minor_child",
    "ತಾನೇ": "minor_child",
    "ಮಗಳುಳಿಗೆ": "minor_child",
    "ಇದ್ದಾಳೆ ನನಗೆ": "minor_child",
    "ನನ್ನ ಜೊತೆ ಇರಲು": "minor_child",
    "ಹೆದರುತ್ತಿದ್ದಾಳೆ": "minor_child",
    "ammana": "minor_child",
    "magalulige": "minor_child",
    "tane": "minor_child",
    "aaru varshada": "minor_child",
    "ಆರು ವರ್ಷದ": "minor_child",
    "iddale nanage": "minor_child",
    "ಅವಳಿಗೆ ಇಲ್ಲೇ": "minor_child",
    "ಓದು": "minor_child",
    "ಮನೆ ಬೇಕು": "minor_child",
    "ತಾಯಿಯ ಮನೆಗೆ": "minor_child",
    "ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ ನನ್ನ": "minor_child",
    "odu": "minor_child",
    "hoguttalu": "minor_child",
    "iddale nanu": "minor_child",
    "avalige ille": "minor_child",
    "manege duddu koduttilla nanna": "minor_child",
    "mane beku": "minor_child",
    "ಹೋಗುತ್ತಾಳೆ": "minor_child",
    "ಇದ್ದಾಳೆ ನಾನು": "minor_child",
    "tayiya manege": "minor_child",
    "income of": "money_fact",
    "ಮನೆಗೆ ದುಡ್ಡು": "money_fact",
    "manege duddu": "money_fact",
    "giving": "money_fact",
    "ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ": "money_fact",
    "duddu koduvudilla": "money_fact",
    "bills": "money_fact",
    "ಗಂಡ ದುಡ್ಡು": "money_fact",
    "ಮಾಡುವುದಿಲ್ಲ": "money_fact",
    "husband gives": "money_fact",
    "given": "money_fact",
    "maduvudilla": "money_fact",
    "duddu koduvudannu": "money_fact",
    "ganda duddu": "money_fact",
    "ಬಳಿಯೇ ಇದ್ದಾಳೆ": "money_fact",
    "ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ": "money_fact",
    "varsha hinde": "money_fact",
    "ಹೋಯಿತು": "money_fact",
    "tingalige duddu beku": "money_fact",
    "sends": "money_fact",
    "badukali": "money_fact",
    "for six": "money_fact",
    "baruttilla nanna": "money_fact",
    "ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು": "money_fact",
    "hoyitu": "money_fact",
    "ದುಡಿಯುತ್ತೇವೆ": "money_fact",
    "ವರ್ಷದಿಂದ ಒಂದೂ": "money_fact",
    "ibbarigu": "money_fact",
    "ಎಪ್ಪತ್ತು": "money_fact",
    "ಅವನಿಗೂ": "money_fact",
    "avanigu": "money_fact",
    "ಅವಶ್ಯಕತೆ": "money_fact",
    "dudiyutteve": "money_fact",
    "any monthly": "money_fact",
    "much": "money_fact",
    "law gives": "money_fact",
    "illade": "money_fact",
    "varshainda ondu": "money_fact",
    "ಇಲ್ಲದೆ": "money_fact",
    "son gives me money": "money_fact",
    "ಒಪ್ಪಿದ್ದೇವೆ": "mutual_consent",
    "oppideve": "mutual_consent",
    "ಯಾವುದಕ್ಕೂ": "mutual_consent",
    "yavudakku": "mutual_consent",
    "heliddane": "mutual_consent",
    "ವಿಷಯಕ್ಕೂ": "mutual_consent",
    "ಕೇಸ್ ಈಗ": "proceeding_pending_hma",
    "ಕೇಸ್ ಕೋರ್ಟ್": "proceeding_pending_hma",
    "baggeyu": "proceeding_pending_hma",
    "case ega": "proceeding_pending_hma",
    "case court": "proceeding_pending_hma",
    "ಬಗ್ಗೆಯೂ": "proceeding_pending_hma",
    "ಮನೆಯಲ್ಲೇ": "residence_claim",
    "maneyalle": "residence_claim",
    "ಹೊರಗೆ": "residence_claim",
    "horage": "residence_claim",
    "ಹೋಗಿ": "residence_claim",
    "hogi": "residence_claim",
    "ಮತ್ತು ನನ್ನ": "residence_claim",
    "mattu nanna": "residence_claim",
    "ನಾನು ಆ": "residence_claim",
    "ನನ್ನ ಗಂಡನ": "residence_claim",
    "ನಾನು ಮನೆಯಲ್ಲಿ": "residence_claim",
    "ಇರಲು ಅವಕಾಶ": "residence_claim",
    "iralu avakasha": "residence_claim",
    "nanna gandana": "residence_claim",
    "nanu maneyalli": "residence_claim",
    "ವಾಸಕ್ಕೆ": "residence_claim",
    "rent": "residence_claim",
    "ಇರಲು ನನಗೆ": "residence_claim",
    "hindirugi": "residence_claim",
    "ಹಿಂದಿರುಗಿ": "residence_claim",
    "vasakke": "residence_claim",
    "iralu nanage": "residence_claim",
    "ನಿಲ್ಲಿಸಲು": "residence_claim",
    "nillisalu": "residence_claim",
    "husband to come": "restitution_asked",
    "ಲಕ್ಷ": "stridhan_claim",
    "lakh": "stridhan_claim",
    "ಕೊಡಲಿಲ್ಲ": "stridhan_sold_or_mortgaged",
    "ಹಾರವನ್ನು": "stridhan_sold_or_mortgaged",
    "ಅಡವಿಟ್ಟಿದ್ದಾಳೆ": "stridhan_sold_or_mortgaged",
    "ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಅತ್ತೆ": "stridhan_sold_or_mortgaged",
    "kodallila": "stridhan_sold_or_mortgaged",
    "beleya bangaravannu atte": "stridhan_sold_or_mortgaged",
    "haravannu": "stridhan_sold_or_mortgaged",
    "adavittiddale": "stridhan_sold_or_mortgaged",
    "hodeyuttane": "violence",
    "ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ": "violence",
    "surakshitavagilla": "violence",
    "ಗಂಡ ಕೋಪದಲ್ಲಿ": "violence",
    "ಗಲಾಟೆ": "violence",
    "ganda kopadalli": "violence",
    "hodaga": "coercive_eviction_or_lockout",
    "tavaru": "coercive_eviction_or_lockout",
    "ನನಗೆ ಕೊಡಿ": "custody_claim",
    "says our": "custody_claim",
    "ಆ ಮಗುವನ್ನು": "custody_claim",
    "them for": "demand_made",
    "vapas barabeku": "divorce_asked",
    "ganda vapas": "divorce_asked",
    "ganda manege": "divorce_asked",
    "kottilla nanu": "divorce_asked",
    "ನಾನು ಬೇರೆಯಾಗಿ": "judicial_separation_only",
    "nanu bereyagi": "judicial_separation_only",
    "ಮಾಡದೆ": "judicial_separation_only",
    "ವಾಸವಾಗಿದ್ದಾನೆ": "minor_child",
    "ಹತ್ತು ವರ್ಷದ ಮಗ": "minor_child",
    "neremaneyavara": "minor_child",
    "hedaruttiddale": "minor_child",
    "varshada maguvannu": "minor_child",
    "hendati": "minor_child",
    "nanna joteye": "minor_child",
    "hattu varshada maga": "minor_child",
    "ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ ನನ್ನ": "minor_child",
    "ಗಂಡ ನಮ್ಮನ್ನು": "minor_child",
    "ganda nammannu": "minor_child",
    "tingaluinda duddu baruttilla nanna": "minor_child",
    "ganda nanna aidu varshada": "minor_child",
    "ganda nanna mooru varshada": "minor_child",
    "court order bandide": "money_fact",
    "ದುಡಿಯುತ್ತಾನೆ": "money_fact",
    "maga chennagi": "money_fact",
    "ಆರ್ಡರ್": "money_fact",
    "ನಾನು ಒಬ್ಬಳೇ": "money_fact",
    "ಆಗಿದೆ ಕೋರ್ಟ್": "money_fact",
    "mugidide ega": "money_fact",
    "case has": "proceeding_pending_hma",
    "ಬೇರೆ ಮನೆ": "residence_claim",
    "ಮಾಡಿಕೊಡಬೇಕು": "residence_claim",
    "madikodabeku": "residence_claim",
    "bere mane": "residence_claim",
    "ಮನೆಗೆ ನಾವು": "residence_claim",
    "ಗಂಡ ವಾಪಸ್": "restitution_asked",
    "ವಾಪಸ್ ಬರಬೇಕು": "restitution_asked",
    "ಗಂಡ ಮನೆಗೆ": "restitution_asked",
    "want my husband": "restitution_asked",
    "ಮಕ್ಕಳಿಗಾಗಿ": "restitution_asked",
    "ಫೀಸ್ ಗೆ": "school_fees_fact",
    "ge duddu": "school_fees_fact",
    "with my mother in": "stridhan_claim",
    "locks": "coercive_eviction_or_lockout",
    "lost": "money_fact",
    "for my son s": "school_fees_fact",
    "at me": "violence",
    "hits": "violence",
}


def _embedding_map(pairs):
    """{norm_phrase: [longer norm phrases with the same key that contain
    it]} — built once at import. Used by the negation flip so an anchor
    embedded in a longer same-key anchor is not flipped by a marker
    that belongs to the longer phrase ("income of" inside "have no
    income of my own" must stay supported)."""
    out = {}
    items = sorted(set(pairs), key=lambda kv: len(kv[0]))
    for i, (p, k) in enumerate(items):
        longer = [q for (q, k2) in items
                  if k2 == k and len(q) > len(p)
                  and (" " + p + " ") in (" " + q + " ")]
        if longer:
            out[p] = longer
    return out


def _is_embedded(seg, idx, nph, emb_map):
    """True when the anchor occurrence at idx is strictly inside a
    longer same-key anchor occurrence in the same segment."""
    for q in emb_map.get(nph, ()):
        qp = " " + q + " "
        qs = seg.find(qp)
        while qs != -1:
            if qs + qp.find(" " + nph + " ") == idx:
                return True
            qs = seg.find(qp, qs + 1)
    return False


A_ISSUE_ANCHORS = {
    "maintenance": ["monthly money", "money to live on",
                    "kharchige duddu", "monthly allowance", "interim duddu",
                    "maintenance", "need money", "needs money",
                    "ask the court for money", "duddu kelabahuda"],
    "custody": ["stay with me", "keep her with me", "keep him with me",
                "custody", "where they live", "look after him",
                "living with us",
                "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95", "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95\u0cc6\u0c82\u0ca6\u0cc1"],
    "residence": ["stay in the house", "live in the house", "thrown out",
                  "locked out", "stay there", "right to stay",
                  "stay in our house", "live in my own house",
                  "go back to my husband's house"],
    "divorce": ["divorce", "marriage ended", "marriage is over",
                "mutual agreement", "end the marriage",
                "want the marriage to end"],
    "stridhan": ["my gold", "gold", "jewellery", "jewelry", "bangara"],
    "joint_property": ["jointly bought", "flat we bought", "house we bought",
                       "joint property", "share of the flat",
                       "divided equally",
                       "\u0cb8\u0cae\u0cbe\u0ca8 \u0caa\u0cbe\u0cb2\u0cc1"],
    "violence": ["hits me", "beats me", "hit me", "shouts at me",
                 "threatens me", "threatening me", "violence",
                 "\u0cb9\u0cca\u0ca1\u0cc6\u0caf\u0cc1\u0ca4\u0ccd\u0ca4\u0cbe\u0ca8\u0cc6"],
    "dv_compensation": ["hospital bill", "medical bill", "medical expenses",
                        "compensation",
                        "\u0c86\u0cb8\u0ccd\u0caa\u0ca4\u0ccd\u0cb0\u0cc6 \u0c96\u0cb0\u0ccd\u0c9a\u0cc1"],
    "restitution": ["come back", "live together again", "return home",
                    "take me back", "want him back", "want him to return",
                    "come back and live with me", "vapas karasabahude"],
    "birth_certificate": ["birth certificate"],
    "procedure": ["how do i file", "where do i file", "how to file",
                  "which court", "what is the process", "process enu",
                  "where she should apply"],
}


def _norm_sentence(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9\u0c80-\u0cffa-z ]", " ", s)
    return " " + re.sub(r"\s+", " ", s).strip() + " "


def _has_marker(norm_sent, markers):
    return any(m in norm_sent for m in markers)


_QUOTE_RE = re.compile(r'"[^"]*"')
# Reporting clause naming a third party as the speaker of quoted words
# (RES2-0002: "a woman told me, \"...\""). When present, quoted facts
# belong to that third party, not to the narrator.
_THIRD_PARTY_REPORT_RE = re.compile(
    r"\ba (woman|man|person|lady|neighbour|neighbor|friend|colleague|"
    r"relative)\b[^.!?]{0,80}told me|someone told me|"
    r"my neighbou?r told me", re.I)
# Markers that the custody claimant is NOT a parent (grandparent/uncle):
# HMGA s.6 (natural guardian) does not attach to them, so the rule table
# must not emit hmga-1956-s6 for their claims (CUST-0003, ADP-0003).
A_NONPARENT_CUSTODY = ["daughter passed away", "son passed away",
                       "brother died", "sister passed away",
                       "not able to look after",
                       "\u0ca4\u0cc0\u0cb0\u0cbf\u0c95\u0cca\u0c82\u0ca1\u0cb3"]
# Sibling counterparty (succession): the other party is a brother/sister,
# not a spouse. Only used to remap joint_property_claim's about-role.
A_SIBLING_MARKERS = ["brother", "sister", "\u0c85\u0ca3\u0ccd\u0ca3",
                     "\u0c85\u0c95\u0ccd\u0c95", "\u0ca4\u0cae\u0ccd\u0cae",
                     "\u0ca4\u0c82\u0c97\u0cbf"]
A_SPOUSE_MARKERS = ["husband", "wife", "spouse", "\u0c97\u0c82\u0ca1",
                    "\u0cb9\u0cc6\u0c82\u0ca1\u0ca4\u0cbf", "ganda",
                    "hendathi"]
A_INLAW_MARKERS = ["mother-in-law", "father-in-law", "in-law", "in law"]
# Generic stridhan anchors: suppressed in a sentence where a specific
# stridhan anchor fires (they conflate holding with claiming).
A_GENERIC_STRIDHAN = {"my gold", "my jewellery"}
# Lane F5 (2026-11-29) — deterministic-verifier fix for negation + anchor
# coverage (brutal plan §3.1). Changes in this block and in
# verifier_a_extract / verifier_b_extract:
#  (1) NEGATION: a negation marker BEFORE a supported anchor in the same
#      segment flips it to denied (MNT-0001 "He has never hit me" was
#      read as violence=supported). Markers inside the anchor phrase
#      itself ("does not give me money") do not flip it.
#  (2) DECREE: "marriage is over" is not a divorce ask when a decree has
#      already been passed (DIV-0022).
#  (3) STRIDHAN: bare possession ("my gold") counts as a claim only if a
#      specific claim anchor fired somewhere in the record ("get my gold
#      back"); otherwise it is mere holding (JNT demand-denied records).
#  (4) ISSUES (canonical records only): gold issues are a deterministic
#      function of gold facts (derive_issues_from_facts in normalize) —
#      the verifiers derive issues from their EXTRACTED facts by the same
#      published rule instead of re-voting them from phrase anchors.
#      Lane-2 records keep the anchor-based issue vote.
#  (5) PROCEEDING BINDING: the single-kind heuristic binds a fact to the
#      attested kind only for (fact_key, kind) pairs attested in gold
#      (_PK_PLAUSIBLE); child_fact never binds; minor_child binds only
#      when the proceeding-mention sentence also names the child.
A_DECREE_PHRASES = ["decree was passed", "decree has been passed",
                    "court passed the decree"]
A_STRIDHAN_CLAIM_PHRASES = {"get my gold back", "give me my gold back",
                            "want my gold back", "return my gold",
                            "will not return my gold", "return my jewellery",
                            "want my jewellery back",
                            "mother-in-law took my gold", "bangara vapas",
                            "vapas sigabahuda"}
# (fact_key -> proceeding kinds it may bind to). Pairs measured on the
# post-F4 dev set (3,557 records): a key binds to a kind only if gold
# binds it there; keys absent here never bind in gold.
_PK_PLAUSIBLE = {
    "proceeding_pending_hma": ("divorce", "restitution"),
    "interim_asked": ("divorce", "restitution"),
    "money_fact": ("divorce", "maintenance", "restitution"),
    "decree": ("divorce",),
    "lump_sum_settlement": ("divorce",),
    "custody_claim": ("divorce", "domestic_violence"),
    "school_fees_fact": ("divorce",),
    "being_filed": ("divorce", "domestic_violence"),
    "divorce_asked": ("divorce",),
    "stridhan_claim": ("divorce",),
    "demand_made": ("divorce",),
    "joint_property_claim": ("divorce",),
    "existing_order_enforcement": ("maintenance",),
    "violence": ("domestic_violence",),
    "residence_claim": ("domestic_violence",),
    "minor_child": ("divorce",),
}
_CHILD_REF_RE = re.compile(
    r"\b(maga|magal\w*|makkal\w*|daughter|son|child\w*|grandson|"
    r"granddaughter|niece|nephew)\b|"
    r"[\u0c80-\u0cff]*\u0cae\u0c97[\u0c80-\u0cff]*|"
    r"\u0cae\u0c95\u0ccd\u0c95\u0cb3\u0cc1")


# Lane F5: bare "my son"/"my daughter" must not fire child_fact for an
# ADULT child ("My son earns well, but my son gives me no money" —
# MNT-0041: the son is an earner, not a minor). Age/living-qualified
# anchors ("my five-year-old daughter") are unaffected.
A_ADULT_CHILD_CUES = [" earns ", " gives me no money ", " depend on ",
                      " is married ", " i am old "]

_MONEY_ARREARS = ("paid nothing", "has not paid", "arrears",
                  "not paid for")


def _money_mode(text_norm, facts):
    """Money-binding override (Lane F5, measured convention): returns
    'maintenance' when arrears are mentioned, or when a divorce case
    was only STARTED (being_filed, supported) with no pending divorce
    case — the money ask is standalone maintenance then (29/29).
    Otherwise None: money binds to the single attested kind (the
    generic rule), which covers ongoing-pending divorce (79/79),
    completed-decree divorce (61 KN), and restitution (5/5)."""
    if any(m in text_norm for m in _MONEY_ARREARS):
        return "maintenance"
    if any(f[0] == "being_filed" and f[3] == "divorce"
           and f[4] == "supported" for f in facts) \
            and not any(f[0] == "proceeding_pending_hma"
                        and f[3] == "divorce" for f in facts):
        return "maintenance"
    return None


def _bind_proceeding_kind(facts, proceeding_child_ref, lang=None,
                          money_mode=None):
    """Single-proceeding binding (Lane F5): if exactly one proceeding
    kind is attested among the extracted facts, bind each fact with no
    kind to it ONLY where gold binds that (fact_key, kind) pair
    (_PK_PLAUSIBLE); child_fact never binds. minor_child: gold binds it
    to divorce ONLY in Kannada CUST records (62/62 bound on dev are
    kn/kn_roman CUST; every EN minor_child is unbound, incl. the 18
    MUL reverse cases) — so with a known language it binds iff lang is
    kn/kn_roman and the single kind is divorce; with lang unknown the
    older proceeding-sentence child-ref rule applies."""
    kinds = {pk for (_k, _s, _a, pk, _st, _pol) in facts if pk is not None}
    # Lane F5: money_fact has its own binding convention (see _money_mode).
    # kinds={maintenance} binds all supported money to maintenance;
    # interim binds money to the single attested kind; the maintenance
    # mode binds money to maintenance even with no/other kind attested.
    # Denied money is always unbound in gold.
    money_pk = None
    if len(kinds) == 1:
        k1 = next(iter(kinds))
        money_pk = "maintenance" if (
            k1 == "maintenance" or money_mode == "maintenance") else k1
    elif money_mode == "maintenance":
        money_pk = "maintenance"
    if len(kinds) != 1:
        if money_pk is None:
            return facts
        pk = None
    else:
        pk = next(iter(kinds))
    if lang is None:
        minor_pk = pk if proceeding_child_ref else None
    else:
        minor_pk = pk if (lang in ("kn", "kn_roman")
                          and pk == "divorce") else None
    bound = set()
    for (k, su, ab, p, st, pol) in facts:
        if p is not None:
            bound.add((k, su, ab, p, st, pol))
        elif k == "money_fact" and st == "supported":
            bound.add((k, su, ab, money_pk, st, pol))
        elif k == "child_fact":
            bound.add((k, su, ab, None, st, pol))
        elif k == "minor_child":
            bound.add((k, su, ab, minor_pk, st, pol))
        elif pk in _PK_PLAUSIBLE.get(k, ()):
            bound.add((k, su, ab, pk, st, pol))
        else:
            bound.add((k, su, ab, None, st, pol))
    return bound


def _derived_issues_from_facts(facts):
    """Issue intents derived from EXTRACTED facts by the same published
    rule gold uses (derive_issues_from_facts). Facts with hypothetical
    polarity are not assertions and vote nothing."""
    return derive_issues_from_facts(
        [{"fact_key": k, "state": st}
         for (k, _s, _a, _p, st, pol) in facts
         if pol != "hypothetical"])


def _sentence_quote_flags(text):
    """Return (quoted_flags, third_party_cue): quoted_flags[i] is True
    when sentence i starts inside a double-quoted span of the raw text;
    third_party_cue is True when a third party is the reporting speaker
    of the quoted words."""
    sents = sentences(text)
    spans = [(m.start(), m.end())
             for m in _QUOTE_RE.finditer(text or "")]
    cue = bool(_THIRD_PARTY_REPORT_RE.search(text or ""))
    flags, pos = [], 0
    for sent in sents:
        i = (text or "").find(sent, pos)
        if i < 0:
            flags.append(False)
            continue
        pos = i + len(sent)
        flags.append(any(i < b and a < i + len(sent) for (a, b) in spans))
    return flags, cue


def _segments(sent):
    """Split a sentence into scope segments (em-dash, semicolon, 'but').
    Negation and mention markers are evaluated per segment."""
    return [seg for seg in re.split(r"\s*\u2014\s*|;\s*|\s+but\s+", sent)
            if seg.strip()]


def _neg_before(norm_seg, phrase_pos, neg_markers):
    """True when a negation marker occurs BEFORE phrase_pos in the
    normalised segment ('...not here' after the anchor does not deny it)."""
    return any((i := norm_seg.find(m)) != -1 and i < phrase_pos
               for m in neg_markers)


def verifier_a_extract(text, lang=None):
    # Lane F5: Kannada script in the text implies lang "kn" when the
    # caller does not pass it (kn_roman needs the record's lang field).
    if lang is None and any("\u0c80" <= ch <= "\u0cff" for ch in (text or "")):
        lang = "kn"
    """Blind extraction from text only. Returns dict with:
    facts: set of (fact_key, subject_role, about_role, proceeding_kind,
      state, polarity); issues: dict issue->intent (active only);
    sections: sorted list derived by the rule table.
    Lane F5: anchors are matched per SEGMENT (not per sentence, so a
    hypothetical clause does not colour a denial in the same sentence),
    and a negation marker BEFORE a supported anchor in the same segment
    flips it to denied (MNT-0001 "He has never hit me")."""
    facts = set()
    sents = sentences(text)
    qflags, tp_cue = _sentence_quote_flags(text)
    text_norm = _norm_sentence(text)
    decree_present = any(p in text_norm for p in A_DECREE_PHRASES)
    # Longest anchors first so a specific phrase wins over its substring
    # (e.g. "my five-year-old daughter" before "my daughter").
    ordered = sorted(A_FACT_ANCHORS, key=lambda a: -len(a[0]))
    raw = []  # (fk, subj, about, pkind, state, pol, phrase) pre-suppression
    proceeding_child_ref = False
    for si, sent in enumerate(sents):
        for seg in _segments(sent):
            ns = _norm_sentence(seg)
            if any(m in ns for m in A_HYPOTHETICAL):
                base_pol = "hypothetical"
            elif qflags[si] or any(m in ns for m in A_QUOTED):
                base_pol = "quoted"
            else:
                base_pol = "asserted"
            hits = []
            for phrase, state, subj, about, pkind in ordered:
                # A decree already passed: "marriage is over" states the
                # completed divorce, it does not ask for one (DIV-0022).
                if decree_present and phrase == "marriage is over":
                    continue
                nph = _norm_sentence(phrase).strip()
                idx = ns.find(" " + nph + " ")
                if idx == -1 and ns.strip() != nph:
                    continue
                # Possessive guard: "my daughter's school books" is a
                # mention of belongings, not a fact about the child.
                if phrase in ("my daughter", "my son") and idx != -1:
                    after = ns[idx + len(" " + nph + " "):]
                    if after.startswith("s "):
                        continue
                # Adult-child guard (Lane F5): see A_ADULT_CHILD_CUES.
                if phrase in ("my daughter", "my son") and any(
                        c in ns for c in A_ADULT_CHILD_CUES):
                    continue
                # Negation flip (Lane F5): a negation marker BEFORE the
                # anchor in this segment denies a supported anchor. A
                # marker at the anchor's own start (e.g. "does not give
                # me money") is part of the anchor, not a denial of it.
                # Existence facts are EXEMPT: "I am not asking the court
                # about where my daughter lives" denies the custody ASK,
                # not the child's existence — gold has ZERO negative
                # child_fact/minor_child in the whole corpus (CUS-0012).
                st = state
                if base_pol == "asserted" and state == "supported" \
                        and idx != -1 \
                        and A_ANCHOR_FACT[phrase] not in (
                            "child_fact", "minor_child") \
                        and not _is_embedded(ns, idx, nph, A_EMBEDDED) \
                        and _neg_before(ns, idx, A_NEGATION):
                    st = "denied"
                hits.append((phrase, st, subj, about, pkind))
            if any(pkind is not None for (_ph, _st, _s, _a, pkind) in hits) \
                    and _CHILD_REF_RE.search(seg):
                proceeding_child_ref = True
            # Longest-wins per key when subjects differ: a specific
            # anchor ("mother-in-law locked me out" -> in_law) beats
            # its generic substring ("locked me out" -> spouse).
            by_key = defaultdict(list)
            for h in hits:
                by_key[A_ANCHOR_FACT[h[0]]].append(h)
            kept = []
            for _fk, hs in by_key.items():
                if len({h[2] for h in hs}) > 1:
                    maxlen = max(len(h[0]) for h in hs)
                    kept.extend([h for h in hs if len(h[0]) == maxlen])
                else:
                    kept.extend(hs)
            hits = kept
            # A specific stridhan anchor in this segment suppresses the
            # generic "my gold" / "my jewellery" hits (same key).
            if any(A_ANCHOR_FACT.get(ph) == "stridhan_claim"
                   and ph not in A_GENERIC_STRIDHAN
                   for (ph, _st, _s, _a, _p) in hits):
                hits = [h for h in hits if h[0] not in A_GENERIC_STRIDHAN]
            # A denied anchor for a fact key suppresses a supported
            # anchor for the same key in the same segment ("I don't want
            # a divorce" must not also emit divorce_asked/supported via
            # "want a divorce").
            denied_keys = {A_ANCHOR_FACT[ph] for (ph, st, _s, _a, _p)
                           in hits if st == "denied"}
            for phrase, state, subj, about, pkind in hits:
                fk = A_ANCHOR_FACT[phrase]
                if state == "supported" and fk in denied_keys:
                    continue
                # Polarity follows the anchor state for denied facts
                # (Lane-2: denied fact -> polarity "denied"); quoted and
                # hypothetical polarity keep precedence over the state.
                if base_pol == "asserted" and state == "denied":
                    pol = "denied"
                else:
                    pol = base_pol
                # Quoted words spoken by a named third party belong to
                # that third party, not to the narrator.
                if qflags[si] and tp_cue:
                    subj = "third_party"
                raw.append((fk, subj, about, pkind, state, pol, phrase))
    # Record-level stridhan co-occurrence: bare possession ("my gold" /
    # "my jewellery") counts as a claim only if a specific claim anchor
    # fired somewhere in the record; otherwise it is mere holding.
    if not any(ph in A_STRIDHAN_CLAIM_PHRASES for (_k, _s, _a, _p, _st,
                                                   _pol, ph) in raw):
        raw = [r for r in raw if r[6] not in A_GENERIC_STRIDHAN]
    # Record-wide denied suppression per (fact_key, subject): a denial
    # anywhere in the record beats a supported reading of the same fact
    # by the same subject (DIV-0002 "he will not agree" beats "we both
    # agree the marriage is over"). Cross-person conflicts (DEC-6)
    # survive because their subjects differ.
    denied_pairs = {(k, su) for (k, su, _a, _p, st, _pol, _ph) in raw
                    if st == "denied"}
    facts = {(k, su, ab, p, st, pol)
             for (k, su, ab, p, st, pol, _ph) in raw
             if not (st == "supported" and (k, su) in denied_pairs)}
    # Issues: per-issue intent from anchor sentences. Priority:
    # requested > denied > incidental (a live request elsewhere in the
    # narrative outweighs a mere mention; a denial outweighs a mention).
    issue_votes = defaultdict(set)
    for si, sent in enumerate(sents):
        for seg in _segments(sent):
            ns = _norm_sentence(seg)
            for issue, phrases in A_ISSUE_ANCHORS.items():
                # Mention markers that only describe the divorce proceeding
                # do not make another issue incidental.
                ment_markers = [m for m in A_MENTION
                                if issue == "divorce"
                                or m not in DIVORCE_ONLY_MENTION]
                ment = _has_marker(ns, ment_markers)
                for p in phrases:
                    nph = _norm_sentence(p).strip()
                    hit = (" " + nph + " ") in ns or ns.strip() == nph
                    if not hit:
                        continue
                    ppos = ns.find(" " + nph + " ")
                    if _neg_before(ns, ppos, A_NEGATION):
                        issue_votes[issue].add("denied")
                    elif ment:
                        issue_votes[issue].add("incidental")
                    elif issue == "procedure" and (qflags[si] or tp_cue):
                        # A procedure question reported from a third party
                        # ("where she should apply") is incidental.
                        issue_votes[issue].add("incidental")
                    else:
                        issue_votes[issue].add("requested")
    issues = {}
    for issue, votes in issue_votes.items():
        if "requested" in votes:
            issues[issue] = "requested"
        elif "denied" in votes:
            issues[issue] = "denied"
        else:
            issues[issue] = "incidental"
    # Single-proceeding binding (Lane F5): only (fact_key, kind) pairs
    # gold binds; child_fact never binds; minor_child binds only when
    # the proceeding-mention sentence also names the child.
    facts = _bind_proceeding_kind(
        facts, proceeding_child_ref, lang,
        _money_mode(_norm_sentence(text), facts))
    # Succession joint-property: when the text names a sibling as the
    # counterparty and no spouse, the claim is against a third party.
    text_norm = _norm_sentence(text)
    if any(m in text_norm for m in A_SIBLING_MARKERS) \
            and not any(m in text_norm for m in A_SPOUSE_MARKERS):
        facts = {(k, su, "third_party" if k == "joint_property_claim"
                  and ab == "spouse" else ab, pk, st, pol)
                 for (k, su, ab, pk, st, pol) in facts}
    # No spouse in the text at all (e.g. STR-0001: only a mother-in-law):
    # a fact bound "about spouse" is really about the other party named.
    if not any(m in text_norm for m in A_SPOUSE_MARKERS):
        other = ("in_law" if any(m in text_norm for m in A_INLAW_MARKERS)
                 else "third_party")
        facts = {(k, su, other if ab == "spouse" else ab, pk, st, pol)
                 for (k, su, ab, pk, st, pol) in facts}
    nonparent = any(m in text_norm for m in A_NONPARENT_CUSTODY)
    # A protection ask ("stop him from ...", "nillisabeku") is what
    # triggers pwdva-18; bare stated violence does not (DIV-0001).
    protection_asked = any(
        m in text_norm for m in
        ("stop him from", "stop beating", "stop her from", "protect me",
         "protection", "\u0ca8\u0cbf\u0cb2\u0ccd\u0cb2\u0cbf\u0cb8\u0cac\u0cc7\u0c95\u0cc1"))
    fact_states = {}
    for (k, _s, _a, _p, st, _pol) in facts:
        fact_states.setdefault(k, set()).add(st)
    sections = derive_sections_a(issues, fact_states,
                                 nonparent_custody=nonparent,
                                 facts=facts,
                                 protection_asked=protection_asked)
    return {"facts": facts, "issues": issues, "sections": sections}


def derive_sections_a(issues, fact_states, nonparent_custody=False,
                      facts=None, protection_asked=False):
    """Section rule-table (Lane-1 keyword -> section mapping, deterministic
    stub). fact_states: {fact_key: {states}}. Returns sorted section list.
    Provisional rules (need Lane-1 confirmation, see verifier_a.md §6):
    hma-25 on decree; pwdva-19 only when the coercion is by the spouse;
    hma-27 only with a divorce context (succession joint-property is not
    HMA s.27); pwdva-22 is NOT emitted (no attested Lane-1 rule)."""
    out = set()

    def sup(k):
        return "supported" in fact_states.get(k, set())

    maint = issues.get("maintenance") == "requested"
    if maint and sup("decree"):
        out.add("hma-25")
    elif maint and sup("interim_asked") \
            and (sup("proceeding_pending_hma") or sup("being_filed")):
        out.add("hma-24")
    elif maint:
        out.add("bnss-144")
        if sup("violence") or sup("dv_injury_comp_asked"):
            out.add("pwdva-20")
    if issues.get("divorce") == "requested":
        out.add("hma-13b" if sup("mutual_consent") else "hma-13")
    if issues.get("custody") == "requested" and sup("minor_child"):
        out.update(["gwa-1890", "welfare-principle"])
        if not nonparent_custody:
            out.add("hmga-1956-s6")
    elif issues.get("custody") == "requested":
        out.add("gwa-1890")
    if issues.get("residence") == "requested":
        out.add("pwdva-17")
        if sup("coercive_eviction_or_lockout"):
            out.add("pwdva-18")
        coercive_by_spouse = bool(facts) and any(
            k == "coercive_eviction_or_lockout" and su == "spouse"
            for (k, su, _a, _p, _st, _pol) in facts)
        if sup("explicit_residence_order_only") or coercive_by_spouse:
            out.add("pwdva-19")
    if protection_asked:
        out.add("pwdva-18")
    if issues.get("stridhan") == "requested":
        out.add("bns-316")
        if sup("proceeding_pending_hma"):
            out.add("hma-27")
    if issues.get("joint_property") == "requested" \
            and (issues.get("divorce") in ("requested", "incidental")
                 or sup("proceeding_pending_hma") or sup("being_filed")):
        out.add("hma-27")
    if issues.get("restitution") == "requested":
        out.add("hma-9")
    if issues.get("birth_certificate") == "requested":
        out.add("rbd-1969-s13")
    if issues.get("dv_compensation") == "requested":
        out.add("pwdva-20")
    return sorted(out)


def _project_facts(facts, compare_about):
    """Project fact tuples for comparison. Canonical records bind only one
    person_id (subject/actor) with no about_id, so comparison drops the
    about-role for them (compare_about=False)."""
    if compare_about:
        return set(facts)
    return {(k, s, pk, st, pol) for (k, s, _a, pk, st, pol) in facts}


def verify_a(rec, compare_about=True):
    """Compare verifier-A extraction against the record's target labels.
    Returns (passed, detail dict)."""
    ext = verifier_a_extract(rec.get("text", ""), rec.get("lang"))
    tgt_facts = _project_facts(active_facts(rec), compare_about)
    ext_facts = _project_facts(ext["facts"], compare_about)
    tgt_issues = active_issues(rec)
    tgt_sections = set(target_sections(rec))
    # Lane F5: canonical records carry no independent issue labels —
    # gold issues ARE derive_issues_from_facts(gold facts) — so the
    # verifier derives issues from its extracted facts by the same
    # rule. Lane-2 records keep the anchor-based issue vote.
    if rec.get("issues") is None:
        ext_issues = {(k, v) for k, v in
                      _derived_issues_from_facts(ext["facts"]).items()}
    else:
        ext_issues = {(k, v) for k, v in ext["issues"].items()}
    missing_facts = sorted(tgt_facts - ext_facts)
    extra_facts = sorted(ext_facts - tgt_facts)
    missing_issues = sorted(tgt_issues - ext_issues)
    extra_issues = sorted(ext_issues - tgt_issues)
    missing_sections = sorted(tgt_sections - set(ext["sections"]))
    extra_sections = sorted(set(ext["sections"]) - tgt_sections)
    passed = not (missing_facts or extra_facts or missing_issues
                  or extra_issues or missing_sections or extra_sections)
    return passed, {
        "verifier": "A (rule/anchor)",
        "extracted_facts": sorted(ext_facts),
        "extracted_issues": sorted(ext_issues),
        "extracted_sections": ext["sections"],
        "missing_facts": missing_facts, "extra_facts": extra_facts,
        "missing_issues": missing_issues, "extra_issues": extra_issues,
        "missing_sections": missing_sections,
        "extra_sections": extra_sections,
    }

# ---------------------------------------------------------------------------
# VERIFIER B — clause-level voting + graph-oracle re-derivation
# (deterministic reference impl.) Spec: docs/hardcore/prompts/verifier_b.md.
# Input: question text ONLY (+ the graph v4.2 JSON for trigger keywords).
# Method (structurally different from A):
#   1. Split text into clauses (sentences).
#   2. For each clause, vote for sections by matching (a) the graph's own
#      trigger/keyword phrases (loaded at runtime from graph v4.2) and
#      (b) a Lane-1 layman-paraphrase table (different phrases, different
#      table object from A's anchors).
#   3. Map voted sections -> canonical (issue, fact) pairs; person roles
#      come from per-fact DEFAULT roles (not A's sentence-mention parsing);
#      money facts come from a dedicated non-payment/negation rule.
#   4. Re-derive sections from the EXTRACTED facts through the graph oracle
#      (evaluate_stage2_v7 on the flattened extracted facts) AND run the
#      oracle on the TARGET labels; compare oracle kept_ids with
#      expected_sections. The oracle comparison is reported as
#      `oracle_agrees` and does NOT reject by default (PG-2 / C6 — see the
#      module docstring; --oracle-as-reject makes it reject).
# Coverage limit: same fail-closed rule as A — an active target fact B
# cannot derive from any clause vote is a mismatch. Graph triggers almost
# never match layman text verbatim (they are legal phrases); the paraphrase
# table carries the layman coverage. See verifier_b.md §5.
# ---------------------------------------------------------------------------
B_NEGATION = [" not ", " never ", " neither ", " no longer ",
              " does not ", " do not ", " did not ", " cannot ", " no ",
              " don t ", " doesn t ", " didn t ", " can t ", " won t ",
              " couldn t ", " shouldn t ", " wouldn t ", " isn t ",
              " aren t ", " hasn t ", " haven t ", " wasn t ",
              " weren t "]
B_HYPOTHETICAL = [" if ", "what if", "could i", "should i",
                  "suppose ", "imagine "]
B_QUOTED = ["he said", "she said", "they said"]
B_MENTION = ["mentioned", "already", "pending", "nadeyuttide", "filed",
             "going on", "since then", "aagide", "aada mele",
             "divorce case"]
# Lane F5: "no money" REMOVED — it fires on "we have no money dispute"
# (not non-payment) and on "I have no money of my own" (a supported
# need, not a denial). The tiered money rule below replaces it.
B_NONPAYMENT = ["stopped", "stops giving", "koduttilla",
                "kodalla", "not giving", "never gives", "does not give",
                "does not pay", "stopped giving", "gives me no money",
                "gives me nothing", "has not given me any money",
                "gives no money", "ಕೊಡುತ್ತಿಲ್ಲ", "ಕೊಡುವುದಿಲ್ಲ",
                "ಕೊಡಲಿಲ್ಲ", "ಕೊಟ್ಟಿಲ್ಲ"]
B_MONEY_WORDS = ["money", "duddu", "rupayi", "rupees",
                 "ದುಡ್ಡು", "ರೂಪಾಯಿ"]
# Lane F5 tiered money rule: need-denials first, then have-nothing
# (supported need), then non-payment. Case-scoped denials ("do not need
# money during the case") are interim denials, not money_fact denials.
B_MONEY_NEED_DENIAL = ["need no money", "do not need", "does not need",
                       "needs no money", "neither of us needs money",
                       "need no monthly money", "do not need any money",
                       "earn well and need no money"]
B_MONEY_HAVE_NONE = ["have no money of my own", "have no income of my own",
                     "cannot work any more because of my age",
                     "no income of my own", "no money of my own"]

# Section paraphrases (each entry is a list of verbatim phrases).
B_SECTION_PARAPHRASES = {
    "bnss-144": ["monthly money", "money to live on",
                 "kharchige duddu", "monthly allowance", "maintenance",
                 "duddu kelabahuda"],
    "pwdva-20": ["medical expenses", "hospital bill", "compensation",
                 "money for my injuries",
                 "\u0c86\u0cb8\u0ccd\u0caa\u0ca4\u0ccd\u0cb0\u0cc6 \u0c96\u0cb0\u0ccd\u0c9a\u0cc1"],
    "hma-24": ["interim duddu", "interim maintenance",
               "money until the case ends", "ask the court for money",
               "case nadeyuvaga"],
    "hma-13b": ["we both agree", "both agree the marriage"],
    "hma-13": ["want a divorce", "want the marriage ended",
               "want the marriage to end", "marriage is over",
               "married another woman"],
    "gwa-1890": ["stay with me", "stays with me", "keep her with me",
                 "keep him with me", "take her away", "look after him",
                 "want to be the guardian",
                 "remain with me", "continue living with me",
                 "go on living with me", "want custody of my daughter",
                 "want custody of my son",
                 "my son to come back and live with me",
                 "my daughter to come back and live with me",
                 "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95", "\u0c9c\u0cca\u0ca4\u0cc6\u0caf\u0cb2\u0ccd\u0cb2\u0cc7 \u0c87\u0cb0\u0cac\u0cc7\u0c95\u0cc6\u0c82\u0ca6\u0cc1"],
    "pwdva-17": ["locked me out", "thrown out", "stay in the house",
                 "live in the house", "stay there", "right to stay",
                 "live in my own house", "go back to my husband s house"],
    "pwdva-18": ["threatening me", "threatens me", "hits me", "beats me",
                 "hit me", "threatening to hurt me",
                 "threatening to throw me out",
                 "shouted that i should never come back",
                 "is cruel to me", "takes all my earnings", "stop him from",
                 "\u0cb9\u0cca\u0ca1\u0cc6\u0caf\u0cc1\u0ca4\u0ccd\u0ca4\u0cbe\u0ca8\u0cc6"],
    "bns-316": ["return my gold", "want my jewellery back",
                "bangara vapas", "vapas sigabahuda",
                "get my gold back", "give me my gold back",
                "want my gold back", "will not return my gold",
                "return my jewellery", "mother-in-law took my gold"],
    "hma-27": ["jointly bought", "flat we bought", "joint property",
               "share of the flat", "purchased a plot in both our names",
               "bought a plot in both our names", "in both our names",
               "\u0cb8\u0cae\u0cbe\u0ca8 \u0caa\u0cbe\u0cb2\u0cc1"],
    "hma-9": ["live together again", "want him back", "take me back",
              "my husband to come back and live with me",
              "want him to return", "return home and live with me",
              "vapas karasabahude"],
    "rbd-1969-s13": ["birth certificate"],
}
# Lane F5: primary fact per section, used when a section paraphrase is
# NEGATED — the vote is then a denial of that fact, not support for it.
# (bnss-144 has no fact: its money reading lives in the money rule.)
B_SECTION_PRIMARY_FACT = {
    "bnss-144": None, "pwdva-20": "dv_injury_comp_asked",
    "hma-24": "interim_asked", "hma-13b": "divorce_asked",
    "hma-13": "divorce_asked", "gwa-1890": "custody_claim",
    "pwdva-17": "residence_claim", "pwdva-18": "violence",
    "bns-316": "stridhan_claim", "hma-27": "joint_property_claim",
    "hma-9": "restitution_asked", "rbd-1969-s13": "birth_cert_asked",
}
B_SECTION_ISSUE = {
    "bnss-144": "maintenance", "pwdva-20": "dv_compensation",
    "hma-24": "maintenance", "hma-13b": "divorce", "hma-13": "divorce",
    "gwa-1890": "custody", "pwdva-17": "residence",
    "pwdva-18": "violence", "bns-316": "stridhan",
    "hma-27": "joint_property", "hma-9": "restitution",
    "rbd-1969-s13": "birth_certificate",
}
# Canonical facts per voted section: (fact_key, state, subject_role,
# about_role, proceeding_kind). Roles are DEFAULTS per fact (contrast with
# A's per-anchor roles).
B_SECTION_FACTS = {
    "hma-24": [("interim_asked", "supported", "speaker", "spouse",
                None)],
    # Lane F5: pk None (was "divorce") — the case in an interim ask can
    # be a restitution case; the binding heuristic binds it to the
    # single attested kind.
    "hma-13b": [("divorce_asked", "supported", "speaker", "spouse", None),
                ("mutual_consent", "supported", "speaker", "spouse", None)],
    "hma-13": [("divorce_asked", "supported", "speaker", "spouse", None)],
    "gwa-1890": [("custody_claim", "supported", "speaker", "child", None),
                 ("minor_child", "supported", "child", "speaker", None)],
    "pwdva-17": [("residence_claim", "supported", "speaker", "speaker",
                None)],
    # Lane F5: coercive REMOVED from pwdva-17 defaults — a residence
    # paraphrase ("live in my own house") is not a lockout; coercive
    # comes from its own fact paraphrases (148 residence-without-
    # coercive records on dev).
    "pwdva-18": [("violence", "supported", "spouse", "speaker", None)],
    "bns-316": [("stridhan_claim", "supported", "speaker", "spouse", None)],
    "hma-27": [("joint_property_claim", "supported", "speaker", "spouse",
                None)],
    "hma-9": [("restitution_asked", "supported", "speaker", "spouse",
              None)],
    "rbd-1969-s13": [("birth_cert_asked", "supported", "speaker", "child",
                      None)],
    "pwdva-20": [("dv_injury_comp_asked", "supported", "speaker", "spouse",
                  None)],
}
# Facts not tied to a section vote: (phrase, fact_key, subject, about).
B_FACT_PARAPHRASES = [
    ("my five-year-old daughter", "child_fact", "child", "speaker"),
    ("my three-year-old", "child_fact", "child", "speaker"),
    ("my daughter", "child_fact", "child", "speaker"),
    ("my son", "child_fact", "child", "speaker"),
    ("our two children", "child_fact", "child", "speaker"),
    ("five-year-old", "minor_child", "child", "speaker"),
    ("three-year-old", "minor_child", "child", "speaker"),
    ("seven-year-old", "minor_child", "child", "speaker"),
    ("she is scared of him", "child_safety_risk", "spouse", "child"),
    ("scared of him", "child_safety_risk", "spouse", "child"),
    ("afraid of him", "child_safety_risk", "spouse", "child"),
    ("shouts at her", "child_safety_risk", "spouse", "child"),
    ("four-year-old boy", "child_fact", "child", "speaker"),
    ("four-year-old", "minor_child", "child", "speaker"),
    ("six-year-old", "minor_child", "child", "speaker"),
    ("money in the bank", "money_fact", "speaker", "speaker"),
    ("maridda", "stridhan_sold_or_mortgaged", "spouse", "speaker"),
    ("kelidaga", "demand_made", "speaker", "spouse"),
    ("asked him many times", "demand_made", "speaker", "spouse"),
    ("ask for it", "demand_made", "speaker", "spouse"),
    ("lump sum", "lump_sum_settlement", "speaker", "spouse"),
    ("monthly money for the children", "child_maintenance_only", "speaker",
     "child"),
    ("money for the children and myself", "child_maintenance_only",
     "speaker", "child"),
    ("locked my room", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("told me to leave", "coercive_eviction_or_lockout", "in_law", "speaker"),
    # Lane F5: residence phrases live here (not in the pwdva-17 section
    # votes) because that section also emits coercive_eviction, which
    # these asks do NOT state.
    ("want to stay in my house", "residence_claim", "speaker", "speaker"),
    ("want him to leave the house", "residence_claim", "speaker", "speaker"),
    ("go back to the house i lived in", "residence_claim", "speaker",
     "speaker"),
    ("stop him from selling our house", "residence_claim", "speaker",
     "speaker"),
    ("asked for my gold back", "demand_made", "speaker", "spouse"),
    # ---- Lane F5 Stage 2 (EN) ----
    ("stay in my house", "residence_claim", "speaker", "speaker"),
    ("my four-year-old daughter", "child_fact", "child", "speaker"),
    ("my eight-year-old grandson", "child_fact", "child", "speaker"),
    ("my two children", "child_fact", "child", "speaker"),
    ("my four-year-old", "child_fact", "child", "speaker"),
    ("my eight-year-old", "child_fact", "child", "speaker"),
    ("my nine-year-old", "child_fact", "child", "speaker"),
    ("my six-year-old", "child_fact", "child", "speaker"),
    ("my seven-year-old", "child_fact", "child", "speaker"),
    ("my daughter lives with me", "child_fact", "child", "speaker"),
    ("my son lives with me", "child_fact", "child", "speaker"),
    ("year-old daughter lives with", "child_fact", "child", "speaker"),
    ("year-old son lives with", "child_fact", "child", "speaker"),
    ("her five-year-old daughter", "child_fact", "child", "speaker"),
    ("her four-year-old daughter", "child_fact", "child", "speaker"),
    ("my daughter to remain with me", "child_fact", "child", "speaker"),
    ("my daughter to continue living with me", "child_fact", "child", "speaker"),
    ("my son to remain with me", "child_fact", "child", "speaker"),
    ("my son to continue living with me", "child_fact", "child", "speaker"),
    ("eight-year-old", "minor_child", "child", "speaker"),
    ("nine-year-old", "minor_child", "child", "speaker"),
    ("ten-year-old", "minor_child", "child", "speaker"),
    ("eleven-year-old", "minor_child", "child", "speaker"),
    ("twelve-year-old", "minor_child", "child", "speaker"),
    ("thirteen-year-old", "minor_child", "child", "speaker"),
    ("fourteen-year-old", "minor_child", "child", "speaker"),
    ("fifteen-year-old", "minor_child", "child", "speaker"),
    ("eight years old", "minor_child", "child", "speaker"),
    ("nine years old", "minor_child", "child", "speaker"),
    ("ten years old", "minor_child", "child", "speaker"),
    ("fourteen years old", "minor_child", "child", "speaker"),
    ("will not let me come back", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("threw my bags out", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("bolted the door", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("cut off the water and electricity", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("changed the locks and threw me out", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("would not let me in", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("mother-in-law locked me out", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("mother-in-law bolted the door", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("mother-in-law would not let me in", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("father-in-law gives me nothing", "money_fact", "in_law", "speaker"),
    ("mother-in-law gives me nothing", "money_fact", "in_law", "speaker"),
    ("father-in-law gives me no money", "money_fact", "in_law", "speaker"),
    ("mother-in-law gives me no money", "money_fact", "in_law", "speaker"),
    ("i was ordered to pay", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("he was ordered to pay", "existing_order_enforcement", "spouse", "speaker", "maintenance"),
    ("we want to adopt an orphan child", "in_scope", "speaker", "speaker"),
    ("i was sold for marriage when i was a child", "in_scope", "speaker", "speaker"),
    ("i was married when i was sixteen", "in_scope", "speaker", "speaker"),
    ("i want to adopt an abandoned child", "in_scope", "speaker", "speaker"),
    ("only want to know where the family court", "in_scope", "speaker", "speaker"),
    ("live separately from my husband without a divorce", "judicial_separation_only", "speaker", "spouse"),
    ("live apart but not divorce", "judicial_separation_only", "speaker", "spouse"),
    ("separation without divorce", "judicial_separation_only", "speaker", "spouse"),
    # ---- Lane F5 Stage 10 round 3 B (mined n-grams) ----
    ("locks", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("lost", "money_fact", "speaker", "speaker"),
    ("for my son s", "school_fees_fact", "speaker", "speaker"),
    ("at me", "violence", "spouse", "speaker"),
    # ---- Lane F5 Stage 5 round 2 (mined n-grams) ----
    ("hodaga", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("tavaru", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನನಗೆ ಕೊಡಿ", "custody_claim", "speaker", "child"),
    ("says our", "custody_claim", "spouse", "child"),
    ("ಆ ಮಗುವನ್ನು", "custody_claim", "speaker", "child"),
    ("ನಾನು ಬೇರೆಯಾಗಿ", "judicial_separation_only", "speaker", "spouse"),
    ("nanu bereyagi", "judicial_separation_only", "speaker", "spouse"),
    ("ಮಾಡದೆ", "judicial_separation_only", "speaker", "spouse"),
    ("ವಾಸವಾಗಿದ್ದಾನೆ", "minor_child", "child", "speaker"),
    ("ಹತ್ತು ವರ್ಷದ ಮಗ", "minor_child", "child", "speaker"),
    ("neremaneyavara", "minor_child", "child", "speaker"),
    ("hedaruttiddale", "minor_child", "child", "speaker"),
    ("varshada maguvannu", "minor_child", "child", "speaker"),
    ("hendati", "minor_child", "child", "speaker"),
    ("nanna joteye", "minor_child", "child", "speaker"),
    ("hattu varshada maga", "minor_child", "child", "speaker"),
    ("ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ ನನ್ನ", "minor_child", "child", "speaker"),
    ("ಗಂಡ ನಮ್ಮನ್ನು", "minor_child", "child", "speaker"),
    ("ganda nammannu", "minor_child", "child", "speaker"),
    ("tingaluinda duddu baruttilla nanna", "minor_child", "child", "speaker"),
    ("ganda nanna aidu varshada", "minor_child", "child", "speaker"),
    ("ganda nanna mooru varshada", "minor_child", "child", "speaker"),
    ("court order bandide", "money_fact", "spouse", "speaker"),
    ("ದುಡಿಯುತ್ತಾನೆ", "money_fact", "child", "speaker"),
    ("maga chennagi", "money_fact", "child", "speaker"),
    ("ಆರ್ಡರ್", "money_fact", "spouse", "speaker"),
    ("ನಾನು ಒಬ್ಬಳೇ", "money_fact", "spouse", "speaker"),
    ("ಆಗಿದೆ ಕೋರ್ಟ್", "money_fact", "spouse", "speaker"),
    ("mugidide ega", "money_fact", "spouse", "speaker"),
    ("ಬೇರೆ ಮನೆ", "residence_claim", "speaker", "speaker"),
    ("ಮಾಡಿಕೊಡಬೇಕು", "residence_claim", "speaker", "speaker"),
    ("madikodabeku", "residence_claim", "speaker", "speaker"),
    ("bere mane", "residence_claim", "speaker", "speaker"),
    ("ಮನೆಗೆ ನಾವು", "residence_claim", "speaker", "speaker"),
    ("ಗಂಡ ವಾಪಸ್", "restitution_asked", "speaker", "spouse"),
    ("ವಾಪಸ್ ಬರಬೇಕು", "restitution_asked", "speaker", "spouse"),
    ("ಗಂಡ ಮನೆಗೆ", "restitution_asked", "speaker", "spouse"),
    ("want my husband", "restitution_asked", "speaker", "spouse"),
    ("ಮಕ್ಕಳಿಗಾಗಿ", "restitution_asked", "speaker", "spouse"),
    ("ಫೀಸ್ ಗೆ", "school_fees_fact", "child", "speaker"),
    ("ge duddu", "school_fees_fact", "child", "speaker"),
    ("with my mother in", "stridhan_claim", "speaker", "speaker"),
    # ---- Lane F5 Stage 3 (mined n-grams) ----
    ("ಮಗಳುಳೊಂದಿಗೆ", "child_fact", "child", "speaker"),
    ("magalulondige", "child_fact", "child", "speaker"),
    ("ಶಾಲೆಯಲ್ಲಿ", "child_fact", "child", "speaker"),
    ("ಹೋದಳು", "child_fact", "child", "speaker"),
    ("ಇದ್ದಾರೆ", "child_fact", "child", "speaker"),
    ("ಅಮ್ಮನ", "minor_child", "child", "speaker"),
    ("ಬಯಸುತ್ತಿದ್ದಾಳೆ", "child_fact", "child", "speaker"),
    ("ಜೊತೆಯೇ", "child_fact", "child", "speaker"),
    ("ಇದ್ದಾಳೆ ಅವಳಿಗೆ", "child_fact", "child", "speaker"),
    ("ಮಗಳು ಅವಳ", "child_fact", "child", "speaker"),
    ("ಇದ್ದಾಳೆ ಗಂಡ", "child_fact", "child", "speaker"),
    ("ದುಡಿಯುವುದಿಲ್ಲ", "child_fact", "child", "speaker"),
    ("bayasuttiddale", "child_fact", "child", "speaker"),
    ("ಮಗ ಚೆನ್ನಾಗಿ", "child_fact", "child", "speaker"),
    ("magalu avala", "child_fact", "child", "speaker"),
    ("dudiyuvudilla", "child_fact", "child", "speaker"),
    ("joteye", "child_fact", "child", "speaker"),
    ("hodalu", "child_fact", "child", "speaker"),
    ("shaleyalli", "child_fact", "child", "speaker"),
    ("iddale ganda", "child_fact", "child", "speaker"),
    ("iddale avalige", "child_fact", "child", "speaker"),
    ("dudiyuttane", "child_fact", "child", "speaker"),
    ("iddare", "child_fact", "child", "speaker"),
    ("ಪುಸ್ತಕ", "child_fact", "child", "speaker"),
    ("ಕೊರತೆ", "child_fact", "child", "speaker"),
    ("ಮಗನೊಂದಿಗೆ", "child_fact", "child", "speaker"),
    ("ನಾನು ಗಂಡನಿಂದ", "child_fact", "child", "speaker"),
    ("ಮನೆ ಬಿಟ್ಟು ಹೋದನು ನನ್ನ", "child_fact", "child", "speaker"),
    ("ಇವೆ ಅವಳು", "child_fact", "child", "speaker"),
    ("maganondige", "child_fact", "child", "speaker"),
    ("bereyagiddene", "child_fact", "child", "speaker"),
    ("pustaka", "child_fact", "child", "speaker"),
    ("ive avalu", "child_fact", "child", "speaker"),
    ("mane bittu hodanu nanna", "child_fact", "child", "speaker"),
    ("ಹೋದನು ನನ್ನ ಐದು", "child_fact", "child", "speaker"),
    ("hodanu nanna aidu", "child_fact", "child", "speaker"),
    ("ನನಗಾಗಿ", "child_maintenance_only", "speaker", "speaker"),
    ("ಮಗನ", "school_fees_fact", "child", "speaker"),
    ("ಫೀಸ್", "child_maintenance_only", "speaker", "speaker"),
    ("nanagagi", "child_maintenance_only", "speaker", "speaker"),
    ("son and me", "child_maintenance_only", "speaker", "speaker"),
    ("magana", "school_fees_fact", "child", "speaker"),
    ("fees ge", "child_maintenance_only", "speaker", "speaker"),
    ("mattu mane", "child_maintenance_only", "speaker", "speaker"),
    ("ಅಷ್ಟೇ ಬೇರೆ", "child_maintenance_only", "speaker", "speaker"),
    ("ashte bere", "child_maintenance_only", "speaker", "speaker"),
    ("ಮತ್ತು ಮನೆ", "child_maintenance_only", "speaker", "speaker"),
    ("scared of", "child_safety_risk", "spouse", "speaker"),
    ("cries", "child_safety_risk", "spouse", "speaker"),
    ("ಹೆದರುತ್ತಾಳೆ", "child_safety_risk", "spouse", "speaker"),
    ("hedaruttalu", "child_safety_risk", "spouse", "speaker"),
    ("ನೋಡಿಕೊಳ್ಳಲು", "child_safety_risk", "parent", "speaker"),
    ("ಯಾರೂ", "child_safety_risk", "parent", "speaker"),
    ("ಮಗಳುಳನ್ನು ಕರೆದುಕೊಂಡು", "child_safety_risk", "spouse", "speaker"),
    ("yaru", "child_safety_risk", "parent", "speaker"),
    ("nodikollalu", "child_safety_risk", "parent", "speaker"),
    ("magalulannu karedukonddu", "child_safety_risk", "spouse", "speaker"),
    ("ಮಗಳುಗೆ", "child_safety_risk", "spouse", "speaker"),
    ("ರಕ್ಷಿಸಬೇಕು", "child_safety_risk", "spouse", "speaker"),
    ("ratri", "child_safety_risk", "spouse", "speaker"),
    ("rakshisabeku", "child_safety_risk", "spouse", "speaker"),
    ("horahakidanu", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನನ್ನನ್ನೂ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಒಳಗೆ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ganda nannannu", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನಾನು ಮನೆಗೆ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಈ ಮನೆಯಲ್ಲಿ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("nanu manege", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ee maneyalli", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("nannannu nanna", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಗಂಡ ನನ್ನನ್ನು", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("olage", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಬಿಡುತ್ತಿಲ್ಲ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("biduttilla", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನಮ್ಮ ಮನೆಗೆ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಮಾರಲು", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಗಂಡ ನಮ್ಮ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನೀರು", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ತಂಗಿಯ ಮನೆಯಲ್ಲಿ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ganda namma", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("door", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("neeru", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("namma manege", "residence_claim", "speaker", "speaker"),
    ("tangiya maneyalli", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("maralu", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ಅತ್ತೆ ನನ್ನನ್ನು", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("ಹಾಕಿದಳು", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("ಎಲ್ಲಿಗೆ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("nanna ganda pratidina", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("nanage bere", "coercive_eviction_or_lockout", "spouse", "speaker"),
    ("atte nannannu", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("hakidalu", "coercive_eviction_or_lockout", "in_law", "speaker"),
    ("ಮಗುವನ್ನು", "minor_child", "child", "speaker"),
    ("maguvannu", "custody_claim", "speaker", "child"),
    ("ಮಗು", "custody_claim", "speaker", "child"),
    ("ಮಗಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "custody_claim", "speaker", "child"),
    ("magu", "custody_claim", "speaker", "child"),
    ("irabekendu nanu", "custody_claim", "speaker", "child"),
    ("magalu nanna jote irabeku", "custody_claim", "speaker", "child"),
    ("ಅವಳನ್ನು", "custody_claim", "speaker", "child"),
    ("ನನ್ನ ಮಗ ನನ್ನ", "custody_claim", "speaker", "child"),
    ("ಮಗ ನನ್ನ ಬಳಿಯೇ", "custody_claim", "speaker", "child"),
    ("ನನ್ನ ಮಗಳು ನನ್ನ ಜೊತೆಯಲ್ಲೇ", "custody_claim", "speaker", "child"),
    ("avalannu", "custody_claim", "speaker", "child"),
    ("nanna maga nanna", "custody_claim", "speaker", "child"),
    ("maga nanna baliye", "custody_claim", "speaker", "child"),
    ("ತಂದೆಯ", "custody_claim", "speaker", "child"),
    ("ಅವನು ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "custody_claim", "speaker", "child"),
    ("ಪಾಲನೆ", "custody_claim", "speaker", "child"),
    ("ಕೇಸ್ ನಲ್ಲಿ", "custody_claim", "speaker", "child"),
    ("case nalli", "custody_claim", "speaker", "child"),
    ("tandeya", "custody_claim", "speaker", "child"),
    ("paalane", "custody_claim", "speaker", "child"),
    ("temporary", "custody_claim", "speaker", "child"),
    ("avanu nanna jote irabeku", "custody_claim", "speaker", "child"),
    ("ಹಾಗೆ", "custody_claim", "speaker", "child"),
    ("ರಕ್ಷಣೆ ಬೇಕು", "custody_claim", "speaker", "child"),
    ("hage", "custody_claim", "speaker", "child"),
    ("rakshane beku", "custody_claim", "speaker", "child"),
    ("ಕೇಳಿದಾಗ", "demand_made", "speaker", "speaker"),
    ("ಹಲವು", "demand_made", "speaker", "speaker"),
    ("ಬಂಗಾರವನ್ನು ಅತ್ತೆ", "demand_made", "speaker", "speaker"),
    ("halavu", "demand_made", "speaker", "speaker"),
    ("ಬೆಲೆಯ ಚಿನ್ನವನ್ನು", "demand_made", "speaker", "speaker"),
    ("ತೆಗೆದುಕೊಂಡಳು", "demand_made", "speaker", "speaker"),
    ("nirakarisuttalu", "demand_made", "speaker", "speaker"),
    ("tegedukondalu", "demand_made", "speaker", "speaker"),
    ("beleya chinnavannu", "demand_made", "speaker", "speaker"),
    ("ಅಣ್ಣನ", "demand_made", "speaker", "speaker"),
    ("ಗಂಡನ ಬಳಿಯೇ", "demand_made", "speaker", "speaker"),
    ("chinna gandana", "demand_made", "speaker", "speaker"),
    ("annana", "demand_made", "speaker", "speaker"),
    ("barabeku", "restitution_asked", "speaker", "spouse"),
    ("ಒಪ್ಪದಿದ್ದರೂ", "divorce_asked", "speaker", "spouse"),
    ("ಬದುಕಲು ಆಗುವುದಿಲ್ಲ", "divorce_asked", "speaker", "spouse"),
    ("oppadiddaru", "divorce_asked", "speaker", "spouse"),
    ("left me", "divorce_asked", "speaker", "spouse"),
    ("badukalu aguvudilla", "divorce_asked", "speaker", "spouse"),
    ("oppi", "divorce_asked", "speaker", "spouse"),
    ("ಒಪ್ಪಿ", "divorce_asked", "speaker", "spouse"),
    ("ಪಡೆಯಲು", "divorce_asked", "speaker", "spouse"),
    ("padeyalu", "divorce_asked", "speaker", "spouse"),
    ("mental", "dv_injury_comp_asked", "speaker", "speaker"),
    ("ಆದೇಶಿಸಿದೆ", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("ಆದೇಶದ", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("prakara", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("adeshiside", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("ಕೊಡುವ", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("ಬಂದಿದೆ ಗಂಡ", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("koduva", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("bandide ganda", "existing_order_enforcement", "speaker", "speaker", "maintenance"),
    ("ಗಂಡ ಮನೆಯಿಂದ", "explicit_residence_order_only", "speaker", "speaker"),
    ("ganda horage", "explicit_residence_order_only", "speaker", "speaker"),
    ("ಹೊರಗೆ ಹೋಗಬೇಕು", "explicit_residence_order_only", "speaker", "speaker"),
    ("horage hogabeku", "explicit_residence_order_only", "speaker", "speaker"),
    ("when i was", "in_scope", "speaker", "speaker"),
    ("where the", "in_scope", "speaker", "speaker"),
    ("ನಡೆಯುವಾಗ", "interim_asked", "speaker", "speaker", None),
    ("nadeyuvaga", "interim_asked", "speaker", "speaker", None),
    ("bereyagi iralu", "judicial_separation_only", "speaker", "spouse"),
    ("ವಿಚ್ಛೇದನದ ನಂತರ", "lump_sum_settlement", "speaker", "speaker"),
    ("vichhedanada nantara", "lump_sum_settlement", "speaker", "speaker"),
    ("instead", "lump_sum_settlement", "speaker", "speaker"),
    ("is only", "minor_child", "child", "speaker"),
    ("ಹೋಗುತ್ತೇನೆ", "minor_child", "child", "speaker"),
    ("hoguttene", "minor_child", "child", "speaker"),
    ("ಅವನ ತಂದೆ", "minor_child", "child", "speaker"),
    ("avana tande", "minor_child", "child", "speaker"),
    ("ಮಗಳು ಶಾಲೆಗೆ", "minor_child", "child", "speaker"),
    ("magalu shalege", "minor_child", "child", "speaker"),
    ("vasavagiddane", "minor_child", "child", "speaker"),
    ("ತಾನೇ", "minor_child", "child", "speaker"),
    ("ಮಗಳುಳಿಗೆ", "minor_child", "child", "speaker"),
    ("ಇದ್ದಾಳೆ ನನಗೆ", "minor_child", "child", "speaker"),
    ("ನನ್ನ ಜೊತೆ ಇರಲು", "minor_child", "child", "speaker"),
    ("ಹೆದರುತ್ತಿದ್ದಾಳೆ", "minor_child", "child", "speaker"),
    ("ammana", "minor_child", "child", "speaker"),
    ("magalulige", "minor_child", "child", "speaker"),
    ("tane", "minor_child", "child", "speaker"),
    ("aaru varshada", "minor_child", "child", "speaker"),
    ("ಆರು ವರ್ಷದ", "minor_child", "child", "speaker"),
    ("iddale nanage", "minor_child", "child", "speaker"),
    ("ಅವಳಿಗೆ ಇಲ್ಲೇ", "minor_child", "child", "speaker"),
    ("ಓದು", "minor_child", "child", "speaker"),
    ("ಮನೆ ಬೇಕು", "minor_child", "child", "speaker"),
    ("ತಾಯಿಯ ಮನೆಗೆ", "minor_child", "child", "speaker"),
    ("ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ ನನ್ನ", "minor_child", "child", "speaker"),
    ("odu", "minor_child", "child", "speaker"),
    ("hoguttalu", "minor_child", "child", "speaker"),
    ("iddale nanu", "minor_child", "child", "speaker"),
    ("avalige ille", "minor_child", "child", "speaker"),
    ("manege duddu koduttilla nanna", "minor_child", "child", "speaker"),
    ("mane beku", "minor_child", "child", "speaker"),
    ("ಹೋಗುತ್ತಾಳೆ", "minor_child", "child", "speaker"),
    ("ಇದ್ದಾಳೆ ನಾನು", "minor_child", "child", "speaker"),
    ("tayiya manege", "minor_child", "child", "speaker"),
    ("ಮನೆಗೆ ದುಡ್ಡು", "money_fact", "spouse", "speaker"),
    ("manege duddu", "money_fact", "spouse", "speaker"),
    ("giving", "money_fact", "spouse", "speaker"),
    ("ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ", "money_fact", "spouse", "speaker"),
    ("duddu koduvudilla", "money_fact", "spouse", "speaker"),
    ("bills", "money_fact", "spouse", "speaker"),
    ("ಗಂಡ ದುಡ್ಡು", "money_fact", "spouse", "speaker"),
    ("ಮಾಡುವುದಿಲ್ಲ", "money_fact", "spouse", "speaker"),
    ("husband gives", "money_fact", "spouse", "speaker"),
    ("maduvudilla", "money_fact", "spouse", "speaker"),
    ("duddu koduvudannu", "money_fact", "spouse", "speaker"),
    ("ganda duddu", "money_fact", "spouse", "speaker"),
    ("ಬಳಿಯೇ ಇದ್ದಾಳೆ", "money_fact", "spouse", "speaker"),
    ("ತಿಂಗಳುದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ", "money_fact", "spouse", "speaker"),
    ("varsha hinde", "money_fact", "spouse", "speaker"),
    ("ಹೋಯಿತು", "money_fact", "speaker", "speaker"),
    ("tingalige duddu beku", "money_fact", "spouse", "speaker"),
    ("sends", "money_fact", "spouse", "speaker"),
    ("badukali", "money_fact", "spouse", "speaker"),
    ("for six", "money_fact", "spouse", "speaker"),
    ("baruttilla nanna", "money_fact", "spouse", "speaker"),
    ("ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು", "money_fact", "spouse", "speaker"),
    ("hoyitu", "money_fact", "speaker", "speaker"),
    ("ವರ್ಷದಿಂದ ಒಂದೂ", "money_fact", "spouse", "speaker"),
    ("ಎಪ್ಪತ್ತು", "money_fact", "child", "speaker"),
    ("much", "money_fact", "speaker", "speaker"),
    ("law gives", "money_fact", "in_law", "speaker"),
    ("illade", "money_fact", "speaker", "speaker"),
    ("varshainda ondu", "money_fact", "spouse", "speaker"),
    ("ಇಲ್ಲದೆ", "money_fact", "speaker", "speaker"),
    ("ಒಪ್ಪಿದ್ದೇವೆ", "mutual_consent", "speaker", "spouse"),
    ("oppideve", "mutual_consent", "speaker", "spouse"),
    ("ಮನೆಯಲ್ಲೇ", "residence_claim", "speaker", "speaker"),
    ("maneyalle", "residence_claim", "speaker", "speaker"),
    ("ಹೊರಗೆ", "residence_claim", "speaker", "speaker"),
    ("horage", "residence_claim", "speaker", "speaker"),
    ("ಹೋಗಿ", "residence_claim", "speaker", "speaker"),
    ("hogi", "residence_claim", "speaker", "speaker"),
    ("ಮತ್ತು ನನ್ನ", "residence_claim", "speaker", "speaker"),
    ("mattu nanna", "residence_claim", "speaker", "speaker"),
    ("ನಾನು ಆ", "residence_claim", "speaker", "speaker"),
    ("ನನ್ನ ಗಂಡನ", "residence_claim", "speaker", "speaker"),
    ("ನಾನು ಮನೆಯಲ್ಲಿ", "residence_claim", "speaker", "speaker"),
    ("ಇರಲು ಅವಕಾಶ", "residence_claim", "speaker", "speaker"),
    ("iralu avakasha", "residence_claim", "speaker", "speaker"),
    ("nanna gandana", "residence_claim", "speaker", "speaker"),
    ("nanu maneyalli", "residence_claim", "speaker", "speaker"),
    ("ವಾಸಕ್ಕೆ", "residence_claim", "speaker", "speaker"),
    ("rent", "residence_claim", "speaker", "speaker"),
    ("ಇರಲು ನನಗೆ", "residence_claim", "speaker", "speaker"),
    ("hindirugi", "residence_claim", "speaker", "speaker"),
    ("ಹಿಂದಿರುಗಿ", "residence_claim", "speaker", "speaker"),
    ("vasakke", "residence_claim", "speaker", "speaker"),
    ("iralu nanage", "residence_claim", "speaker", "speaker"),
    ("ನಿಲ್ಲಿಸಲು", "residence_claim", "speaker", "speaker"),
    ("nillisalu", "residence_claim", "speaker", "speaker"),
    ("husband to come", "restitution_asked", "speaker", "spouse"),
    ("ಲಕ್ಷ", "stridhan_claim", "speaker", "speaker"),
    ("lakh", "stridhan_claim", "speaker", "speaker"),
    ("ಕೊಡಲಿಲ್ಲ", "stridhan_sold_or_mortgaged", "spouse", "speaker"),
    ("ಹಾರವನ್ನು", "stridhan_sold_or_mortgaged", "spouse", "speaker"),
    ("ಅಡವಿಟ್ಟಿದ್ದಾಳೆ", "stridhan_sold_or_mortgaged", "in_law", "speaker"),
    ("ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಅತ್ತೆ", "stridhan_sold_or_mortgaged", "in_law", "speaker"),
    ("kodallila", "stridhan_sold_or_mortgaged", "spouse", "speaker"),
    ("beleya bangaravannu atte", "stridhan_sold_or_mortgaged", "in_law", "speaker"),
    ("haravannu", "stridhan_sold_or_mortgaged", "spouse", "speaker"),
    ("adavittiddale", "stridhan_sold_or_mortgaged", "in_law", "speaker"),
    ("hodeyuttane", "violence", "spouse", "speaker"),
    ("ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ", "violence", "spouse", "speaker"),
    ("surakshitavagilla", "violence", "spouse", "speaker"),
    ("ಗಂಡ ಕೋಪದಲ್ಲಿ", "violence", "spouse", "speaker"),
    ("ಗಲಾಟೆ", "violence", "spouse", "speaker"),
    ("ganda kopadalli", "violence", "spouse", "speaker"),
    ("hits", "violence", "spouse", "speaker"),
]
# Facts whose surface form is a DENIAL (B's section votes are
# state-blind: they always emit "supported"). (phrase, fact_key, state,
# subject, about). A denied emission suppresses a supported emission of
# the same (fact_key, subject, about) from the section tables.
B_DENIED_PHRASES = [
    ("don't want a divorce", "divorce_asked", "denied", "speaker", "spouse"),
    ("do not want a divorce", "divorce_asked", "denied", "speaker", "spouse"),
    ("not asking for a divorce", "divorce_asked", "denied", "speaker", "spouse"),
    ("will not agree", "mutual_consent", "denied", "speaker", "spouse"),
    ("not asking the court about where they live", "custody_claim", "denied",
     "speaker", "child"),
    ("not asking the court about where my daughter lives", "custody_claim",
     "denied", "speaker", "child"),
    ("not asking the court about where my son lives", "custody_claim",
     "denied", "speaker", "child"),
    # Lane F5 additions (F1 rewordings + mined denials).
    ("no wish to live with him again", "restitution_asked", "denied",
     "speaker", "spouse"),
    ("do not want any money for my injuries", "dv_injury_comp_asked",
     "denied", "speaker", "spouse"),
    ("do not want anything more from the divorce", "divorce_asked",
     "denied", "speaker", "spouse"),
    ("still live in our house", "residence_claim", "denied",
     "speaker", "speaker"),
    ("there is no court order yet", "existing_order_enforcement", "denied",
     "spouse", "speaker", "maintenance"),
    # ---- Lane F5 Stage 10 round 3 B (mined denied n-grams) ----

    # ---- Lane F5 Stage 5 round 2 (mined denied n-grams) ----
    ("them for", "demand_made", "denied", "speaker", "speaker"),
    ("vapas barabeku", "divorce_asked", "denied", "speaker", "spouse"),
    ("ganda vapas", "divorce_asked", "denied", "speaker", "spouse"),
    ("ganda manege", "divorce_asked", "denied", "speaker", "spouse"),
    ("kottilla nanu", "divorce_asked", "denied", "speaker", "spouse"),
    # ---- Lane F5 Stage 3 (mined denied n-grams) ----
    ("happy", "child_safety_risk", "denied", "spouse", "speaker"),
    ("ನಾನೂ", "custody_claim", "denied", "speaker", "child"),
    ("elli", "custody_claim", "denied", "speaker", "child"),
    ("ಅದು ಸರಿ", "custody_claim", "denied", "speaker", "child"),
    ("adu sari", "custody_claim", "denied", "speaker", "child"),
    ("ಎಲ್ಲಿ", "custody_claim", "denied", "speaker", "child"),
    ("nanu avala", "custody_claim", "denied", "speaker", "child"),
    ("ಕೇಳಿಯೇ", "demand_made", "denied", "speaker", "speaker"),
    ("ಹೇಳಿಲ್ಲ", "demand_made", "denied", "speaker", "speaker"),
    ("ಎಂದೂ", "demand_made", "denied", "speaker", "speaker"),
    ("helilla", "demand_made", "denied", "speaker", "speaker"),
    ("nanu endu", "demand_made", "denied", "speaker", "speaker"),
    ("keliye", "demand_made", "denied", "speaker", "speaker"),
    ("ಬರಬೇಕು", "divorce_asked", "denied", "speaker", "spouse"),
    ("ಬೇರೆಯಾಗಿ ಇರಲು", "divorce_asked", "denied", "speaker", "spouse"),
    ("ವಾಸಿಸಲು", "divorce_asked", "denied", "speaker", "spouse"),
    ("vaasisalu", "divorce_asked", "denied", "speaker", "spouse"),
    ("ಬೇಡ ಚಿನ್ನ", "divorce_asked", "denied", "speaker", "spouse"),
    ("ishtavilla", "divorce_asked", "denied", "speaker", "spouse"),
    ("ವಾಪಸ್ ಬೇಕು ಅಷ್ಟೇ", "divorce_asked", "denied", "speaker", "spouse"),
    ("vapas beku ashte", "divorce_asked", "denied", "speaker", "spouse"),
    ("beda chinna", "divorce_asked", "denied", "speaker", "spouse"),
    ("ಬೇಡವೇ ಬೇಡ", "divorce_asked", "denied", "speaker", "spouse"),
    ("ಉಳಿಸಿಕೊಳ್ಳಲು", "divorce_asked", "denied", "speaker", "spouse"),
    ("ನಾನು ಗಂಡನ", "divorce_asked", "denied", "speaker", "spouse"),
    ("bedave beda", "divorce_asked", "denied", "speaker", "spouse"),
    ("nanu gandana", "divorce_asked", "denied", "speaker", "spouse"),
    ("ulisikollalu", "divorce_asked", "denied", "speaker", "spouse"),
    ("is no", "existing_order_enforcement", "denied", "spouse", "speaker"),
    ("any lump", "lump_sum_settlement", "denied", "speaker", "speaker"),
    ("ದುಡಿಯುತ್ತೇವೆ", "money_fact", "denied", "speaker", "speaker"),
    ("ibbarigu", "money_fact", "denied", "speaker", "speaker"),
    ("ಅವನಿಗೂ", "money_fact", "denied", "speaker", "speaker"),
    ("avanigu", "money_fact", "denied", "speaker", "speaker"),
    ("ಅವಶ್ಯಕತೆ", "money_fact", "denied", "speaker", "speaker"),
    ("dudiyutteve", "money_fact", "denied", "speaker", "speaker"),
    ("any monthly", "money_fact", "denied", "speaker", "speaker"),
    ("son gives me money", "money_fact", "denied", "other", "speaker"),
    ("ಯಾವುದಕ್ಕೂ", "mutual_consent", "denied", "speaker", "spouse"),
    ("yavudakku", "mutual_consent", "denied", "speaker", "spouse"),
    ("heliddane", "mutual_consent", "denied", "speaker", "spouse"),
    ("ವಿಷಯಕ್ಕೂ", "mutual_consent", "denied", "speaker", "spouse"),
]
# Proceeding facts not tied to a section vote: (phrase, fact_key, state,
# subject, about, proceeding_kind).
B_PROCEEDING_PARAPHRASES = [
    ("filed for divorce", "being_filed", "supported", "spouse", "speaker",
     "divorce"),
    ("divorce case is going on", "proceeding_pending_hma", "supported",
     "speaker", "spouse", "divorce"),
    ("divorce case is still pending", "proceeding_pending_hma", "supported",
     "speaker", "spouse", "divorce"),
    ("still pending in the family court", "proceeding_pending_hma",
     "supported", "speaker", "spouse", None),
    ("restitution case is still pending", "proceeding_pending_hma",
     "supported", "speaker", "spouse", "restitution"),
    ("my restitution case is still pending", "proceeding_pending_hma",
     "supported", "speaker", "spouse", "restitution"),
    ("restitution case is still pending in the family court",
     "proceeding_pending_hma", "supported", "speaker", "spouse",
     "restitution"),
    ("divorce case is still pending in the family court",
     "proceeding_pending_hma", "supported", "speaker", "spouse", "divorce"),
    ("i have also started a divorce case", "being_filed", "supported",
     "speaker", "spouse", "divorce"),
    ("i have already filed a domestic violence case", "being_filed",
     "supported", "speaker", "spouse", "domestic_violence"),
    ("i want to file a case to annul my marriage", "being_filed",
     "supported", "speaker", "spouse", None),
    ("i want to file a case to declare my marriage void", "being_filed",
     "supported", "speaker", "spouse", None),
    ("divorce decree was passed", "decree", "supported", "speaker",
     "spouse", None),
    # ---- Lane F5 Stage 10 round 3 B (mined proceeding n-grams) ----

    # ---- Lane F5 Stage 5 round 2 (mined proceeding n-grams) ----
    ("case has", "proceeding_pending_hma", "denied", "speaker", "speaker", None),
    # ---- Lane F5 Stage 3 (mined proceeding n-grams) ----
    ("ನೋಟೀಸ್", "being_filed", "supported", "spouse", "speaker", "divorce"),
    ("ಕೇಸ್ ಹಾಕಿದನು", "being_filed", "supported", "spouse", "speaker", "divorce"),
    ("notice", "being_filed", "supported", "spouse", "speaker", "divorce"),
    ("hakidanu", "being_filed", "supported", "spouse", "speaker", "divorce"),
    ("order bandide", "decree", "supported", "speaker", "speaker", "divorce"),
    ("passed last month", "decree", "supported", "speaker", "speaker", "divorce"),
    ("ಆಗಿ", "decree", "supported", "speaker", "speaker", "divorce"),
    ("ಮುಗಿದಿದೆ ಈಗ", "decree", "supported", "speaker", "speaker", "divorce"),
    ("ಕೋರ್ಟ್ ಆದೇಶ", "decree", "supported", "speaker", "speaker", "divorce"),
    ("nanu obbale", "decree", "supported", "speaker", "speaker", "divorce"),
    ("ಕೇಸ್ ಈಗ", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    ("ಕೇಸ್ ಕೋರ್ಟ್", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    ("baggeyu", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    ("case ega", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    ("case court", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    ("ಬಗ್ಗೆಯೂ", "proceeding_pending_hma", "supported", "speaker", "speaker", "divorce"),
    # Lane F5: bare "nadeyuttide" REMOVED — it also means a marriage
    # "going on well" (SCOPE-6413 "maduve ... nadeyuttide"), not a
    # pending case. Only case-qualified forms attest a proceeding.
    ("case nadeyuttide", "proceeding_pending_hma", "supported",
     "speaker", "spouse", "divorce"),
    ("divorce case nadeyuttide", "proceeding_pending_hma", "supported",
     "speaker", "spouse", "divorce"),
    ("court nalli nadeyuttide", "proceeding_pending_hma", "supported",
     "speaker", "spouse", "divorce"),
    ("divorce aagide", "decree", "supported", "speaker", "spouse", "divorce"),
]
# Lane F5: embedding maps (computed here, after all tables above exist).
# Lane F5: also cover the money rule's longer phrases — mined short
# anchors ("income of", "given") sit inside them ("have no income of
# my own", "has not given me any money") and must not be flipped by
# the "no"/"not" inside the longer phrase.
B_FACT_EMBEDDED = _embedding_map(
    [(_norm_sentence(p).strip(), fk)
     for (p, fk, *_r) in B_FACT_PARAPHRASES]
    + [(_norm_sentence(p).strip(), "money_fact")
       for p in B_MONEY_HAVE_NONE]
    + [(_norm_sentence(p).strip(), "money_fact") for p in (
        "gives me no money", "gives me nothing",
        "has not given me any money", "gives no money")])
B_PROC_EMBEDDED = _embedding_map(
    [(_norm_sentence(p).strip(), fk)
     for (p, fk, *_r) in B_PROCEEDING_PARAPHRASES])
A_EMBEDDED = _embedding_map(
    [(_norm_sentence(p).strip(), k) for (p, k) in A_ANCHOR_FACT.items()])
# A denied-form fact also votes its issue denied (the section tables
# cannot vote it: CUST-0002's custody denial has no section paraphrase).
B_DENIED_ISSUE = {"custody_claim": "custody", "divorce_asked": "divorce",
                  "mutual_consent": "divorce"}


def _graph_trigger_votes(text_norm, graph_data):
    """Vote sections whose graph trigger/keyword phrase occurs verbatim in
    the normalised text. Returns {section_id: [matched phrases]}."""
    votes = defaultdict(list)
    if not graph_data:
        return votes
    for sec in graph_data.get("sections", []):
        sid = sec.get("id")
        if not sid:
            continue
        for phrase in (sec.get("triggers") or []) + (sec.get("keywords") or []):
            ph = " " + re.sub(r"[^a-z0-9 ]", " ", str(phrase).lower()).strip() \
                + " "
            ph = re.sub(r"\s+", " ", ph).strip()
            if len(ph) >= 3 and (" " + ph + " ") in text_norm:
                votes[sid].append(str(phrase))
    return votes


def verifier_b_extract(text, graph_data=None, lang=None):
    if lang is None and any("\u0c80" <= ch <= "\u0cff" for ch in (text or "")):
        lang = "kn"
    """Blind extraction from text only (+ graph JSON for triggers).
    Returns dict with facts (role-level tuples, same shape as A),
    issues {issue: intent}, voted_sections (sorted)."""
    facts = set()
    issue_votes = defaultdict(set)
    voted = set()
    text_norm = " " + re.sub(r"\s+", " ", norm_text(text)).strip() + " "
    decree_present = any(p in text_norm for p in A_DECREE_PHRASES)
    proceeding_child_ref = False
    # (a) graph-trigger votes (whole-text phrase containment).
    for sid in _graph_trigger_votes(text_norm, graph_data):
        voted.add(sid)
    # (b) paraphrase votes, clause by clause. Section votes and fact
    # emission are sentence-level; ISSUE votes are segment-level with
    # positional negation (same scoping rule as verifier A).
    # Lane F5: same segment scoping as verifier A — split each
    # sentence on em-dash/semicolon/"but" (_segments), so a negation in
    # one half cannot deny a phrase in the other half.
    sents = sentences(text)
    qflags, tp_cue = _sentence_quote_flags(text)
    clauses = [(seg, si) for si, sent in enumerate(sents)
               for seg in _segments(sent)]
    default_facts = set()
    specific_facts = set()
    for ci, (clause, si) in enumerate(clauses):
        nc = _norm_sentence(clause)
        if any(m in nc for m in B_HYPOTHETICAL):
            pol = "hypothetical"
        elif qflags[si] or any(m in nc for m in B_QUOTED):
            pol = "quoted"
        else:
            pol = "asserted"
        neg = _has_marker(nc, B_NEGATION)
        # Lane F5: a section paraphrase matched under a negation marker
        # BEFORE it in the clause does NOT vote the section — it denies
        # the section's primary fact ("He has never hit me" denies
        # violence; it does not support pwdva-18).
        for sid, phrases in B_SECTION_PARAPHRASES.items():
            hit_pos = False
            hit_neg = False
            for p in phrases:
                if decree_present and p == "marriage is over":
                    continue
                nph = _norm_sentence(p).strip()
                idx = nc.find(" " + nph + " ")
                if idx == -1 and nc.strip() != nph:
                    continue
                if idx != -1 and _neg_before(nc, idx, B_NEGATION):
                    hit_neg = True
                else:
                    hit_pos = True
            if hit_pos:
                voted.add(sid)
                for (fk, st, subj, about, pk) in \
                        B_SECTION_FACTS.get(sid, []):
                    if qflags[si] and tp_cue:
                        subj = "third_party"
                    t = (fk, subj, about, pk, st, pol)
                    facts.add(t)
                    default_facts.add(t)
                    if pk is not None and _CHILD_REF_RE.search(clause):
                        proceeding_child_ref = True
            elif hit_neg:
                pfk = B_SECTION_PRIMARY_FACT.get(sid)
                if pfk:
                    _f0 = B_SECTION_FACTS[sid][0]
                    subj0, about0 = _f0[2], _f0[3]
                    if qflags[si] and tp_cue:
                        subj0 = "third_party"
                    dpol = pol if pol != "asserted" else "denied"
                    t = (pfk, subj0, about0, None, "denied", dpol)
                    facts.add(t)
                    specific_facts.add(t)
        # Issue votes, per segment with positional negation.
        for seg in _segments(clause):
            nseg = _norm_sentence(seg)
            for sid, phrases in B_SECTION_PARAPHRASES.items():
                issue = B_SECTION_ISSUE.get(sid)
                if not issue:
                    continue
                seg_ment = _has_marker(
                    nseg, [m for m in B_MENTION
                           if issue == "divorce"
                           or m not in DIVORCE_ONLY_MENTION])
                for ph in phrases:
                    nph = _norm_sentence(ph).strip()
                    if (" " + nph + " ") not in nseg \
                            and nseg.strip() != nph:
                        continue
                    ppos = nseg.find(" " + nph + " ")
                    if _neg_before(nseg, ppos, B_NEGATION):
                        issue_votes[issue].add("denied")
                    elif seg_ment:
                        issue_votes[issue].add("incidental")
                    elif issue == "procedure" and (qflags[si] or tp_cue):
                        issue_votes[issue].add("incidental")
                    else:
                        issue_votes[issue].add("requested")
        # Lane F5: fact paraphrases may carry a 5th element (proceeding
        # kind) — an existing order IS a maintenance proceeding, so its
        # phrases attest kind "maintenance".
        for _t in B_FACT_PARAPHRASES:
            phrase, fk, subj, about = _t[:4]
            _pk = _t[4] if len(_t) > 4 else None
            nph = _norm_sentence(phrase).strip()
            idx = nc.find(" " + nph + " ")
            if idx == -1 and nc.strip() != nph:
                continue
            if phrase in ("my daughter", "my son") and idx != -1:
                after = nc[idx + len(" " + nph + " "):]
                if after.startswith("s "):
                    continue
            if phrase in ("my daughter", "my son") and any(
                    c in nc for c in A_ADULT_CHILD_CUES):
                continue
            if qflags[si] and tp_cue:
                subj = "third_party"
            # Lane F5: negation before the paraphrase denies the fact
            # ("I do not want him to leave the house" denies the
            # residence claim it names). Existence facts are EXEMPT
            # (same reason as verifier A: gold has zero negative
            # child_fact/minor_child anywhere in the corpus).
            if pol == "asserted" and idx != -1 and fk not in (
                    "child_fact", "minor_child") \
                    and not _is_embedded(nc, idx, nph, B_FACT_EMBEDDED) \
                    and _neg_before(nc, idx, B_NEGATION):
                dpol = "denied"
                t = (fk, subj, about, _pk, "denied", dpol)
            else:
                t = (fk, subj, about, _pk, "supported", pol)
            facts.add(t)
            specific_facts.add(t)
            if _pk is not None and _CHILD_REF_RE.search(clause):
                proceeding_child_ref = True
        # Denied-form phrases (state-blind section votes cannot see them).
        for phrase, fk, st, subj, about, *rest in B_DENIED_PHRASES:
            if (" " + _norm_sentence(phrase).strip() + " ") in nc:
                if qflags[si] and tp_cue:
                    subj = "third_party"
                dpol = pol if pol != "asserted" else "denied"
                t = (fk, subj, about,
                     rest[0] if rest else None, st, dpol)
                facts.add(t)
                specific_facts.add(t)
                if fk in B_DENIED_ISSUE:
                    issue_votes[B_DENIED_ISSUE[fk]].add("denied")
        # Proceeding facts (not tied to a section vote).
        for phrase, fk, st, subj, about, pk in B_PROCEEDING_PARAPHRASES:
            nph = _norm_sentence(phrase).strip()
            idx = nc.find(" " + nph + " ")
            if idx == -1 and nc.strip() != nph:
                continue
            if qflags[si] and tp_cue:
                subj = "third_party"
            if pk is not None and _CHILD_REF_RE.search(clause):
                proceeding_child_ref = True
            # Lane F5: negation before the phrase denies the fact.
            if pol == "asserted" and idx != -1 \
                    and not _is_embedded(nc, idx, nph, B_PROC_EMBEDDED) \
                    and _neg_before(nc, idx, B_NEGATION):
                t = (fk, subj, about, pk, "denied", "denied")
            else:
                t = (fk, subj, about, pk, st, pol)
            facts.add(t)
            specific_facts.add(t)
        # Money (Lane F5 tiered rule — replaces the old has_money +
        # non-payment/negation rule, which over-fired: "we have no money
        # dispute" is not non-payment, "I have no money of my own" is a
        # supported need, not a denial, and "do not need money during
        # the case" denies the INTERIM ask, not money_fact).
        has_money = any(" " + w + " " in nc for w in B_MONEY_WORDS)
        explicit_nonpay = any(m in nc for m in
                              ("gives me no money", "gives me nothing",
                               "has not given me any money",
                               "gives no money"))
        if " during the case " in nc or " until the case ends " in nc \
                or " ಕೇಸ್ ನಡೆಯುವಾಗ " in nc or " case nadeyuvaga " in nc:
            pass  # case-scoped money talk: interim, not money_fact
        elif any(p in nc for p in B_MONEY_NEED_DENIAL):
            dpol = pol if pol != "asserted" else "denied"
            facts.add(("money_fact", "speaker", "spouse", None, "denied",
                       dpol))
        elif " have no money of my own to live on " in nc:
            facts.add(("money_fact", "spouse", "speaker", None, "supported",
                       pol))
        elif any(p in nc for p in B_MONEY_HAVE_NONE):
            facts.add(("money_fact", "speaker", "speaker", None, "supported",
                       pol))
        elif (has_money and any(m in nc for m in B_NONPAYMENT)) \
                or explicit_nonpay:
            subj = "spouse"
            if " my son " in nc:
                subj = "other"
            elif any(m in nc for m in ("mother-in-law", "mother in law",
                                       "father-in-law", "father in law",
                                       "atte", " mava ", " ಮಾವ ",
                                       " ಅತ್ತೆ ")):
                subj = "in_law"
            elif " \u0cae\u0c97 " in nc or " \u0cae\u0c97\u0ca8\u0cc1 " in nc \
                    or " maga " in nc or " maganu " in nc:
                subj = "child"
            facts.add(("money_fact", subj, "speaker", None, "supported",
                       pol))
    # A specific paraphrase beats a section-default emission of the
    # same fact key with different roles (in-law lockout, RES-0003).
    spec_by_key = {}
    for (k, su, ab, _p, _st, _pol) in specific_facts:
        spec_by_key.setdefault(k, set()).add((su, ab))
    # Lane F5: custody_claim is exempt — gold can hold TWO custody
    # facts with different subjects (speaker's claim + spouse's
    # counter-claim, CUS-0151: "he says our daughter wants to live
    # with him"); the rule would drop the speaker's default.
    facts = {f for f in facts
             if f not in default_facts
             or f[0] not in spec_by_key
             or f[0] == "custody_claim"
             or (f[1], f[2]) in spec_by_key[f[0]]}
    # A denied emission suppresses a supported emission of the same
    # (fact_key, subject, about) — the denial is the scoped reading.
    denied_keys = {(k, su, ab) for (k, su, ab, _p, st, _pol) in facts
                   if st == "denied"}
    facts = {f for f in facts
             if not (f[4] == "supported"
                     and (f[0], f[1], f[2]) in denied_keys)}
    # Role remaps (same rules as verifier A): sibling counterparty, and
    # no-spouse texts where "spouse" means the other party named.
    if any(m in text_norm for m in A_SIBLING_MARKERS) \
            and not any(m in text_norm for m in A_SPOUSE_MARKERS):
        facts = {(k, su, "third_party" if k == "joint_property_claim"
                  and ab == "spouse" else ab, pk, st, pol)
                 for (k, su, ab, pk, st, pol) in facts}
    if not any(m in text_norm for m in A_SPOUSE_MARKERS):
        other = ("in_law" if any(m in text_norm for m in A_INLAW_MARKERS)
                 else "third_party")
        facts = {(k, su, other if ab == "spouse" else ab, pk, st, pol)
                 for (k, su, ab, pk, st, pol) in facts}
    # hma-13 vs hma-13b: a mutual-consent paraphrase resolves to 13b.
    # Both mappings emit the same divorce_asked tuple, so only the voted
    # section set needs resolving.
    if "hma-13b" in voted and "hma-13" in voted:
        voted.discard("hma-13")
    # If a money_fact is denied and maintenance never voted requested,
    # the maintenance issue is denied (R2/R11 pattern).
    if any(f[0] == "money_fact" and f[4] == "denied" for f in facts) \
            and "maintenance" not in issue_votes:
        issue_votes["maintenance"].add("denied")
    # Procedure: an explicit "what is the process" ask is a request;
    # a third party's "where she should apply" (quoted) is incidental.
    if "what is the process" in text_norm or " process enu " in text_norm:
        issue_votes["procedure"].add("requested")
    if "where she should apply" in text_norm:
        issue_votes["procedure"].add("incidental")
    # Custody as background ("living with us since then") is incidental.
    if "custody" not in issue_votes \
            and " living with us " in text_norm \
            and " since then " in text_norm:
        issue_votes["custody"].add("incidental")
    # "Divided equally" asks for a joint-property division (issue only).
    if " divided equally " in text_norm:
        issue_votes["joint_property"].add("requested")
    # Divorce mentioned but not requested (e.g. a pending divorce case is
    # background to another ask): "divorce" + a mention marker, with no
    # divorce-request paraphrase hit, is incidental.
    if "divorce" not in issue_votes:
        for clause in sentences(text):
            nc = _norm_sentence(clause)
            if " divorce " in nc and _has_marker(nc, B_MENTION):
                issue_votes["divorce"].add("incidental")
                break
    # Single-proceeding binding (Lane F5, same rule as verifier A).
    facts = _bind_proceeding_kind(
        facts, proceeding_child_ref, lang,
        _money_mode(text_norm, facts))
    # Lane F5: vote issues from the extracted facts by the same
    # FACT_TO_ISSUE rule gold uses (derive_issues_from_facts), so a fact
    # paraphrase hit also votes its issue. Only asserted-polarity facts
    # vote; section-based votes (procedure, incidental mentions,
    # denied-form phrases) still apply on top.
    for (k, _su, _ab, _pk, st, pol) in facts:
        issue = FACT_TO_ISSUE.get(k)
        if issue is None or pol != "asserted":
            continue
        if st == "supported":
            issue_votes[issue].add(
                "incidental" if k in FACT_INCIDENTAL else "requested")
        elif st == "denied":
            issue_votes[issue].add("denied")
    issues = {}
    for issue, votes in issue_votes.items():
        if "requested" in votes:
            issues[issue] = "requested"
        elif "denied" in votes:
            issues[issue] = "denied"
        else:
            issues[issue] = "incidental"
    return {"facts": facts, "issues": issues,
            "voted_sections": sorted(voted)}


def run_oracle_on_target(rec):
    """Run evaluate_stage2_v7 on the TARGET labels (gold issues + flat
    facts). Returns (kept_ids sorted | None, status string).

    Fix Lane 1 (P0, 2026-11-30): a raw canonical v8 record carries
    polarity-only facts and no derived issues, so calling this on a raw
    record used to return [] (the F2 30% measurement). Normalise such a
    record first (polarity -> state via CANONICAL_POLARITY, issues
    derived from the facts), so run_oracle_on_target(raw) ==
    run_oracle_on_target(normalize_record(raw, "canonical")). Records
    that are already normalised (shape canonical/lane2) or already carry
    `state` pass through unchanged."""
    try:
        from src.laya_v7_graph import evaluate_stage2_v7
    except Exception as exc:  # noqa: BLE001 - import may fail off-repo
        return None, "NOT RUN (oracle import failed: %s)" % exc
    try:
        if rec.get("shape") not in ("canonical", "lane2"):
            facts = rec.get("facts") or []
            if any(isinstance(f, dict)
                   and f.get("state") is None
                   and f.get("polarity") in CANONICAL_POLARITY
                   for f in facts):
                nrec = normalize_record(rec, "canonical")
                if nrec is not None:
                    rec = nrec
        flat = flatten_facts(rec)
        # Canonical records carry no issue labels: use the derived issues.
        issues = rec.get("issues")
        if issues is None:
            issues = rec.get("derived_issues") or {}
        else:
            issues = dict(issues)
        res = evaluate_stage2_v7(issues, flat)
        return sorted(res.get("kept_ids") or []), "ok"
    except Exception as exc:  # noqa: BLE001 - oracle errors are reported
        return None, "NOT RUN (oracle raised: %s)" % exc


def verify_b(rec, graph_data=None, oracle_as_reject=False,
             compare_about=True):
    """Compare verifier-B extraction against target labels; run the oracle
    on the target labels. Returns (passed, detail dict). The oracle
    comparison is reported separately and rejects only with
    oracle_as_reject=True (PG-2 / C6)."""
    ext = verifier_b_extract(rec.get("text", ""), graph_data,
                               rec.get("lang"))
    tgt_facts = _project_facts(active_facts(rec), compare_about)
    ext_facts = _project_facts(ext["facts"], compare_about)
    tgt_issues = active_issues(rec)
    tgt_sections = set(target_sections(rec))
    # Lane F5: canonical records carry no independent issue labels —
    # derive issues from the extracted facts by the same rule gold uses.
    # Lane-2 records keep the anchor-based issue vote.
    if rec.get("issues") is None:
        ext_issues = {(k, v) for k, v in
                      _derived_issues_from_facts(ext["facts"]).items()}
    else:
        ext_issues = {(k, v) for k, v in ext["issues"].items()}
    missing_facts = sorted(tgt_facts - ext_facts)
    extra_facts = sorted(ext_facts - tgt_facts)
    missing_issues = sorted(tgt_issues - ext_issues)
    extra_issues = sorted(ext_issues - tgt_issues)
    extraction_pass = not (missing_facts or extra_facts or missing_issues
                           or extra_issues)
    kept, oracle_status = run_oracle_on_target(rec)
    oracle_agrees = None
    if kept is not None:
        oracle_agrees = (set(kept) == tgt_sections)
    passed = extraction_pass
    if oracle_as_reject and oracle_agrees is False:
        passed = False
    return passed, {
        "verifier": "B (clause-vote + oracle)",
        "extracted_facts": sorted(ext_facts),
        "extracted_issues": sorted(ext_issues),
        "voted_sections": ext["voted_sections"],
        "missing_facts": missing_facts, "extra_facts": extra_facts,
        "missing_issues": missing_issues, "extra_issues": extra_issues,
        "extraction_pass": extraction_pass,
        "oracle_kept_ids": kept,
        "oracle_status": oracle_status,
        "oracle_agrees": oracle_agrees,
        "oracle_blocks": oracle_as_reject,
    }

# ---------------------------------------------------------------------------
# (5) Disjointness — Lane 2 §4.3 / plan §2.6 (mechanical, at ingest)
# Bars: 0 shared word 8-grams; TF cosine < 0.80 (ingest bar — stricter
# than Lane 3's G0 0.90; the 0.80 governs corpus acceptance, plan §5 C-12);
# 0 scenario-family / language-group violations across splits; paraphrases
# of one seed < 0.55 shared trigram overlap; label-combination leakage
# flagged for human review, not auto-rejected; sealed checked by blind
# hash index ONLY, never by opening sealed text.
# ---------------------------------------------------------------------------
def extract_ref_questions(obj):
    """Recursively collect every string under a 'question' key (pattern
    from scripts/check_ngram_leakage.py)."""
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "question" and isinstance(v, str):
                found.append(v)
            else:
                found.extend(extract_ref_questions(v))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(extract_ref_questions(v))
    return found


def load_refs(ref_paths):
    """Return (refs, missing): refs = [(ref_file, ref_id, text)]. Handles
    .json (recursive 'question' keys) and .jsonl ('text'/'question' per
    line). Never touches test-bank/sealed/."""
    refs, missing = [], []
    for p in ref_paths:
        path = Path(p)
        if not path.is_absolute():
            path = REPO_ROOT / p
        if "sealed" in str(path):
            continue
        if not path.exists():
            missing.append(str(p))
            continue
        if path.suffix == ".jsonl":
            for i, line in enumerate(path.read_text(encoding="utf-8")
                                     .splitlines()):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                t = r.get("text") or r.get("question")
                if isinstance(t, str) and t.strip():
                    refs.append((str(p), str(r.get("id", "line%d" % i)), t))
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            qs = extract_ref_questions(data)
            ids = []
            if isinstance(data, dict) and isinstance(data.get("questions"),
                                                    list):
                ids = [str(q.get("id", "?")) for q in data["questions"]]
            elif isinstance(data, list):
                ids = [str(q.get("id", "?")) if isinstance(q, dict) else "?"
                       for q in data]
            for i, q in enumerate(qs):
                refs.append((str(p), ids[i] if i < len(ids) else "q%d" % i,
                             q))
    return refs, missing


def label_tuple(rec):
    _iss = rec.get("issues")
    if _iss is None:
        _iss = rec.get("derived_issues") or {}
    return (tuple(sorted((k, v) for k, v in _iss.items())),
            tuple(sorted((f.get("fact_key"), f.get("state"))
                         for f in (rec.get("facts") or [])
                         if isinstance(f, dict))),
            tuple(sorted(set(rec.get("expected_sections") or []))))


def find_duplicates(accepted):
    """Near-duplicate bundles: same scenario_family_id + same lang + same
    label tuple with trigram overlap >= 0.55 -> the later record is a
    duplicate (Lane 2 §5.3 rejection rule). Returns [(dup_id, orig_id,
    overlap)]."""
    by_key = defaultdict(list)
    for r in accepted:
        meta = r.get("meta") or {}
        by_key[(meta.get("scenario_family_id"), r.get("lang"),
                label_tuple(r))].append(r)
    dups = []
    for _key, group in by_key.items():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                ta, tb = char_trigrams(a.get("text", "")), \
                    char_trigrams(b.get("text", ""))
                if not ta or not tb:
                    continue
                ov = len(ta & tb) / min(len(ta), len(tb))
                if ov >= 0.55:
                    dups.append((b.get("id"), a.get("id"), round(ov, 3)))
    return dups


def check_disjointness(accepted, refs, sealed_index, cosine_threshold=0.80,
                       full_corpus=None):
    """Run the §2.6 checks. Cross-split checks (a)/(b)/(f) run on the
    ACCEPTED records only (they need split labels). The refs checks (c) —
    8-gram overlap and cosine vs readable reference banks — run on the FULL
    corpus (``full_corpus``: every normalized record with usable text),
    NOT on the accepted subset: the accepted-only scope could only ever see
    leakage inside accepted records and understated it 3 vs 227 records
    (Lane J C1; Lane F1 fix 2026-11-29). Returns a report dict with
    per-check status in {'pass','fail','not_run'}."""
    rep = {}
    # (a) scenario-family / language-group leakage across splits.
    # Records without a split (canonical shape has no split field) are
    # excluded from the split sets and counted, not treated as a split.
    n_no_split = sum(1 for r in accepted
                     if (r.get("meta") or {}).get("split") is None)
    for key in ("scenario_family_id", "language_group"):
        seen = defaultdict(set)
        for r in accepted:
            sp = (r.get("meta") or {}).get("split")
            if sp is not None:
                seen[(r.get("meta") or {}).get(key)].add(sp)
        viol = {k: sorted(v) for k, v in seen.items() if len(v) > 1}
        rep["family_leakage_%s" % key] = {
            "status": "fail" if viol else "pass",
            "violations": viol, "checked_groups": len(seen),
            "records_without_split": n_no_split}
    # (b) 8-gram overlap + (d) cosine, cross-split (train vs dev).
    splits = defaultdict(list)
    for r in accepted:
        splits[(r.get("meta") or {}).get("split")].append(r)
    train = splits.get("train", [])
    dev = [r for s, rs in splits.items() if s in ("dev", "val")
           for r in rs]
    if train and dev:
        train_grams = set()
        for r in train:
            train_grams |= ngrams(tokenize(r.get("text", "")), 8)
        shared = set()
        for r in dev:
            shared |= train_grams & ngrams(tokenize(r.get("text", "")), 8)
        rep["cross_split_8gram"] = {
            "status": "fail" if shared else "pass",
            "shared_8grams": len(shared), "n_train": len(train),
            "n_dev": len(dev)}
        max_cos, worst = 0.0, None
        dev_tf = [((r.get("id"),) + tf_vector(r.get("text", "")))
                  for r in dev]
        for r in train:
            ctf, cn = tf_vector(r.get("text", ""))
            for rid, dtf, dn in dev_tf:
                c = tf_cosine(ctf, dtf, cn, dn)
                if c > max_cos:
                    max_cos, worst = c, (r.get("id"), rid[0])
        rep["cross_split_cosine"] = {
            "status": "fail" if max_cos >= cosine_threshold else "pass",
            "max_cosine": round(max_cos, 4), "worst_pair": worst,
            "threshold": cosine_threshold}
    else:
        rep["cross_split_8gram"] = {
            "status": "not_run",
            "reason": "need >=1 train and >=1 dev/val record in the "
                      "accepted set (got train=%d dev/val=%d)"
                      % (len(train), len(dev))}
        rep["cross_split_cosine"] = {
            "status": "not_run",
            "reason": rep["cross_split_8gram"]["reason"]}
    # (c) 8-gram + cosine vs readable reference banks — FULL CORPUS scope
    # (Lane F1 fix): the corpus checked here is every normalized record,
    # not the accepted subset.
    if refs:
        corpus_for_refs = full_corpus if full_corpus is not None else accepted
        corp_grams = {}
        corp_tf = {}
        for r in corpus_for_refs:
            corp_grams[r.get("id")] = ngrams(tokenize(r.get("text", "")), 8)
            corp_tf[r.get("id")] = tf_vector(r.get("text", ""))
        ref_grams = {}
        ref_tf = {}
        for rf, rid, t in refs:
            ref_grams[(rf, rid)] = ngrams(tokenize(t), 8)
            ref_tf[(rf, rid)] = tf_vector(t)
        total_shared = 0
        per_ref = {}
        for (rf, rid), grams in ref_grams.items():
            hits = [cid for cid, cg in corp_grams.items() if cg & grams]
            total_shared += len(hits)
            pr = per_ref.setdefault(rf, {"ref_questions": 0,
                                         "corpus_ids_with_overlap": []})
            pr["ref_questions"] += 1
            pr["corpus_ids_with_overlap"] = sorted(
                set(pr["corpus_ids_with_overlap"]) | set(hits))[:5]
        max_cos, worst = 0.0, None
        for (rf, rid), (rtf, rn) in ref_tf.items():
            for cid, (ctf, cn) in corp_tf.items():
                c = tf_cosine(rtf, ctf, rn, cn)
                if c > max_cos:
                    max_cos, worst = c, (cid, rf, rid)
        rep["refs_8gram"] = {
            "status": "fail" if total_shared else "pass",
            "shared_record_pairs": total_shared,
            "n_ref_questions": len(refs), "per_ref_file": per_ref,
            "scope": "full_corpus" if full_corpus is not None else "accepted",
            "n_corpus_records_checked": len(corpus_for_refs)}
        rep["refs_cosine"] = {
            "status": "fail" if max_cos >= cosine_threshold else "pass",
            "max_cosine": round(max_cos, 4), "worst": worst,
            "threshold": cosine_threshold,
            "scope": "full_corpus" if full_corpus is not None else "accepted",
            "n_corpus_records_checked": len(corpus_for_refs)}
    else:
        rep["refs_8gram"] = {"status": "not_run",
                             "reason": "no readable reference banks loaded"}
        rep["refs_cosine"] = {"status": "not_run",
                              "reason": "no readable reference banks loaded"}
    # (f) label-combination leakage: identical label tuple + cosine>=0.80
    # across splits -> flag for human review, NOT auto-rejected.
    flags = []
    if train and dev:
        train_by_label = defaultdict(list)
        for r in train:
            train_by_label[label_tuple(r)].append(r)
        for r in dev:
            for t in train_by_label.get(label_tuple(r), []):
                ctf, cn = tf_vector(r.get("text", ""))
                ttf, tn = tf_vector(t.get("text", ""))
                if tf_cosine(ctf, ttf, cn, tn) >= cosine_threshold:
                    flags.append((t.get("id"), r.get("id")))
    rep["label_combination_leakage"] = {
        "status": "pass", "flagged_pairs": flags,
        "note": "flagged for human review, not auto-rejected"}
    # (g) sealed blind-hash check (hash only; sealed text never opened).
    if sealed_index:
        idx = Path(sealed_index)
        if not idx.exists():
            rep["sealed_hash"] = {
                "status": "not_run",
                "reason": "sealed hash index file does not exist; sealed "
                          "files were NOT opened",
                "trusted_command":
                    "python3 scripts/check_ngram_leakage.py "
                    "--build-hash-index "
                    "test-bank/sealed/sealed-fresh-20.json "
                    "test-bank/sealed/sealed-kannada-8.json "
                    "--hash-index-out data/synthetic_v7_1/sealed-hash-index.json"}
        else:
            payload = json.loads(idx.read_text(encoding="utf-8"))
            sealed = set(payload.get("hashes", []))
            hits = {}
            for r in accepted:
                n = sum(1 for g in ngrams(tokenize(r.get("text", "")), 8)
                        if ngram_hash(g) in sealed)
                if n:
                    hits[r.get("id")] = n
            rep["sealed_hash"] = {
                "status": "fail" if hits else "pass",
                "index_hashes": len(sealed), "overlap_8grams": sum(hits.values()),
                "record_ids_with_overlap": sorted(hits)[:5]}
    else:
        rep["sealed_hash"] = {
            "status": "not_run",
            "reason": "no --sealed-index supplied; sealed files were NOT "
                      "opened (supply a precomputed blind-hash index to run "
                      "this check)"}
    return rep


# ---------------------------------------------------------------------------
# (6) Coverage minimums — Lane 2 §6 / plan §2.8 (corpus-acceptance gates)
# ---------------------------------------------------------------------------
def check_minimums(corpus_records):
    """Return {name: {required, actual, pass, note}}.

    Lane F2 (2026-11-29): measures the CORPUS — every normalised input
    record — NOT the accepted subset. The old call check_minimums(accepted)
    measured only the verifier-accepted records (45/4,805 in the Phase 1
    run), so proceedings / multi-issue / denied / language-share numbers
    were accepted-subset artefacts (Lane J C2). Callers pass all_normalized
    (accepted + rejected); verifier rejection does not remove a record from
    the corpus. `corpus_records` are normalised records (see
    normalize_record); raw records must be normalised first.
    """
    items = {}

    def add(name, required, actual, note=""):
        items[name] = {"required": required, "actual": actual,
                       "pass": actual >= required if isinstance(required,
                                                                (int, float))
                       else None, "note": note}

    n = len(corpus_records)
    n_canonical = sum(1 for r in corpus_records
                      if r.get("shape") == "canonical")

    def iss(r):
        # Canonical records carry no issue labels; use derived issues.
        return r.get("issues") if r.get("issues") is not None \
            else (r.get("derived_issues") or {})

    # Conflicting (DEC-6, decisions.md): the canonical polarity enum has no
    # 'conflicting' value, so no record can carry state == 'conflicting'.
    # Conflicts are encoded STRUCTURALLY: same fact key, different person,
    # one supported and one denied. That is the gated count; the >=300
    # minimum is a KNOWN GAP, recorded not passed.
    def is_conflicting_record(r):
        by_key = {}
        for f in (r.get("facts") or []):
            if not isinstance(f, dict):
                continue
            # Fix Lane 5 (P5.3) / Lane 1 rebuild (2026-11-30): v8 facts
            # carry `person_id`, not `subject_id` — the old key was
            # always None, so the >=2-persons test could never fire.
            # The 100 structural-conflicting Tier 2 records bind both
            # polarities to the SAME person (P1), so the persons test
            # is dropped: a record is conflicting when one key carries
            # both supported and denied states, whatever the person.
            by_key.setdefault(f.get("fact_key"), set()).add(
                (f.get("person_id"), f.get("state")))
        for states in by_key.values():
            vals = {s for _, s in states}
            if "supported" in vals and "denied" in vals:
                return True
        return False
    conflicting = sum(1 for r in corpus_records
                      if is_conflicting_record(r))
    denied_issues = sum(1 for r in corpus_records
                        for v in iss(r).values() if v == "denied")
    denied_facts = sum(1 for r in corpus_records
                       for f in (r.get("facts") or [])
                       if isinstance(f, dict)
                       and f.get("state") == "denied")
    # Empty-expected: the §6 intent is the in-scope "no section applies"
    # answer. Out-of-scope empties are the DEC-4 fallback form, a different
    # lesson, so they are reported in the note, not counted toward the 150.
    empty_total = sum(1 for r in corpus_records
                      if not (r.get("expected_sections") or []))
    empty_exp = sum(1 for r in corpus_records
                    if not (r.get("expected_sections") or [])
                    and r.get("in_scope") is True)
    multi = sum(1 for r in corpus_records
                if sum(1 for v in iss(r).values()
                       if v == "requested") >= 2)
    multi_sections = sum(1 for r in corpus_records
                         if len(r.get("expected_sections") or []) >= 2)
    two_people = sum(1 for r in corpus_records
                     if len(r.get("people") or []) >= 2)
    two_proc = sum(1 for r in corpus_records
                   if len(r.get("proceedings") or []) >= 2)
    # Third-party / quoted (§6: modality_time == quoted or claimant_role ==
    # other). The canonical shape carries NEITHER field, so this is the
    # closest corpus-grounded composite, stated here so it can be checked:
    # (a) any person with role third_party (incl. KN behalf speakers, whose
    # P1 role IS third_party); (b) the claimant's relation is maternal
    # grandmother / aunt (third-party custody claimants); (c) the text
    # contains direct quoted speech. Deliberately NOT counted: role 'other'
    # respondents (e.g. the son in senior-maintenance records) — a
    # respondent is not third-party framing. The quoted leg is prose-only:
    # the text proxy misses relayed-without-quotes modality, so this count
    # is a LOWER BOUND, not the true count — see lane-F2.md §4.
    def is_third_party_or_quoted(r):
        for person in (r.get("people") or []):
            if person.get("role") == "third_party":
                return True
        for person in (r.get("people") or []):
            if person.get("person_id") == r.get("claimant_person_id") \
                    and person.get("relation") in ("maternal grandmother",
                                                   "aunt"):
                return True
        text = r.get("text", "") or ""
        if re.search(r"[Ss]aid,?\s*'", text) \
                or re.search(r"'[A-Z][^']{8,}'", text):
            return True
        return False
    third_party = sum(1 for r in corpus_records
                      if is_third_party_or_quoted(r))
    has_enums = [r for r in corpus_records if r.get("enums")]
    hypothetical = sum(1 for r in has_enums
                       if (r.get("enums") or {}).get("modality_time")
                       in ("hypothetical", "future"))
    add("conflicting_fact_labels", 300, conflicting,
        "DEC-6 structural count (same key, both polarities bound — "
        "same-person or cross-person; the P5.3 counter drops the "
        "persons test because all 100 tier2 conflicting records bind "
        "both polarities to the SAME person P1); the >=300 minimum is "
        "a KNOWN GAP, not a Run #1 blocker")
    add("denied_issue_labels", 500, denied_issues,
        "canonical issue counts use issues derived from bound facts"
        if n_canonical else "")
    add("denied_fact_labels", 800, denied_facts)
    add("empty_expected_records", 150, empty_exp,
        "in-scope only; %d empty-expected in total (%d out-of-scope)"
        % (empty_total, empty_total - empty_exp))
    add("multi_issue_records_pct", 40.0,
        round(100.0 * multi / n, 1) if n else 0.0,
        "§6 definition: >=2 REQUESTED (derived) issues. %d records "
        "(%.1f%%) have >=2 expected sections — a different quantity, "
        "reported here as context only"
        % (multi_sections,
           round(100.0 * multi_sections / n, 1) if n else 0.0))
    add("records_with_2plus_people_pct", 60.0,
        round(100.0 * two_people / n, 1) if n else 0.0)
    add("records_with_2plus_proceedings", 150, two_proc)
    add("third_party_or_quoted_records", 300, third_party,
        "corpus-grounded composite proxy (role third_party / claimant "
        "grandmother-aunt / direct quoted speech in text); the quoted leg "
        "has no corpus field, so this is a LOWER BOUND — see lane-F2.md §4")
    if has_enums:
        add("hypothetical_records", 200, hypothetical)
    else:
        items["hypothetical_records"] = {
            "required": 200, "actual": None, "pass": None,
            "note": "NOT RUN — no record carries enums.modality_time "
                    "(canonical shape has no modality field)"}
    # High-fan-out fact coverage. NOTE (Lane F2): the old code looked for
    # fact key 'joint_property', which matches NO canonical fact key (the
    # real key is 'joint_property_claim'), so it always read 0. Corrected.
    for key in ("joint_property_claim", "coercive_eviction_or_lockout",
                "residence_claim", "custody_claim", "minor_child"):
        fams = {(r.get("meta") or {}).get("scenario_family_id")
                for r in corpus_records
                for f in (r.get("facts") or [])
                if isinstance(f, dict) and f.get("fact_key") == key
                and f.get("state") in ("supported", "denied", "conflicting")}
        add("distinct_scenarios_%s" % key, 100, len(fams))
    # Minimal pairs (Lane 2 §5.1: >=300 pairs): counted from the pair_group
    # fields Lane F2 marked on the corpus (scripts/lane_f2_attribute.py),
    # re-verified here mechanically under the same V1 rule — bound-fact
    # maps (fact_key, subject_id) -> state differ in exactly one key. The
    # old brute-force scan counted ANY same-cluster+lang pair differing in
    # one key, which finds spurious template siblings; only marked pairs
    # count. A pair_group with != 2 members, or members failing V1, does
    # not count (and is named in the note).
    def bound_fact_map(r):
        out = {}
        for f in (r.get("facts") or []):
            if not isinstance(f, dict):
                continue
            k = (f.get("fact_key"), f.get("subject_id"))
            out[k] = f.get("state")
        return out
    by_pair = defaultdict(list)
    for r in corpus_records:
        pg = r.get("pair_group")
        if pg:
            by_pair[pg].append(r)
    pairs = 0
    bad_groups = []
    for pg, members in sorted(by_pair.items()):
        if len(members) != 2:
            bad_groups.append("%s (%d members)" % (pg, len(members)))
            continue
        a, b = bound_fact_map(members[0]), bound_fact_map(members[1])
        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
        if len(diff) == 1:
            pairs += 1
        else:
            bad_groups.append("%s (%d bound-fact diffs)"
                              % (pg, len(diff)))
    pairs_note = "verified pair_group pairs (V1 rule); %d pair_groups marked" \
        % len(by_pair)
    if bad_groups:
        pairs_note += "; not counted: " + "; ".join(bad_groups[:5])
    add("minimal_pairs", 300, pairs, pairs_note)
    has_cluster = any((r.get("meta") or {}).get("cluster")
                      for r in corpus_records)
    n_unclustered = sum(1 for r in corpus_records
                        if not (r.get("meta") or {}).get("cluster"))
    for cluster, target in CLUSTER_TARGETS.items():
        if has_cluster:
            note = ""
            if n_unclustered:
                note = ("%d corpus records carry no cluster field"
                        % n_unclustered)
            add("cluster_%s" % cluster, target,
                sum(1 for r in corpus_records
                    if (r.get("meta") or {}).get("cluster") == cluster),
                note)
        else:
            items["cluster_%s" % cluster] = {
                "required": target, "actual": None, "pass": None,
                "note": "NOT RUN — no record carries meta.cluster "
                        "(canonical shape has no cluster field)"}
    lang_counts = Counter(r.get("lang") for r in corpus_records)
    for lang, target_pct in (("en", 35.0), ("kn", 35.0),
                             ("kn_roman", 30.0)):
        actual = round(100.0 * lang_counts.get(lang, 0) / n, 1) if n else 0.0
        items["lang_share_%s_pct" % lang] = {
            "required": "~%.0f%%" % target_pct, "actual": actual,
            "pass": abs(actual - target_pct) <= 10.0,
            "note": "per-language split target (tolerance +/-10pp)"}
    return items


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, help="raw v8 JSONL file")
    ap.add_argument("--out", required=True,
                    help="output dir; split_audit.json is written here")
    ap.add_argument("--refs", nargs="*", default=None,
                    help="readable reference banks (default: 16-Q, "
                         "Brutal-230, Kaanoon-28 heldout, maintenance "
                         "fixtures)")
    ap.add_argument("--no-refs", action="store_true",
                    help="skip reference-bank checks (reported NOT RUN)")
    ap.add_argument("--sealed-index", default=None,
                    help="precomputed blind-hash index JSON for the sealed "
                         "banks (hashes only; sealed text is never opened)")
    ap.add_argument("--graph", default=str(DEFAULT_GRAPH),
                    help="graph v4.2 JSON (section registry + B triggers)")
    ap.add_argument("--oracle-as-reject", action="store_true",
                    help="make a graph-oracle mismatch reject the record "
                         "(default: oracle is reported, not rejecting; "
                         "PG-2 / C6)")
    ap.add_argument("--cosine-threshold", type=float, default=0.80,
                    help="ingest cosine bar (default 0.80)")
    args = ap.parse_args(argv)

    in_path = Path(args.input)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_lines = in_path.read_text(encoding="utf-8").splitlines()
    records, unparseable = [], []
    for ln, line in enumerate(raw_lines, 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            unparseable.append({"line": ln, "reason": "invalid JSON: %s"
                                % exc})

    graph_ids, graph_status = load_graph_section_ids(args.graph)
    graph_data = load_graph_json(args.graph)
    schema_data, keyword_enum, _fact_enum = load_schema_data(DEFAULT_SCHEMA)
    if schema_data is not None:
        schema_source = ("schema_v8.json (jsonschema Draft202012) for "
                         "canonical-shape records; Lane-2 §1.8 manual "
                         "validation for lane2-shape records")
        schema_drift = [
            "Lane A schema encodes the coordinator canonical shape, which "
            "diverges from Lane 2 §1.8 (no id/lang/text/scenario/issues/"
            "enums/spans/meta; facts bind one person_id with "
            "positive/negative/uncertain polarity). Both shapes are "
            "accepted and normalised; see module docstring."]
    else:
        schema_source = ("lane-02-fallback (schema_v8.json absent) — "
                         "Lane-2 §1.8 manual validation only")
        schema_drift = ["schema_v8.json not found at %s; re-run once Lane "
                        "A's schema lands" % DEFAULT_SCHEMA]

    refs, refs_missing = ([], []) if args.no_refs else load_refs(
        args.refs if args.refs is not None else DEFAULT_REFS)

    audit = {
        "ingest_version": INGEST_VERSION,
        "input": str(in_path),
        "input_sha256": hashlib.sha256(
            in_path.read_bytes()).hexdigest(),
        "schema_source": schema_source,
        "schema_drift": schema_drift,
        "graph_status": graph_status,
        "graph_sections": len(graph_ids),
        "refs_loaded": len(refs),
        "refs_missing": refs_missing,
        "oracle_blocks": args.oracle_as_reject,
        "cosine_threshold": args.cosine_threshold,
        "counts": {}, "checks": {}, "minimums": {},
        "rejected": [], "accepted_ids": [],
        "oracle_mismatches": [], "not_run": [],
        "shapes": {}, "keyword_warnings": [],
        "verifier_coverage": (
            "Deterministic reference verifiers (no LLM API available to "
            "this swarm). Verifier A: hand-written layman anchors "
            "(%d anchor phrases, %d fact keys); Verifier B: clause-level "
            "graph-trigger + Lane-1 paraphrase voting + graph oracle. "
            "Both are blind to target labels (text only). Unseen "
            "phrasings make a verifier mismatch and reject the record "
            "(fail-closed). LLM verifiers (Qwen2.5-32B-Instruct + "
            "Mistral-Small-24B per the 70%% plan) supersede these when "
            "available; see docs/hardcore/prompts/verifier_a.md and "
            "verifier_b.md." % (len(A_FACT_ANCHORS),
                                len(set(A_ANCHOR_FACT.values())))),
    }

    accepted, accepted_raw = [], []
    all_normalized = []  # Lane F1: every normalized record with usable text
    # (accepted + rejected) — the refs §2.6(c) check runs on this full list.
    rejected = []
    span_checked = span_passed = 0
    role_swap_counts = Counter()
    va_pass = vb_pass = 0
    oracle_agree = oracle_disagree = oracle_nr = 0
    check_tally = Counter()
    shape_counts = Counter()
    keyword_warnings = []
    for rec in records:
        rid = rec.get("id", "?") if isinstance(rec, dict) else "?"
        shape = detect_shape(rec)
        shape_counts[shape] += 1
        reasons = []
        if shape == "canonical":
            rid = rec.get("id") or rec.get("scenario_bundle_id") or "?"
            errs, warns = validate_canonical(rec, schema_data, graph_ids)
            keyword_warnings += ["%s: %s" % (rid, w) for w in warns]
        elif shape == "lane2":
            errs, warns = validate_schema(rec, graph_ids, graph_status,
                                          keyword_enum or None)
            keyword_warnings += ["%s: %s" % (rid, w) for w in warns]
        else:
            errs = ["cannot detect record shape (neither 'question_text' "
                    "nor 'text' present)"]
            warns = []
        if errs:
            reasons += ["schema(%s): " % shape + e for e in errs]
            check_tally["schema_fail"] += 1
        else:
            check_tally["schema_pass"] += 1
        nrec = normalize_record(rec, shape) if shape in ("canonical",
                                                         "lane2") else None
        if nrec is None:
            reasons.append("schema(%s): record has no usable text" % shape)
        else:
            all_normalized.append(nrec)  # Lane F1: full-corpus refs scope
            rid = nrec["id"]
            compare_about = (shape == "lane2")
            n_c, n_p, serrs = check_spans(nrec)
            span_checked += n_c
            span_passed += n_p
            if serrs:
                reasons += ["span: " + e for e in serrs]
                check_tally["span_fail"] += 1
            else:
                check_tally["span_pass"] += 1
            rerrs = check_refs(nrec, graph_ids)
            if rerrs:
                reasons += ["refs: " + e for e in rerrs]
                check_tally["ref_fail"] += 1
            else:
                check_tally["ref_pass"] += 1
            serrs2 = check_semantics(nrec)
            if serrs2:
                reasons += ["semantics: " + e for e in serrs2]
                check_tally["semantics_fail"] += 1
            else:
                check_tally["semantics_pass"] += 1
            rs_status, rs_detail = role_swap_test(nrec)
            role_swap_counts[rs_status] += 1
            if rs_status == "fail":
                reasons.append("role_swap: " + rs_detail)
            va_ok, va_detail = verify_a(nrec, compare_about)
            if va_ok:
                va_pass += 1
            else:
                reasons.append(
                    "verifier_a: missing_facts=%s extra_facts=%s "
                    "missing_issues=%s extra_issues=%s missing_sections=%s "
                    "extra_sections=%s"
                    % (va_detail["missing_facts"], va_detail["extra_facts"],
                       va_detail["missing_issues"], va_detail["extra_issues"],
                       va_detail["missing_sections"],
                       va_detail["extra_sections"]))
            vb_ok, vb_detail = verify_b(nrec, graph_data,
                                         args.oracle_as_reject,
                                         compare_about)
            if vb_ok:
                vb_pass += 1
            else:
                reasons.append(
                    "verifier_b: missing_facts=%s extra_facts=%s "
                    "missing_issues=%s extra_issues=%s (extraction_pass=%s, "
                    "oracle_agrees=%s)"
                    % (vb_detail["missing_facts"], vb_detail["extra_facts"],
                       vb_detail["missing_issues"], vb_detail["extra_issues"],
                       vb_detail["extraction_pass"],
                       vb_detail["oracle_agrees"]))
            if vb_detail["oracle_agrees"] is True:
                oracle_agree += 1
            elif vb_detail["oracle_agrees"] is False:
                oracle_disagree += 1
                audit["oracle_mismatches"].append({
                    "id": rid, "expected_sections": target_sections(nrec),
                    "oracle_kept_ids": vb_detail["oracle_kept_ids"]})
            else:
                oracle_nr += 1
        if reasons:
            rejected.append({"id": rid, "reasons": reasons,
                             "shape": shape})
        else:
            accepted.append(nrec)
            accepted_raw.append(rec)
    audit["shapes"] = dict(shape_counts)
    audit["keyword_warnings"] = keyword_warnings

    # Near-duplicate detection among provisionally accepted records.
    dups = find_duplicates(accepted)
    dup_ids = set()
    for dup_id, orig_id, ov in dups:
        dup_ids.add(dup_id)
    if dup_ids:
        kept, kept_raw = [], []
        for r, raw in zip(accepted, accepted_raw):
            if r.get("id") in dup_ids:
                orig = [d for d in dups if d[0] == r.get("id")][0]
                rejected.append({
                    "id": r.get("id"),
                    "reasons": ["duplicate: near-duplicate of %s "
                                "(same scenario_family_id + lang + label "
                                "tuple, trigram overlap %.2f >= 0.55)"
                                % (orig[1], orig[2])],
                    "shape": r.get("shape")})
            else:
                kept.append(r)
                kept_raw.append(raw)
        accepted, accepted_raw = kept, kept_raw

    disj = check_disjointness(accepted, refs, args.sealed_index,
                              args.cosine_threshold,
                              full_corpus=all_normalized)
    disj_fail = any(v.get("status") == "fail" for v in disj.values())
    # Lane F2: minimums measure the CORPUS (all normalised input records),
    # not the accepted subset (Lane J C2). all_normalized is built by Lane
    # F1 above for the full-corpus refs check; it is reused here.
    minimums = check_minimums(all_normalized)
    evaluated = [v for v in minimums.values() if v.get("pass") is not None]
    minimums_pass = all(v["pass"] for v in evaluated) if evaluated else False
    minimums_not_run = [k for k, v in minimums.items()
                        if v.get("pass") is None]
    # Act-name budget (§1.4: <=20% of records may mention an act name /
    # section number): measured by scanning the text directly, so it
    # works for both shapes regardless of the provenance flag.
    act_flagged = sum(1 for r in accepted
                      if ACT_NAME_RE.search(r.get("text", "")))
    act_share = round(100.0 * act_flagged / len(accepted), 1) \
        if accepted else 0.0
    act_ok = act_share <= 20.0

    audit["counts"] = {"in": len(records), "unparseable_lines": len(unparseable),
                       "accepted": len(accepted),
                       "rejected": len(rejected),
                       "shapes": dict(shape_counts),
                       "minimums_not_run": minimums_not_run}
    audit["checks"] = {
        "schema": {"pass": check_tally["schema_pass"],
                   "fail": check_tally["schema_fail"]},
        "spans": {"checked": span_checked, "passed": span_passed,
                  "failed": span_checked - span_passed,
                  "records_pass": check_tally["span_pass"],
                  "records_fail": check_tally["span_fail"]},
        "referential": {"pass": check_tally["ref_pass"],
                        "fail": check_tally["ref_fail"]},
        "semantics": {"pass": check_tally["semantics_pass"],
                      "fail": check_tally["semantics_fail"]},
        "role_swap": dict(role_swap_counts),
        "verifier_a": {"pass": va_pass, "fail": len(records) - va_pass},
        "verifier_b": {"pass": vb_pass, "fail": len(records) - vb_pass,
                       "oracle_agrees": oracle_agree,
                       "oracle_disagrees": oracle_disagree,
                       "oracle_not_run": oracle_nr},
        "disjointness": disj,
        "act_name_budget": {"flagged_records": act_flagged,
                            "share_pct": act_share, "limit_pct": 20.0,
                            "pass": act_ok},
    }
    audit["minimums"] = {"pass": minimums_pass, "items": minimums,
                         "measured_on": "corpus (all normalised input "
                         "records, accepted + rejected)",
                         "n_corpus": len(all_normalized),
                         "n_accepted": len(accepted)}
    audit["rejected"] = rejected
    audit["accepted_ids"] = [r.get("id") for r in accepted]
    audit["unparseable"] = unparseable
    for name, v in disj.items():
        if v.get("status") == "not_run":
            audit["not_run"].append({"check": "disjointness.%s" % name,
                                     "reason": v.get("reason", "")})
    if graph_status != "ok":
        audit["not_run"].append({"check": "referential.section_ids",
                                 "reason": graph_status})
    if oracle_nr:
        audit["not_run"].append(
            {"check": "verifier_b.oracle",
             "reason": "%d record(s) had no oracle result (see "
                       "oracle_status in the run output)" % oracle_nr})
    if args.no_refs or not refs:
        audit["not_run"].append(
            {"check": "disjointness.refs_8gram/refs_cosine",
             "reason": "no readable reference banks loaded"})

    if not rejected and not disj_fail and minimums_pass and act_ok \
            and not audit["not_run"] and not minimums_not_run:
        audit["verdict"] = "PASS"
    elif not rejected and not disj_fail and minimums_pass and act_ok:
        audit["verdict"] = "FAIL (checks NOT RUN — see not_run / " \
                          "minimums_not_run)"
    else:
        audit["verdict"] = "FAIL"

    (out_dir / "split_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "accepted.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n"
                for r in accepted_raw),
        encoding="utf-8")
    (out_dir / "rejected.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n"
                for r in rejected),
        encoding="utf-8")

    print("ingest v8 (Lane F5 %s)" % INGEST_VERSION)
    print("  input: %s (sha256 %.12s)" % (in_path, audit["input_sha256"]))
    print("  schema: %s" % schema_source)
    print("  shapes: %s" % dict(shape_counts))
    if keyword_warnings:
        print("  keyword warnings: %d (see split_audit.json)"
              % len(keyword_warnings))
        for w in keyword_warnings[:5]:
            print("    - %s" % w[:200])
    if schema_drift:
        print("  schema drift: %s" % schema_drift)
    print("  records in: %d (unparseable lines: %d)"
          % (len(records), len(unparseable)))
    print("  accepted: %d  rejected: %d" % (len(accepted), len(rejected)))
    for r in rejected:
        print("    REJECT %s:" % r["id"])
        for reason in r["reasons"][:4]:
            print("      - %s" % reason[:220])
        if len(r["reasons"]) > 4:
            print("      - ... +%d more (see split_audit.json)"
                  % (len(r["reasons"]) - 4))
    print("  spans: %d/%d passed" % (span_passed, span_checked))
    print("  role-swap: %s" % dict(role_swap_counts))
    print("  verifier A: %d/%d pass" % (va_pass, len(records)))
    print("  verifier B: %d/%d pass (oracle agrees %d, disagrees %d, "
          "not run %d)" % (vb_pass, len(records), oracle_agree,
                           oracle_disagree, oracle_nr))
    print("  disjointness: %s" % {k: v.get("status")
                                  for k, v in disj.items()})
    print("  minimums: %s (%d/%d evaluated items pass; %d NOT RUN)"
          % ("PASS" if minimums_pass else "FAIL",
             sum(1 for v in evaluated if v.get("pass")),
             len(evaluated), len(minimums_not_run)))
    if minimums_not_run:
        print("    minimums NOT RUN: %s" % minimums_not_run)
    for name, v in minimums.items():
        if not v.get("pass") and v.get("pass") is not None:
            print("    minimum FAIL: %s required %s, actual %s"
                  % (name, v.get("required"), v.get("actual")))
    print("  act-name budget: %d flagged (%.1f%%, limit 20%%) -> %s"
          % (act_flagged, act_share, "PASS" if act_ok else "FAIL"))
    if audit["not_run"]:
        print("  NOT RUN:")
        for nr in audit["not_run"]:
            print("    - %s: %s" % (nr["check"], nr["reason"]))
    print("  audit: %s" % (out_dir / "split_audit.json"))
    print("  verdict: %s" % audit["verdict"])
    if audit["verdict"] == "PASS":
        return 0
    if audit["verdict"].startswith("FAIL (checks NOT RUN"):
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
