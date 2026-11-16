"""Result model: one case per browser action, with the evidence it produced."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

PASS, FAIL, SKIP, ERROR = "PASS", "FAIL", "SKIP", "ERROR"


@dataclass
class CaseResult:
    group: str
    name: str
    status: str
    page: str = ""
    control: str = ""
    action: str = ""
    expected: str = ""
    actual: str = ""
    evidence: str = ""
    screenshot: str = ""
    backend: str = ""
    console_errors: list = field(default_factory=list)
    network_errors: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


@dataclass
class DomainResult:
    label: str
    source: str
    contract_origin: str
    project_name: str = ""
    resources: list = field(default_factory=list)
    field_types: list = field(default_factory=list)
    servers: dict = field(default_factory=dict)
    started: str = ""
    seconds: float = 0.0
    cases: list = field(default_factory=list)
    setup_error: str = ""

    # ------------------------------------------------------------------ add
    def add(self, group, name, status, **kwargs):
        case = CaseResult(group=group, name=name, status=status, **kwargs)
        self.cases.append(case)
        return case

    def extend(self, cases):
        self.cases.extend(cases)

    # --------------------------------------------------------------- counts
    def status_counts(self):
        counts = {PASS: 0, FAIL: 0, SKIP: 0, ERROR: 0}
        for case in self.cases:
            counts[case.status] = counts.get(case.status, 0) + 1
        return counts

    @property
    def verdict(self):
        counts = self.status_counts()
        if not self.cases or self.setup_error:
            return "ERROR"
        if counts[FAIL] or counts[ERROR]:
            return "FAIL"
        if counts[PASS] and counts[SKIP]:
            return "PASS (with skips)"
        if counts[PASS]:
            return "PASS"
        return "SKIP"

    def to_dict(self):
        data = {key: value for key, value in asdict(self).items() if key != "cases"}
        data["cases"] = [case.to_dict() for case in self.cases]
        data["counts"] = self.status_counts()
        data["verdict"] = self.verdict
        return data

    def write(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    def summary_line(self):
        counts = self.status_counts()
        return (
            f"{self.label}: {self.verdict} "
            f"(pass {counts[PASS]}, fail {counts[FAIL]}, skip {counts[SKIP]}, error {counts[ERROR]})"
        )
