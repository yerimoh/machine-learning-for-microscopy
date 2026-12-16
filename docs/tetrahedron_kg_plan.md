# Automated Expert-Style Question Generation & Materials Tetrahedron Knowledge Graph

## Goal Description

Build an end-to-end system learned from expert annotations in `annotation_dashboard/materials_tetrahedron_annotations.json` (5 papers, 29 annotated figures, 39 unique questions by Faizan Hijazi) that:

1. **Triages figures with a rule-based classifier** to select only the kinds of substantive characterization/microstructure/evolution/property figures that the domain expert asked questions about (skipping specimen-dimension schematics, generic process diagrams, and redundant appendix plots).
2. **Automates expert-style question asking via the Claude API** (multimodal Messages API with `ANTHROPIC_API_KEY`) on any new paper's XML text and figures from `superalloy/`.
3. **Grounds answers across the full paper** (target figure image + caption + referencing paragraphs + compact index of all paper figure captions + top relevant sections), abstaining cleanly when a paper lacks evidence.
4. **Extracts and merges a typed, quantitative Materials Tetrahedron Knowledge Graph** (inspired by `GraphReasoning/GraphReasoning/graph_generation.py`) designed to support:
   - **Multi-hop PSPP reasoning** (`Material` + `Processing` → `Structure` → `Property` / `Performance`)
   - **Experimental-protocol querying** (*"How do I perform an experiment on material X to observe structure/property/phenomenon Y?"* — traversing both `Processing` recipes and `Characterization` observation protocols with structured quantitative parameters).

### Locked Design Decisions

| Decision | Choice |
|---|---|
| **Figure selection** | Rule-based classifier (`figure_triage.py`) tuned & validated against the expert's 29 annotated vs. 25 skipped figures |
| **VLM / LLM backend** | **Claude API** (Anthropic `/v1/messages` with vision support via `ANTHROPIC_API_KEY`, configurable `--model`, zero-dependency `urllib.request` + SHA-256 disk cache) |
| **KG node schema** | **7 Typed Materials Tetrahedron node types** + **structured quantitative attributes** (`value`, `unit`, `temperature`, `duration`, `rate`, `conditions`) on nodes & edges |
| **Provenance** | Pure scientific concept graph; `paper_id`, `doi`, `figure_id`, `figure_label`, `question`, `answer`, `evidence_sections`, and `evidence_quotes` stored as **edge metadata** |
| **Graph exports** | `GraphReasoning`-compatible `kg.graphml` + `kg_nodes_edges.json` + `triplets.csv` + standalone interactive `kg_viewer.html` |

---

### Empirical Analysis of the 39 Expert Questions

1. **Six Expert Question Archetypes**:
   | Archetype | Share | Representative Expert Example |
   |---|---:|---|
   | **Processing → Structure Evolution** | ~23% | *"How does slow cooling at −5 °C/min control whether the GB-γ' is discrete or continuous...?"* |
   | **Mechanistic "Why" / Driving Force** | ~23% | *"Is the serration driven by stored strain or by precipitation? What does the KAM evidence show?"* |
   | **Structure → Property / Performance** | ~18% | *"Why does the surface hardness gradient disappear after double aging even though the surface grains are fine?"* |
   | **Quantitative Structure / Crystallography** | ~15% | *"What is the habit plane of the plate-like γ', and what is the γ/γ' lattice misfit at the facet?"* |
   | **Evidence-to-Claim Verification** | ~10% | *"What chemical evidence shows that GB-γ' nucleates on M6C and not on M23C6?"* |
   | **Methodological / Modeling Critique** | ~11% | *"Which microstructural features does the CP-FEM model leave out, and how does that limit its ductility prediction?"* |
2. **Compound Multi-Hop Style**: >65% of questions pair a concrete observation/processing condition with its physical mechanism or property consequence, mapping directly to multi-hop PSPP chains.
3. **Cross-Figure Grounding**: Several questions on Figure *N* require evidence from adjacent figures (e.g., BF-TEM/EDX `Fig. 5` asking about SAED evidence in `Fig. 6`), so the QA Answerer includes a compact index of all figure captions in the paper.

