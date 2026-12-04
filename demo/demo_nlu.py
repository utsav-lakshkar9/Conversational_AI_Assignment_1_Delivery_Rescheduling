import json

from nlu.nlu_pipeline import parse_message


def main():

    print("=" * 60)
    print("DELIVERY RESCHEDULING ASSISTANT")
    print("Group 160 - Person 1: NLU Demonstration")
    print("=" * 60)

    print("\nEnter a natural language request.")
    print("Type /exit to terminate.\n")

    while True:

        try:
            text = input("User: ")

        except (EOFError, KeyboardInterrupt):
            print("\nDemonstration completed.")
            break

        if text.strip().lower() == "/exit":
            print("Demonstration completed.")
            break

        result = parse_message(text)

        print("\nNLU Output:")

        print(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
            )
        )

        print("-" * 60)


if __name__ == "__main__":
    main()
