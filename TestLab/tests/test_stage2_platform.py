"""第二阶段平台回归：规格、需求、执行引擎、适配器、不确定度与报告。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from drivers.adapter import AdapterError, InstrumentAdapter
from drivers.backend import SimulationBackend, create_backend
from drivers.safety import (
    HardwareNotAuthorizedError,
    HardwareSafetyError,
    SafetyLimits,
    require_hardware_authorization,
)
from stage2.dut_spec import load_all_specs
from stage2.plan import load_requirements, load_test_plan
from stage2.runner import PCBAValidator, Stage2Status
from stage2.uncertainty import (
    current_budget,
    repeatability_study,
    run_uncertainty_study,
    voltage_budget,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def specs():
    return load_all_specs()


@pytest.fixture(scope="module")
def requirements():
    return load_requirements()


@pytest.fixture(scope="module")
def plan(specs, requirements):
    return load_test_plan(specs=specs, requirements=requirements)


def test_three_dut_specs_are_complete(specs) -> None:
    assert set(specs) == {"powerlab_buck", "batterylab_bms", "batterylab_charger"}
    for spec in specs.values():
        assert spec.vin_min < spec.vin_max
        assert spec.vout_min < spec.vout_max
        assert spec.iout_rated > 0
        assert spec.hardware_verified is False
        assert spec.evidence_level


def test_requirements_have_source_and_cases(requirements) -> None:
    assert len(requirements) == 40
    for req in requirements.values():
        assert req.source
        assert req.test_cases
        assert req.verification in {"test", "hardware", "manual"}


def test_plan_ids_unique_and_blocked_have_reason(plan) -> None:
    ids = [item.item_id for item in plan]
    assert len(ids) == len(set(ids)) == 55
    for item in plan:
        if item.verification_layer in {"hardware", "blocked"}:
            assert item.blocked_reason
        if item.verification_layer == "model":
            assert item.measurement.kind == "model"


def test_runner_preserves_failures_and_blocked(plan, requirements, specs) -> None:
    artifacts = PCBAValidator(specs=specs, items=plan, requirements=requirements).run(
        run_id="pytest_stage2", write=False
    )
    counts = artifacts.summary["counts"]
    assert counts["FAIL"] == 4
    assert counts["BLOCKED"] == 12
    failed = {e.item_id for e in artifacts.executions if e.status is Stage2Status.FAIL}
    assert failed == {"PL-DYN-003", "PL-DYN-004", "PL-DYN-008", "PL-DYN-009"}
    assert all(e.issue_id for e in artifacts.executions if e.status is Stage2Status.FAIL)
    blocked = [e for e in artifacts.executions if e.status is Stage2Status.BLOCKED]
    assert all(e.blocked_reason for e in blocked)
    assert all(e.actual == {} for e in blocked)


def test_pass_rate_definition_excludes_blocked(plan, requirements, specs) -> None:
    summary = PCBAValidator(specs=specs, items=plan, requirements=requirements).run(
        run_id="pytest_stage2_rate", write=False
    ).summary
    counts = summary["counts"]
    expected = counts["PASS"] / (counts["PASS"] + counts["FAIL"]) * 100.0
    assert summary["pass_rate_percent"] == pytest.approx(expected)


def test_uncertainty_budget_and_repeatability() -> None:
    budget = voltage_budget(5.0)
    assert budget.combined_std > 0
    assert budget.expanded(2.0) > budget.combined_std
    first = repeatability_study(seed=7, samples=20)
    second = repeatability_study(seed=7, samples=20)
    third = repeatability_study(seed=8, samples=20)
    assert first["mean_v"] == second["mean_v"]
    assert first["mean_v"] != third["mean_v"]
    assert current_budget(2.0).expanded() > 0


def test_uncertainty_study_writes_files(tmp_path) -> None:
    payload = run_uncertainty_study(tmp_path, samples=10)
    assert (tmp_path / "uncertainty.json").is_file()
    assert (tmp_path / "uncertainty.csv").is_file()
    assert len(payload["budgets"]) == 3


def test_safety_gate_defaults_closed() -> None:
    with pytest.raises(HardwareNotAuthorizedError):
        require_hardware_authorization({}, SafetyLimits(20, 5))
    limits = require_hardware_authorization(
        {"TESTLAB_ENABLE_REAL_HARDWARE": "1", "TESTLAB_HARDWARE_AUTHORIZED": "1"},
        SafetyLimits(20, 5),
    )
    with pytest.raises(HardwareSafetyError):
        limits.check_voltage(21)


def test_simulation_backend_and_adapter() -> None:
    backend = SimulationBackend()
    adapter = InstrumentAdapter(backend, "psu", limits=SafetyLimits(20.0, 3.0))
    adapter.connect()
    try:
        adapter.write("VOLT 12")
        assert float(adapter.query("VOLT?")) == pytest.approx(12.0)
        assert "0" in adapter.read_error_queue()
        with pytest.raises(HardwareSafetyError):
            adapter.write("VOLT 25")
    finally:
        adapter.close()
        backend.close()


def test_create_backend_requires_limits_for_real() -> None:
    assert isinstance(create_backend(), SimulationBackend)
    with pytest.raises(ValueError):
        create_backend(real=True)


def test_traceability_workbook(tmp_path, plan, requirements) -> None:
    from stage2 import report

    executions = PCBAValidator(specs=load_all_specs(), items=plan, requirements=requirements).run(
        run_id="pytest_trace", write=False
    ).executions
    path = tmp_path / "trace.xlsx"
    report._write_traceability(path, requirements, [e.to_dict() for e in executions], plan)
    from openpyxl import load_workbook

    workbook = load_workbook(path)
    assert workbook.sheetnames == ["需求追溯", "用例执行"]
    rows = list(workbook["需求追溯"].iter_rows(values_only=True))
    assert rows[0][0] == "Requirement ID"
    assert len(rows) == len(requirements) + 1