---

### Materials Tetrahedron KG Schema (Typed + Quantitative Attributes + Edge Provenance)

```mermaid
flowchart LR
    M["Material<br/>(alloy, composition)"]
    P["Processing<br/>(heat treatment, cooling rate,<br/>thermal cycling, HIP)<br/>+ quant attrs: T, t, rate, P"]
    S["Structure<br/>(phase, precipitate, GB,<br/>misfit, grain, GND)<br/>+ quant attrs: size, vol%, misfit"]
    MECH["Mechanism<br/>(recrystallization, diffusion,<br/>serration, back stress)"]
    PR["Property<br/>(hardness, ductility,<br/>flow stress, CTE)<br/>+ quant attrs: value, unit"]
    PF["Performance<br/>(oxidation resistance,<br/>creep/hot-workability)"]
    CH["Characterization<br/>(EBSD-KAM, STEM-EDS,<br/>in-situ XRD, HR-TEM/SAED)<br/>+ quant attrs: T, zone axis, step"]

    M -- "undergoes" --> P
    P -- "produces / alters" --> S
    S -- "governed_by / driven_by" --> MECH
    S -- "controls / affects" --> PR
    PR -- "determines" --> PF
    CH -- "observes / quantifies / proves" --> S
    CH -- "measures" --> PR
```

- **Node schema**:
  ```json
  {
    "id": "processing::slow_cooling_5c_min",
    "label": "slow cooling at -5 °C/min",
    "type": "Processing",
    "attributes": {
      "cooling_rate": {"value": -5, "unit": "°C/min"},
      "temperature": null,
      "duration": null,
      "conditions": "post-solution treatment"
    },
    "aliases": ["slow cooling (-5 °C/min)"],
    "papers": ["S0925838824037198"]
  }
  ```
- **Edge schema** (with full provenance & quantitative conditions):
  ```json
  {
    "source": "processing::slow_cooling_5c_min",
    "target": "structure::discrete_gb_gamma_prime",
    "relation": "controls_morphology_of",
    "direction_effect": "promotes discrete over continuous",
    "quantitative_context": {"cooling_rate": "-5 °C/min"},
    "provenance": [
      {
        "paper_id": "S0925838824037198",
        "doi": "10.1016/j.jallcom.2024.177131",
        "figure_id": "fig0005",
        "figure_label": "Fig. 1",
        "question_source": "expert",
        "question": "How does slow cooling at −5 °C/min control whether the GB-γ' is discrete or continuous, and why does that matter for hot-working ductility?",
        "answer": "...",
        "evidence_sections": ["3.2 Grain boundary precipitates", "4.1 Formation of grain boundary serrations"],
        "evidence_quotes": ["..."]
      }
    ]
  }
  ```

---

## Proposed Changes

All new code will live in a self-contained package `tetrahedron_kg/` at the repo root.

### 1. Shared XML Parser & Expert Exemplar Bank
- **`tetrahedron_kg/xml_parser.py`**: Clean Elsevier XML parser extracting paper metadata, abstract, sections (`id`, `heading`, `text`), and figures (`id`, `label`, `caption_text`, `image_paths`, `referencing_paragraphs`, `section_headings`), plus a `PIL` image resizing/base64 helper (max 1344px on long edge) for Claude Vision.
- **`tetrahedron_kg/prepare_exemplars.py`**: Cleans `annotation_dashboard/materials_tetrahedron_annotations.json` (removes test/empty entries, deduplicates repeated questions, maps paths to local `superalloy/` files), tags each of the 39 unique questions with its archetype, and writes `tetrahedron_kg/data/expert_exemplars.json`.

