
# Conversational AI – Delivery Rescheduling Assistant

**BITS Pilani – Work Integrated Learning Programmes (WILP)**  
**M.Tech. Artificial Intelligence and Machine Learning**  
**Course:** Conversational AI  
**Assignment:** Assignment 1 – Phase I  
**Group:** 160  
**Domain:** E-commerce and Customer Support  
**Application:** Delivery Rescheduling Assistant

---

## 1. Project Overview

The Delivery Rescheduling Assistant is a task-oriented conversational
AI system designed to assist customers with shipment tracking, delivery
delay explanation and delivery rescheduling through natural language
interactions.

The system combines Natural Language Understanding (NLU), multi-turn
dialogue management, mock backend services and natural language response
generation to provide a structured customer support experience.

The assistant is designed to understand user requests, extract relevant
information, maintain conversational context, request missing details,
handle corrections, validate delivery availability and execute
rescheduling operations after explicit user confirmation.

All shipment and delivery information used in this project is synthetic.
No real customer information or production delivery services are used.

---

## 2. Problem Statement

Traditional delivery support systems often require customers to navigate
multiple interfaces or contact customer support representatives to track
shipments, understand delivery delays or modify delivery schedules.

This project aims to develop a conversational assistant that simplifies
these interactions by allowing customers to communicate their requests
using natural language.

The assistant is designed to:

- Retrieve shipment information using a tracking ID.
- Explain shipment and delivery delays.
- Understand delivery rescheduling requests.
- Extract multiple entities from a single user utterance.
- Maintain conversational context across multiple turns.
- Request missing or invalid information.
- Handle user corrections and preference changes.
- Check delivery slot availability.
- Obtain explicit confirmation before rescheduling.
- Communicate verified transaction outcomes.
- Handle ambiguous inputs and backend failures gracefully.

---

## 3. Project Objectives

1. Develop a task-oriented conversational AI application.
2. Implement intent classification using machine learning.
3. Extract and normalize domain-specific entities.
4. Support multi-turn dialogue and conversational state management.
5. Integrate conversational workflows with mock backend services.
6. Validate user inputs and handle conversational errors.
7. Ensure explicit confirmation before modifying delivery schedules.
8. Evaluate individual components and end-to-end system performance.
9. Maintain a modular and independently testable architecture.
10. Establish a foundation for future conversational AI enhancements.

---

## 4. Group Members and Responsibilities

| Person | Group Member | Primary Responsibility |
|--------|--------------|------------------------|
| Person 1 | Utsav Lakshkar | Natural Language Understanding and Intent Classification |
| Person 2 | Akesh | Dialogue Management and Conversational State Tracking |
| Person 3 | Aparna | Mock Backend Services and Delivery Operations |
| Person 4 | Sandya | User Interface, Response Generation and System Evaluation |

### 4.1 Person 1 – Utsav

Natural Language Understanding:

- Synthetic NLU dataset generation.
- Dataset validation.
- Leakage-aware dataset splitting.
- Text preprocessing.
- Intent classification.
- Machine learning model comparison.
- Confidence threshold selection.
- Natural language date parsing.
- Tracking ID extraction.
- Delivery time slot extraction.
- Entity validation and normalization.
- Rule-based intent classification.
- Unified hybrid NLU pipeline.
- NLU unit testing.
- NLU performance evaluation.
- Individual technical documentation.

### 4.2 Person 2 – Akesh

Dialogue Management:

- Dialogue state management.
- Session and context tracking.
- Slot filling.
- Missing information handling.
- User correction handling.
- Confirmation management.
- Backend service routing.
- Conversational error handling.
- Dialogue management testing.
- Dialogue workflow documentation.

### 4.3 Person 3 – Aparna

Mock Backend Services:

- Synthetic shipment data generation.
- Shipment lookup.
- Delivery status retrieval.
- Delivery delay explanation.
- Delivery slot availability checking.
- Delivery rescheduling.
- Backend input validation.
- Transaction confirmation generation.
- Backend error handling.
- Backend service testing.

### 4.4 Person 4 – Sandya

User Interface and System Evaluation:

- Conversational user interface.
- User session handling.
- Natural language response generation.
- Response templates.
- Conversation summaries.
- End-to-end system integration.
- Conversation transcripts.
- Scenario-based system evaluation.
- User interface testing.
- Final system demonstration.

---

## 5. System Architecture

The application follows a modular architecture that allows individual
components to be developed and tested independently.

```mermaid
flowchart TD
    A[User Input] --> B[Conversational User Interface]
    B --> C[NLU Pipeline]

    C --> D[Text Preprocessing]
    D --> E[ML Intent Classification]
    D --> F[Entity Extraction]

    E --> G[Rule-Based Intent Refinement]
    F --> H[Entity Normalization and Validation]

    G --> I[Unified NLU Output]
    H --> I

    I --> J[Dialogue Manager]
    J <--> K[Dialogue State and Context]
    J <--> L[Mock Backend Services]

    L --> M[Shipment Lookup]
    L --> N[Delay Explanation]
    L --> O[Slot Availability]
    L --> P[Delivery Rescheduling]

    J --> Q[Response Generation]
    Q --> B
    B --> R[User Response]
```

### Architecture Layers

