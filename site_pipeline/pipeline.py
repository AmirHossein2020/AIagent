"""The URL-driven reconstruction pipeline (Phase B2.2, static only).

    request -> plan -> analysis -> decision -> gate -> brief
            -> staged generation -> install/build -> browser verification
            -> atomic publication

The route table has no fallback. ``full_stack_website`` is refused by the gate
before any generator is imported or called, so a backend cannot be produced by
this phase even accidentally.

Publication is one ``os.rename`` of a fully checked staged project, taken under a
per-target lock and never replacing an existing target (see
:mod:`site_pipeline.safety` for the exact platform guarantee). A blocked,
refused or failed run creates nothing under ``output/`` and leaves any previous
project byte-identical.
"""

import json
import os
import shutil
import uuid
from pathlib import Path

from site_semantics import analyze, decide, summary as semantics_summary, validate_semantics
from website_inspired.brief import build_brief, validate_brief
from website_inspired.generate import (
    GenerationError,
    _safe_project_name,
    check_project,
    generate_project,
    load_plan,
)
from website_plan import validate_plan
from website_plan.generate import build_frontend, detach_node_modules, install_dependencies

from site_pipeline import approval as approval_module
from site_pipeline import artifacts, safety
from site_pipeline.gate import GateResult, authorize
from site_pipeline.result import BLOCKED, FAILED, OK, REFUSED, ReconstructionResult

STAGING_DIRNAME = ".staging"


def _result(status, code, message, *, identity=None, decision=None, audit_dir="", **extra):
    return ReconstructionResult(
        status=status,
        code=code,
        message=message,
        architecture=str((decision or {}).get("architecture") or ""),
        decision_state=str((decision or {}).get("decision_state") or ""),
        route=str((decision or {}).get("generation_route") or ""),
        reconstruction_id=(identity.run_id if identity else ""),
        audit_dir=str(audit_dir),
        **extra,
    )


def _early(audit_dir, status, code, message, **kwargs):
    """A result that ends the run before staging, recorded in the audit dir."""
    result = _result(status, code, message, audit_dir=audit_dir, **kwargs)
    artifacts.write_result(result, audit_dir)
    return result


def _load_plan(request, config, emit):
    """Return ``(plan, error)``; a plan file is the offline and resume path."""
    path = config.plan_path
    if path is None and config.resume:
        candidate = Path(config.output_dir) / "website_plan.json"
        if candidate.exists():
            path = candidate
        else:
            return None, "resume"
    if path is not None:
        source = Path(path)
        if not source.exists():
            return None, f"the plan file {source} does not exist"
        try:
            plan = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            return None, f"the plan file could not be read: {error}"
        if not isinstance(plan, dict) or "plan_version" not in plan:
            return None, f"{source} is not a website plan"
        emit(f"WebsitePlan loaded from {source}")
        return plan, ""
    emit(f"Inspecting {request.url} ...")
    try:
        return (
            load_plan(
                request.url,
                artifacts_dir=config.output_dir,
                max_pages=config.max_pages,
                max_depth=config.max_depth,
                timeout=config.inspection_timeout,
                log=emit,
            ),
            "",
        )
    except (GenerationError, ValueError, OSError) as error:
        return None, str(error)