### 2. Rule-Based Figure Triage
- **`tetrahedron_kg/figure_triage.py`**: Rule-based classifier operating on `(figure_label, caption_text, referencing_section_headings)` to decide `keep: bool`, `figure_category`, and `reason`:
  - **Excludes**: Appendix/supplementary figures (`Fig. A./B./C./S`), specimen-dimension schematics / experimental setup drawings / Ashby plots, and empty captions.
  - **Includes**: `microscopy_sem_ebsd`, `microscopy_tem_eds`, `diffraction_xrd`, `quantitative_microstructure`, and `property_or_modeling`.
  - Includes `--eval-on-faizan` to report precision, recall, and confusion breakdown against the expert's 29 annotated vs. 25 skipped figures.

### 3. Claude API Multimodal Client
- **`tetrahedron_kg/llm_client.py`**: Zero-dependency HTTP client (`urllib.request`) for Anthropic Messages API (`/v1/messages` using `ANTHROPIC_API_KEY`, configurable `--model`) with vision support, retries/backoff, SHA-256 disk caching in `tetrahedron_kg/cache/`, and `--dry-run` mock mode.

### 4. Automated Question Generator & Grounded QA Answerer
- **`tetrahedron_kg/question_generator.py`**: Runs `figure_triage.py`, retrieves `k=4` topically similar, archetype-diverse expert exemplars, and calls Claude Vision to generate 1–3 compound, mechanism/property-linked Materials Tetrahedron questions per substantive figure.
- **`tetrahedron_kg/qa_answerer.py`**: Answers both manual expert questions and auto-generated questions using target figure image(s) + caption + referencing paragraphs + compact index of all paper figure captions + abstract + top-ranked relevant sections, with explicit abstention (`answerable: false`) when evidence is absent.

### 5. GraphReasoning-Style KG Extractor, Merger & Experimental-Protocol Query Engine
- **`tetrahedron_kg/kg_extractor.py`**: Two-pass extraction (Extract → Normalize & Refine) producing typed Materials Tetrahedron triplets with structured quantitative attributes and edge provenance.
- **`tetrahedron_kg/kg_builder.py`**: Merges triplets across figures and papers with canonical entity deduplication and exports `kg_nodes_edges.json`, `kg.graphml`, `triplets.csv`, and standalone interactive `kg_viewer.html`.
- **`tetrahedron_kg/kg_query.py`**: Supports multi-hop PSPP path search and experimental-protocol retrieval (*"How to perform an experiment for `<material>` to observe `<structure/property/phenomenon>`"*).
- **`tetrahedron_kg/run_pipeline.py`** & **`tetrahedron_kg/eval_lopo.py`**: Unified CLI (`prepare`, `triage`, `seed-kg`, `auto-kg`, `eval-lopo`, `query`) and Leave-One-Paper-Out evaluation harness.

---

## Verification Plan

### Automated Tests
1. **Rule-based triage & exemplar validation**:
   ```bash
   python3 tetrahedron_kg/run_pipeline.py prepare
   python3 tetrahedron_kg/run_pipeline.py triage --eval-on-faizan
   ```
2. **Dry-run end-to-end pipeline test (no API cost)**:
   ```bash
   python3 tetrahedron_kg/run_pipeline.py seed-kg --dry-run
   python3 tetrahedron_kg/run_pipeline.py auto-kg --papers S0925838822018564 --dry-run
   python3 tetrahedron_kg/run_pipeline.py query "How to observe GB serrations in Ni-based superalloy?"
   ```
3. **Unit tests**: Verify entity canonicalization, JSON extraction, GraphML XML validity, and quantitative attribute preservation.

### Manual Verification
1. Open `tetrahedron_kg/output/kg_viewer.html` in a browser to verify node color-coding by the 7 types, quantitative attribute inspection, and edge provenance popups.
2. Run a live smoke test with `ANTHROPIC_API_KEY` on 1 paper (`seed-kg` and `auto-kg`) and review the generated questions, answers, and KG triplets.
