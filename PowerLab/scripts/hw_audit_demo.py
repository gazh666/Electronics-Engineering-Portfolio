"""任务一：升级前工程审计与历史指标复现。

复现对象：
- combo_C 效率/纹波（68 µH、330 µF、100 kHz、DCR 20 mΩ、ESR 5 mΩ）
- 默认非理想 Buck（47 µH、100 µF、DCR 50 mΩ、ESR 30 mΩ）
- 2 ms 软启动超调

所有复现均为真实 ngspice 运行；历史值从既有 results 文件读取，不修改。
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd

from analysis.stability_analysis import solve_operating_duty
from circuits.closed_loop_config import load_closed_loop_config
from circuits.nonideal_config import load_nonideal_buck_config
from experiments._stage8_common import run_case
from simulations.closed_loop_runner import run_closed_loop_with_fallback
from validation.reference_cases import averaged_parameters_for_case

from hardware.reporting import PROJECT_ROOT, new_run_dir, write_json

HISTORICAL_SWEEP = PROJECT_ROOT / "results" / "hardening" / "stage6_optimization" / "sweep.csv"
HISTORICAL_SOFT_START = PROJECT_ROOT / "results" / "stage7" / "experiments" / "soft_start.json"


class Budget:
    def __init__(self) -> None:
        self.spice = 0

    def add_spice(self) -> None:
        self.spice += 1


def _historical_combo_c() -> dict[str, Any]:
    frame = pd.read_csv(HISTORICAL_SWEEP)
    row = frame[frame["name"] == "combo_C"].iloc[0]
    return {
        "run_id": str(row["run_id"]),
        "vout_v": float(row["vout_v"]),
        "ripple_vpp": float(row["ripple_vpp"]),
        "efficiency_stage_pct": float(row["efficiency_stage_percent"]),
        "efficiency_system_pct": float(row["efficiency_system_percent"]),
        "total_loss_w": float(row["total_loss_w"]),
        "duty_cycle": float(row["duty_cycle"]),
        "used_step_time_s": float(row["used_step_time_s"]),
        "data_source": "spice_derived",
    }


def _combo_c_config():
    base = load_nonideal_buck_config()
    config = replace(
        base,
        circuit_name="audit_combo_C",
        switching_frequency_hz=100e3,
        inductor=replace(base.inductor, inductance_h=68e-6, dcr_ohm=0.02),
        capacitor=replace(base.capacitor, capacitance_f=330e-6, esr_ohm=0.005),
    )
    duty = solve_operating_duty(averaged_parameters_for_case(config), config.target_output_voltage_v)
    return config.with_duty(duty)


def _relative(new: float, old: float) -> float:
    return (new - old) / old * 100.0 if old else float("nan")


def _soft_start_check(run_dir: Path) -> dict[str, Any]:
    from analysis.startup_analysis import analyze_startup

    base = load_closed_loop_config()
    config = (
        base.with_soft_start(0.002, enabled=True)
        .with_name("audit_soft_start_2ms")
        .with_timing(0.012, step_time_s=5e-8, max_step_time_s=5e-8)
    )
    run = run_closed_loop_with_fallback(config, mode="closed_loop")
    metrics = analyze_startup(
        run.data["time_s"], run.data["vout_v"], run.data["vref_v"],
        run.data["il_a"], run.data["iin_a"],
        target_v=config.target_voltage_v, period_s=config.period_s,
        duty_raw=run.data["raw_v"], duty_limited=run.data["duty_cmd_v"],
        data_source=run.data_source,
    )
    payload = {
        "run_id": run.run_id,
        "soft_start_duration_s": 0.002,
        "overshoot_percent": metrics.get("overshoot_percent"),
        "peak_inductor_current_a": metrics.get("peak_inductor_current_a"),
        "peak_input_current_a": metrics.get("peak_input_current_a"),
        "point_count": run.point_count,
        "data_source": run.data_source,
    }
    write_json(run_dir / "soft_start_2ms.json", payload)
    return payload


def main() -> int:
    run_dir = new_run_dir("hardware_audit")
    budget = Budget()
    historical = _historical_combo_c()

    combo = _combo_c_config()
    repro = run_case(
        combo, "E", budget,
        label="audit_combo_C",
        step_time_s=1e-7,
        max_step_time_s=1e-7,
        end_time_s=5e-3,
        save=True,
        save_waveform=False,
    )
    metrics = repro.get("metrics", {})
    compare = {
        "vout_v": {"historical": historical["vout_v"], "reproduced": metrics.get("output_voltage_mean_v")},
        "ripple_vpp": {"historical": historical["ripple_vpp"], "reproduced": metrics.get("output_voltage_ripple_vpp")},
        "efficiency_stage_pct": {
            "historical": historical["efficiency_stage_pct"],
            "reproduced": metrics.get("efficiency_power_stage_percent"),
        },
        "total_loss_w": {"historical": historical["total_loss_w"], "reproduced": metrics.get("total_loss_w")},
    }
    for key, item in compare.items():
        if item["reproduced"] is not None:
            item["relative_error_pct"] = _relative(item["reproduced"], item["historical"])
        item["within_0p5pct"] = (
            abs(item.get("relative_error_pct", 999.0)) <= 0.5
        )

    baseline = run_case(
        load_nonideal_buck_config(), "E", budget,
        label="audit_default_E",
        step_time_s=5e-8,
        max_step_time_s=2.5e-8,
        end_time_s=5e-3,
        save=False,
    )

    soft_start = None
    try:
        soft_start = _soft_start_check(run_dir)
    except Exception as exc:  # noqa: BLE001 - 失败必须如实记录
        soft_start = {"status": "ERROR", "error": str(exc)}

    historical_soft = {}
    if HISTORICAL_SOFT_START.is_file():
        payload = json.loads(HISTORICAL_SOFT_START.read_text(encoding="utf-8"))
        for record in payload.get("records", []):
            if record.get("label") == "soft_start_2ms":
                historical_soft = {
                    "overshoot_percent": record.get("startup", {}).get("overshoot_percent"),
                    "peak_inductor_current_a": record.get("startup", {}).get("peak_inductor_current_a"),
                }

    report = {
        "audit_time": pd.Timestamp.now().isoformat(),
        "git_baseline_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, capture_output=True, text=True
        ).stdout.strip() or "UNKNOWN",
        "environment": {
            "python": sys.version.split()[0],
            "pyspice": __import__("PySpice").__version__,
            "ngspice": "PySpice 1.5 自带 ngspice DLL（版本未单独查询）",
        },
        "historical_combo_c": historical,
        "reproduced_combo_c": {
            "run_id": repro.get("run_id"),
            "status": repro.get("status"),
            "metrics": metrics,
            "step_time_s": repro.get("step_time_s"),
            "end_time_s": repro.get("end_time_s"),
        },
        "comparison": compare,
        "default_variant_e": {
            "run_id": baseline.get("run_id"),
            "status": baseline.get("status"),
            "metrics": baseline.get("metrics"),
        },
        "soft_start_2ms": {"historical": historical_soft, "reproduced": soft_start},
        "spice_runs": budget.spice,
        "data_source": "spice_simulation",
        "known_gaps": [
            "所有波形来自 ngspice 教学模型，不是硬件实测",
            "MOSFET 为 Level 1 平方律模型，Qg/Coss 与温度特性未建模",
            "二极管为低储存电荷教学模型，无真实反向恢复",
            "电感未建模饱和与磁芯损耗",
            "电解/聚合物电容仅有集总 ESR，无频率与寿命模型",
            "开环基线没有 OCP/OVP/软启动硬件保护",
        ],
    }
    write_json(run_dir / "audit_report.json", report)
    print(f"审计结果目录: {run_dir}")
    for key, item in compare.items():
        print(f"{key}: 历史={item['historical']}, 复现={item['reproduced']}, 误差={item.get('relative_error_pct')}")
    print(f"软启动: 历史={historical_soft}, 复现={soft_start}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
