"""The Full-Stack generation engine (B2.3.4).

One authoritative entry point, :func:`fullstack.generation.generate.generate`,
takes a *sealed* contract directory and produces an independent Django + React
project. Every module below consumes :class:`fullstack.generation.input.GenerationInput`,
a frozen projection of the already-validated contract, and never a caller-supplied
contract dictionary: a lower-level emitter cannot be reached around the gate
because it cannot be given the input the gate alone constructs.
"""

from fullstack.generation.generate import dry_run, generate, generate_to_staging
from fullstack.generation.input import GenerationInput, Prepared, prepare

__all__ = [
    "GenerationInput",
    "Prepared",
    "dry_run",
    "generate",
    "generate_to_staging",
    "prepare",
]