def reconstruct_website(request, *, config, log=None):
    """Run one reconstruction and return a structured result. Never raises."""
    emit = log if log is not None else (lambda message: None)
    audit_dir = Path(config.output_dir)
    output_root = Path(config.output_root)
    identity = None
    decision = None
    staging = None
    lock = None

    try:
        audit_dir.mkdir(parents=True, exist_ok=True)
        emit(f"Reference: {request.url}")

        # --- 1. plan -------------------------------------------------------
        plan, problem = _load_plan(request, config, emit)
        if plan is None:
            if problem == "resume":
                return _early(
                    audit_dir,
                    FAILED,
                    "failed.resume_without_plan",
                    "resume was requested but no website_plan.json exists in the audit directory",
                )
            return _early(
                audit_dir,
                FAILED,
                "failed.inspection_or_plan",
                f"inspection or planning failed: {problem}",
            )

        report = validate_plan(plan)
        if not report.ok:
            first = report.errors[0]
            return _early(
                audit_dir,
                FAILED,
                "failed.plan_invalid",
                f"the website plan does not validate ({first.code} at {first.path}: {first.message})",
            )
        stored_plan = audit_dir / "website_plan.json"
        if not (config.plan_path and Path(config.plan_path).resolve() == stored_plan.resolve()):
            artifacts.write_plan(plan, report, audit_dir)
        identity = approval_module.identity_of(plan)
        emit(
            f"WebsitePlan validated: {len(plan.get('pages') or [])} page(s), "
            f"plan {identity.plan_id}"
        )

        # --- 2. approvals (an input to analysis, not a check after it) -----
        # The ledger is bound to this plan's canonical hash before analysis, so
        # an approved capability reaches the decision instead of sitting beside
        # it. A ledger that cannot prove which plan it was written for is
        # rejected entry by entry and authorises nothing.
        ledger = None
        if config.approvals_path is not None:
            try:
                approval_file = approval_module.read_approvals(config.approvals_path)
            except approval_module.ApprovalBindingError as error:
                return _early(
                    audit_dir,
                    BLOCKED,
                    "blocked.approval_rejected",
                    str(error),
                    identity=identity,
                )
            ledger, identity = approval_module.bind(approval_file, plan)
            emit(
                f"Approvals: {len(ledger.assumptions)} bound to this plan, "
                f"{len(approval_module.rejected(ledger))} rejected"
            )
            for reason in approval_module.rejected(ledger):
                emit(f"  rejected: {reason}")

        # --- 3. semantics and decision -------------------------------------
        try:
            analysis = analyze(
                plan,
                ledger=ledger,
                ledger_rejected=approval_module.rejected(ledger),
            )
        except Exception as error:  # noqa: BLE001 - analysis must fail closed, not crash
            return _early(
                audit_dir,
                FAILED,
                "failed.analysis",
                f"semantic analysis failed: {error}",
                identity=identity,
            )
        analysis_report = validate_semantics(analysis, plan)
        if not analysis_report.ok:
            issue = analysis_report.errors[0]
            return _early(
                audit_dir,
                FAILED,
                "failed.analysis_invalid",
                f"the semantic analysis does not validate ({issue.code} at {issue.path}: "
                f"{issue.message})",
                identity=identity,
            )

        try:
            decision = decide(analysis, allow_demo=config.allow_demo)
        except Exception as error:  # noqa: BLE001 - a decision bug must not crash the CLI
            return _early(
                audit_dir, FAILED, "failed.decision", f"the architecture decision failed: {error}",
                identity=identity,
            )
        artifacts.write_semantics(analysis, decision, audit_dir)
        emit(f"Semantics: {semantics_summary(analysis)}")
        emit(
            f"Decision: {decision['architecture']} / {decision['decision_state']} "
            f"(rule {decision['rule_id']})"
        )

        # --- 4. interactive approval ---------------------------------------
        # Only a decision that is waiting for input raises the prompt; a decision
        # the ledger already authorised returns ``None`` and simply continues.
        if config.interactive_approval:
            consent = _interactive_consent(decision, ledger, emit)
            if consent is False:
                refusal = GateResult(
                    allowed=False,
                    status=BLOCKED,
                    code="blocked.approval_rejected",
                    message="interactive approval was not given; no file was written",
                    architecture=decision.get("architecture", ""),
                    decision_state=decision.get("decision_state", ""),
                )
                artifacts.write_gate(decision, refusal, audit_dir)
                artifacts.write_approval_requests(decision, ledger, identity, audit_dir)
                result = _result(
                    BLOCKED,
                    "blocked.approval_rejected",
                    refusal.message,
                    identity=identity,
                    decision=decision,
                    audit_dir=audit_dir,
                )
                artifacts.write_result(result, audit_dir)
                return result

        # --- 5. gate --------------------------------------------------------
        gate = authorize(decision, analysis, plan, ledger, acknowledge_demo=config.allow_demo)
        artifacts.write_gate(decision, gate, audit_dir)
        if ledger is not None:
            artifacts.write_approval_requests(decision, ledger, identity, audit_dir)
        if not gate.allowed:
            result = _result(
                gate.status,
                gate.code,
                gate.message,
                identity=identity,
                decision=decision,
                audit_dir=audit_dir,
                details=gate.details,
            )
            artifacts.write_result(result, audit_dir)
            emit(result.message)
            return result
        emit(f"Gate: allowed ({gate.route})")

        # --- 6. brief -------------------------------------------------------
        try:
            brief = build_brief(plan)
        except (ValueError, KeyError) as error:
            return _early(
                audit_dir,
                FAILED,
                "failed.brief",
                f"the generation brief failed: {error}",
                identity=identity,
                decision=decision,
            )
        if request.instructions:
            brief.setdefault("source", {})["instructions"] = request.instructions
        problems = validate_brief(brief, plan)
        if problems:
            return _early(
                audit_dir,
                FAILED,
                "failed.brief",
                "the generation brief does not validate: " + "; ".join(problems[:3]),
                identity=identity,
                decision=decision,
            )
        artifacts.write_brief(brief, audit_dir)

        # --- 7. exclusion, target claim, isolated staging --------------------
        # The lock is taken before anything is checked, cleaned or claimed, and is
        # held until this run has published or given up, so two reconstructions
        # of one project can never interleave their staging or their publication.
        project_name = _safe_project_name(brief)
        target = output_root / project_name
        lock = safety.TargetLock(output_root, project_name)
        if not lock.acquire():
            result = _result(
                REFUSED,
                "refused.output_locked",
                f"another reconstruction is publishing {target}; this run did not start",
                identity=identity,
                decision=decision,
                audit_dir=audit_dir,
                details={"target": str(target), "lock": str(lock.path)},
            )
            artifacts.write_result(result, audit_dir)
            emit(result.message)
            return result
        if os.path.lexists(target):
            result = _result(
                REFUSED,
                "refused.output_exists",
                f"{target} already exists; an existing project is never overwritten",
                identity=identity,
                decision=decision,
                audit_dir=audit_dir,
                details={"target": str(target)},
            )
            artifacts.write_result(result, audit_dir)
            return result

        # --- 8. staged generation (one private tree per execution) -----------
        # The run id is deterministic, so the directory is not: a second run of
        # the same plan must never be able to delete this run's in-progress tree,
        # and this run never deletes a directory it did not create.
        staging_root = output_root / STAGING_DIRNAME / f"{identity.run_id}-{uuid.uuid4().hex[:12]}"
        staging_root.mkdir(parents=True, exist_ok=False)
        staging = staging_root

        try:
            project = generate_project(
                plan=plan, brief=brief, output_root=str(staging_root), check=False
            )
        except Exception as error:  # noqa: BLE001 - generation is a reported failure
            return _failed(
                FAILED, "failed.generation", f"static generation failed: {error}",
                identity, decision, audit_dir, emit,
            )

        found = check_project(project)
        if found:
            return _failed(
                FAILED,
                "failed.generation",
                f"the generated site failed its checks: {found[0]}",
                identity, decision, audit_dir, emit,
            )

        checks = {"generation": {"ok": True, "detail": f"{len(project.files)} file(s)"}}

        if config.build:
            installed = install_dependencies(project, log=emit)
            checks["install"] = {
                "ok": bool(installed.ok),
                "detail": f"returncode {installed.returncode} in {installed.seconds:.1f}s",
            }
            if not installed.ok:
                return _failed(
                    FAILED,
                    "failed.install",
                    f"dependency install failed: {installed.output.strip()[:300]}",
                    identity, decision, audit_dir, emit, checks,
                )
            built = build_frontend(project)
            checks["build"] = {
                "ok": bool(built.ok),
                "detail": f"returncode {built.returncode} in {built.seconds:.1f}s",
            }
            if not built.ok:
                return _failed(
                    FAILED,
                    "failed.build",
                    f"frontend build failed: {built.output.strip()[-500:]}",
                    identity, decision, audit_dir, emit, checks,
                )
            emit(f"Frontend build passed in {built.seconds:.1f}s.")

        if config.verify:
            from website_inspired.verify import verify_project

            try:
                verification = verify_project(
                    project,
                    plan=plan,
                    screenshots_dir=artifacts.ensure_dir(audit_dir, "screenshots"),
                    log=emit,
                )
            except Exception as error:  # noqa: BLE001 - browser startup is environmental
                return _failed(
                    FAILED,
                    "failed.verification",
                    f"browser verification could not run: {error}",
                    identity, decision, audit_dir, emit, checks,
                )
            artifacts.write_json(audit_dir, "verification.json", verification.to_dict())
            artifacts.write_text(audit_dir, "verification.md", verification.to_markdown())
            checks["verification"] = {"ok": bool(verification.ok), "detail": verification.summary()}
            if not verification.ok:
                failures = "; ".join(
                    f"{failure.name}: {failure.detail}" for failure in verification.failures[:3]
                )
                return _failed(
                    FAILED,
                    "failed.verification",
                    f"browser verification failed: {failures}",
                    identity, decision, audit_dir, emit, checks,
                )
            emit(f"Browser verification passed ({verification.summary()}).")

        # --- 9. isolated, no-clobber publication -----------------------------
        # The published project must stand on its own: the shared dependency store
        # the build used is unlinked here, so nothing under output/ points at a
        # staging-time location. The manifest and the built dist stay.
        if config.build:
            detach_node_modules(project.frontend)
        outcome = safety.publish_directory(project.root, target)
        if not outcome.ok:
            if outcome.conflict:
                return _failed(
                    REFUSED,
                    "refused.output_exists",
                    f"publication refused, the target is taken: {outcome.detail}",
                    identity, decision, audit_dir, emit, checks,
                )
            return _failed(
                FAILED, "failed.publication", f"publication failed: {outcome.detail}",
                identity, decision, audit_dir, emit, checks,
            )

        result = ReconstructionResult(
            status=OK,
            code="ok.published",
            route=gate.route,
            architecture=gate.architecture,
            decision_state=gate.decision_state,
            reconstruction_id=identity.run_id,
            audit_dir=str(audit_dir),
            project_path=str(target),
            staging_discarded=True,
            details={
                "plan_id": identity.plan_id,
                "plan_sha256": identity.plan_sha256,
                "project_name": project_name,
                "files": len(project.files),
                "routes": project.routes,
            },
            checks=checks,
        )
        artifacts.write_result(result, audit_dir)
        emit("Project generation completed successfully (static reconstruction).")
        return result

    except Exception as error:  # noqa: BLE001 - one reported failure, never a crash
        try:
            result = _result(
                FAILED,
                "failed.generation",
                f"the reconstruction stopped on an unexpected error: "
                f"{type(error).__name__}: {error}",
                identity=identity,
                decision=decision,
                audit_dir=audit_dir,
            )
            artifacts.write_result(result, audit_dir)
        except Exception:  # noqa: BLE001 - the audit directory itself is unusable
            pass
        return result

    finally:
        if lock is not None:
            lock.release()
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)


