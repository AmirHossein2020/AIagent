"""Run the browser scenarios against generated applications.

    python -m f19_browser.run --all
    python -m f19_browser.run --domains library
    python -m f19_browser.run --domains llm:project --headed

Each domain is staged on the work disk, served with its real Django API and
Vite frontend, driven in Chromium, then removed. One domain at a time, so the
dependency store never has to hold several ``node_modules`` trees.
"""

import argparse
import shutil
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from f19_browser import scenarios
from f19_browser.browser import UISession, browser_context
from f19_browser.contracts import discover_projects, load_contract
from f19_browser.results import DomainResult
from f19_browser.servers import ProjectServers, ServersUnavailable
from f19_browser.staging import (
    default_work_root,
    ensure_frontend_dependencies,
    purge_dependency_store,
    release_staged,
    stage_project,
)

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARTIFACTS = HERE / "artifacts"
LOGS = HERE / "logs"

DESKTOP_GROUPS = (
    scenarios.navigation,
    scenarios.empty_state,
    scenarios.field_controls,
    scenarios.typed_values,
    scenarios.crud,
    scenarios.relationships,
    scenarios.datetime_local,
    scenarios.reliability,
    scenarios.responsive,
)


class Log:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.handle = path.open("a", encoding="utf-8")

    def __call__(self, message):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {message}"
        print(line)
        self.handle.write(line + "\n")
        self.handle.flush()

    def close(self):
        self.handle.close()


def _slug(label):
    return label.replace(":", "-").replace(" ", "-")


def run_group(session, function, label):
    started = time.monotonic()
    try:
        function(session)
    except Exception as failure:  # noqa: BLE001 - a broken group is a recorded case
        session.error(
            getattr(function, "__name__", "group"),
            f"{getattr(function, '__name__', 'group')} raised",
            f"{type(failure).__name__}: {failure}\n{traceback.format_exc(limit=4)}",
        )
        session.screenshot(f"error-{getattr(function, '__name__', 'group')}")
    print(f"  {label}: {time.monotonic() - started:.1f}s")


def run_domain(label, project, options, log):
    print(f"\n=== {label}: {project}")
    contract, origin = load_contract(project)
    result = DomainResult(
        label=label,
        source=str(project),
        contract_origin=origin,
        project_name=contract.project_name,
        resources=[resource.name for resource in contract.resources],
        field_types=sorted(
            {
                field.relation or field.type
                for resource in contract.resources
                for field in resource.fields
            }
        ),
        started=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    artifacts = Path(options.artifacts_dir) if options.artifacts_dir else ARTIFACTS
    started = time.monotonic()
    staged = None
    try:
        staged = stage_project(project, options.work_root, _slug(label))
        log(f"staged {staged}")
        ok, detail = ensure_frontend_dependencies(staged, options.work_root, log=log)
        log(detail)
        if not ok:
            result.setup_error = detail
            result.add("0. setup", "frontend dependencies", "ERROR", actual=detail)
            return result

        with ProjectServers(staged, contract, log=log) as servers:
            result.servers = servers.to_dict()
            log(f"api {servers.api_url} / web {servers.web_url}")
            with browser_context(
                headless=not options.headed,
                artifacts_dir=artifacts / _slug(label),
            ) as context:
                page = context.new_page()
                session = UISession(
                    page, contract, result, label, artifacts / _slug(label), servers.web_url
                )
                # Warm-up navigation: the first load's requests are aborted by
                # the scenario's own navigation, so they are not evidence.
                session.goto("/")
                session.clear_events()
                for function in DESKTOP_GROUPS:
                    if options.groups and function.__name__ not in options.groups:
                        continue
                    run_group(session, function, function.__name__)

            # The timezone scenario needs a browser in a non-UTC zone; the
            # servers stay up so it is the same application and database.
            if not options.groups or "datetime_timezone" in options.groups:
                with browser_context(
                    headless=not options.headed,
                    timezone_id=scenarios.TIMEZONE,
                    artifacts_dir=artifacts / _slug(label),
                ) as context:
                    page = context.new_page()
                    session = UISession(
                        page, contract, result, label, artifacts / _slug(label), servers.web_url
                    )
                    session.goto("/")
                    run_group(session, scenarios.datetime_timezone, "datetime_timezone")
    except ServersUnavailable as failure:
        result.setup_error = failure.reason
        result.add("0. setup", "services start", "ERROR", actual=failure.reason)
        log(f"setup failed: {failure.reason}")
    except Exception as failure:  # noqa: BLE001
        result.setup_error = f"{type(failure).__name__}: {failure}"
        result.add("0. setup", "run", "ERROR", actual=result.setup_error)
        log(traceback.format_exc())
    finally:
        result.seconds = round(time.monotonic() - started, 1)
        if staged and not options.keep:
            release_staged(staged)
        elif staged:
            log(f"kept {staged}")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="F19 browser verification")
    parser.add_argument("--domains", nargs="*", default=[], help="domain labels to run")
    parser.add_argument("--all", action="store_true", help="every discovered domain, deterministic and real-LLM")
    parser.add_argument("--include-llm", action="store_true", help="also run every real-LLM scenario")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    parser.add_argument("--groups", nargs="*", default=[], help="scenario function names to run")
    parser.add_argument("--work-root", default=None, help="where staged projects and dependencies live")
    parser.add_argument("--results-dir", default=None, help="write result JSON somewhere other than f19_browser/results")
    parser.add_argument("--artifacts-dir", default=None, help="write screenshots somewhere other than f19_browser/artifacts")
    parser.add_argument("--keep", action="store_true", help="keep the staged project after the run")
    parser.add_argument("--purge-deps", action="store_true", help="delete the dependency store after the run")
    options = parser.parse_args(argv)

    projects = discover_projects()
    if options.all:
        labels = list(projects)
    else:
        labels = list(options.domains)
    if options.include_llm:
        labels += [name for name in projects if name.startswith("llm:")]
    labels = [label for label in dict.fromkeys(labels) if label in projects]
    if not labels:
        parser.error(f"no known domain in {options.domains}; known: {sorted(projects)}")

    options.work_root = Path(options.work_root) if options.work_root else default_work_root()
    print(f"work root: {options.work_root} (free {shutil.disk_usage(options.work_root).free // 1024 ** 2} MiB)")
    LOGS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log = Log(LOGS / f"run-{stamp}.log")

    results = []
    for label in labels:
        result = run_domain(label, projects[label], options, log)
        results_dir = Path(options.results_dir) if options.results_dir else RESULTS
        path = result.write(results_dir / f"{_slug(label)}.json")
        log(f"{result.summary_line()} -> {path}")
        results.append(result)

    if options.purge_deps:
        purge_dependency_store(options.work_root)
        log("dependency store purged")
    log.close()

    print("\n=== summary")
    for result in results:
        print("  " + result.summary_line())
    failed = [result for result in results if result.verdict.startswith("FAIL") or result.verdict == "ERROR"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
