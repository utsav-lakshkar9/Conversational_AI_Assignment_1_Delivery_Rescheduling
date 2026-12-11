# Delivery Rescheduling Assistant

Conversational AI, Assignment 1 (Phase I) · BITS Pilani WILP, M.Tech AIML · Group 160

A command-line assistant that helps a customer track a parcel, understand why it is late, and move the delivery to another date and time slot. It keeps track of the conversation, asks for anything that is missing, accepts corrections, and only changes a delivery after the customer confirms.

All shipments and delivery slots are synthetic. No real customer data or delivery systems are used.

## Running it

Requires Python 3.11 or 3.12.

```bash
git clone https://github.com/utsav-lakshkar9/Conversational_AI_Assignment_1_Delivery_Rescheduling.git
cd Conversational_AI_Assignment_1_Delivery_Rescheduling
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-prayogshala.txt

python app.py            # start the assistant
python app.py --debug    # also print the dialogue action behind each reply
python -m pytest tests   # run the tests
```

Type `start over` to begin a new conversation and `quit` to exit.

## Example conversation

```text
You: Why is my parcel TRK1001 delayed?
Assistant: Shipment TRK1001 to Kochi is delayed. It is scheduled for Wednesday 9 Dec 2026,
morning (10:00-12:00). Reason for the delay: Heavy rain disrupted line-haul at the Mumbai hub.
Latest update: Departed Mumbai hub after a 2-day hold. Would you like to reschedule?
Reply 'yes' or tell me a new date.

You: yes
Assistant: Which date would you like? Dates with free slots: Wednesday 9 Dec 2026,
Thursday 10 Dec 2026, Friday 11 Dec 2026, Saturday 12 Dec 2026, Monday 14 Dec 2026,
Tuesday 15 Dec 2026.

You: Friday afternoon
Assistant: Sorry, afternoon (14:00-16:00) on Friday 11 Dec 2026 is fully booked. Available on
that day: morning (10:00-12:00), 3 left; evening (16:00-18:00), 3 left. Pick one of these, or
tell me another date.

You: actually make it Saturday
Assistant: Please confirm: move TRK1001 from Wednesday 9 Dec 2026, morning (10:00-12:00) to
Saturday 12 Dec 2026, afternoon (14:00-16:00). Reply 'confirm' to go ahead or 'cancel' to keep
your current slot.

You: confirm
Assistant: Done. TRK1001 has been rescheduled to Saturday 12 Dec 2026, afternoon (14:00-16:00)
(previously Wednesday 9 Dec 2026, morning (10:00-12:00)). Confirmation ID: RSC10001.
Is there anything else I can help with?
```

The assistant remembered the tracking ID and the afternoon preference across turns, offered alternatives when the slot was full, and only made the change after `confirm`.

**About dates:** the synthetic data is built around 8 December 2026, and the app uses that as "today" by default. So "Friday" always means 11 Dec and "Saturday" 12 Dec, which keeps demos and tests reproducible.

## What it can do

| Use case | Try typing |
|---|---|
| Track a shipment | `Track TRK1002` |
| Explain a delay | `Why is TRK1001 late?` |
| Reschedule over several turns | `I want to reschedule my delivery` → `TRK1002` → `Saturday` → `morning` → `confirm` |
| Give everything in one message | `Reschedule TRK1002 to Saturday morning` |
| Change your mind | `Reschedule TRK1002 to Saturday morning` → `make it Monday instead` |
| Full slot | `Reschedule TRK1001 to Friday afternoon` |
| Cancel | `cancel` at the confirmation step: nothing is changed |

It also handles problems without guessing:

| Input | Response |
|---|---|
| `Track TRK9999` | Shipment not found |
| `Track TRK123` | Not a valid tracking ID (format is TRK + 4 digits) |
| `Reschedule TRK1003 to Saturday` | Already delivered, cannot be moved |
| `Reschedule TRK1001 to yesterday` | Date is in the past |
| `deliver it 3 to 5` | Asks whether that is AM or PM |
| `Reschedule TRK1001 to Sunday` | No slots that day, lists other dates |
| `Track TRK1500` | Simulated service outage: says nothing was changed |
| `what's the weather?` | Explains what it can help with and continues where it left off |

## How it works

Every message goes through four steps:

```mermaid
flowchart LR
    U[User message] --> N[NLU<br/>intent + entities]
    N --> D[Dialogue manager<br/>state + next action]
    D <--> B[Backend<br/>lookup, availability, reschedule]
    D --> R[Response generator<br/>reply text]
    R --> U
```

