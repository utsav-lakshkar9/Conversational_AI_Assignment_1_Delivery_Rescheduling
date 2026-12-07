# Group 160 – Delivery Rescheduling Assistant (Phase I)

A Python, command-line conversational assistant using synthetic shipment data and mock delivery-slot services.

## Requirements
- Python 3.9+
- No third-party Python packages required

## Run
```bash
python run.py
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Demo conversation
```text
You: TRK1001
Assistant: Shipment TRK1001 is Delayed ... Would you like to reschedule delivery?
You: 2026-12-08
Assistant: Available slots ... 09:00-12:00, 15:00-18:00 ...
You: evening
Assistant: Please confirm rescheduling ...
You: confirm
Assistant: Rescheduling successful (mock service). Confirmation ID: ...
```

## Synthetic data
- `delivery_assistant/data.py`: three synthetic shipments and slot capacity.
- Slot dates are fixed to 8–10 December 2026 for reproducible testing.
- No real courier, customer, or delivery system is contacted.

## Architecture
User message → input parsing → conversation state → shipment lookup / slot-capacity lookup → validation → confirmation gate → mock reservation write → response.

## Important submission work still requiring the team
1. Run the project on BITS Prayogshala and capture genuine screenshots.
2. Replace all member placeholders in the report with actual names, registration numbers, owned modules, commits and video timestamps.
3. Push the project to the team's GitHub repository, create tag `assignment-1`, and add the repository URL.
4. Record a 12–20 minute Microsoft Stream screen-and-voice demonstration and add a faculty-accessible link.
5. Review, understand, and adapt the implementation as a team before submission.
