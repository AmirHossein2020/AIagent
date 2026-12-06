# Contributing

## Getting started

1. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv venv
   venv/Scripts/activate        # Windows (Git Bash)
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and add your own keys. `.env` is ignored and
   must never be committed.
3. Run the fast test suites before opening a pull request:

   ```bash
   python -m unittest test_domain test_reliability test_scaffold test_smoke
   ```

## Making changes

- Keep the pipeline stages independent. A later stage must not re-implement an
  earlier one; pass artifacts forward instead.
- Add or update tests for behavioural changes. Do not weaken assertions to make
  a suite pass.
- Preserve the bounded-budget guarantees of the inspector (page, depth, time).
- Generated output is reproducible. Do not commit generated applications,
  databases, caches or inspection artifacts; the relevant paths are ignored.

## Commit style

- One logical change per commit, with a short imperative subject.
- Reference the phase or issue the change belongs to when applicable.
- Do not commit secrets, local environment files or `venv/`.

## Reporting problems

Include the command you ran, the input URL or prompt, the Python and Node
versions, and the relevant log output (redact any credentials).
