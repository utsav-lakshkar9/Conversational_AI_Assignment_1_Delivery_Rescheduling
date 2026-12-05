# Group 160 — Work distribution

Conversational AI Assignment 1, Phase I: Delivery Rescheduling Assistant.

| Person | Member | Component | Feature branch |
|---|---|---|---|
| 1 | Utsav Lakshkar | NLU | feature/nlu-pipeline |
| 2 | Akesh | Dialogue management | feature/dialogue-management |
| 3 | Aparna | Mock backend | feature/backend-services |
| 4 | Sandya | UI, response generation and system evaluation | feature/interface-evaluation |

## Individual deliverables
**Utsav:** synthetic utterances, leakage-aware splits, preprocessing, classifier training and selection, date/ID/slot extraction, hybrid rules, public NLU interface, tests, evaluation and technical documentation.

**Akesh:** session state, slot filling, clarification, correction handling, explicit confirmation of current validated details, backend routing, failure handling and dialogue tests.

**Aparna:** synthetic shipment and capacity data, tracking lookup, delay explanations, availability checks, rescheduling, backend validation, transaction confirmation and backend tests.

**Sandya:** conversational UI, response templates, session handling, integration, conversation transcripts, scenario evaluation, UI tests and demonstration coordination.

## Parallel development and integration
Each owner develops and tests against the shared [interface contract](contracts/interface_contract.md), using mocks for unavailable components. Independent development does not remove the final integration dependency. All members review contract changes, merge compatible feature branches, verify multi-turn correction and confirmation, handle backend failures, and ensure success messages reflect verified outcomes.

## Shared submission responsibilities
Each member supplies individual contribution evidence, relevant commits, module tests, Prayogshala execution evidence and their own demonstration segment. The group assembles the report, contribution matrix, integrated scenarios, repository and video links, and final assignment-1 tag.

## Status
Person 1 standalone implementation and quantitative QA are complete (272 passing tests, 87.08% core coverage). Other members' implementation status is not asserted here; owners should update it before final submission. Integrated system verification and final submission remain pending.