| Layer | Responsibility | Owner |
|-------|----------------|-------|
| User Interface | User interaction and message presentation | Sandya |
| NLU | Intent classification and entity extraction | Utsav |
| Dialogue Management | State tracking and conversational decisions | Akesh |
| Backend Services | Shipment and delivery operations | Aparna |
| Response Generation | Natural language response construction | Sandya |
| Evaluation | Component and system-level evaluation | All Members |

The architecture represents the intended integrated system.
Individual components are being developed on separate feature branches.

---

## 6. Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Primary programming language |
| Scikit-learn | Machine learning and intent classification |
| TF-IDF | Text feature extraction |
| Multinomial Naive Bayes | Baseline intent classifier |
| Logistic Regression | Candidate intent classifier |
| Regular Expressions | Entity extraction and intent rules |
| Dateparser | Natural language date parsing |
| Datetime | Relative date normalization |
| ZoneInfo | Timezone-aware date handling |
| NumPy | Numerical operations |
| Pandas | Dataset and evaluation processing |
| Joblib | Model serialization |
| Matplotlib | Evaluation visualization |
| JSON | Synthetic datasets and structured outputs |
| Pytest | Unit testing |
| Pytest-cov | Code coverage |
| Black | Python code formatting |
| Flake8 | Python linting |
| isort | Import organization |
| Git and GitHub | Version control and collaboration |
| BITS Prayogshala | Assignment execution and demonstration environment |

Additional technologies may be introduced during backend, dialogue
management and user interface integration.

---

## 7. Repository Structure

The following structure represents the current NLU implementation
and the shared project directories.

```text
Conversational_AI_Assignment_1_Delivery_Rescheduling/
│
├── nlu/
│   ├── __init__.py
│   ├── preprocessing.py
│   ├── intent_classifier.py
│   ├── date_parser.py
│   ├── entity_extractor.py
│   ├── intent_rules.py
│   └── nlu_pipeline.py
│
├── dialogue/
│   └── __init__.py
│
├── backend/
│   └── __init__.py
│
├── response/
│   └── __init__.py
│
├── ui/
│   └── __init__.py
│
├── data/
│   ├── nlu_examples.json
│   └── nlu_splits/
│       ├── train.json
│       ├── validation.json
│       └── test.json
│
├── scripts/
│   ├── generate_nlu_dataset.py
│   ├── validate_nlu_dataset.py
│   └── split_nlu_dataset.py
│
├── models/
│   └── nlu/
│       ├── intent_classifier.joblib
│       └── intent_metadata.json
│
├── evaluation/
│   └── nlu_results/
│       └── model_comparison.json
│
├── mocks/
│   └── __init__.py
│
├── tests/
│   ├── __init__.py
│   ├── test_preprocessing.py
│   ├── test_intent_classifier.py
│   ├── test_date_parser.py
│   ├── test_entity_extractor.py
│   ├── test_intent_rules.py
│   └── test_nlu_pipeline.py
│
├── demo/
│   └── demo_nlu.py
│
├── docs/
│   ├── contracts/
│   │   └── interface_contract.md
│   └── screenshots/
│       └── utsav/
│
├── app.py
├── requirements.txt
├── requirements-nlu.txt
├── .env.example
├── .flake8
├── .gitignore
└── README.md
```

The repository structure will be updated as additional components
are implemented and integrated.

---

## 8. Installation and Environment Setup

### 8.1 Prerequisites

- Python 3.11 recommended.
- Git.
- Access to the GitHub repository.
- Visual Studio Code or another Python IDE.
- BITS Prayogshala access for assignment execution.

### 8.2 Clone the Repository

```bash
git clone https://github.com/utsav-lakshkar9/Conversational_AI_Assignment_1_Delivery_Rescheduling.git

cd Conversational_AI_Assignment_1_Delivery_Rescheduling
```

The repository is private. Ensure that the required GitHub access
has been granted before cloning.

### 8.3 Create a Virtual Environment

```bash
python3 -m venv .venv
```

For macOS and Linux:

```bash
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 8.4 Install Dependencies

```bash
python -m pip install --upgrade pip

python -m pip install -r requirements.txt
```

### 8.5 Verify Installation

```bash
python --version

python -m pip list
```

The current NLU implementation does not require an external LLM,
API key or paid inference service.

---

## 9. Git Branching Strategy

Each group member should develop their assigned component on a
dedicated feature branch.

| Branch | Owner | Purpose |
|--------|-------|---------|
| main | All Members | Stable integrated implementation |
| feature/nlu-pipeline | Utsav | Natural Language Understanding |
| feature/dialogue-management | Akesh | Dialogue Management |
| feature/backend-services | Aparna | Mock Backend Services |
| feature/interface-evaluation | Sandya | UI, Response Generation and Evaluation |

### Switch to the NLU Branch

```bash
git fetch origin

git switch feature/nlu-pipeline
```

### Create a New Feature Branch

If the assigned branch does not already exist:

```bash
git switch main

git pull origin main

git switch -c feature/<component-name>

