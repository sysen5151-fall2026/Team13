"""Checks that docs/traceability.md and contracts/api-v1.yaml stay consistent with the code."""

from __future__ import annotations

import importlib
import re
from pathlib import Path

import tests.test_functional_requirements as functional
from job_seeker_interface.server import ROUTES

ROOT = Path(__file__).resolve().parent.parent


def _trace_rows():
    rows = []
    for line in (ROOT / "docs/traceability.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) == 6 and re.fullmatch(r"A\d(\.\d)?", cells[0]):
            rows.append(dict(zip(["fid", "function", "asset", "module", "req", "test"], cells)))
    return rows


def test_traceability_tests_exist():
    for row in _trace_rows():
        if row["test"] != "—":
            assert hasattr(functional, row["test"]), row["test"]


def test_traceability_modules_carry_function_id():
    for row in _trace_rows():
        path = ROOT / row["module"]
        assert path.exists(), row["module"]
        module = importlib.import_module(row["module"].removesuffix(".py").removesuffix("/__init__").replace("/", "."))
        assert row["fid"] in (module.__doc__ or ""), f"{row['fid']} missing from docstring of {row['module']}"


def test_contract_operations_match_routes():
    contract = (ROOT / "contracts/api-v1.yaml").read_text(encoding="utf-8")
    in_contract = set(re.findall(r"operationId:\s*(\w+)", contract))
    in_code = {op for _method, _pattern, op, _handler in ROUTES}
    assert in_contract == in_code


def test_contract_a3_operations_carry_internal_flows():
    from job_seeker_interface.server import dispatch
    code, validated = dispatch("POST", "/api/v1/matching-requests/validate", {"job_seeker_id": "JS-003"})
    assert code == 200                                                   # flow 1.1
    code, assembled = dispatch("POST", "/api/v1/matching-requests/assemble",
                               {"validated_recommendation_request": validated})
    assert code == 200 and assembled["request_id"] == validated["request_id"]   # flow 4.1
    code, structured = dispatch("POST", "/api/v1/matching-requests/construct",
                                {"assembled_matching_information": assembled})
    assert code == 200 and structured["schema"] == "ai-request/v1"        # flow 5
    code, control = dispatch("POST", f"/api/v1/matching-requests/{validated['request_id']}/recovery",
                             {"request_id": validated["request_id"], "action": "rebuild_with_job_limit", "max_jobs": 3})
    assert code == 200 and control["recovery_execution_control"]["max_jobs"] == 3
    code, _ = dispatch("POST", "/api/v1/matching-requests/validate", {})
    assert code == 422