**1. NLU** (`nlu/`) turns the message into an intent and entities. A Logistic Regression classifier on TF-IDF features predicts one of 10 intents, and keyword rules override it for clear cases. Rule-based extractors find the tracking ID, date and time slot and mark each one as valid, missing, invalid, ambiguous or in the past. On the held-out test set, intent accuracy is 69% and entity extraction is 100%. Full details: [docs/nlu.md](docs/nlu.md).

**2. Dialogue manager** (`dialogue/`) remembers the conversation: tracking ID, date, slot, what the user is trying to do, and whether a change is waiting for confirmation. It decides the next step:
- keep valid values from earlier turns, and never let a missing value overwrite them
- ask about values that are invalid, ambiguous or in the past
- look up the shipment, ask for the date, then the slot, then check capacity
- when the user corrects something, cancel any pending confirmation and check again
- run the reschedule only after an explicit `confirm`

It returns an action such as `request_confirmation` with its data, not text. Details: [docs/dialogue_manager.md](docs/dialogue_manager.md).

**3. Backend** (`backend/delivery_service.py`) is a mock delivery system that reads synthetic data from `data/mock_backend/`. It looks up shipments, lists free dates and slots, checks capacity and performs the reschedule. It checks everything again before writing, because a slot can fill up between the check and the user's confirmation. Changes are kept in memory, so each run starts from the same data.

**4. Response generator** (`response/generator.py`) turns each action into a reply using templates, one per action. Replies only contain values the backend actually returned, so the assistant cannot make up a confirmation ID or a date.

`app.py` connects the four parts and runs the chat loop.

## Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| ML + rules for intents, no LLM | Small fixed set of intents; fast, free, reproducible | Unusual phrasings can be misread |
| Rules for entities | Tracking IDs, dates and slots have fixed formats | New formats need new rules |
| Rule-based dialogue manager | Guarantees no change without confirmation, and is easy to test | Less flexible than a learned policy |
| Template responses | Never states anything the backend did not return | Replies can sound repetitive |
| Synthetic JSON data, changes kept in memory | Same results on every run | Nothing persists after restart |
| Command-line interface | Runs anywhere, including Prayogshala, without a server | No graphical interface |

## Project structure

```text
app.py                  entry point
nlu/                    intent classification and entity extraction
dialogue/               conversation state and dialogue manager
backend/                mock delivery service
response/               reply templates
data/mock_backend/      synthetic shipments and slot capacity
data/                   NLU training and evaluation data
models/nlu/             trained intent classifier
mocks/                  in-memory backend used by dialogue tests
tests/                  all tests
evaluation/             NLU evaluation scripts and results
docs/                   module documentation, interface contract, transcripts
```

## Tests

```bash
python -m pytest tests -q
```

| Area | Tests |
|---|---:|
| NLU | 272 |
| Dialogue manager | 27 |
| Backend | 19 |
| Response generator | 8 |
| End to end (`app.py`) | 12 |
| **Total** | **338** |

The end-to-end tests run the use cases above through the full application, including the failure cases. Run pytest on the `tests/` folder only.

`requirements-prayogshala.txt` pins scikit-learn 1.9.1 because the saved NLU model was trained with it. Other versions show an `InconsistentVersionWarning` and may give different predictions.

## Limitations

- Intent accuracy is 69% on the held-out test set. Messages with no recognisable details may get "Sorry, I didn't understand that".
- The training data is small and synthetic, so real customer phrasing may not be understood as well.
- One shipment per conversation at a time.
- The conversation and any reschedules are lost when the app exits.
- Command line only; there is no web or graphical interface.

Possible Phase II work: more and real training data, a transformer-based intent model, LLM-based rephrasing of replies, persistent storage, and a web interface.

## Team

| Member | Module |
|---|---|
| Utsav Lakshkar | NLU |
| Akesh John Koshy | Dialogue management |
| Aparna Geetha | Backend services |
| Sandya B K | Response generation, integration and evaluation |

AI tools were used to help with code and documentation. Each member reviewed, ran and is responsible for their own module. Details are in the assignment report.

## Links

- Assignment report: submitted on the BITS LMS (Group 160)
- Demonstration video: [Microsoft Stream / SharePoint](https://wilpbitspilaniacin0-my.sharepoint.com/:f:/g/personal/2025ab05181_wilp_bits-pilani_ac_in/IgAhxoW1SF_kRaFThlVXzXgTASDkSGn8HVey30HFj1-7yGE?e=0b7B7C) (institutional login required)
- Submission tag: `assignment-1`
