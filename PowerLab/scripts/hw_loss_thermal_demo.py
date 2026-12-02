"""器件损耗分布、效率曲线、结温曲线与环境温度-最大负载关系。"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from hardware.loss import (
    LossInputs,
    derating_comparison,
    max_load_for_temperature,
    solve_electrothermal,
    sweep_ambient,
    sweep_line,
    sweep_load,
)
from hardware.reporting import configure_chinese_font, new_run_dir, write_json


def _save_csv(rows: list[dict], path: Path) -> None:
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")


def main() -> int:
    configure_chinese_font()
    run_dir = new_run_dir("hardware_thermal")

    nominal = solve_electrothermal(LossInputs(vin_v=12.0, iout_a=2.0, ambient_c=85.0))
    load_25 = sweep_load(ambient_c=25.0)
    load_85 = sweep_load(ambient_c=85.0)
    line = sweep_line(iout_a=2.0, ambient_c=85.0)
    ambient = sweep_ambient(iout_a=2.0)
    derating = derating_comparison(85.0)
    max_load_curve = [max_load_for_temperature(t) for t in (25, 45, 65, 85, 105)]

    _save_csv([nominal], run_dir / "loss_breakdown_12v_2a_85c.csv")
    _save_csv(load_25, run_dir / "efficiency_vs_load_25c.csv")
    _save_csv(load_85, run_dir / "efficiency_vs_load_85c.csv")
    _save_csv(line, run_dir / "efficiency_vs_vin_85c.csv")
    _save_csv(ambient, run_dir / "temperature_vs_ambient.csv")
    _save_csv(max_load_curve, run_dir / "max_load_vs_ambient.csv")
    _save_csv(derating, run_dir / "derating_comparison.csv")

    # 1) 损耗分解
    labels = ["MOSFET 导通", "MOSFET 开关", "栅极驱动", "二极管", "电感 DCR",
              "输出电容 ESR", "输入电容 ESR", "控制器", "PCB 铜箔"]
    keys = ["mosfet_conduction_w", "mosfet_switching_w", "gate_drive_w", "diode_w",
            "inductor_dcr_w", "output_cap_esr_w", "input_cap_esr_w", "controller_w",
            "pcb_copper_w"]
    values = [nominal[k] * 1000 for k in keys]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.bar(labels, values, color="#2e75b6")
    ax.set_ylabel("损耗 (mW)")
    ax.set_title(f"12 V→5 V/2 A 损耗分解（Tamb=85 °C，总损耗 {nominal['total_loss_w']*1000:.1f} mW）")
    ax.grid(axis="y", alpha=0.3)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 1, f"{value:.1f}", ha="center", fontsize=8)
    plt.xticks(rotation=25, ha="right")
    fig.tight_layout()
    fig.savefig(run_dir / "loss_breakdown.png")
    plt.close(fig)

    # 2) 效率-负载
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot([r["iout_a"] for r in load_25], [r["efficiency_pct"] for r in load_25], "o-", label="Tamb=25 °C")
    ax.plot([r["iout_a"] for r in load_85], [r["efficiency_pct"] for r in load_85], "s--", label="Tamb=85 °C")
    ax.axhline(88.0, color="red", linestyle=":", label="目标 88%")
    ax.set_xlabel("负载电流 (A)")
    ax.set_ylabel("效率 (%)")
    ax.set_title("解析模型：效率随负载变化（非实测）")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(run_dir / "efficiency_vs_load.png")
    plt.close(fig)

    # 3) 结温-负载
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot([r["iout_a"] for r in load_85], [r["tj_q1_c"] for r in load_85], "o-", label="Q1 结温")
    ax.plot([r["iout_a"] for r in load_85], [r["tj_d1_c"] for r in load_85], "s-", label="D1 结温")
    ax.plot([r["iout_a"] for r in load_85], [r["inductor_temp_c"] for r in load_85], "^-", label="L1 估算温度")
    ax.axhline(125.0, color="red", linestyle="--", label="125 °C 降额上限")
    ax.set_xlabel("负载电流 (A)")
    ax.set_ylabel("温度 (°C)")
    ax.set_title("Tamb=85 °C：器件温度随负载（一维 Rθ 模型）")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(run_dir / "temperature_vs_load.png")
    plt.close(fig)

    # 4) 环境温度-最大允许负载
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot([r["ambient_c"] for r in max_load_curve], [r["max_load_a"] for r in max_load_curve], "o-")
    for row in max_load_curve:
        ax.annotate(row["limiting_device"], (row["ambient_c"], row["max_load_a"]),
                    textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ax.axvline(85.0, color="red", linestyle=":", label="85 °C 最高环境")
    ax.set_xlabel("环境温度 (°C)")
    ax.set_ylabel("最大允许负载 (A)")
    ax.set_title("降额后（Tj≤125 °C）最大允许负载")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(run_dir / "max_load_vs_ambient.png")
    plt.close(fig)

    # 5) 降额前后
    fig, ax = plt.subplots(figsize=(6, 4.2))
    names = [row["case"] for row in derating]
    vals = [row["max_load_a"] for row in derating]
    bars = ax.bar(names, vals, color=["#a6a6a6", "#2e75b6"])
    ax.set_ylabel("85 °C 下最大负载 (A)")
    ax.set_title("降额前后对比（150 °C 绝对上限 vs 125 °C 降额）")
    for bar, value in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.02, f"{value:.2f}", ha="center")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(run_dir / "derating_before_after.png")
    plt.close(fig)

    # 6) 效率-输入电压
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.plot([r["vin_v"] for r in line], [r["efficiency_pct"] for r in line], "o-")
    ax.set_xlabel("输入电压 (V)")
    ax.set_ylabel("效率 (%)")
    ax.set_title("2 A 负载、85 °C 环境：效率随输入电压（解析模型）")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(run_dir / "efficiency_vs_vin.png")
    plt.close(fig)

    # Qg 敏感性（±50%）
    qg_sensitivity = []
    for factor in (0.5, 1.0, 1.5):
        from dataclasses import replace
        import hardware.loss as loss_module
        original = loss_module.QG_NC
        loss_module.QG_NC = original * factor
        try:
            result = solve_electrothermal(LossInputs(vin_v=12.0, iout_a=2.0, ambient_c=85.0))
        finally:
            loss_module.QG_NC = original
        qg_sensitivity.append({
            "qg_factor": factor,
            "qg_nc": original * factor,
            "total_loss_w": result["total_loss_w"],
            "efficiency_pct": result["efficiency_pct"],
            "data_source": "analytical_model",
        })

    # 开关边沿时间敏感性：Qg/driver 电流估算 60 nC / 200 mA ≈ 300 ns 为慢速上限
    import hardware.loss as loss_module
    edge_sensitivity = []
    for edge_ns in (25, 50, 100, 200, 300):
        original_tr, original_tf = loss_module.TR_S, loss_module.TF_S
        loss_module.TR_S = edge_ns * 1e-9
        loss_module.TF_S = edge_ns * 1e-9
        try:
            result = solve_electrothermal(LossInputs(vin_v=12.0, iout_a=2.0, ambient_c=85.0))
        finally:
            loss_module.TR_S, loss_module.TF_S = original_tr, original_tf
        edge_sensitivity.append({
            "edge_time_ns": edge_ns,
            "switching_loss_w": result["mosfet_switching_w"],
            "total_loss_w": result["total_loss_w"],
            "efficiency_pct": result["efficiency_pct"],
            "data_source": "analytical_model",
        })


    write_json(run_dir / "thermal_analysis.json", {
        "nominal": nominal,
        "max_load_curve": max_load_curve,
        "derating": derating,
        "qg_sensitivity": qg_sensitivity,
        "edge_time_sensitivity": edge_sensitivity,
        "core_loss_note": "磁芯损耗因缺少可引用的 Steinmetz 参数与磁芯体积未计入；敏感性 0–50 mW",
        "data_source": "analytical_model",
        "limitations": [
            "一维 Rθ 集总模型，不是 PCB 三维热仿真",
            "没有硬件测温数据",
            "二极管 RθJA=100 °C/W 为估算值",
            "MOSFET Qg 为曲线目视值，已做 ±50% 敏感性",
        ],
    })
    print(f"结果目录: {run_dir}")
    print(f"12V/2A/85C: 效率 {nominal['efficiency_pct']:.2f}%, 总损耗 {nominal['total_loss_w']*1000:.1f} mW, "
          f"Tj(Q1) {nominal['tj_q1_c']:.1f} °C, Tj(D1) {nominal['tj_d1_c']:.1f} °C")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
