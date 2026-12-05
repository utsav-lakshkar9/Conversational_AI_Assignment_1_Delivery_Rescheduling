# Individual technical contribution — Person 1

**Group 160 | Utsav Lakshkar | Conversational AI Assignment 1, Phase I**

## Scope and responsibility
I own the standalone Natural Language Understanding (NLU) component of the Delivery Rescheduling Assistant: synthetic utterance generation, preprocessing, intent classification, entity extraction, validation, hybrid inference, testing and evaluation. Dialogue state, shipment operations and UI are separate components.

## Implementation
- `scripts/generate_nlu_dataset.py`, `validate_nlu_dataset.py`, `split_nlu_dataset.py`: 500 synthetic examples, 50 per intent, split by template group (319 training, 87 validation, 94 test).
- `nlu/preprocessing.py`: Unicode normalization, whitespace handling and tracking-ID masking for classification.
- `nlu/intent_classifier.py`: word and character TF-IDF; Multinomial Naive Bayes compared with Logistic Regression. Logistic Regression selected using validation macro F1; confidence threshold 0.30.
- `nlu/date_parser.py`: relative and explicit dates, Asia/Kolkata reference date, ISO normalization and ambiguity/past-date validation.
- `nlu/entity_extractor.py`: tracking IDs, dates and delivery windows with per-entity diagnostics.
- `nlu/intent_rules.py` and `nlu/nlu_pipeline.py`: deterministic intent refinement over ML, explicit confirmation protection and cached public inference interface.
- `evaluation/` and `tests/`: held-out evaluation, regression and supplemental benchmarks, isolated training lifecycle and report-generation tests.

## Architecture
```mermaid
flowchart TD
 A[User utterance] --> B[Normalize text]
 B --> C[ML classifier]
 B --> D[Entity extraction and validation]
 B --> E[Intent rules]
 D --> E
 C --> F[Hybrid decision and confirmation guard]
 E --> F
 F --> G[Structured NLU result]
 D --> G
 G --> H[Dialogue manager]
```

The public interface is `from nlu.nlu_pipeline import parse_message`. See [interface contract](contracts/interface_contract.md). NLU is stateless and does not perform backend writes.

## Technical challenges and decisions
Template-group splitting reduces leakage from near-identical generated examples. Character n-grams complement word features. V1 regression failures exposed indirect tracking, negated arrival questions, between-and time ranges, date/time overlap and greeting-related false slots; V2 addressed these. V3 rejects ML-only confirmation, deliberately trading some intent accuracy for conservative handling of write requests. Dialogue must still authorize the current validated request.

## Evaluation
Reference date: 2026-12-04. The original held-out set has 94 synthetic utterances.

| Metric | V1 | V2 | V3 |
|---|---:|---:|---:|
| ML accuracy | 60.64% | 60.64% | 60.64% |
| Hybrid accuracy | 71.28% | 71.28% | 69.15% |
| Hybrid macro F1 | 0.6958 | 0.6958 | 0.6635 |
| Regression cases passed | 20/25 | 25/25 | 25/25 |

Final hybrid improves ML accuracy by 8.51 percentage points (57 to 65 correct). Ten ML errors were corrected and two correct ML predictions overridden. Entity exact match is 100% on the original set, with 33 tracking IDs and 20 dates; no positive time-slot annotations were present. Supplemental time-slot evaluation: 40/40, F1 1.00 on 20 positive slots. Supplemental conversational evaluation: 18/20, macro F1 0.8933. Latest committed warm inference mean 0.521 ms, P95 0.612 ms; model loading 2.149 ms. These are local component measurements, not end-to-end timings.

## Quality assurance
The committed JUnit report records 272 passing tests, zero failures/errors/skips. Core statement coverage increased from 74.58% to 87.08%; classifier coverage reached 91.53%, combined coverage 77.09%, supplemental evaluation coverage 99.21%. Tests use temporary directories for training and evaluation artifacts.

Evidence: [evaluation summary](../evaluation/nlu_results/evaluation_summary.json), [supplemental summary](../evaluation/nlu_results/supplemental/supplemental_summary.json), [JUnit](../evaluation/nlu_results/unit_test_results.xml), [core coverage](../evaluation/nlu_results/coverage_core.json), [combined coverage](../evaluation/nlu_results/coverage_combined.json).

## Reproduction and demonstration
Install dependencies as described in the [README](../README.md), then run from the repository root:
```bash
python -m nlu.nlu_pipeline
python -m evaluation.nlu_evaluation
python -m evaluation.nlu_supplemental_evaluation
```
Use the explicit NLU test selection in README Section 24. Preserve archived V1/V2 results and the committed model. Individual demonstration should cover tracking, multi-entity rescheduling, corrections, ambiguous inputs and explicit confirmation protection.

## Limitations
Synthetic data and author-created challenge cases do not establish real-world generalization. Regression cases were used during refinement. Confidence is not calibrated. The held-out accuracy is below the proposed target. Slot syntax validation does not establish capacity or availability. NLU cannot authorize or verify transactions.

## Contribution evidence and outstanding submission items
- [Feature branch and commit history](https://github.com/utsav-lakshkar9/Conversational_AI_Assignment_1_Delivery_Rescheduling/commits/feature/nlu-pipeline/)
- Prayogshala execution screenshots: pending Phase 9C.
- Final lint evidence and release tag: verify before submission.
- Integrated conversation demonstration and video link: pending group integration.
- AI assistance disclosure: ChatGPT assisted with planning, code/test drafting, debugging and documentation. The student must review this disclosure and confirm the actual extent of assistance and personal verification before submission.
