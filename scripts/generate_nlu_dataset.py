import json
import random
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT_DIR / "data" / "nlu_examples.json"

RANDOM_SEED = 42
SAMPLES_PER_INTENT = 50

random.seed(RANDOM_SEED)

TRACKING_IDS = [f"TRK{i}" for i in range(1001, 1051)]

DATES = [
    "tomorrow",
    "Friday",
    "Monday",
    "Saturday",
    "next Tuesday",
    "next Wednesday",
    "day after tomorrow",
    "next Thursday",
    "Sunday",
    "next week",
]

TIME_SLOTS = [
    "morning",
    "afternoon",
    "evening",
    "10 AM to 12 PM",
    "2 PM to 4 PM",
    "4 PM to 6 PM",
]

TEMPLATES = {
    "track_shipment": [
        "Where is my shipment {tracking_id}?",
        "Track my parcel {tracking_id}",
        "What is the status of {tracking_id}?",
        "Has {tracking_id} been dispatched?",
        "Can you locate package {tracking_id}?",
        "Give me an update on {tracking_id}",
        "When will {tracking_id} arrive?",
        "Check delivery status for {tracking_id}",
        "I want to track {tracking_id}",
        "Show me the current location of {tracking_id}",
    ],
    "check_delay": [
        "Why is {tracking_id} delayed?",
        "What caused the delay for {tracking_id}?",
        "Why hasn't {tracking_id} arrived yet?",
        "Explain the delay for shipment {tracking_id}",
        "Is there a delivery issue with {tracking_id}?",
        "What happened to my delayed parcel {tracking_id}?",
        "Why is {tracking_id} running late?",
        "Tell me why {tracking_id} is taking so long",
        "What is holding up {tracking_id}?",
        "Can you explain why {tracking_id} is late?",
    ],
    "reschedule_delivery": [
        "Reschedule {tracking_id} to {date}",
        "Deliver {tracking_id} on {date}",
        "Move my delivery to {date}",
        "Change {tracking_id} to {date} {time_slot}",
        "Can you deliver my parcel {date}?",
        "I want {tracking_id} delivered {date} {time_slot}",
        "Book a new delivery slot for {tracking_id}",
        "Postpone my delivery until {date}",
        "Arrange delivery for {date} {time_slot}",
        "Please change the delivery schedule for {tracking_id}",
    ],
    "provide_details": [
        "My tracking ID is {tracking_id}",
        "The shipment number is {tracking_id}",
        "{tracking_id}",
        "I prefer {date}",
        "{time_slot} works for me",
        "My preferred date is {date}",
        "The tracking number you need is {tracking_id}",
        "{date} {time_slot}",
        "Here is my tracking ID {tracking_id}",
        "I am available {date}",
    ],
    "correct_details": [
        "Actually make it {date}",
        "Change that to {date}",
        "I meant {time_slot}",
        "Instead, deliver it {date}",
        "Sorry, the correct ID is {tracking_id}",
        "Not that date, make it {date}",
        "Switch the slot to {time_slot}",
        "I changed my mind, use {date}",
        "Correction: {tracking_id}",
        "Make it {date} {time_slot} instead",
    ],
    "confirm": [
        "Yes",
        "Confirm",
        "Go ahead",
        "Proceed",
        "Yes please",
        "That works",
        "I agree",
        "Confirm the delivery",
        "Book it",
        "Sounds good",
        "That is correct",
        "Yes, confirm the slot",
        "Please proceed",
        "I accept",
        "Finalize it",
        "Approved",
        "Absolutely",
        "Sure",
        "That is fine",
        "Confirm my request",
        "Proceed with the booking",
        "I approve",
        "Please finalize",
        "Yes, do it",
        "Lock in the slot",
    ],
    "cancel": [
        "Cancel",
        "No",
        "Stop",
        "Do not proceed",
        "Cancel my request",
        "Never mind",
        "Forget it",
        "Abort the request",
        "I don't want to reschedule",
        "Reject the proposed slot",
        "Do not confirm",
        "Cancel the changes",
        "Stop the rescheduling",
        "No thanks",
        "Leave it as it is",
        "Withdraw my request",
        "Keep the original delivery",
        "I decline",
        "Do not book it",
        "Cancel this operation",
        "I no longer need this",
        "Don't change anything",
        "Please stop",
        "Discard the request",
        "I reject the new slot",
    ],
    "out_of_scope": [
        "What is the weather today?",
        "Tell me a joke",
        "Book a flight",
        "Recommend a movie",
        "What is the stock market doing?",
        "Order pizza for me",
        "Write a poem",
        "Translate this into French",
        "Who is the prime minister?",
        "Play some music",
        "Book a hotel",
        "Tell me a recipe",
        "Solve this equation",
        "Explain quantum physics",
        "Recommend a restaurant",
        "Help me buy a laptop",
        "Create a workout plan",
        "Tell me today's news",
        "Find a taxi",
        "Write an essay",
        "What is machine learning?",
        "Teach me Spanish",
        "Calculate my taxes",
        "Suggest a holiday destination",
        "Recommend a book",
    ],
    "unknown": [
        "Hmm",
        "Maybe",
        "Something",
        "Not sure",
        "I don't know",
        "Whatever",
        "Umm",
        "What?",
        "Somehow",
        "Perhaps",
        "I am confused",
        "No idea",
        "Let me think",
        "Possibly",
        "Random text",
        "ABC XYZ",
        "12345",
        "Unclear",
        "Something else",
        "I cannot decide",
        "Not certain",
        "Could be",
        "I wonder",
        "Nothing specific",
        "I am unsure",
    ],
    "greeting": [
        "Hello",
        "Hi",
        "Hey",
        "Good morning",
        "Good afternoon",
        "Good evening",
        "Greetings",
        "Hi there",
        "Hello there",
        "Hey there",
        "How are you?",
        "Nice to meet you",
        "Good day",
        "Hi assistant",
        "Hello assistant",
        "Hey assistant",
        "Welcome",
        "Hello everyone",
        "Hi team",
        "Greetings assistant",
        "Hey buddy",
        "Hello friend",
        "Hi friend",
        "Hey friend",
        "Good to see you",
    ],
}


