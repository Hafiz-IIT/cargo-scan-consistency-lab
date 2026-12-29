# Cargo Scan Consistency Lab

<p align="center"><strong>Declaration vs Observation: A Synthetic Cargo-Evidence Lab</strong><br/><sub>Model discrepancies explicitly before they become operational decisions.</sub></p>

<p align="center"><a href="https://github.com/Hafiz-IIT/cargo-scan-consistency-lab/actions"><img src="https://img.shields.io/github/actions/workflow/status/Hafiz-IIT/cargo-scan-consistency-lab/ci.yml?label=CI" alt="CI"/></a> <img src="https://img.shields.io/badge/status-reproducible%20prototype-blue" alt="Prototype"/></p>

## Research question

**How should an AI system report disagreement between a shipment declaration and observed cargo evidence without pretending the observation source is infallible?**

## Pipeline

```
Declared record + observed record
              ↓
 category / weight / dimensions / seal
              ↓
       tolerance checks
              ↓
      discrepancy severity
              ↓
        review signal
```

## Try it

```bash
python cargo_scan_consistency_lab.py
python -m unittest discover -s tests -v
```

Additional modules include provenance-aware multimodal fusion and synthetic scenarios. Fusion preserves disagreements inside a declared source group rather than silently selecting one category.

## Implemented

- declared/observed structured records
- category mismatch detection
- weight and dimension tolerances
- seal-state comparison
- discrepancy severity
- provenance-aware evidence fusion
- synthetic scenarios
- deterministic CI

## Fusion interpretation

The fusion score is a relative heuristic, not a calibrated probability. Independence-group labels are caller-supplied; the code does not authenticate sensor identity or establish physical independence. Disagreement between categories—including disagreement among channels assigned to the same group—forces review. This is a structured-observation simulator, not sensor-fusion validation on real hardware.

## Real-source-derived documentary cases

Three redacted and transformed shipment cases now test a strict evidence boundary: invoices, packing lists and truck-receipt copies may agree, but without an actual physical scan the lab must return `NOT_EVALUABLE_NO_PHYSICAL_SCAN`. See [`data/real_world_documentary_cases.json`](data/real_world_documentary_cases.json). These are documentary examples, not sensor-validation results.

## Critical boundary

**This repository does not implement an X-ray, IR, RF, THz or physical cargo scanner.** It models structured observations so the decision layer can be studied independently of hardware.

Related: [EXIM Document Truth Bench](https://github.com/Hafiz-IIT/exim-document-truth-bench) · [EXIM Copilot Core](https://github.com/Hafiz-IIT/exim-copilot-core)
