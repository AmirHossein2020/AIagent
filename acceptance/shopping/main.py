import sys

from core.orchestrator import Orchestrator


def main():
    print("=" * 50)
    print("AI Developer")
    print("=" * 50)

    # A prompt on the command line keeps the interactive workflow intact while
    # making the pipeline scriptable and reproducible.
    prompt = " ".join(sys.argv[1:]).strip() or input("Describe your project:\n\n")

    orchestrator = Orchestrator()
    success = orchestrator.build_project(prompt)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