git push -u origin feature/<component-name>
```

### Development Guidelines

- Develop assigned modules independently.
- Follow the agreed interface contracts.
- Use mock inputs and outputs where required.
- Maintain individual commits.
- Execute unit tests before pushing changes.
- Run formatting and linting checks.
- Avoid committing virtual environments or credentials.
- Merge changes into main after review and integration testing.
- Do not modify another member's module without coordination.

---

## 10. Natural Language Understanding

**Module Owner:** Utsav Lakshkar  
**Development Branch:** feature/nlu-pipeline

The NLU module converts natural language user requests into
structured information that can be consumed by the dialogue manager.

The NLU implementation consists of:

1. Synthetic dataset generation.
2. Dataset validation.
3. Leakage-aware dataset splitting.
4. Text preprocessing.
5. Machine learning intent classification.
6. Natural language date parsing.
7. Domain-specific entity extraction.
8. Rule-based intent classification.
9. Unified hybrid NLU processing.

---

## 11. Synthetic NLU Dataset

### 11.1 Dataset Overview

The synthetic dataset contains 500 labelled user utterances covering
10 supported intent categories.

| Dataset Property | Value |
|------------------|-------|
| Total utterances | 500 |
| Intent categories | 10 |
| Utterances per intent | 50 |
| Unique utterances | 500 |
| Template groups | 170 |
| Dataset format | JSON |
| Random seed | 42 |

Dataset location:

```text
data/nlu_examples.json
```

### 11.2 Supported Intents

| Intent | Description |
|--------|-------------|
| track_shipment | Retrieve shipment tracking information |
| check_delay | Request an explanation for a delivery delay |
| reschedule_delivery | Request a delivery schedule change |
| provide_details | Supply requested tracking, date or slot information |
| correct_details | Modify previously supplied information |
| confirm | Express confirmation or acceptance |
| cancel | Reject or cancel an ongoing request |
| greeting | Initiate a conversation |
| out_of_scope | Request unsupported information or services |
| unknown | Represent unclear or unrecognized requests |

### 11.3 Sample Dataset Record

```json
{
  "id": "NLU0001",
  "text": "Reschedule TRK1001 to tomorrow afternoon",
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": "TRK1001",
    "delivery_date": "tomorrow",
    "time_slot": "afternoon"
  },
  "template_group": "reschedule_delivery_00"
}
```

This is an illustrative record showing the dataset schema.

The dataset stores raw entity expressions. Entity normalization
is performed during NLU inference.

### 11.4 Dataset Generation

```bash
python scripts/generate_nlu_dataset.py
```

### 11.5 Dataset Validation

```bash
python scripts/validate_nlu_dataset.py
```

Dataset validation includes:

- Required dataset existence.
- Expected record count.
- Required record fields.
- Intent category validation.
- Balanced intent distribution.
- Duplicate utterance detection.
- Duplicate identifier detection.
- Empty utterance detection.
- Entity schema validation.
- Tracking ID format validation.
- Entity annotation consistency.
- Template group validation.

---

## 12. Leakage-Aware Dataset Splitting

The dataset is divided into training, validation and testing subsets.

Instead of randomly splitting individual utterances, the splitting
process groups records by their generation templates.

Complete template groups are assigned to individual dataset subsets
to reduce leakage between training and evaluation data.

### Dataset Distribution

| Dataset | Records | Percentage |
|---------|--------:|-----------:|
| Training | 319 | 63.8% |
| Validation | 87 | 17.4% |
| Testing | 94 | 18.8% |
| Total | 500 | 100% |

All ten intent categories are represented in each dataset subset.

No template groups overlap between the training, validation and
testing datasets.

This reduces template-level leakage but does not guarantee complete
semantic independence between synthetic utterances.

### Generate Dataset Splits

```bash
python scripts/split_nlu_dataset.py
```

Generated files:

```text
data/nlu_splits/train.json
data/nlu_splits/validation.json
data/nlu_splits/test.json
```

The validation dataset is used for model selection and confidence
threshold tuning.

The testing dataset is reserved for final performance evaluation.

---

## 13. Text Preprocessing

Implementation:

```text
nlu/preprocessing.py
```

The preprocessing module prepares user utterances for intent
classification and entity extraction.

### Supported Operations

- Unicode normalization.
- Whitespace normalization.
- Apostrophe and quotation normalization.
- Dash normalization.
- Lowercase conversion for intent classification.
- Tracking ID masking for intent classification.
- Preservation of original entity information.

### Example

Original input:

```text
Reschedule TRK1001 to Tomorrow Afternoon
```

Intent classification input:

```text
reschedule tracking_id to tomorrow afternoon
```

Entity extraction input:

```text
Reschedule TRK1001 to Tomorrow Afternoon
```

Separate preprocessing functions are used to ensure that information
required for entity extraction is not removed during text preparation.

### Execute

```bash
python -m nlu.preprocessing
```

---

## 14. Machine Learning Intent Classification

Implementation:

```text
nlu/intent_classifier.py
```

The intent classifier uses supervised machine learning to predict
one of the ten supported intent categories.

### 14.1 Feature Extraction

Two complementary TF-IDF feature representations are combined.

| Feature Type | Configuration |
|--------------|---------------|
| Word TF-IDF | Unigrams and bigrams |
| Character TF-IDF | Character n-grams of length 3–5 |
| Feature Combination | Scikit-learn FeatureUnion |
| Term Frequency Scaling | Sublinear TF |

Word features capture semantic patterns and common phrases.

Character features help capture spelling variations and partial
word patterns.

### 14.2 Candidate Models

The following algorithms are trained and compared:

- Multinomial Naive Bayes.
- Logistic Regression.

### 14.3 Validation Results

| Model | Accuracy | Macro F1 | Confidence Threshold |
|-------|---------:|---------:|---------------------:|
| Multinomial Naive Bayes | 70.11% | 0.6647 | 0.40 |
| Logistic Regression | 73.56% | 0.7296 | 0.30 |

### 14.4 Selected Model

| Property | Value |
|----------|-------|
| Selected algorithm | Logistic Regression |
| Training records | 319 |
| Validation records | 87 |
| Validation accuracy | 73.56% |
| Validation macro F1 | 0.7296 |
| Confidence threshold | 0.30 |
| Random seed | 42 |

Logistic Regression was selected because it achieved a higher
validation macro F1-score than Multinomial Naive Bayes.

### 14.5 Intent-wise Validation Performance

| Intent | Precision | Recall | F1-score |
|--------|----------:|-------:|---------:|
| cancel | 0.7273 | 0.8000 | 0.7619 |
| check_delay | 1.0000 | 1.0000 | 1.0000 |
| confirm | 0.7778 | 1.0000 | 0.8750 |
| correct_details | 1.0000 | 0.5714 | 0.7273 |
| greeting | 1.0000 | 1.0000 | 1.0000 |
| out_of_scope | 1.0000 | 0.3000 | 0.4615 |
| provide_details | 0.3750 | 0.5000 | 0.4286 |
| reschedule_delivery | 0.6000 | 0.8182 | 0.6923 |
| track_shipment | 0.6667 | 0.5000 | 0.5714 |
| unknown | 0.6364 | 1.0000 | 0.7778 |

These results represent the initial machine learning baseline.

Final held-out test performance and hybrid NLU performance
will be reported after the evaluation phase.

### 14.6 Train the Models

```bash
python -m nlu.intent_classifier
```

### 14.7 Generated Model Artifacts

```text
models/nlu/intent_classifier.joblib
models/nlu/intent_metadata.json
evaluation/nlu_results/model_comparison.json
```

The serialized model should only be loaded from trusted project
artifacts.

If model loading fails because of dependency version differences,
regenerate the model using the training command.

---

## 15. Natural Language Date Parsing

Implementation:

```text
nlu/date_parser.py
```

The date parser extracts and normalizes natural language date
expressions into ISO date format.

```text
YYYY-MM-DD
```

### Supported Date Expressions

- Today.
- Tomorrow.
- Day after tomorrow.
- Yesterday.
- Weekday expressions.
- Relative day expressions.
- Explicit calendar dates.
- ISO-formatted dates.
- Numeric dates.
- Ambiguous date expressions.

### Example Date Normalization

Reference date: 2026-12-04.

| User Expression | Normalized Date |
|-----------------|-----------------|
| today | 2026-12-04 |
| tomorrow | 2026-12-05 |
| day after tomorrow | 2026-12-06 |
| Monday | 2026-12-07 |
| next Tuesday | 2026-12-08 |
| 10th December | 2026-12-10 |
| 25/12/2026 | 2026-12-25 |
| next week | Requires clarification |
| 31st February | Invalid date |

### Date Validation Statuses

| Status | Description |
|--------|-------------|
| valid | Successfully normalized date |
| missing | No date expression supplied |
| invalid | Invalid calendar date |
| ambiguous | Date requires clarification |
| past_date | Date precedes the reference date |

### Date Parsing Conventions

- Timezone: Asia/Kolkata.
- Numeric date order: DMY.
- Weekdays use the next-occurring-weekday convention.
- Multiple distinct date expressions require clarification.
- Relative dates use the current date unless a reference date
  is explicitly supplied.

### Execute

```bash
python -m nlu.date_parser
```

---

## 16. Entity Extraction

Implementation:

```text
nlu/entity_extractor.py
```

The entity extraction module identifies and normalizes
domain-specific information required for delivery operations.

### 16.1 Supported Entities

| Entity | Description | Normalized Format |
|--------|-------------|-------------------|
| tracking_id | Shipment identifier | TRK followed by four digits |
| delivery_date | Requested delivery date | YYYY-MM-DD |
| time_slot | Requested delivery window | HH:MM-HH:MM |

### 16.2 Time Slot Mapping

| User Expression | Normalized Time Slot |
|-----------------|----------------------|
| morning | 10:00-12:00 |
| afternoon | 14:00-16:00 |
| evening | 16:00-18:00 |
| 10 AM to 12 PM | 10:00-12:00 |
| 2 PM to 4 PM | 14:00-16:00 |
| 4 PM to 6 PM | 16:00-18:00 |

These are the current NLU mappings and must remain consistent
with the backend delivery slot configuration.

### 16.3 Multi-Entity Extraction

Input:

```text
Reschedule TRK1001 to tomorrow afternoon
```

Normalized entities using reference date 2026-12-04:

```json
{
  "tracking_id": "TRK1001",
  "delivery_date": "2026-12-05",
  "time_slot": "14:00-16:00"
}
```

### 16.4 Entity Validation

The entity extractor detects:

- Invalid tracking ID formats.
- Multiple tracking IDs.
- Missing entity values.
- Invalid calendar dates.
- Ambiguous dates.
- Past delivery dates.
- Invalid time ranges.
- Ambiguous delivery time slots.

Entity format validation is performed by the NLU module.

Shipment existence and actual delivery slot availability are
validated by the backend services.

### Execute

```bash
python -m nlu.entity_extractor
```

---

## 17. Hybrid Intent Classification

Implementation:

```text
nlu/intent_rules.py
```

The hybrid intent classification approach combines the trained
Logistic Regression model with deterministic intent rules.

The rule-based component handles explicit conversational patterns,
including:

- Shipment tracking requests.
- Delivery delay queries.
- Rescheduling requests.
- Explicit user corrections.
- Standalone tracking IDs.
- Standalone date and time expressions.
- Explicit confirmations.
- Explicit cancellations.
- Greetings.

When no rule matches, the machine learning prediction is retained.

### Hybrid Classification Workflow

```mermaid
flowchart TD
    A[User Utterance] --> B[Text Preprocessing]
    B --> C[ML Intent Prediction]
    B --> D[Entity Extraction]
    D --> E[Intent Rule Evaluation]
    C --> F{Rule Matched?}
    E --> F
    F -->|Yes| G[Rule-Based Intent]
    F -->|No| H[ML Intent]
    G --> I[Final NLU Output]
    H --> I
