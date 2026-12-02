"""任务五：环路稳定性、动态性能与补偿优化（真实 SPICE + 平均模型）。

对照口径（指标先固定，不因结果调整）：
- 负载阶跃 1 A→2 A：最大偏差 ≤ 0.30 V，恢复 ≤ 10 ms（configs/transient_limits.yaml）
- 相位裕度 ≥ 45°，有限增益裕度 ≥ 6 dB
- 对照 A：原始 100 µF 输出电容
- 对照 B：真实 BOM 330 µF 输出电容（同 PI 参数）

温度/容差敏感性在本脚本内对最终 660 µF 设计单独扫描，并对两个最不利角点做 SPICE 复核；
不重复伪造第八阶段的 Monte Carlo 实验。
"""

from __future__ import annotations

from dataclasses import replace

import matplotlib.pyplot as plt
import pandas as pd

from analysis.control_comparison import evaluate_limits
from analysis.stability_analysis import plant_from_parameters, solve_operating_duty, stability_report
from circuits.closed_loop_config import load_closed_loop_config
from control.controller_tuning import tuning_matrix
from experiments import load_transient_limits
from experiments.load_step import _analyse, _limit_profile, load_events
from simulations.averaged_model_runner import averaged_parameters_from_config
from simulations.closed_loop_runner import run_closed_loop_with_fallback
from hardware.reporting import configure_chinese_font, new_run_dir, write_json


def with_capacitance(config, capacitance_f: float):
    power_stage = replace(
        config.power_stage,
        capacitor=replace(config.power_stage.capacitor, capacitance_f=capacitance_f),
    )
    return replace(config, power_stage=power_stage)


def with_components(
    config,
    *,
    inductance_scale: float = 1.0,
    capacitance_scale: float = 1.0,
    dcr_scale: float = 1.0,
    esr_scale: float = 1.0,
):
    """按比例缩放无源器件参数，用于容差敏感性分析（不改变标称配置）。"""
    power_stage = config.power_stage
    inductor = replace(
        power_stage.inductor,
        inductance_h=power_stage.inductor.inductance_h * inductance_scale,
        dcr_ohm=power_stage.inductor.dcr_ohm * dcr_scale,
    )
    capacitor = replace(
        power_stage.capacitor,
        capacitance_f=power_stage.capacitor.capacitance_f * capacitance_scale,
        esr_ohm=power_stage.capacitor.esr_ohm * esr_scale,
    )
    return replace(config, power_stage=replace(power_stage, inductor=inductor, capacitor=capacitor))


def run_load_case(config, case_name: str) -> dict:
    limits = load_transient_limits()
    target = config.target_voltage_v
    tolerance = float(limits.get("recovery", {}).get("tolerance_v", 0.05))
    cfg = config.with_named_load(case_name).with_name(f"hw_loop_{case_name}")
    events = load_events(cfg)
    run = run_closed_loop_with_fallback(cfg, mode="closed_loop")
    metrics = _analyse(
        run, events, target_v=target, tolerance_v=tolerance,
        period_s=cfg.period_s, data_source=run.data_source,
    )
    # 限值表包含 recovery_tolerance_v 项；显式写入本次使用的判定带宽，避免空值误判
    recovery = metrics[0].get("recovery_strict") or {}
    payload = {
        "maximum_absolute_deviation_v": metrics[0].get("maximum_absolute_deviation_v"),
        "recovery_time_s": recovery.get("recovery_time_s"),
        "recovery_tolerance_v": tolerance,
    }
    judgment = evaluate_limits(payload, _limit_profile(case_name, limits))
    return {
        "case": case_name,
        "run_id": run.run_id,
        "metrics": metrics,
        "limit_check": judgment,
        "point_count": run.point_count,
        "data_source": run.data_source,
    }


