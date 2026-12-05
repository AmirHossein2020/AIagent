"""Command-line parsing for the reconstruction entry point.

Flags may appear anywhere; every other token, in original order, is the prompt.
This is what keeps a domain in a flag-bearing request from being handed to the
generic planner as prose (``https://x.com --demo`` used to become a planner
prompt because the trailing flag broke the URL shape).
"""

from dataclasses import dataclass
from pathlib import Path

USAGE = (
    "usage: main.py [--approvals PATH] [--plan PATH] [--demo] [--resume] "
    "[--interactive-approval] [--no-verify] [--help] <request>"
)


@dataclass(frozen=True)
class Options:
    approvals: Path | None = None
    plan: Path | None = None
    demo: bool = False
    resume: bool = False
    interactive_approval: bool = False
    verify: bool = True


@dataclass(frozen=True)
class Command:
    prompt: str
    options: Options
    usage_error: str = ""
    help: bool = False


def _take_value(tokens, index, flag):
    """The value for a flag, or ``(None, index, error)``."""
    token = tokens[index]
    if token.startswith(flag + "="):
        value = token.split("=", 1)[1]
        return value, index, ""
    index += 1
    if index >= len(tokens):
        return "", index, f"{flag} requires a path"
    return tokens[index], index, ""


def parse_argv(argv):
    """Return a :class:`Command`; never raise on bad input."""
    tokens = list(argv or [])
    words = []
    approvals = None
    plan = None
    demo = resume = interactive = False
    verify = True
    wants_help = False
    usage_error = ""
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--approvals" or token.startswith("--approvals="):
            value, index, error = _take_value(tokens, index, "--approvals")
            if error:
                usage_error = error
                break
            if not value:
                usage_error = "--approvals requires a path"
                break
            approvals = Path(value)
        elif token == "--plan" or token.startswith("--plan="):
            value, index, error = _take_value(tokens, index, "--plan")
            if error:
                usage_error = error
                break
            if not value:
                usage_error = "--plan requires a path"
                break
            plan = Path(value)
        elif token == "--demo":
            demo = True
        elif token == "--resume":
            resume = True
        elif token == "--interactive-approval":
            interactive = True
        elif token == "--no-verify":
            verify = False
        elif token in ("--help", "-h"):
            wants_help = True
        elif token.startswith("-"):
            # Record the first bad flag but keep collecting the prompt, so a
            # usage error never also becomes a generation request.
            usage_error = usage_error or f"unknown option {token!r}"
        else:
            words.append(token)
        index += 1

    return Command(
        prompt=" ".join(words).strip(),
        options=Options(
            approvals=approvals,
            plan=plan,
            demo=demo,
            resume=resume,
            interactive_approval=interactive,
            verify=verify,
        ),
        usage_error=usage_error,
        help=wants_help,
    )