```

The original ML prediction is retained for diagnostic purposes
and subsequent performance comparison.

The hybrid approach has been implemented. Its performance
improvement over the ML baseline is yet to be measured.

---

## 18. Unified NLU Pipeline

Implementation:

```text
nlu/nlu_pipeline.py
```

The unified NLU pipeline combines:

- Text preprocessing.
- Machine learning intent classification.
- Rule-based intent refinement.
- Tracking ID extraction.
- Date parsing.
- Time slot normalization.
- Entity validation.
- Structured diagnostic information.

The pipeline loads and caches the trained model once per process.

### Execute the Unified Pipeline

```bash
python -m nlu.nlu_pipeline
```

---

## 19. NLU Integration Guide

**This section defines the public NLU interface for all group members.**

### 19.1 Import the NLU Pipeline

```python
from nlu.nlu_pipeline import parse_message
```

### 19.2 Process a User Request

```python
result = parse_message(
    "Reschedule TRK1001 to tomorrow afternoon"
)
```

The current date is automatically used for relative date resolution.

For reproducible testing, supply a fixed reference date:

```python
result = parse_message(
    "Reschedule TRK1001 to tomorrow afternoon",
    reference_date="2026-12-04",
)
```

### 19.3 Public Function Signature

```python
def parse_message(
    text: str,
    reference_date=None,
) -> dict:
    ...