def main() -> int:
    configure_chinese_font()
    run_dir = new_run_dir("hardware_loop")
    base = load_closed_loop_config()
    kp, ki = base.controller.kp, base.controller.ki

    configs = {
        "cinternal_100uF": with_capacitance(base, 100e-6),
        "cbom_330uF": with_capacitance(base, 330e-6),
        "cbom_660uF": with_capacitance(base, 660e-6),
    }

    # 1) 平均模型 Bode 与裕度
    bode_rows = []
    margins = {}
    for name, cfg in configs.items():
        parameters = averaged_parameters_from_config(cfg)
        report = stability_report(parameters, kp, ki, target_v=cfg.target_voltage_v)
        margins[name] = {
            "duty": report["operating_duty"],
            "phase_margin_deg": report["phase_margin_deg"],
            "gain_margin_db": report["gain_margin_db"],
            "bandwidth_hz": report["bandwidth_hz"],
            "status": report["status"],
            "model_source": report["model_source"],
            "not_full_spice_ac_analysis": report["not_full_spice_ac_analysis"],
        }
        frame = report["frequency_response"].copy()
        frame["case"] = name
        bode_rows.append(frame)
    bode = pd.concat(bode_rows, ignore_index=True)
    bode.to_csv(run_dir / "bode.csv", index=False, encoding="utf-8-sig")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    for name in configs:
        subset = bode[bode["case"] == name]
        ax1.semilogx(subset["frequency_hz"], subset["magnitude_db"], label=name)
        ax2.semilogx(subset["frequency_hz"], subset["phase_deg"], label=name)
    ax1.axhline(0, color="black", linewidth=0.8)
    ax1.set_ylabel("幅值 (dB)")
    ax1.set_title("环路增益（线性化平均模型，非 SPICE AC）")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend()
    ax2.axhline(-180, color="black", linewidth=0.8)
    ax2.set_ylabel("相位 (°)")
    ax2.set_xlabel("频率 (Hz)")
    ax2.grid(True, which="both", alpha=0.3)
    ax2.legend()
    fig.tight_layout()
    fig.savefig(run_dir / "bode.png")
    plt.close(fig)

    # 2) 负载阶跃对照（每个电容分别跑 1→2 A 与 2→1 A）
    load_cases = ("load_step_1a_to_2a", "load_step_2a_to_1a")
    records = []
    for name, cfg in configs.items():
        for case in load_cases:
            result = run_load_case(cfg, case)
            result["capacitance"] = name
            records.append(result)
    write_json(run_dir / "load_step_results.json", records)

    # 2b) 轻载/半载/满载动态（最终 660 µF）：0.5 A↔2 A 覆盖三个负载档位
    light_records = []
    for case in ("load_step_0p5a_to_2a", "load_step_2a_to_0p5a"):
        result = run_load_case(configs["cbom_660uF"], case)
        result["capacitance"] = "cbom_660uF"
        light_records.append(result)
    write_json(run_dir / "load_step_light_records.json", light_records)

    # 3) 输入电压阶跃（330 µF）
    line_records = []
    for case in ("vin_step_down_12_to_9", "vin_step_up_12_to_16"):
        cfg = configs["cbom_330uF"].with_named_line(case).with_name(f"hw_line_{case}")
        run = run_closed_loop_with_fallback(cfg, mode="closed_loop")
        frame = run.data
        end = float(frame["time_s"].iloc[-1])
        post = frame[frame["time_s"] >= end - 1e-3]
        line_records.append({
            "case": case,
            "run_id": run.run_id,
            "vout_final_v": float(post["vout_v"].mean()),
            "vout_min_v": float(frame[frame["time_s"] >= 0.005]["vout_v"].min()),
            "vout_max_v": float(frame[frame["time_s"] >= 0.005]["vout_v"].max()),
            "data_source": run.data_source,
        })
    write_json(run_dir / "line_step_results.json", line_records)

    # 4) 启动（330 µF，2 ms 软启动）
    startup_cfg = (
        configs["cbom_330uF"].with_soft_start(0.002, enabled=True)
        .with_timing(0.012, step_time_s=5e-8, max_step_time_s=5e-8)
    )
    startup_run = run_closed_loop_with_fallback(startup_cfg, mode="closed_loop")

    # 5) 补偿优化（平均模型矩阵 + 最优候选 SPICE 复核）
    parameters = averaged_parameters_from_config(configs["cbom_660uF"])
    duty = solve_operating_duty(parameters, configs["cbom_660uF"].target_voltage_v)
    plant, _ = plant_from_parameters(parameters, duty)
    matrix = tuning_matrix(plant, kp, ki, factors=(0.5, 1.0, 2.0))
    matrix.to_csv(run_dir / "tuning_matrix.csv", index=False, encoding="utf-8-sig")
    stable = matrix[(matrix["classification"] == "stable") & (matrix["phase_margin_deg"] >= 45.0)]
    candidate = stable.iloc[0] if not stable.empty else matrix.iloc[0]
    candidate_kp = float(candidate["kp"])
    candidate_ki = float(candidate["ki"])
    verified = run_load_case(
        configs["cbom_660uF"].with_gains(candidate_kp, candidate_ki),
        "load_step_1a_to_2a",
    )

    # 负载阶跃对比图
    fig, ax = plt.subplots(figsize=(7, 4.2))
    labels, deviations = [], []
    for row in records:
        if row["case"] != "load_step_1a_to_2a":
            continue
        name = row["capacitance"]
        labels.append(name)
        deviations.append(row["metrics"][0].get("maximum_absolute_deviation_v"))
    ax.bar(labels, deviations, color=["#a6a6a6", "#7f7f7f", "#2e75b6"])
    ax.axhline(0.30, color="red", linestyle="--", label="0.30 V 限值")
    ax.set_ylabel("负载阶跃最大偏差 (V)")
    ax.set_title("1 A→2 A 负载阶跃：输出电容对照（同一 PI）")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(run_dir / "load_step_comparison.png")
    plt.close(fig)

    # 5b) 容差与温度敏感性（线性化平均模型，最终 660 µF）
    base_params = averaged_parameters_from_config(configs["cbom_660uF"])
    tolerance_cases = [
        ("nominal", "标称", base_params, kp, ki),
        ("L_minus20", "电感 −20%", replace(base_params, inductance_h=base_params.inductance_h * 0.8), kp, ki),
        ("L_plus20", "电感 +20%", replace(base_params, inductance_h=base_params.inductance_h * 1.2), kp, ki),
        ("C_minus20", "电容 −20%", replace(base_params, capacitance_f=base_params.capacitance_f * 0.8), kp, ki),
        ("C_plus20", "电容 +20%", replace(base_params, capacitance_f=base_params.capacitance_f * 1.2), kp, ki),
        ("ESR_plus50", "ESR +50%", replace(base_params, esr_ohm=base_params.esr_ohm * 1.5), kp, ki),
        ("DCR_plus10", "DCR +10%", replace(base_params, dcr_ohm=base_params.dcr_ohm * 1.1), kp, ki),
        ("Rds_plus21", "Rds(on) +21%", replace(base_params, rds_on_ohm=base_params.rds_on_ohm * 1.21), kp, ki),
        ("temp_85c", "85 °C（DCR +23.5%、Rds +21%）", replace(
            base_params,
            dcr_ohm=base_params.dcr_ohm * 1.235,
            rds_on_ohm=base_params.rds_on_ohm * 1.21,
        ), kp, ki),
        ("kp_minus20", "Kp −20%", base_params, kp * 0.8, ki),
        ("kp_plus20", "Kp +20%", base_params, kp * 1.2, ki),
        ("ki_minus20", "Ki −20%", base_params, kp, ki * 0.8),
        ("ki_plus20", "Ki +20%", base_params, kp, ki * 1.2),
    ]
    tolerance_rows = []
    for name, label, params, kp_case, ki_case in tolerance_cases:
        report = stability_report(params, kp_case, ki_case, target_v=configs["cbom_660uF"].target_voltage_v)
        tolerance_rows.append({
            "case": name,
            "variation": label,
            "kp": kp_case,
            "ki": ki_case,
            "phase_margin_deg": report["phase_margin_deg"],
            "gain_margin_db": report["gain_margin_db"],
            "bandwidth_hz": report["bandwidth_hz"],
            "operating_duty": report["operating_duty"],
            "status": report["status"],
        })
    tolerance_frame = pd.DataFrame(tolerance_rows)
    tolerance_frame.to_csv(run_dir / "tolerance_sensitivity.csv", index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(tolerance_frame["variation"], tolerance_frame["phase_margin_deg"], color="#2e75b6")
    ax.axhline(45.0, color="red", linestyle="--", label="45° 限值")
    ax.set_ylabel("相位裕度 (°)")
    ax.set_title("容差与温度敏感性（线性化平均模型，660 µF）")
    ax.tick_params(axis="x", rotation=60, labelsize=8)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(run_dir / "tolerance_sensitivity.png")
    plt.close(fig)

    # 5c) 容差角点的真实 SPICE 复核（1 A→2 A，仅取两个最不利角点）
    tolerance_spice = []
    for label, cfg in (
        ("C_minus20", with_components(configs["cbom_660uF"], capacitance_scale=0.8)),
        ("L_minus20", with_components(configs["cbom_660uF"], inductance_scale=0.8)),
    ):
        result = run_load_case(cfg, "load_step_1a_to_2a")
        result["corner"] = label
        tolerance_spice.append(result)
    write_json(run_dir / "tolerance_spice.json", tolerance_spice)

    write_json(run_dir / "loop_summary.json", {
        "controller": {"kp": kp, "ki": ki},
        "margins": margins,
        "load_steps": records,
        "light_load_steps": light_records,
        "tolerance_sensitivity": tolerance_rows,
        "tolerance_spice": tolerance_spice,
        "line_steps": line_records,
        "startup": {
            "run_id": startup_run.run_id,
            "vout_peak_v": float(startup_run.data["vout_v"].max()),
            "point_count": startup_run.point_count,
        },
        "tuning": {
            "candidate_kp": candidate_kp,
            "candidate_ki": candidate_ki,
            "candidate_pm_deg": float(candidate["phase_margin_deg"]),
            "candidate_bandwidth_hz": float(candidate["bandwidth_hz"]),
            "spice_verification": verified,
            "selected_for_default": False,
            "note": "默认 PI 参数未替换；候选仅在单工况验证，需更全面复核",
        },
        "data_source": "spice_simulation_plus_linearized_average_model",
        "limitations": [
            "Bode 来自线性化平均模型，不是 SPICE AC 扫描",
            "温度对 Rds(on)/DCR 的影响未进入 SPICE 模型，由解析热模型单独评估",
            "关断与重复启动未建模使能引脚，标记 NOT_VERIFIED",
            "负载阶跃为恒流源阶跃，不是电子负载实测",
            "容差敏感性中 DCR/Rds 的温度缩放为线性近似，非器件实测曲线",
        ],
    })
    print(f"结果目录: {run_dir}")
    for name, item in margins.items():
        print(f"{name}: PM={item['phase_margin_deg']:.2f}°, GM={item['gain_margin_db']}, 带宽={item['bandwidth_hz']:.1f} Hz")
    for row in records:
        print(f"{row['capacitance']} {row['case']}: 偏差={row['metrics'][0].get('maximum_absolute_deviation_v')}, "
              f"判定={row['limit_check']['status']}")
    for row in light_records:
        print(f"660uF {row['case']}: 偏差={row['metrics'][0].get('maximum_absolute_deviation_v')}, "
              f"判定={row['limit_check']['status']}")
    worst = min(tolerance_rows, key=lambda item: item["phase_margin_deg"])
    print(f"容差敏感性: 最低 PM={worst['phase_margin_deg']:.2f}° ({worst['variation']})")
    for row in tolerance_spice:
        print(f"容差角点 {row['corner']}: 偏差={row['metrics'][0].get('maximum_absolute_deviation_v')}, "
              f"判定={row['limit_check']['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
