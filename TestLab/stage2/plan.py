"""PCBA 测试大纲与需求登记表加载器。

在控制任何仪器之前完成全部配置校验：编号唯一、DUT 存在、需求可达、
指标限值合法、硬件项必须有明确阻塞原因。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import yaml

from .common import CONFIG_DIR
from .dut_spec import DUTSpec

PLAN_PATH = CONFIG_DIR / "pcba_test_plan.yaml"
REQUIREMENTS_PATH = CONFIG_DIR / "requirements.yaml"
IMPORTED_PATH = CONFIG_DIR / "imported_measurements.yaml"

LAYERS = ("model", "imported", "hardware", "blocked")
MEASUREMENT_KINDS = ("model", "imported", "hardware", "blocked")


@dataclass(frozen=True)
class MetricSpec:
    name: str
    unit: str
    minimum: float
    maximum: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "unit": self.unit,
            "limits": {"min": self.minimum, "max": self.maximum},
        }


@dataclass(frozen=True)
class MeasurementSpec:
    kind: str
    adapter: str | None = None
    key: str | None = None


@dataclass(frozen=True)
class ParameterSet:
    name: str
    params: Mapping[str, Any] = field(default_factory=dict)
    expect: Mapping[str, float] = field(default_factory=dict)
    limits: Mapping[str, Mapping[str, float]] = field(default_factory=dict)


@dataclass(frozen=True)
class TestPlanItem:
    item_id: str
    dut: str
    category: str
    title: str
    requirement_ids: tuple[str, ...]
    purpose: str
    equipment: tuple[str, ...]
    wiring: str
    conditions: Mapping[str, Any]
    steps: tuple[str, ...]
    acceptance: str
    judgement_basis: str
    verification_layer: str
    measurement: MeasurementSpec
    params: Mapping[str, Any]
    parameter_sets: tuple[ParameterSet, ...]
    metrics: tuple[MetricSpec, ...]
    hardware_required: bool = False
    blocked_reason: str | None = None
    issue_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.item_id,
            "dut": self.dut,
            "category": self.category,
            "title": self.title,
            "requirement_ids": list(self.requirement_ids),
            "purpose": self.purpose,
            "equipment": list(self.equipment),
            "wiring": self.wiring,
            "conditions": dict(self.conditions),
            "steps": list(self.steps),
            "acceptance": self.acceptance,
            "judgement_basis": self.judgement_basis,
            "verification_layer": self.verification_layer,
            "measurement": {
                "kind": self.measurement.kind,
                "adapter": self.measurement.adapter,
                "key": self.measurement.key,
            },
            "hardware_required": self.hardware_required,
            "blocked_reason": self.blocked_reason,
            "issue_id": self.issue_id,
            "metrics": [metric.to_dict() for metric in self.metrics],
        }


@dataclass(frozen=True)
class Requirement:
    req_id: str
    dut: str
    title: str
    specification: str
    source: str
    verification: str
    test_cases: tuple[str, ...]
    dfmea_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.req_id,
            "dut": self.dut,
            "title": self.title,
            "specification": self.specification,
            "source": self.source,
            "verification": self.verification,
            "test_cases": list(self.test_cases),
            "dfmea_ids": list(self.dfmea_ids),
        }


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} 必须是数字，收到 {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} 必须是有限数值")
    return number


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} 必须是映射")
    return value


def load_requirements(path: str | Path = REQUIREMENTS_PATH) -> dict[str, Requirement]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or "requirements" not in raw:
        raise ValueError("需求文件缺少 requirements 段")

    requirements: dict[str, Requirement] = {}
    for index, entry in enumerate(raw["requirements"]):
        item = _mapping(entry, f"requirements[{index}]")
        req_id = _text(item.get("id"), f"requirements[{index}].id")
        if req_id in requirements:
            raise ValueError(f"重复的需求编号: {req_id}")

        cases = item.get("test_cases")
        if not isinstance(cases, list) or not cases:
            raise ValueError(f"{req_id}.test_cases 必须是非空列表")
        dfmea = item.get("dfmea_ids", [])
        if not isinstance(dfmea, list):
            raise ValueError(f"{req_id}.dfmea_ids 必须是列表")

        verification = _text(item.get("verification"), f"{req_id}.verification")
        if verification not in {"test", "hardware", "manual"}:
            raise ValueError(f"{req_id}.verification 非法: {verification}")

        requirements[req_id] = Requirement(
            req_id=req_id,
            dut=_text(item.get("dut"), f"{req_id}.dut"),
            title=_text(item.get("title"), f"{req_id}.title"),
            specification=_text(item.get("specification"), f"{req_id}.specification"),
            source=_text(item.get("source"), f"{req_id}.source"),
            verification=verification,
            test_cases=tuple(_text(case, f"{req_id}.test_cases[]") for case in cases),
            dfmea_ids=tuple(_text(dfmea, f"{req_id}.dfmea_ids[]") for dfmea in dfmea),
        )
    return requirements


def load_imported_measurements(
    path: str | Path = IMPORTED_PATH,
) -> dict[str, Mapping[str, Any]]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or "measurements" not in raw:
        raise ValueError("导入测量文件缺少 measurements 段")
    measurements = _mapping(raw["measurements"], "measurements")
    result: dict[str, Mapping[str, Any]] = {}
    for key, entry in measurements.items():
        payload = _mapping(entry, f"measurements.{key}")
        values = _mapping(payload.get("values"), f"measurements.{key}.values")
        result[str(key)] = {
            "description": payload.get("description", ""),
            "source_type": _text(
                payload.get("source_type"), f"measurements.{key}.source_type"
            ),
            "source_file": _text(
                payload.get("source_file"), f"measurements.{key}.source_file"
            ),
            "values": dict(values),
        }
    return result


def _parse_metrics(raw: Any, item_id: str) -> tuple[MetricSpec, ...]:
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"{item_id}.metrics 必须是非空列表")
    metrics: list[MetricSpec] = []
    for index, entry in enumerate(raw):
        item = _mapping(entry, f"{item_id}.metrics[{index}]")
        name = _text(item.get("name"), f"{item_id}.metrics[{index}].name")
        limits = _mapping(item.get("limits"), f"{item_id}.metrics[{index}].limits")
        allowed = set(limits) - {"min", "max"}
        if allowed:
            raise ValueError(f"{item_id}.metrics[{index}] 含未知字段: {allowed}")
        if "min" not in limits or "max" not in limits:
            raise ValueError(f"{item_id}.metrics[{index}] 必须同时提供 min/max")
        minimum = _number(limits["min"], f"{item_id}.{name}.min")
        maximum = _number(limits["max"], f"{item_id}.{name}.max")
        if minimum > maximum:
            raise ValueError(f"{item_id}.{name}: min 不能大于 max")
        metrics.append(
            MetricSpec(
                name=name,
                unit=str(item.get("unit", "")),
                minimum=minimum,
                maximum=maximum,
            )
        )
    return tuple(metrics)


def _parse_parameter_sets(raw: Any, item_id: str) -> tuple[ParameterSet, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"{item_id}.parameter_sets 必须是非空列表")
    sets: list[ParameterSet] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw):
        item = _mapping(entry, f"{item_id}.parameter_sets[{index}]")
        name = _text(item.get("name"), f"{item_id}.parameter_sets[{index}].name")
        if name in seen:
            raise ValueError(f"{item_id} 重复的参数集名称: {name}")
        seen.add(name)
        params = _mapping(item.get("params", {}), f"{item_id}.{name}.params")
        expect = _mapping(item.get("expect", {}), f"{item_id}.{name}.expect")
        limits_raw = _mapping(item.get("limits", {}), f"{item_id}.{name}.limits")
        limits: dict[str, dict[str, float]] = {}
        for metric, bounds in limits_raw.items():
            bound = _mapping(bounds, f"{item_id}.{name}.limits.{metric}")
            if "min" not in bound or "max" not in bound:
                raise ValueError(f"{item_id}.{name}.limits.{metric} 需要 min/max")
            limits[str(metric)] = {
                "min": _number(bound["min"], f"{item_id}.{name}.{metric}.min"),
                "max": _number(bound["max"], f"{item_id}.{name}.{metric}.max"),
            }
        sets.append(
            ParameterSet(
                name=name,
                params=dict(params),
                expect={str(k): float(v) for k, v in expect.items()},
                limits=limits,
            )
        )
    return tuple(sets)


def load_test_plan(
    path: str | Path = PLAN_PATH,
    *,
    specs: Mapping[str, DUTSpec] | None = None,
    requirements: Mapping[str, Requirement] | None = None,
    imported: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[TestPlanItem]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or "items" not in raw:
        raise ValueError("测试大纲缺少 items 段")

    specs = specs or {}
    requirements = requirements or load_requirements()
    imported = imported if imported is not None else load_imported_measurements()

    items: list[TestPlanItem] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw["items"]):
        payload = _mapping(entry, f"items[{index}]")
        item_id = _text(payload.get("id"), f"items[{index}].id")
        if item_id in seen:
            raise ValueError(f"重复的测试编号: {item_id}")
        seen.add(item_id)

        dut = _text(payload.get("dut"), f"{item_id}.dut")
        if specs and dut not in specs:
            raise ValueError(f"{item_id} 引用不存在的 DUT: {dut}")

        layer = _text(payload.get("verification_layer"), f"{item_id}.verification_layer")
        if layer not in LAYERS:
            raise ValueError(f"{item_id}.verification_layer 非法: {layer}")

        requirement_ids = payload.get("requirement_ids")
        if not isinstance(requirement_ids, list) or not requirement_ids:
            raise ValueError(f"{item_id}.requirement_ids 必须是非空列表")
        for req_id in requirement_ids:
            if req_id not in requirements:
                raise ValueError(f"{item_id} 引用不存在的需求: {req_id}")

        measurement = _mapping(payload.get("measurement", {}), f"{item_id}.measurement")
        kind = _text(measurement.get("kind", layer), f"{item_id}.measurement.kind")
        if kind not in MEASUREMENT_KINDS:
            raise ValueError(f"{item_id}.measurement.kind 非法: {kind}")
        if layer == "model" and kind != "model":
            raise ValueError(f"{item_id}: model 层必须使用 model 测量")
        if layer == "imported" and kind != "imported":
            raise ValueError(f"{item_id}: imported 层必须使用 imported 测量")
        if layer in {"hardware", "blocked"} and kind not in {"hardware", "blocked"}:
            raise ValueError(f"{item_id}: 硬件/阻塞层不能使用模型或导入测量")

        adapter = measurement.get("adapter")
        key = measurement.get("key")
        if kind == "model" and not adapter:
            raise ValueError(f"{item_id} 缺少 measurement.adapter")
        if kind == "imported":
            if not key:
                raise ValueError(f"{item_id} 缺少 measurement.key")
            if key not in imported:
                raise ValueError(f"{item_id} 引用不存在的导入测量: {key}")

        blocked_reason = payload.get("blocked_reason")
        if layer in {"hardware", "blocked"} and not blocked_reason:
            raise ValueError(f"{item_id} 必须给出 blocked_reason")

        equipment = payload.get("equipment")
        steps = payload.get("steps")
        if not isinstance(equipment, list) or not equipment:
            raise ValueError(f"{item_id}.equipment 必须是非空列表")
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"{item_id}.steps 必须是非空列表")

        items.append(
            TestPlanItem(
                item_id=item_id,
                dut=dut,
                category=_text(payload.get("category"), f"{item_id}.category"),
                title=_text(payload.get("title"), f"{item_id}.title"),
                requirement_ids=tuple(str(r) for r in requirement_ids),
                purpose=_text(payload.get("purpose"), f"{item_id}.purpose"),
                equipment=tuple(str(e) for e in equipment),
                wiring=_text(payload.get("wiring"), f"{item_id}.wiring"),
                conditions=dict(_mapping(payload.get("conditions", {}), f"{item_id}.conditions")),
                steps=tuple(str(s) for s in steps),
                acceptance=_text(payload.get("acceptance"), f"{item_id}.acceptance"),
                judgement_basis=_text(
                    payload.get("judgement_basis"), f"{item_id}.judgement_basis"
                ),
                verification_layer=layer,
                measurement=MeasurementSpec(kind=kind, adapter=adapter, key=key),
                params=dict(_mapping(payload.get("params", {}), f"{item_id}.params")),
                parameter_sets=_parse_parameter_sets(
                    payload.get("parameter_sets"), item_id
                ),
                metrics=_parse_metrics(payload.get("metrics"), item_id),
                hardware_required=bool(payload.get("hardware_required", False)),
                blocked_reason=blocked_reason,
                issue_id=payload.get("issue_id"),
            )
        )

    # 双向追溯检查：需求登记的用例必须存在，且覆盖登记的用例
    by_id = {item.item_id: item for item in items}
    for requirement in requirements.values():
        for case_id in requirement.test_cases:
            if case_id not in by_id:
                raise ValueError(f"需求 {requirement.req_id} 引用不存在的用例: {case_id}")
    for item in items:
        for req_id in item.requirement_ids:
            requirement = requirements[req_id]
            if item.item_id not in requirement.test_cases:
                raise ValueError(
                    f"{item.item_id} 关联需求 {req_id}，但该需求未登记此用例"
                )
    return items