```

### 19.4 Core Output Contract

```json
{
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-05",
    "time_slot": "14:00-16:00"
  }
}
```

The actual output also includes additional diagnostic fields.

### 19.5 Complete Output Schema

| Field | Type | Description |
|-------|------|-------------|
| intent | string | Final hybrid intent prediction |
| entities | dictionary | Normalized entity values |
| confidence | float or null | ML confidence for ML-based decisions |
| intent_source | string | rule or ml |
| ml_intent | string | Original machine learning prediction |
| ml_confidence | float | Original ML prediction confidence |
| entity_details | dictionary | Raw values, normalized values and statuses |
| entity_issues | dictionary | Invalid, ambiguous or past-date entities |

Rule-based predictions return null for the confidence field.

The ml_confidence field is retained regardless of the final
intent source.

### 19.6 Entity Details Example

```json
{
  "entity_details": {
    "tracking_id": {
      "raw_value": "TRK1001",
      "value": "TRK1001",
      "status": "valid"
    },
    "delivery_date": {
      "raw_value": "tomorrow",
      "value": "2026-12-05",
      "status": "valid"
    },
    "time_slot": {
      "raw_value": "afternoon",
      "value": "14:00-16:00",
      "status": "valid"
    }
  },
  "entity_issues": {}
}
```

### 19.7 Missing Entity Handling

Input:

```text
Track my shipment
```

The tracking ID will be returned as null when no tracking ID
is detected.

Missing values are represented by null in the entities object.

The corresponding entity_details status is missing.

The dialogue manager should request missing information based
on the active intent and conversational state.

Not every intent requires all three entities.

### 19.8 Invalid Entity Handling

Input:

```text
Track TRK123
```

Relevant output:

```json
{
  "intent": "track_shipment",
  "entities": {
    "tracking_id": null,
    "delivery_date": null,
    "time_slot": null
  },
  "entity_issues": {
    "tracking_id": "invalid"
  }
}
```

The dialogue manager should request a valid tracking ID instead
of forwarding the invalid value to the backend.

### 19.9 Ambiguous Entity Handling

Input:

```text
Deliver next week
```

Relevant output:

```json
{
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": null,
    "delivery_date": null,
    "time_slot": null
  },
  "entity_issues": {
    "delivery_date": "ambiguous"
  }
}
```

The dialogue manager should request a specific delivery date.

### 19.10 Dialogue Manager Integration

The dialogue manager should consume the NLU output as follows:

```python
from nlu.nlu_pipeline import parse_message

nlu_output = parse_message(user_input)

