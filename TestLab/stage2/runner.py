"""PCBA 测试执行引擎：把测试大纲变成可追溯的执行记录。

状态定义
--------
- ``PASS``：所有指标均在限值内；
- ``FAIL``：至少一个指标超限；
- ``ERROR``：配置/模型/数据异常，无法判定；
- ``BLOCKED``：需要真实硬件或设计缺失，禁止伪造 PASS；
- ``SKIP``：显式跳过（当前仅用于筛选外的占位）。

数据来源逐条记录；导入值必须带来源文件。
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import yaml

from engine.result_judge import judge_range

from .common import (
    CONFIG_DIR,
    STAGE2_CONFIG_DIR,
    config_fingerprint,
    environment_snapshot,
    now_iso,
    relative,
    stage2_results_dir,
    timestamp_slug,
    write_json,
    write_jsonl,
)
from .dut_spec import DUTSpec, load_all_specs
from .models import UnifiedDUTModel
from .plan import (
    IMPORTED_PATH,
    PLAN_PATH,
    REQUIREMENTS_PATH,
    Requirement,
    TestPlanItem,
    load_imported_measurements,
    load_requirements,
    load_test_plan,
)

STAGE2_MODEL_VERSION = "unified-dut-model-1.0"
KNOWN_ISSUES_PATH = CONFIG_DIR / "known_issues.yaml"


class Stage2Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    ERROR = "ERROR"
    BLOCKED = "BLOCKED"
    SKIP = "SKIP"

    def __str__(self) -> str:
        return self.value


@dataclass
class Execution:
    """一次测试执行（一个用例 × 一个参数集 × 一次重复）。"""

    execution_id: str
    run_id: str
    item_id: str
    dut: str
    title: str
    category: str
    parameter_set: str | None
    status: Stage2Status
    verification_layer: str
    requirement_ids: list[str] = field(default_factory=list)
    expected: dict[str, Any] = field(default_factory=dict)
    actual: dict[str, Any] = field(default_factory=dict)
    checks: list[dict[str, Any]] = field(default_factory=list)
    source: str | None = None
    source_file: str | None = None
    issue_id: str | None = None
    blocked_reason: str | None = None
    error_message: str | None = None
    started_at: str = ""
    duration_ms: float = 0.0
    repeat_index: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "run_id": self.run_id,
            "item_id": self.item_id,
            "dut": self.dut,
            "title": self.title,
            "category": self.category,
            "parameter_set": self.parameter_set,
            "status": self.status.value,
            "verification_layer": self.verification_layer,
            "requirement_ids": list(self.requirement_ids),
            "expected": self.expected,
            "actual": self.actual,
            "checks": self.checks,
            "source": self.source,
            "source_file": self.source_file,
            "issue_id": self.issue_id,
            "blocked_reason": self.blocked_reason,
            "error_message": self.error_message,
            "started_at": self.started_at,
            "duration_ms": self.duration_ms,
            "repeat_index": self.repeat_index,
        }


@dataclass
class RunArtifacts:
    run_id: str
    output_dir: Path
    executions: list[Execution]
    summary: dict[str, Any]


def load_known_issues(path: str | Path = KNOWN_ISSUES_PATH) -> dict[str, dict[str, Any]]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or "issues" not in raw:
        raise ValueError("问题单文件缺少 issues 段")
    issues: dict[str, dict[str, Any]] = {}
    for entry in raw["issues"]:
        if not isinstance(entry, Mapping) or "id" not in entry:
            raise ValueError("问题单条目缺少 id")
        issue_id = str(entry["id"])
        if issue_id in issues:
            raise ValueError(f"重复的问题单编号: {issue_id}")
        issues[issue_id] = dict(entry)
    return issues


class PCBAValidator:
    """按大纲执行模型/导入/硬件阻塞三类测试。"""

    def __init__(
        self,
        specs: Mapping[str, DUTSpec] | None = None,
        items: Sequence[TestPlanItem] | None = None,
        requirements: Mapping[str, Requirement] | None = None,
        imported: Mapping[str, Mapping[str, Any]] | None = None,
        issues: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> None:
        self.specs = dict(specs or load_all_specs())
        self.requirements = dict(requirements or load_requirements())
        self.imported = dict(
            imported if imported is not None else load_imported_measurements()
        )
        self.issues = dict(issues if issues is not None else load_known_issues())
        self.items = list(
            items
            if items is not None
            else load_test_plan(
                specs=self.specs,
                requirements=self.requirements,
                imported=self.imported,
            )
        )
        self.models = {
            dut_id: UnifiedDUTModel(spec) for dut_id, spec in self.specs.items()
        }

    # ------------------------------------------------------------------
    def run(
        self,
        *,
        run_id: str | None = None,
        dut_filter: Iterable[str] | None = None,
        item_filter: Iterable[str] | None = None,
        repeats: int = 1,
        write: bool = True,
    ) -> RunArtifacts:
        if repeats < 1:
            raise ValueError("repeats 必须 ≥1")
        run_id = run_id or f"stage2_{timestamp_slug()}"
        duts = set(dut_filter) if dut_filter else None
        item_ids = set(item_filter) if item_filter else None

        selected = [
            item
            for item in self.items
            if (duts is None or item.dut in duts)
            and (item_ids is None or item.item_id in item_ids)
        ]
        if not selected:
            raise ValueError("筛选后没有可执行用例")

        executions: list[Execution] = []
        for item in selected:
            for repeat_index in range(repeats):
                executions.extend(self._run_item(item, run_id, repeat_index, repeats))

        summary = self._summarize(run_id, selected, executions)
        output_dir = stage2_results_dir() / run_id
        if write:
            write_jsonl(
                output_dir / "executions.jsonl",
                [execution.to_dict() for execution in executions],
            )
            write_json(output_dir / "summary.json", summary)
            write_json(
                output_dir / "config_snapshot.json",
                {
                    "plan": item.to_dict() for item in self.items
                },
            )
        return RunArtifacts(
            run_id=run_id,
            output_dir=output_dir,
            executions=executions,
            summary=summary,
        )

    # ------------------------------------------------------------------
    def _run_item(
        self, item: TestPlanItem, run_id: str, repeat_index: int, repeats: int
    ) -> list[Execution]:
        if item.verification_layer in {"hardware", "blocked"}:
            return [
                self._blocked_execution(item, run_id, repeat_index, repeats)
            ]

        sets = item.parameter_sets or (None,)
        results: list[Execution] = []
        for parameter_set in sets:
            suffix = f"-{parameter_set.name}" if parameter_set else ""
            if repeats > 1:
                suffix += f"-r{repeat_index + 1}"
            execution_id = f"{run_id}-{item.item_id}{suffix}"
            started = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            counter = time.perf_counter()
            execution = Execution(
                execution_id=execution_id,
                run_id=run_id,
                item_id=item.item_id,
                dut=item.dut,
                title=item.title,
                category=item.category,
                parameter_set=parameter_set.name if parameter_set else None,
                status=Stage2Status.ERROR,
                verification_layer=item.verification_layer,
                requirement_ids=list(item.requirement_ids),
                issue_id=item.issue_id,
                started_at=started,
                repeat_index=repeat_index,
            )
            try:
                params = dict(item.params)
                if parameter_set is not None:
                    params.update(parameter_set.params)

                values, source, source_file = self._acquire(item, params)
                execution.actual = dict(values)
                execution.source = source
                execution.source_file = source_file

                checks: list[dict[str, Any]] = []
                statuses: list[Stage2Status] = []
                for metric in item.metrics:
                    limits = self._resolve_limits(metric, parameter_set)
                    execution.expected[metric.name] = dict(limits)
                    if metric.name not in values:
                        checks.append(
                            {
                                "name": metric.name,
                                "status": Stage2Status.ERROR.value,
                                "message": "模型/导入结果缺少该指标",
                                "actual": None,
                                "expected": limits,
                            }
                        )
                        statuses.append(Stage2Status.ERROR)
                        continue
                    raw_value = values[metric.name]
                    if raw_value is None:
                        checks.append(
                            {
                                "name": metric.name,
                                "status": Stage2Status.ERROR.value,
                                "message": "指标值为 null，无法判定",
                                "actual": None,
                                "expected": limits,
                            }
                        )
                        statuses.append(Stage2Status.ERROR)
                        continue
                    check = judge_range(
                        metric.name,
                        raw_value,
                        limits["min"],
                        limits["max"],
                        abs_tol=1e-6,
                    )
                    mapped = Stage2Status(check.status.value)
                    statuses.append(mapped)
                    checks.append(
                        {
                            "name": metric.name,
                            "unit": metric.unit,
                            "actual": check.actual,
                            "expected": limits,
                            "status": mapped.value,
                            "message": check.message,
                        }
                    )

                execution.checks = checks
                execution.status = self._aggregate(statuses)
                if execution.status is Stage2Status.FAIL:
                    execution.error_message = "；".join(
                        f"{check['name']}={check['actual']}"
                        for check in checks
                        if check["status"] == Stage2Status.FAIL.value
                    )
                elif execution.status is Stage2Status.ERROR:
                    execution.error_message = "；".join(
                        check["message"]
                        for check in checks
                        if check["status"] == Stage2Status.ERROR.value
                    )
            except Exception as exc:
                execution.status = Stage2Status.ERROR
                execution.error_message = f"{type(exc).__name__}: {exc}"
            finally:
                execution.duration_ms = round(
                    (time.perf_counter() - counter) * 1000.0, 3
                )
            results.append(execution)
        return results

    def _blocked_execution(
        self, item: TestPlanItem, run_id: str, repeat_index: int, repeats: int
    ) -> Execution:
        suffix = f"-r{repeat_index + 1}" if repeats > 1 else ""
        return Execution(
            execution_id=f"{run_id}-{item.item_id}{suffix}",
            run_id=run_id,
            item_id=item.item_id,
            dut=item.dut,
            title=item.title,
            category=item.category,
            parameter_set=None,
            status=Stage2Status.BLOCKED,
            verification_layer=item.verification_layer,
            requirement_ids=list(item.requirement_ids),
            expected={
                metric.name: {"min": metric.minimum, "max": metric.maximum}
                for metric in item.metrics
            },
            actual={},
            checks=[],
            source=None,
            issue_id=item.issue_id,
            blocked_reason=item.blocked_reason
            or ("需要真实硬件" if item.verification_layer == "hardware" else "设计缺失"),
            started_at=now_iso(),
            duration_ms=0.0,
            repeat_index=repeat_index,
        )

    def _acquire(
        self, item: TestPlanItem, params: Mapping[str, Any]
    ) -> tuple[dict[str, Any], str, str | None]:
        kind = item.measurement.kind
        if kind == "model":
            model = self.models[item.dut]
            output = model.measure(str(item.measurement.adapter), params)
            return dict(output.values), output.source, None
        if kind == "imported":
            payload = self.imported[str(item.measurement.key)]
            return (
                dict(payload["values"]),
                str(payload["source_type"]),
                str(payload["source_file"]),
            )
        raise ValueError(f"{item.item_id} 的测量类型 {kind} 不能执行")

    @staticmethod
    def _resolve_limits(metric: Any, parameter_set: Any) -> dict[str, float]:
        if parameter_set is not None:
            if metric.name in parameter_set.limits:
                return dict(parameter_set.limits[metric.name])
            if metric.name in parameter_set.expect:
                value = float(parameter_set.expect[metric.name])
                return {"min": value, "max": value}
        return {"min": metric.minimum, "max": metric.maximum}

    @staticmethod
    def _aggregate(statuses: Sequence[Stage2Status]) -> Stage2Status:
        if not statuses:
            return Stage2Status.ERROR
        if Stage2Status.ERROR in statuses:
            return Stage2Status.ERROR
        if Stage2Status.FAIL in statuses:
            return Stage2Status.FAIL
        if Stage2Status.PASS in statuses:
            return Stage2Status.PASS
        return Stage2Status.SKIP

    # ------------------------------------------------------------------
    def _summarize(
        self,
        run_id: str,
        selected: Sequence[TestPlanItem],
        executions: Sequence[Execution],
    ) -> dict[str, Any]:
        counts = {status.value: 0 for status in Stage2Status}
        for execution in executions:
            counts[execution.status.value] += 1

        # 通过率分母只包含真正执行并可判定的记录（PASS+FAIL）
        judged = counts["PASS"] + counts["FAIL"]
        executed = judged + counts["ERROR"]
        pass_rate = counts["PASS"] / judged * 100.0 if judged else None
        completion = executed / len(executions) * 100.0 if executions else None

        per_dut: dict[str, Any] = {}
        for item in selected:
            dut = item.dut
            entry = per_dut.setdefault(
                dut,
                {
                    "planned_items": 0,
                    "executions": 0,
                    "PASS": 0,
                    "FAIL": 0,
                    "ERROR": 0,
                    "BLOCKED": 0,
                    "SKIP": 0,
                },
            )
            entry["planned_items"] += 1
        for execution in executions:
            entry = per_dut[execution.dut]
            entry["executions"] += 1
            entry[execution.status.value] += 1

        covered_requirements = {
            req_id
            for execution in executions
            if execution.status in {Stage2Status.PASS, Stage2Status.FAIL}
            for req_id in execution.requirement_ids
        }
        hardware_requirements = {
            req.req_id
            for req in self.requirements.values()
            if req.verification == "hardware"
        }
        requirement_total = len(self.requirements)
        executable_requirements = {
            req.req_id
            for req in self.requirements.values()
            if req.verification != "hardware"
        }
        coverage = (
            len(covered_requirements) / requirement_total * 100.0
            if requirement_total
            else None
        )
        executable_coverage = (
            len(covered_requirements & executable_requirements)
            / len(executable_requirements)
            * 100.0
            if executable_requirements
            else None
        )

        failed = [
            {
                "execution_id": execution.execution_id,
                "item_id": execution.item_id,
                "dut": execution.dut,
                "title": execution.title,
                "actual": execution.actual,
                "expected": execution.expected,
                "issue_id": execution.issue_id,
                "source": execution.source,
            }
            for execution in executions
            if execution.status is Stage2Status.FAIL
        ]
        blocked = [
            {
                "execution_id": execution.execution_id,
                "item_id": execution.item_id,
                "dut": execution.dut,
                "reason": execution.blocked_reason,
            }
            for execution in executions
            if execution.status is Stage2Status.BLOCKED
        ]

        config_files = [
            PLAN_PATH,
            REQUIREMENTS_PATH,
            IMPORTED_PATH,
            KNOWN_ISSUES_PATH,
            *(STAGE2_CONFIG_DIR / "duts").glob("*.yaml"),
        ]
        return {
            "run_id": run_id,
            "started_at": executions[0].started_at if executions else now_iso(),
            "finished_at": now_iso(),
            "stage2_version": "2.0.0",
            "model_version": STAGE2_MODEL_VERSION,
            "environment": environment_snapshot(),
            "config_fingerprint": config_fingerprint(config_files),
            "counts": counts,
            "execution_total": len(executions),
            "judged_total": judged,
            "pass_rate_percent": pass_rate,
            "completion_rate_percent": completion,
            "pass_rate_definition": "PASS/(PASS+FAIL)，ERROR/BLOCKED/SKIP 不计入分母",
            "completion_rate_definition": "(PASS+FAIL+ERROR)/执行总数",
            "requirement_coverage_percent": coverage,
            "requirement_coverage_definition": "至少有一条 PASS/FAIL 执行记录的需求数/需求总数（含仅硬件需求）",
            "executable_requirement_coverage_percent": executable_coverage,
            "executable_requirement_coverage_definition": "已覆盖需求数/非纯硬件需求数",
            "requirements_total": requirement_total,
            "requirements_executable_total": len(executable_requirements),
            "requirements_covered": len(covered_requirements),
            "requirements_hardware_only": sorted(hardware_requirements),
            "per_dut": per_dut,
            "failures": failed,
            "blocked": blocked,
            "known_issues": sorted(self.issues),
            "dut_specs": {
                dut_id: {
                    "name": spec.name,
                    "project": spec.project,
                    "evidence_level": spec.evidence_level,
                    "hardware_verified": spec.hardware_verified,
                }
                for dut_id, spec in self.specs.items()
            },
            "files": {
                "executions": relative(stage2_results_dir() / run_id / "executions.jsonl"),
                "summary": relative(stage2_results_dir() / run_id / "summary.json"),
            },
        }


def summarize_executions(executions: Sequence[Execution]) -> dict[str, int]:
    counts = {status.value: 0 for status in Stage2Status}
    for execution in executions:
        counts[execution.status.value] += 1
    return counts


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(float(value))
