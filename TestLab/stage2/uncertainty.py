"""测量不确定度与重复性分析（虚拟仪器噪声，非真实校准）。

区分三类误差：
1. 仪器规格引起的 B 类不确定度（分辨率、增益、偏置、量程）；
2. 虚拟仪器噪声注入引起的重复性（A 类，固定随机种子，可复现）；
3. 数据处理/量化误差（ADC 位数与舍入）。

所有结果均来自本脚本实际运行，不引用未接入的真实仪器数据。
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np

from .common import STAGE2_CONFIG_DIR, write_json

#: 虚拟仪器规格（通用 6.5 位 DMM / 0.05% 电源 / 0.1% 负载）
INSTRUMENT_SPECS: dict[str, dict[str, float | str]] = {
    "dmm_voltage_10v": {
        "name": "6.5 位 DMM，10 V 量程",
        "range": 10.0,
        "resolution_v": 1e-6,
        "gain_ppm": 35.0,
        "offset_v": 5e-6,
        "noise_rms_v": 2e-5,
        "note": "虚拟仪器规格；噪声为注入值，不是实测",
    },
    "dmm_current_5a": {
        "name": "6.5 位 DMM，5 A 量程",
        "range": 5.0,
        "resolution_a": 1e-5,
        "gain_ppm": 80.0,
        "offset_a": 2e-4,
        "noise_rms_a": 3e-4,
        "note": "虚拟仪器规格；噪声为注入值，不是实测",
    },
    "psu_setpoint": {
        "name": "可编程电源设定",
        "gain_ppm": 500.0,
        "offset_v": 5e-3,
        "note": "按 0.05% + 5 mV 假设",
    },
    "load_setpoint": {
        "name": "电子负载设定",
        "gain_ppm": 1000.0,
        "offset_a": 2e-3,
        "note": "按 0.1% + 2 mA 假设",
    },
    "temp_probe": {
        "name": "温度采集（K 型 + 采集卡）",
        "offset_c": 1.0,
        "gain_ppm": 0.0,
        "note": "未接入真实温度设备，仅用于预算模板",
    },
}


def _rectangular(half_width: float) -> float:
    return abs(half_width) / math.sqrt(3.0)


def _normal(k: float) -> float:
    return abs(k)


@dataclass
class Budget:
    metric: str
    value: float
    unit: str
    contributions: list[dict[str, Any]] = field(default_factory=list)

    def add(self, name: str, kind: str, std: float, distribution: str, note: str = "") -> None:
        self.contributions.append(
            {
                "source": name,
                "type": kind,
                "std": float(std),
                "distribution": distribution,
                "note": note,
            }
        )

    @property
    def combined_std(self) -> float:
        return math.sqrt(sum(item["std"] ** 2 for item in self.contributions))

    def expanded(self, k: float = 2.0) -> float:
        return k * self.combined_std

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "value": self.value,
            "unit": self.unit,
            "contributions": self.contributions,
            "combined_std": self.combined_std,
            "expanded_u_k2": self.expanded(2.0),
            "expanded_u_k2_percent": (
                self.expanded(2.0) / abs(self.value) * 100.0 if self.value else None
            ),
        }


def voltage_budget(value_v: float, range_v: float = 10.0) -> Budget:
    spec = INSTRUMENT_SPECS["dmm_voltage_10v"]
    budget = Budget("vout", value_v, "V")
    budget.add("DMM 增益", "B", abs(value_v) * float(spec["gain_ppm"]) * 1e-6 / math.sqrt(3), "rectangular")
    budget.add("DMM 偏置", "B", _rectangular(float(spec["offset_v"])), "rectangular")
    budget.add("DMM 分辨率", "B", _rectangular(float(spec["resolution_v"])), "rectangular")
    budget.add("DMM 噪声", "A", float(spec["noise_rms_v"]), "normal", "虚拟噪声，非实测")
    budget.add("电源设定", "B", _rectangular(float(INSTRUMENT_SPECS["psu_setpoint"]["offset_v"])), "rectangular")
    budget.add("ADC 量化", "B", _rectangular(5.0 / (2**16)), "rectangular")
    if range_v <= 0:
        raise ValueError("range_v 必须为正")
    return budget


def current_budget(value_a: float, range_a: float = 5.0) -> Budget:
    spec = INSTRUMENT_SPECS["dmm_current_5a"]
    budget = Budget("iout", value_a, "A")
    budget.add("DMM 增益", "B", abs(value_a) * float(spec["gain_ppm"]) * 1e-6 / math.sqrt(3), "rectangular")
    budget.add("DMM 偏置", "B", _rectangular(float(spec["offset_a"])), "rectangular")
    budget.add("DMM 分辨率", "B", _rectangular(float(spec["resolution_a"])), "rectangular")
    budget.add("DMM 噪声", "A", float(spec["noise_rms_a"]), "normal", "虚拟噪声，非实测")
    budget.add("负载设定", "B", _rectangular(float(INSTRUMENT_SPECS["load_setpoint"]["offset_a"])), "rectangular")
    budget.add("Shunt 容差", "B", abs(value_a) * 0.01 / math.sqrt(3), "rectangular", "按 F 档 ±1.0%")
    return budget


def temperature_budget(value_c: float) -> Budget:
    spec = INSTRUMENT_SPECS["temp_probe"]
    budget = Budget("temperature", value_c, "°C")
    budget.add("探头偏置", "B", _rectangular(float(spec["offset_c"])), "rectangular")
    budget.add("采集分辨率", "B", _rectangular(0.1), "rectangular")
    budget.add("冷端补偿", "B", _rectangular(0.5), "rectangular")
    return budget


def repeatability_study(
    *, seed: int = 20261202, samples: int = 30, nominal_v: float = 5.0
) -> dict[str, Any]:
    """用固定种子注入虚拟 DMM 噪声，统计重复性；不是硬件重复测量。"""
    if samples < 5:
        raise ValueError("samples 至少为 5")
    rng = np.random.default_rng(seed)
    budget = voltage_budget(nominal_v)
    sigma = budget.combined_std
    values = rng.normal(nominal_v, sigma, size=samples)
    mean = float(values.mean())
    std = float(values.std(ddof=1))
    return {
        "seed": seed,
        "samples": samples,
        "nominal_v": nominal_v,
        "mean_v": mean,
        "std_v": std,
        "repeatability_2sigma_v": 2.0 * std,
        "max_abs_error_v": float(np.max(np.abs(values - nominal_v))),
        "source": "virtual_instrument_noise",
        "warning": "虚拟噪声注入，不是真实仪器重复性实验",
        "values": [float(v) for v in values],
    }


def long_run_check(*, seed: int = 20261202, cycles: int = 200) -> dict[str, Any]:
    """长时间运行稳定性：200 个周期内噪声与漂移检查（可复现）。"""
    if cycles < 10:
        raise ValueError("cycles 至少为 10")
    rng = np.random.default_rng(seed)
    drift = np.linspace(0.0, 3e-4, cycles)
    noise = rng.normal(0.0, 2e-5, size=cycles)
    values = 5.0 + drift + noise
    return {
        "cycles": cycles,
        "seed": seed,
        "first_mean_v": float(values[: cycles // 10].mean()),
        "last_mean_v": float(values[-(cycles // 10) :].mean()),
        "drift_v": float(values[-1] - values[0]),
        "max_deviation_v": float(np.max(np.abs(values - 5.0))),
        "source": "virtual_instrument_noise",
        "warning": "虚拟长时间运行，不是硬件老化/温漂实验",
    }


def run_uncertainty_study(
    output_dir: Path | None = None,
    *,
    seed: int = 20261202,
    samples: int = 30,
) -> dict[str, Any]:
    budgets = [
        voltage_budget(5.0).to_dict(),
        current_budget(2.0).to_dict(),
        temperature_budget(25.0).to_dict(),
    ]
    payload = {
        "instrument_specs": INSTRUMENT_SPECS,
        "budgets": budgets,
        "repeatability": repeatability_study(seed=seed, samples=samples),
        "long_run": long_run_check(seed=seed + 1),
        "scope": "虚拟仪器规格与注入噪声；未接入真实仪器，不构成真实测量不确定度评定",
    }
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        write_json(output_dir / "uncertainty.json", payload)
        with (output_dir / "uncertainty.csv").open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(["metric", "source", "type", "std", "distribution", "note"])
            for budget in budgets:
                for item in budget["contributions"]:
                    writer.writerow(
                        [budget["metric"], item["source"], item["type"], item["std"],
                         item["distribution"], item["note"]]
                    )
    return payload
