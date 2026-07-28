from agents.general_agent import ask_agent


def main():
    print("=" * 50)
    print("AI Developer")
    print("=" * 50)

    prompt = input("Describe your project:\n\n")

    answer = ask_agent(prompt)

    print("\nAI Response:\n")
    print(answer)


if __name__ == "__main__":
    main()