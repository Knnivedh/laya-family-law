# ILSIC-Lay 30-case chatbot benchmark

The frozen manifest points to thirty real questions from ILSIC-Lay, the authors' anonymized release of public Indian legal forum questions. Cases come from the publisher's development split. The run excludes 330 unique source IDs from the earlier Groq snapshot and both ten-case pilots. The earlier reference parser also checks for duplicates against 44 existing LAYA Kaanoon cases. Questions may have appeared in the prior offline 505-case sweep. [Publisher repository](https://github.com/Law-AI/ilsic) · [Dataset paper](https://aclanthology.org/2026.findings-eacl.354/)

The sample includes five cases each for custody, other marriage regimes, maintenance, protection, family-allied provisions, and HMA matrimonial matters. Selection uses the published citations to assign strata, allocates the smallest strata first, and orders eligible questions by salted hash. The balanced sample supports failure diagnosis. Its composition differs from the prevalence of topics in the forum.

The publisher releases ILSIC-Lay for noncommercial academic research under CC BY-NC-SA 4.0. [Dataset paper, Ethical Considerations](https://aclanthology.org/2026.findings-eacl.354.pdf#page=10)

## Replay

Run from the LAYA repository with its Python environment. Point `$pilotSource` to the local ILSIC-Lay release directory containing the exact `ilt-dev.jsonl.xz` recorded in [the frozen manifest](../data/kaanoon_eval/ilsic30_manifest.json). Replay needs that archive and the manifest.

```powershell
$pilotSource = 'C:/path/to/work/kaanoon-500/ilsic-source'
$pilotOutput = 'C:/path/to/benchmark-output'
python -m scripts.kaanoon30_benchmark --source "$pilotSource" --mode evidence --followup --output "$pilotOutput/ilsic30-evidence.json"
python -m scripts.kaanoon30_benchmark --source "$pilotSource" --mode auto --followup --output "$pilotOutput/ilsic30-auto.json"
```

For the optional hosted run, make a Groq API key available to the process through its environment.

```powershell
python -m scripts.kaanoon30_benchmark --source "$pilotSource" --mode llm_hybrid --always-llm --followup --output "$pilotOutput/ilsic30-llm.json"
```

The runner opens a local HTTP server on a free port and exercises `POST /v1/assess`. The manifest and reports store case pointers, fingerprints, and provision IDs. Question and answer text stay out of those files. Before sending any request, the runner masks recognized contact links, email addresses, Indian mobile numbers, and certain explicitly tagged identity details. The hosted option sends the resulting question text to Groq. Review the per-case extractor counts to identify any local fallbacks in a hosted run.

With `--always-llm`, a local fallback makes the command exit nonzero. The JSON report still records every reply and its actual extractor.

## Interpret results

- **Written reply coverage.** Count responses with a populated `answer` field over all 30 cases. The report counts urgent and clarification response states independently. A safety message can be present even if the written-answer field is empty.
- **Literal citation agreement.** Compare each complete set of returned provision IDs with the published reference IDs. Also report micro precision, recall, and F1 across provision IDs and cases with at least one match.
- **Historical counterpart agreement.** Apply the earlier comparator's fixed CrPC-to-BNSS and IPC-to-BNS counterpart map to both sides before measuring agreement. This is a sensitivity analysis. Whether the older or current provision governs depends on the case.
- **Catalogue-projected agreement.** For cases with at least one reference in a catalogue, project both sets onto that catalogue before measuring exact agreement. The report gives the denominator and the number of cases with references outside each catalogue. It uses the v4.4 section list and then that list plus v7.3 statutory metadata in every mode. A metadata entry can identify a provision whose routing is still incomplete.
- **Follow-up agreement.** With `--followup`, the runner answers a governing-law question only where the original text supplies an unambiguous declaration of the applicable marriage act. The first-reply results remain separate. The follow-up summary still includes all 30 cases.

The publisher's citations support measuring agreement with cited provisions. They can include historical, procedural, incidental, or incomplete references. An 85% threshold on this 30-case sample would require 26 exact matches. A release claim about legal accuracy needs an independently adjudicated holdout with the applicable statute, material facts, and appropriate response for each question.

## Reproduce the selection

Use the same reference tools, archives, and prior-run files. The manifest records their checksums. Specify a new output path so the frozen set stays intact.

```powershell
$priorScratch = 'C:/path/to/prior-run/scratch'
python -m scripts.kaanoon30_benchmark --source "$pilotSource" --freeze --manifest "$pilotOutput/rebuilt-manifest.json" `
  --exclude "$priorScratch/kaanoon_phase12_snapshot.jsonl" `
  --exclude "$priorScratch/kaanoon10_groq_eval.json" `
  --exclude "$priorScratch/kaanoon10_phase12_eval.json"
```

The earlier reference tools default to the parent of the archive directory. Pass `--tools-dir` if they are stored elsewhere.