intent = nlu_output["intent"]
entities = nlu_output["entities"]
entity_details = nlu_output["entity_details"]
entity_issues = nlu_output["entity_issues"]
```

Integration guidelines:

- Use intent to determine the conversational action.
- Use entities to populate or update conversation slots.
- Use entity_issues to identify values requiring clarification.
- Use entity_details to inspect missing or invalid information.
- Preserve previously collected valid entities across turns.
- Do not overwrite existing valid values with missing values.
- Do not silently reuse a previous value when the user has
  explicitly supplied an invalid correction.
- Revalidate corrected information.
- Maintain conversation state within the dialogue manager.
- Request confirmation before executing rescheduling operations.
- Revoke previous confirmation when relevant details change.
- Verify backend success before reporting successful rescheduling.

A confirm intent alone does not authorize a backend write operation.

Confirmation must be interpreted in the appropriate dialogue state
and associated with the exact delivery details being confirmed.

The NLU module is stateless with respect to conversation history.
Session management and multi-turn context tracking are handled
by the dialogue manager.

---

## 20. Shared Interface Contracts

The shared interface definitions are maintained in:

```text
docs/contracts/interface_contract.md
```

### 20.1 NLU Output Contract – Utsav

```json
{
  "intent": "reschedule_delivery",
  "entities": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-04",
    "time_slot": "14:00-16:00"
  }
}
```

Additional NLU diagnostic fields are documented in Section 19.

### 20.2 Dialogue Output Contract – Akesh

```json
{
  "action": "request_confirmation",
  "payload": {
    "tracking_id": "TRK1001",
    "delivery_date": "2026-12-04",
    "time_slot": "14:00-16:00"
  }
}
```

### 20.3 Backend Output Contract – Aparna

```json
{
  "success": true,
  "data": {
    "tracking_id": "TRK1001",
    "confirmation_id": "RSC10001",
    "status": "rescheduled"
  },
  "error_code": null,
  "message": null
}
```

### 20.4 Response Generation Contract – Sandya

```python
def generate_response(
    action: str,
    payload: dict,
) -> str:
    ...
```

The dialogue, backend and response contracts are initial interface
definitions and will be expanded as integration progresses.

Any changes to shared interfaces should be communicated to all
affected group members.

---

## 21. Component Responsibility Boundaries

| Operation | Responsible Component |
|-----------|-----------------------|
| Intent classification | NLU |
| Tracking ID format validation | NLU |
| Date normalization | NLU |
| Time slot normalization | NLU |
| Entity ambiguity detection | NLU |
| Missing information clarification | Dialogue Manager |
| Conversational context tracking | Dialogue Manager |
| User correction management | Dialogue Manager |
| Explicit confirmation management | Dialogue Manager |
| Shipment existence validation | Backend |
| Delivery slot availability | Backend |
| Delivery rescheduling | Backend |
| Transaction confirmation | Backend |
| Natural language response generation | Response Module |
| User interaction | User Interface |
| End-to-end evaluation | All Members |

This separation allows each component to be developed and tested
independently while maintaining a consistent integration interface.

---

## 22. Supported Use Cases

The following use cases represent the intended integrated application.

| ID | Use Case | Expected Outcome |
|----|----------|------------------|
| UC01 | Shipment tracking | Retrieve current shipment information |
| UC02 | Delay explanation | Retrieve and explain the delay reason |
| UC03 | Delivery rescheduling | Validate availability and reschedule after confirmation |
| UC04 | Missing information | Request the required missing details |
| UC05 | User correction | Update and revalidate delivery preferences |
| UC06 | Multiple entities | Extract tracking ID, date and slot from one utterance |
| UC07 | Invalid tracking ID | Request a valid tracking identifier |
| UC08 | Unavailable delivery slot | Request an alternative delivery slot |
| UC09 | Cancellation | Cancel the pending conversational operation |
| UC10 | Out-of-scope request | Provide an appropriate fallback response |
| UC11 | Ambiguous date or slot | Request clarification |
| UC12 | Backend failure | Communicate failure without claiming success |

End-to-end validation of these use cases is pending system integration.

---

## 23. Interactive NLU Demonstration

Implementation:

```text
demo/demo_nlu.py
```

Execute:

```bash
python -m demo.demo_nlu
```

The demonstration accepts natural language user input and displays
the corresponding structured NLU output.

### Example Inputs

```text
Hello

Track my shipment TRK1001

Why is TRK1001 delayed?

Reschedule TRK1001 to tomorrow afternoon

Actually make it Monday morning

My tracking ID is TRK1025

TRK1001

Yes, confirm

Cancel my request

Track TRK123

Deliver next week

Deliver yesterday

Morning or evening

Tell me a joke
```

To exit the demonstration:

```text
/exit
```

This demonstration validates the standalone NLU component.
It does not maintain multi-turn conversation state or execute
backend delivery operations.

---

## 24. Unit Testing

Pytest is used to validate individual NLU modules.

### Implemented NLU Test Files

| Test File | Purpose |
|-----------|---------|
| test_preprocessing.py | Text normalization and preprocessing |
| test_intent_classifier.py | ML classifier and prediction interface |
| test_date_parser.py | Date extraction and normalization |
| test_entity_extractor.py | Entity extraction and validation |
| test_intent_rules.py | Deterministic intent rules |
| test_nlu_pipeline.py | Unified NLU integration |

### 24.1 Run Individual Module Tests

```bash
python -m pytest tests/test_preprocessing.py -v

python -m pytest tests/test_intent_classifier.py -v

python -m pytest tests/test_date_parser.py -v

python -m pytest tests/test_entity_extractor.py -v

python -m pytest tests/test_intent_rules.py -v

python -m pytest tests/test_nlu_pipeline.py -v
```

### 24.2 Run All NLU Tests

```bash
python -m pytest \
    tests/test_preprocessing.py \
    tests/test_intent_classifier.py \
    tests/test_date_parser.py \
    tests/test_entity_extractor.py \
    tests/test_intent_rules.py \
    tests/test_nlu_pipeline.py \
    -v
