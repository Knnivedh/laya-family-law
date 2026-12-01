# Official authorities in the v4.4 graph

The graph links to a local index covering all **358 numbered BNS sections**, **531 numbered BNSS sections**, and **506 article identifiers** in the Legislative Department's Constitution edition dated 10 September 2026. The Constitution count includes inserted, repealed and omitted identifiers listed in that edition. Each Constitution record opens the page on which the identifier appears in the official contents.

The numbered criminal-law rows use the NCRB arrangement of sections and verified deep links into its text. The NCRB BNS index skips sections 155–158. Those four references use the Ministry of Home Affairs Gazette PDF. The original commencement notifications are recorded separately, including their exceptions for BNS §106(2) and its BNSS First Schedule entry. [BNS official index](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/IndexBNS.html) · [BNSS official index](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/IndexBNSS.html) · [Official Constitution](https://www.legislative.gov.in/static/uploads/2025/08/b9a933fb88c0a5afba254256bc55a3f0.pdf) · [BNS Gazette](https://www.mha.gov.in/files/documents/250883_english_01042024.pdf)

## Graph and chatbot

- The v4.4 JSON normalises malformed section labels to their statutory numbers, including `28` for `sma-28` and `144(3)` for the BNSS enforcement subroute. Its `authority_catalog` object records the path, SHA-256, counts and family-law authorities. Each linked route carries `authority_refs`.
- `GET /v1/authority/bns-316`, `GET /v1/authority/bnss-144-3` and `GET /v1/authority/constitution-21` return the official document, edition and locator for those identifiers. Unknown identifiers return 404.
- `POST /v1/assess` attaches the official sources to each returned provision. A relation such as `jurisdiction`, `transitional_savings` or `distinct_criminal_context` explains why a neighbouring provision is listed. For example, the BNSS §144 maintenance result links to §145 for procedure and §531 for transitional savings.
- The catalog supports citation and research for every indexed identifier. Case-specific answers use the implemented family-law predicates. Expanding those predicates requires verifying applicability, dates, jurisdiction and prerequisites with independent legal review.

## Rebuild and verify

Download these official snapshots into a local directory.

- `bns-index.html` and `bns-body.html` from the NCRB [BNS index](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/IndexBNS.html) and [BNS numbered text](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/ChaptersBNS.html).
- `bnss-index.html` and `bnss-body.html` from the NCRB [BNSS index](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/IndexBNSS.html) and [BNSS numbered text](https://www.ncrb.mha.gov.in/uploads/SankalanPortal/ChaptersBNSS.html).
- `bns.pdf` from the [BNS Gazette](https://www.mha.gov.in/files/documents/250883_english_01042024.pdf) and `constitution.pdf` from the [Legislative Department](https://www.legislative.gov.in/static/uploads/2025/08/b9a933fb88c0a5afba254256bc55a3f0.pdf).

Use `pdftotext` on the build machine. The catalog records source-file hashes so a later official update can be identified before regenerating the graph. The chatbot reads the generated local files.

```powershell
python -m scripts.build_legal_authority_catalog --source-dir ../official-snapshots --check-only
python scripts/build_graph_v44.py --check-only
python scripts/build_graph_v45.py --check-only
python -m unittest tests.test_legal_authority_catalog tests.test_graph_v45 -q
```

For a deliberate source refresh, rerun the three build commands without `--check-only` in the order shown. Check changes to the recorded source hashes, counts, legal dates and references before deploying the refreshed graph.
