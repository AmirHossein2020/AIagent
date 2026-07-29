from core.orchestrator import Orchestrator



def main():

    
    print("=" * 50)
    print("AI Developer")
    print("=" * 50)

    prompt = input("Describe your project:\n\n")

    orchestrator = Orchestrator()

    orchestrator.build_project(prompt)


if __name__ == "__main__":
    main()