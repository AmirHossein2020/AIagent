import sys
from pathlib import Path

from core.orchestrator import Orchestrator
from core.website_request import parse_website_request
from site_pipeline import ReconstructionConfig, reconstruct_website
from site_pipeline.cli import USAGE, parse_argv

HEADER = "=" * 50


def main():
    print(HEADER)
    print("AI Developer")
    print(HEADER)

    command = parse_argv(sys.argv[1:])
    if command.help:
        print(USAGE)
        return 0
    if command.usage_error:
        print(command.usage_error)
        print(USAGE)
        return 1

    # Options are stripped before routing, so a flag can never turn a URL
    # request into prose and hand a domain to the generic planner.
    prompt = command.prompt or input("Describe your project:\n\n")
    request = parse_website_request(prompt)
    if request is None:
        # Unchanged legacy path: the generic planner sees exactly the prompt.
        return 0 if Orchestrator().build_project(prompt) else 1

    slug = request.domain.replace(":", "_") or "reference"
    config = ReconstructionConfig.from_options(
        command.options, output_dir=Path("f23_audit") / slug
    )
    result = reconstruct_website(request, config=config, log=print)
    for line in result.console_lines():
        print(line)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
