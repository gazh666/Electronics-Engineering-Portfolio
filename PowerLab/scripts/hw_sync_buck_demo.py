"""同步 Buck 与非同步 Buck 对比（行为级开关模型，真实 ngspice）。

方法：
1. 两种拓扑使用相同 VIN、L、DCR、C、ESR、负载与开关频率。
2. 分别校准占空比，使稳态输出都接近 5.0 V。
3. 从真实波形积分输入/输出功率，得到效率。

同目录的 MOSFET 级同步模型（circuits/sync_buck.py）在 100 kHz 毫秒瞬态下
ngspice 不收敛（节点 gate_hs / m2，Timestep too small），已在结果中如实记录为
BLOCKED，不用任何替代数字冒充。
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from circuits.nonideal_config import load_nonideal_buck_config
from simulations.behavioral_runner import efficiency_metrics, run_behavioral_buck
from hardware.reporting import configure_chinese_font, new_run_dir, write_json

DEAD_TIME_S = 200e-9
MOSFET_LEVEL_ERROR = (
    "ngspice TRAN: Timestep too small (time≈130us, timestep≈6.25e-20), "
    "trouble with node gate_hs / nmos_edu_ls-instance m2"
)


def _calibrate(config, *, synchronous: bool, initial_duty: float, target_v=5.0):
    """用真实瞬态终值校准占空比，使两种拓扑都稳定在 5 V 附近。

    每次迭代跑 4 ms（覆盖 LC 启动过程），取最后 10 个周期的平均输出，
    按 ``ΔD = ΔV / Vin`` 修正。最多 3 次，收敛到 10 mV 或占空比触界即停止。
    """
    duty = initial_duty
    trace = []
    for _ in range(3):
        cfg = config.with_duty(duty)
        result = run_behavioral_buck(
            cfg, synchronous=synchronous, dead_time_s=DEAD_TIME_S,
            end_time_s=4e-3, step_time_s=5e-8, max_step_time_s=5e-8,
        )
        metrics = efficiency_metrics(
            result.data, load_resistance_ohm=config.load_resistance_ohm,
            period_s=config.period_s, cycles=10,
        )
        trace.append({"duty": duty, **metrics})
        error = target_v - metrics["vout_mean_v"]
        if abs(error) < 10e-3:
            break
        duty = min(max(duty + error / config.input_voltage_v, 0.05), 0.95)
    return duty, trace


def main() -> int:
    configure_chinese_font()
    run_dir = new_run_dir("hardware_sync_buck")
    base = load_nonideal_buck_config()

    async_duty, async_trace = _calibrate(base, synchronous=False, initial_duty=0.46)
    sync_duty, sync_trace = _calibrate(base, synchronous=True, initial_duty=0.42)

    async_result = run_behavioral_buck(
        base.with_duty(async_duty), synchronous=False, dead_time_s=DEAD_TIME_S,
        end_time_s=4e-3, step_time_s=5e-8, max_step_time_s=5e-8,
    )
    sync_result = run_behavioral_buck(
        base.with_duty(sync_duty), synchronous=True, dead_time_s=DEAD_TIME_S,
        end_time_s=4e-3, step_time_s=5e-8, max_step_time_s=5e-8,
    )
    async_metrics = efficiency_metrics(
        async_result.data, load_resistance_ohm=base.load_resistance_ohm,
        period_s=base.period_s, cycles=20,
    )
    sync_metrics = efficiency_metrics(
        sync_result.data, load_resistance_ohm=base.load_resistance_ohm,
        period_s=base.period_s, cycles=20,
    )

    rows = [
        {"topology": "asynchronous", "duty": async_duty, **async_metrics, "run_id": async_result.run_id},
        {"topology": "synchronous", "duty": sync_duty, **sync_metrics, "run_id": sync_result.run_id},
    ]
    pd.DataFrame(rows).to_csv(run_dir / "comparison.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(async_trace).to_csv(run_dir / "async_calibration.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(sync_trace).to_csv(run_dir / "sync_calibration.csv", index=False, encoding="utf-8-sig")

    fig, axes = plt.subplots(2, 1, figsize=(9, 6))
    for ax, result, label in (
        (axes[0], async_result, "非同步（肖特基续流）"),
        (axes[1], sync_result, "同步（低侧开关）"),
    ):
        frame = result.data
        end = float(frame["time_s"].iloc[-1])
        window = frame[frame["time_s"] >= end - 20e-6]
        ax.plot((window["time_s"] - end + 20e-6) * 1e6, window["out_v"] * 1e3)
        ax.set_title(f"{label} 稳态输出")
        ax.set_ylabel("Vout (mV)")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("时间 (µs)")
    fig.tight_layout()
    fig.savefig(run_dir / "waveform_ripple.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    labels = ["非同步", "同步"]
    values = [async_metrics["efficiency_pct"], sync_metrics["efficiency_pct"]]
    bars = ax.bar(labels, values, color=["#a6a6a6", "#2e75b6"])
    ax.set_ylim(min(values) - 1.5, max(values) + 0.8)
    ax.set_ylabel("效率 (%)")
    ax.set_title("同步 vs 非同步（行为级开关，仅导通损耗）")
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.03, f"{value:.2f}%", ha="center")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(run_dir / "efficiency_comparison.png")
    plt.close(fig)

    write_json(run_dir / "comparison.json", {
        "conditions": {
            "vin_v": base.input_voltage_v,
            "load_resistance_ohm": base.load_resistance_ohm,
            "fsw_hz": base.switching_frequency_hz,
            "inductance_h": base.inductor.inductance_h,
            "dcr_ohm": base.inductor.dcr_ohm,
            "capacitance_f": base.capacitor.capacitance_f,
            "esr_ohm": base.capacitor.esr_ohm,
            "dead_time_s": DEAD_TIME_S,
            "hs_ron_ohm": 0.020,
            "ls_ron_ohm": 0.020,
            "model_level": "behavioral_switch (S element, no gate charge / no switching loss)",
        },
        "results": rows,
        "efficiency_gain_pp": sync_metrics["efficiency_pct"] - async_metrics["efficiency_pct"],
        "calibration": {"async": async_trace, "sync": sync_trace},
        "mosfet_level_model": {
            "status": "BLOCKED",
            "error": MOSFET_LEVEL_ERROR,
            "circuit": "circuits/sync_buck.py",
            "note": "已尝试 20/50/100 ns 边沿、200 ns 死区、10 kΩ 泄放、Gear 积分与放宽容差，仍不收敛",
        },
        "data_source": "spice_simulation",
        "limitations": [
            "S 元件只含 RON，不含栅极电荷、开关损耗、结电容、体二极管反向恢复",
            "同步效率绝对值高于 Model E（92.9%），不能与历史 94.89% 直接比较",
            "只代表拓扑趋势，不代表真实器件性能",
        ],
    })
    print(f"结果目录: {run_dir}")
    print(f"非同步: Vout={async_metrics['vout_mean_v']:.4f} V, 效率={async_metrics['efficiency_pct']:.2f}%")
    print(f"同步:   Vout={sync_metrics['vout_mean_v']:.4f} V, 效率={sync_metrics['efficiency_pct']:.2f}%")
    print(f"提升: {sync_metrics['efficiency_pct'] - async_metrics['efficiency_pct']:.2f} pp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
