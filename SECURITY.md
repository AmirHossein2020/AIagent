# Security Policy

## Supported versions

This project is developed on the `main` branch. Security fixes are applied
there; there are no maintained release branches.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report it privately to
the repository owner (see the GitHub profile for contact details) and include:

- what the issue is and where it lives,
- steps to reproduce,
- the potential impact,
- any suggested remediation.

You will get an acknowledgement and an indication of whether a fix is planned.

## Secrets and credentials

- API keys belong in a local `.env` file. `.env` is ignored by Git and must
  never be committed, pasted into an issue, or included in generated output.
- `.env.example` contains placeholders only.
- If a key is ever exposed, rotate it at the provider immediately. Deleting a
  file from the current branch does not remove it from existing Git history.
- Some earlier commits in this repository's history contain an `.env` file.
  Anyone reusing this history must treat those credentials as compromised and
  rotate them; removing that history requires a coordinated rewrite and
  force-push that only the repository owner may approve.

## Network behaviour

The inspector only crawls public HTTP(S) URLs, honours `robots.txt`, enforces
page/depth/time budgets, and refuses private or loopback addresses unless the
test-only `--allow-local-fixture` flag is used. Keep that default when running
against real sites.