def _failed(status, code, message, identity, decision, audit_dir, emit, checks=None):
    emit(message)
    result = _result(
        status,
        code,
        message,
        identity=identity,
        decision=decision,
        audit_dir=audit_dir,
        staging_discarded=True,
        checks=dict(checks or {}),
    )
    artifacts.write_result(result, audit_dir)
    return result


def _interactive_consent(decision, ledger, emit):
    """Print the complete grant and require the exact phrase. Never a demo."""

    def ask():
        try:
            return input("APPROVE ").strip()
        except EOFError:
            return ""

    if decision.get("decision_state") != "needs_user_input":
        return None
    entries = sorted(
        list((ledger.assumptions if ledger else []) or []),
        key=lambda item: item.assumption_id,
    )
    if not entries:
        return False
    for position, entry in enumerate(entries, start=1):
        emit(f"Approval {position} of {len(entries)}")
        emit(f"  id:           {entry.assumption_id}")
        emit(f"  site:         {entry.site}")
        emit(f"  statement:    {entry.statement}")
        emit(f"  capabilities: {', '.join(entry.permitted_capabilities)}")
        emit(f"  resources:    {', '.join(entry.permitted_resources) or 'none'}")
        emit("  access:       write access is not generated in B2.2")
    emit("Type 'APPROVE <id>' for an approval to continue, or press Enter to stop.")
    answer = ask()
    return answer in {f"APPROVE {entry.assumption_id}" for entry in entries}


__all__ = ["reconstruct_website", "STAGING_DIRNAME"]