def generate_dataset():
    dataset = []
    seen_texts = set()

    for intent, templates in TEMPLATES.items():
        count = 0
        attempts = 0

        while count < SAMPLES_PER_INTENT:
            attempts += 1

            if attempts > 10000:
                raise RuntimeError(f"Insufficient unique samples for {intent}")

            template = random.choice(templates)

            tracking_id = random.choice(TRACKING_IDS)
            date = random.choice(DATES)
            time_slot = random.choice(TIME_SLOTS)

            text = template.format(
                tracking_id=tracking_id, date=date, time_slot=time_slot
            )

            if "{" not in template:
                variants = [text, f"{text} please", f"{text} thanks"]
                text = random.choice(variants)

            normalized_text = text.strip().casefold()

            if normalized_text in seen_texts:
                continue

            entities = {}

            if "{tracking_id}" in template:
                entities["tracking_id"] = tracking_id

            if "{date}" in template:
                entities["delivery_date"] = date

            if "{time_slot}" in template:
                entities["time_slot"] = time_slot

            dataset.append(
                {
                    "id": f"NLU{len(dataset) + 1:04d}",
                    "text": text,
                    "intent": intent,
                    "entities": entities,
                    "template_group": f"{intent}_{templates.index(template):02d}",
                }
            )

            seen_texts.add(normalized_text)
            count += 1

    random.shuffle(dataset)
    return dataset


def main():
    dataset = generate_dataset()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(dataset, file, indent=2, ensure_ascii=False)

    print("\n========== DATASET GENERATION ==========")
    print(f"Total records: {len(dataset)}")
    print(f"Random seed: {RANDOM_SEED}")

    print("\nIntent distribution:")

    distribution = Counter(record["intent"] for record in dataset)

    for intent, count in sorted(distribution.items()):
        print(f"{intent:25s}: {count}")

    print(f"\nDataset saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
