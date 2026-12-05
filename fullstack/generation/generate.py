"""The one Full-Stack generation entry point.

``generate(audit_dir, target)`` is the only supported way to build a full-stack
project. It:

1. runs the gate (:func:`fullstack.generation.input.prepare`), which re-verifies
   the contract version, the seal, the approval-set and evidence hashes, the
   approval coverage and every generation-specific consistency rule;
2. emits the backend, the frontend, OpenAPI and the TypeScript client from the
   frozen input;
3. validates the result by *running* Django in staging: ``check``,
   ``makemigrations``, ``makemigrations --check`` and ``migrate`` against a
   throw-away database;
4. publishes with one atomic rename, or discards staging and returns a failure.

The repair loop is bounded to three attempts per category. Each attempt rebuilds
a *fresh* staging directory, because patching generated files would leave the
generator broken while the output looked fixed.
"""

from pathlib import Path

from fullstack import results as result_codes
from fullstack.generation import api, assemble, backend, client, frontend, openapi
from fullstack.generation.input import prepare

MAX_REPAIR_ATTEMPTS = 3


def _project_name(generation_input):
    return generation_input.project.project_name or generation_input.project.django_project


def _build_files(generation_input):
    files = {}
    files.update(backend.backend_files(generation_input))
    files.update(frontend.frontend_files(generation_input))
    files["frontend/src/api/client.ts"] = client.build_client(generation_input)
    document = openapi.build_document(generation_input)
    files["openapi/openapi.json"] = openapi.dumps(document)
    endpoints = api.build_endpoints(generation_input)
    files["README.md"] = assemble.readme(generation_input, endpoints)
    files[".env.example"] = assemble.env_example(generation_input)
    return files, document


def _fail(message, issues=(), **details):
    return result_codes.failed("failed.generation", message, list(issues), **details)


def generate_to_staging(audit_dir, output_root, plan=None, *, timeout=assemble.DEFAULT_TIMEOUT):
    """Prepare, emit and validate; returns ``(result, staged_path_or_None)``."""
    prepared = prepare(audit_dir, plan)
    if not prepared.ok:
        return prepared.result, None

    generation_input = prepared.input
    staging = assemble.staging_directory(output_root, _project_name(generation_input))
    attempt = 0
    last_error = ""
    checks = {}
    while attempt < MAX_REPAIR_ATTEMPTS:
        attempt += 1
        files, document = _build_files(generation_input)
        assemble.write_tree(staging, files)
        structural = assemble.validate_it(generation_input, staging)
        if structural:
            last_error = "; ".join(structural)
            checks = {"structural": {"ok": False, "detail": last_error}}
            assemble.discard(staging)
            staging = assemble.staging_directory(output_root, _project_name(generation_input))
            continue

        contract_issues = openapi.validate_document(document, generation_input)
        if contract_issues:
            last_error = "; ".join(contract_issues)
            checks = {"openapi": {"ok": False, "detail": last_error}}
            assemble.discard(staging)
            staging = assemble.staging_directory(output_root, _project_name(generation_input))
            continue
        checks = {"openapi": {"ok": True, "detail": "document matches the endpoint projection"}}

        django_checks = assemble.validate_backend(staging, timeout=timeout)
        checks.update(django_checks)
        failing = [name for name, value in django_checks.items() if not value.get("ok")]
        if not failing:
            break
        last_error = "; ".join(f"{name}: {django_checks[name].get('detail', '')[-800:]}" for name in failing)
        assemble.discard(staging)
        staging = assemble.staging_directory(output_root, _project_name(generation_input))
    else:
        assemble.discard(staging)
        return (
            _fail(
                "the generated project did not pass its own validation after "
                f"{MAX_REPAIR_ATTEMPTS} attempts: {last_error}",
                attempt=attempt,
                checks=checks,
            ),
            None,
        )

    details = {
        "attempts": attempt,
        "checks": checks,
        "staged": str(staging),
        "files": len(files),
        "openapi_sha256": assemble.sha256_file(assemble.openapi_path(staging)),
        "operations": list(generation_input.operations()),
        "resources": [resource.name for resource in generation_input.resources],
        "contract_id": generation_input.project.contract_id,
        "payload_sha256": generation_input.project.payload_sha256,
    }
    return result_codes.ok("generation validated in staging", **details), staging


def generate(audit_dir, target, plan=None, *, timeout=assemble.DEFAULT_TIMEOUT):
    """Build, validate and atomically publish a full-stack project at ``target``."""
    target = Path(target).resolve()
    output_root = target.parent
    result, staged = generate_to_staging(audit_dir, output_root, plan, timeout=timeout)
    if not result.ok:
        return result

    outcome = assemble.publish(staged, target, output_root)
    if not outcome.ok:
        assemble.discard(staged)
        if outcome.conflict:
            return result_codes.refused(
                result_codes.SCHEMA_INVALID,
                f"the target {target} already exists; generation never overwrites a project",
                [result_codes.issue("$.target", "generation.target_exists", str(target))],
            )
        return _fail(f"publication failed: {outcome.detail}", target=str(target))

    details = dict(result.details)
    details.pop("staged", None)
    details["project_path"] = str(target)
    details["staging_discarded"] = False
    return result_codes.ok(f"generated and published {target.name}", **details)


def dry_run(audit_dir, plan=None):
    """The gate only: what generation would do, with nothing written."""
    prepared = prepare(audit_dir, plan)
    if not prepared.ok:
        return prepared.result
    generation_input = prepared.input
    return result_codes.ok(
        "the contract may be generated",
        **dict(prepared.details),
        endpoints=[endpoint.operation_id for endpoint in api.build_endpoints(generation_input)],
    )


__all__ = [
    "MAX_REPAIR_ATTEMPTS",
    "dry_run",
    "generate",
    "generate_to_staging",
]
