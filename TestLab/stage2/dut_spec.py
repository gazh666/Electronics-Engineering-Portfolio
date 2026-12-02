"""统一 DUT 规格模型：读取并校验每个被测件的独立规格配置。

设计原则
--------
1. 每个 DUT 一份 YAML，指标必须写明来源文件与证据等级；
2. 规格只描述“设计要满足什么”，不携带实测结果；
3. 任何缺失/非法字段直接抛 ``ValueError``，禁止静默使用默认值；
4. 不支持“统一假设值”覆盖真实工程规格。

证据等级
--------
``datasheet`` / ``project_assumption`` / ``imported_simulation`` /
``engineering_estimate`` / ``hardware_required``。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import yaml

from .common import DUT_SPEC_DIR

#: 支持的 DUT 家族
FAMILIES = ("buck", "bms", "charger")

#: 必填顶层字段
REQUIRED_KEYS = (
    "id",
    "name",
    "project",
    "family",
    "source",
    "input",
    "output",
    "thermal",
)

EVIDENCE_LEVELS = {
    "datasheet",
    "project_assumption",
    "imported_simulation",
    "engineering_estimate",
    "engineering_judgement",
}


def _number(value: Any, label: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} 必须是数字，收到 {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} 必须是有限数值")
    if minimum is not None and number < minimum:
        raise ValueError(f"{label} 不能小于 {minimum:g}，收到 {number:g}")
    return number


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} 必须是映射")
    return value


@dataclass(frozen=True)
class DUTSpec:
    """一个被测件的完整规格（不可变）。"""

    dut_id: str
    name: str
    project: str
    family: str
    source: Mapping[str, Any]
    input: Mapping[str, Any]
    output: Mapping[str, Any]
    thermal: Mapping[str, Any]
    ripple: Mapping[str, Any] = field(default_factory=dict)
    efficiency: Mapping[str, Any] = field(default_factory=dict)
    dynamic: Mapping[str, Any] = field(default_factory=dict)
    protection: Mapping[str, Any] = field(default_factory=dict)
    switching_frequency_hz: float | None = None
    model_parameters: Mapping[str, Any] = field(default_factory=dict)
    test_limits: Mapping[str, Any] = field(default_factory=dict)
    notes: tuple[str, ...] = ()

    # --- 常用只读属性 ---
    @property
    def vin_nominal(self) -> float:
        return float(self.input["nominal_v"])

    @property
    def vin_min(self) -> float:
        return float(self.input["min_v"])

    @property
    def vin_max(self) -> float:
        return float(self.input["max_v"])

    @property
    def vout_nominal(self) -> float:
        return float(self.output["nominal_v"])

    @property
    def vout_min(self) -> float:
        return float(self.output["min_v"])

    @property
    def vout_max(self) -> float:
        return float(self.output["max_v"])

    @property
    def iout_rated(self) -> float:
        return float(self.output["rated_current_a"])

    @property
    def iout_max(self) -> float:
        return float(self.output["max_current_a"])

    @property
    def evidence_level(self) -> str:
        return str(self.source.get("evidence_level", ""))

    @property
    def hardware_verified(self) -> bool:
        return bool(self.source.get("hardware_verified", False))

    def parameter(self, section: str, key: str, default: Any = None) -> Any:
        block = self.model_parameters.get(section)
        if isinstance(block, Mapping):
            return block.get(key, default)
        return default

    def flat(self, key: str, default: Any = None) -> Any:
        """读取 ``model_parameters`` 平铺字段。"""
        return self.model_parameters.get(key, default)

    def block(self, name: str) -> Mapping[str, Any]:
        """读取 ``model_parameters`` 下的嵌套段。"""
        value = self.model_parameters.get(name, {})
        return value if isinstance(value, Mapping) else {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.dut_id,
            "name": self.name,
            "project": self.project,
            "family": self.family,
            "source": dict(self.source),
            "input": dict(self.input),
            "output": dict(self.output),
            "thermal": dict(self.thermal),
            "ripple": dict(self.ripple),
            "efficiency": dict(self.efficiency),
            "dynamic": dict(self.dynamic),
            "protection": dict(self.protection),
            "switching_frequency_hz": self.switching_frequency_hz,
            "model_parameters": dict(self.model_parameters),
            "test_limits": dict(self.test_limits),
            "notes": list(self.notes),
        }


def load_spec(path: str | Path) -> DUTSpec:
    """读取并严格校验一份 DUT 规格。"""
    spec_path = Path(path)
    if not spec_path.is_file():
        raise FileNotFoundError(f"DUT 规格文件不存在: {spec_path}")

    with spec_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    if not isinstance(raw, Mapping):
        raise ValueError(f"{spec_path.name} 顶层必须是映射")

    missing = [key for key in REQUIRED_KEYS if key not in raw]
    if missing:
        raise ValueError(f"{spec_path.name} 缺少字段: {', '.join(missing)}")

    family = str(raw["family"]).strip()
    if family not in FAMILIES:
        raise ValueError(f"{spec_path.name} family 非法: {family}")

    source = _mapping(raw["source"], "source")
    evidence = str(source.get("evidence_level", "")).strip()
    if evidence not in EVIDENCE_LEVELS:
        raise ValueError(
            f"{spec_path.name} source.evidence_level 非法: {evidence!r}"
        )
    if "spec_files" not in source or not isinstance(source["spec_files"], list):
        raise ValueError(f"{spec_path.name} source.spec_files 必须是列表")

    input_block = _mapping(raw["input"], "input")
    output_block = _mapping(raw["output"], "output")
    thermal = _mapping(raw["thermal"], "thermal")

    vin_min = _number(input_block.get("min_v"), "input.min_v", minimum=0.0)
    vin_nom = _number(input_block.get("nominal_v"), "input.nominal_v")
    vin_max = _number(input_block.get("max_v"), "input.max_v")
    if not vin_min < vin_max or not vin_min <= vin_nom <= vin_max:
        raise ValueError(f"{spec_path.name} 输入电压范围非法")

    vout_min = _number(output_block.get("min_v"), "output.min_v")
    vout_nom = _number(output_block.get("nominal_v"), "output.nominal_v")
    vout_max = _number(output_block.get("max_v"), "output.max_v")
    if not vout_min < vout_max or not vout_min <= vout_nom <= vout_max:
        raise ValueError(f"{spec_path.name} 输出电压范围非法")

    rated = _number(output_block.get("rated_current_a"), "output.rated_current_a", minimum=0.0)
    max_current = _number(output_block.get("max_current_a"), "output.max_current_a", minimum=0.0)
    if rated <= 0 or max_current < rated:
        raise ValueError(f"{spec_path.name} 电流规格非法")

    tmin = _number(thermal.get("operating_min_c"), "thermal.operating_min_c")
    tmax = _number(thermal.get("operating_max_c"), "thermal.operating_max_c")
    if tmin >= tmax:
        raise ValueError(f"{spec_path.name} 工作温度范围非法")

    ripple = _mapping(raw.get("ripple", {}), "ripple")
    if ripple and "max_vpp" in ripple:
        _number(ripple["max_vpp"], "ripple.max_vpp", minimum=0.0)

    efficiency = _mapping(raw.get("efficiency", {}), "efficiency")
    if efficiency and "min_percent" in efficiency:
        _number(efficiency["min_percent"], "efficiency.min_percent", minimum=0.0)

    frequency = raw.get("switching_frequency_hz")
    if frequency is not None:
        frequency = _number(frequency, "switching_frequency_hz", minimum=0.0)

    notes = raw.get("notes", [])
    if notes is None:
        notes = []
    if not isinstance(notes, list):
        raise ValueError(f"{spec_path.name} notes 必须是列表")

    return DUTSpec(
        dut_id=str(raw["id"]).strip(),
        name=str(raw["name"]).strip(),
        project=str(raw["project"]).strip(),
        family=family,
        source=dict(source),
        input=dict(input_block),
        output=dict(output_block),
        thermal=dict(thermal),
        ripple=dict(ripple),
        efficiency=dict(efficiency),
        dynamic=dict(_mapping(raw.get("dynamic", {}), "dynamic")),
        protection=dict(_mapping(raw.get("protection", {}), "protection")),
        switching_frequency_hz=frequency,
        model_parameters=dict(_mapping(raw.get("model_parameters", {}), "model_parameters")),
        test_limits=dict(_mapping(raw.get("test_limits", {}), "test_limits")),
        notes=tuple(str(item) for item in notes),
    )


def load_all_specs(directory: str | Path = DUT_SPEC_DIR) -> dict[str, DUTSpec]:
    """加载目录下全部 ``*.yaml``，按 DUT ID 建索引并检查重复。"""
    root = Path(directory)
    if not root.is_dir():
        raise FileNotFoundError(f"DUT 规格目录不存在: {root}")

    specs: dict[str, DUTSpec] = {}
    for path in sorted(root.glob("*.yaml")):
        spec = load_spec(path)
        if spec.dut_id in specs:
            raise ValueError(f"重复的 DUT ID: {spec.dut_id}")
        specs[spec.dut_id] = spec
    if not specs:
        raise ValueError(f"{root} 下没有 DUT 规格文件")
    return specs