```

The trained model artifacts must be available before running
the real-model integration tests.

If required, regenerate them using:

```bash
python -m nlu.intent_classifier
```

### 24.3 Generate Code Coverage

```bash
python -m pytest \
    tests/test_preprocessing.py \
    tests/test_intent_classifier.py \
    tests/test_date_parser.py \
    tests/test_entity_extractor.py \
    tests/test_intent_rules.py \
    tests/test_nlu_pipeline.py \
    --cov=nlu \
    --cov-report=term-missing \
    --cov-report=html:evaluation/nlu_results/coverage
```

Generated HTML report:

```text
evaluation/nlu_results/coverage/index.html
```

Open the coverage report on macOS:

```bash
open evaluation/nlu_results/coverage/index.html
```

Final unit test counts and coverage results will be recorded
after the complete NLU evaluation.

---

## 25. Code Quality and Formatting

The project uses Black, Flake8 and isort to maintain consistent
Python coding standards.

### 25.1 Organize Imports

```bash
isort --profile black nlu/ scripts/ tests/ demo/
```

### 25.2 Format Python Code

```bash
black nlu/ scripts/ tests/ demo/
```

### 25.3 Run Linting

```bash
flake8 nlu/ scripts/ tests/ demo/
```

### 25.4 Verify Formatting

```bash
black --check nlu/ scripts/ tests/ demo/
```

### 25.5 Verify Import Organization

```bash
isort --profile black --check-only nlu/ scripts/ tests/ demo/
```

During independent development, restrict these commands to files
owned by the respective group member.

### 25.6 Flake8 Configuration

The project maintains a shared `.flake8` configuration.

```ini
[flake8]
max-line-length = 88
extend-ignore = E203
exclude =
    .git,
    .venv,
    __pycache__,
    .pytest_cache,
    build,
    dist
```

The E203 rule is excluded to maintain compatibility with
Black's formatting conventions.

---

## 26. NLU Execution Workflow

For a complete standalone NLU execution, run the following commands
from the repository root.

```bash
source .venv/bin/activate

python scripts/generate_nlu_dataset.py

python scripts/validate_nlu_dataset.py

python scripts/split_nlu_dataset.py

python -m nlu.preprocessing

python -m nlu.intent_classifier

python -m nlu.date_parser

python -m nlu.entity_extractor

python -m nlu.nlu_pipeline

python -m demo.demo_nlu
```

Dataset generation, splitting and model training are development
operations and do not need to be repeated for every inference request.

When the trained model is already available, the standalone
demonstration can be executed directly.

```bash
python -m demo.demo_nlu
```

---

## 27. Evaluation Strategy

The NLU component will be evaluated using both quantitative
performance metrics and functional tests.

### 27.1 Intent Classification Metrics

- Accuracy.
- Precision.
- Recall.
- Macro F1-score.
- Weighted F1-score.
- Intent-wise classification report.
- Confusion matrix.

### 27.2 Entity Extraction Metrics

- Entity precision.
- Entity recall.
- Entity F1-score.
- Entity normalization accuracy.
- Multi-entity exact-match accuracy.
- Invalid entity detection.
- Ambiguous entity detection.

### 27.3 Hybrid NLU Evaluation

The final evaluation will compare:

1. Machine learning intent classification baseline.
2. Hybrid machine learning and rule-based classification.

Both approaches will be evaluated using the same held-out test
dataset.

Additional independently authored utterances and edge cases will
be used to assess generalization beyond synthetic templates.

### 27.4 Operational Evaluation

- Average inference latency.
- Model loading behavior.
- Prediction consistency.
- Unit test results.
- Code coverage.
- Formatting and linting results.

### 27.5 Current Evaluation Status

| Evaluation Component | Status |
|----------------------|--------|
| Dataset validation | Completed |
| Template group leakage checks | Completed |
| ML model validation | Completed |
| Candidate model comparison | Completed |
| Confidence threshold selection | Completed |
| Held-out intent evaluation | Pending |
| Hybrid NLU comparison | Pending |
| Entity extraction evaluation | Pending |
| Independent edge-case evaluation | Pending |
| Inference latency evaluation | Pending |
| Final coverage reporting | Pending |
| End-to-end conversation evaluation | Pending |

---

## 28. Development Status

### 28.1 Person 1 – Natural Language Understanding

| Task | Status |
|------|--------|
| Repository initialization | Completed |
| Initial shared interface contract | Completed |
| Synthetic dataset generation | Completed |
| Dataset validation | Completed |
| Leakage-aware dataset splitting | Completed |
| Text preprocessing | Completed |
| ML intent classification | Completed |
| Candidate model comparison | Completed |
| Confidence threshold selection | Completed |
| Model serialization | Completed |
| Natural language date parsing | Completed |
| Tracking ID extraction | Completed |
| Time slot extraction | Completed |
| Entity validation | Completed |
| Rule-based intent classification | Completed |
| Unified hybrid NLU pipeline | Completed |
| NLU unit test implementation | Completed |
| Interactive NLU demonstration | Completed |
| NLU integration interface | Implemented |
| Final NLU performance evaluation | Pending |
| Final unit test and coverage verification | Pending |
| Prayogshala execution evidence | Pending verification |
| Individual technical documentation | In Progress |
| Dialogue manager integration | Pending |

### 28.2 Overall Project Status

| Component | Owner | Status |
|-----------|-------|--------|
| Natural Language Understanding | Utsav | Core Implementation Completed |
| Dialogue Management | Akesh | Status to be updated |
| Mock Backend Services | Aparna | Status to be updated |
| User Interface | Sandya | Status to be updated |
| Response Generation | Sandya | Status to be updated |
| End-to-End Integration | All Members | Pending verification |
| Final System Evaluation | All Members | Pending |
| Assignment Report | All Members | Pending |
| Assignment Video | All Members | Pending |

Each group member should update their respective development
status as implementation progresses.

---

## 29. BITS Prayogshala Execution

The assignment implementation will be executed and demonstrated
using the BITS Prayogshala environment.

Execution evidence should include:

- Environment setup.
- Dataset generation and validation.
- Model training and evaluation.
- Individual module execution.
- Unit testing.
- Code coverage.
- Formatting and linting.
- Integrated conversational workflows.
- Successful backend operations.
- Negative and edge-case scenarios.

Screenshots should be maintained under:

```text
docs/screenshots/
```

Recommended individual screenshot directories:

```text
docs/screenshots/utsav/
docs/screenshots/akesh/
docs/screenshots/aparna/
docs/screenshots/sandya/
```

Execution evidence should reflect actual results obtained in the
required environment.

---

## 30. Known Limitations

The current NLU implementation has the following limitations:

- The dataset is synthetic and relatively small.
- Template-based splitting reduces but does not eliminate
  semantic similarities between dataset subsets.
- The initial ML baseline requires improvement for certain intents.
- Hybrid NLU performance has not yet been measured.
- Model confidence is not a calibrated probability of correctness.
- Mixed or context-dependent intents may require clarification.
- Multiple distinct date expressions may be marked as ambiguous.
- Some complex AM/PM time expressions require further handling.
- Time slot mappings require agreement with the backend module.
- The NLU component does not maintain conversation history.
- The NLU component does not verify shipment existence.
- The NLU component does not check actual delivery availability.
- End-to-end integration and testing are pending verification.

These limitations will be addressed through additional evaluation,
dialogue management and backend integration.

---

## 31. Data Privacy and Responsible AI

The application is developed using synthetic shipment data and
synthetic conversational utterances.

The project does not use:

- Real customer records.
- Personally identifiable customer information.
- Production shipment databases.
- Real payment information.
- Production delivery modification services.

Delivery rescheduling operations must be performed only after
validating the required information, checking slot availability
and obtaining explicit user confirmation.

AI-assisted development tools have been used during planning,
code drafting and documentation preparation.

Group members are responsible for reviewing, understanding,
executing and validating their respective implementations.

Individual AI assistance disclosures will be maintained in the
final assignment documentation as required.

---

## 32. Future Enhancements

Potential future enhancements include:

- Improved intent classification using additional training data.
- Expanded independently authored evaluation datasets.
- Context-aware intent disambiguation.
- Improved correction handling.
- Additional natural language date and time expressions.
- Multilingual conversational support.
- Transformer-based intent classification.
- Advanced named entity recognition.
- Retrieval-augmented response generation.
- Enhanced conversational analytics.
- Production-grade monitoring and observability.

These enhancements are proposed future extensions and are not
claimed as part of the current implementation.

---

## 33. Assignment Deliverables

| Deliverable | Status |
|-------------|--------|
| Problem Definition and Use Cases | Drafted |
| System Architecture | Drafted |
| Shared Interface Contracts | Initial Version Available |
| Individual Component Implementation | In Progress |
| Runnable Integrated Application | Pending |
| Conversation Transcripts | Pending |
| Scenario-Based Evaluation | Pending |
| Individual Contribution Documentation | In Progress |
| Prayogshala Execution Evidence | Pending verification |
| Final Assignment Report | Pending |
| Microsoft Stream Demonstration Video | Pending |
| Final GitHub Release Tag | Pending |

The final assignment submission will include the required
documentation, implementation, evaluation evidence, individual
contribution details and demonstration links.

---

## 34. Repository and Submission Links

### GitHub Repository

[Conversational AI – Delivery Rescheduling Assistant](https://github.com/utsav-lakshkar9/Conversational_AI_Assignment_1_Delivery_Rescheduling)

### Individual Development Branches

- [Natural Language Understanding – Utsav](https://github.com/utsav-lakshkar9/Conversational_AI_Assignment_1_Delivery_Rescheduling/tree/feature/nlu-pipeline)
- Dialogue Management – Akesh: `feature/dialogue-management`
- Mock Backend Services – Aparna: `feature/backend-services`
- User Interface and Evaluation – Sandya: `feature/interface-evaluation`

### Final Assignment Submission

| Resource | Link or Status |
|----------|----------------|
| GitHub Repository | Available |
| Assignment Report | To be added |
| Microsoft Stream Video | To be added |
| Final Release Tag | assignment-1 – Pending |

---

## 35. Project Maintenance

This README is maintained as a living technical reference for
Group 160.

All group members should update their respective sections when:

- New modules are implemented.
- Interface contracts are modified.
- Unit tests are added.
- Evaluation results become available.
- Dependencies are introduced.
- Execution instructions change.
- Integration milestones are completed.

The README should remain consistent with the actual repository
implementation and verified execution results.

---

**Developed by Group 160**

**Utsav Lakshkar | Akesh | Aparna | Sandya**

BITS Pilani – Work Integrated Learning Programmes

Conversational AI – Assignment 1
