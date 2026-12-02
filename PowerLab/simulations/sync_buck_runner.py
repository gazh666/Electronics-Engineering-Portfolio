"""同步 Buck 瞬态仿真入口与效率提取。"""

from __future__ import annotations

from typing import Any

import numpy as np

from circuits.nonideal_config import NonidealBuckConfig
from circuits.sync_buck import DEFAULT_DEAD_TIME_S, build_sync_buck
from simulations.buck_runner import time_step_statistics
from simulations.runner import SimulationRunner


def run_sync_buck(
    config: NonidealBuckConfig,
    *,
    dead_time_s: float = DEFAULT_DEAD_TIME_S,
    end_time_s: float | None = None,
    step_time_s: float | None = None,
    max_step_time_s: float | None = None,
    temperature_c: float | None = None,
) -> Any:
    """执行一次真实同步 Buck 瞬态仿真。"""
    circuit = build_sync_buck(config, dead_time_s=dead_time_s)
    # Gear 积分比梯形法更适合含理想开关/死区的电路；容差仍保持在工程可接受范围。
    # 这些是数值求解设置，不改变器件模型参数。
    circuit.raw_spice += ".options method=gear reltol=0.001 abstol=1e-9 vntol=1e-4\n"
    end = config.transient.end_time_s if end_time_s is None else float(end_time_s)
    step = config.transient.step_time_s if step_time_s is None else float(step_time_s)
    max_step = (
        config.transient.max_step_time_s if max_step_time_s is None else float(max_step_time_s)
    )
    temperature = config.transient.temperature_c if temperature_c is None else float(temperature_c)
    runner = SimulationRunner(temperature_c=temperature)
    result = runner.run_transient(
        circuit,
        step,
        end,
        0.0,
        max_time=max_step,
        parameters={
            "topology": "synchronous_buck",
            "dead_time_s": dead_time_s,
            "duty_cycle": config.duty_cycle,
            "switching_frequency_hz": config.switching_frequency_hz,
        },
    )
    result.metadata["time_step_statistics"] = time_step_statistics(
        result.data["time_s"].to_numpy(), configured_max_step_s=max_step
    )
    result.metadata["topology"] = "synchronous_buck"
    result.metadata["dead_time_s"] = dead_time_s
    result.metadata["data_source"] = "spice_simulation"
    return result


def steady_state_window(
    data: Any, *, period_s: float, cycles: int = 20
) -> Any:
    end = float(data["time_s"].iloc[-1])
    start = max(end - cycles * period_s, float(data["time_s"].iloc[0]))
    return data[(data["time_s"] >= start) & (data["time_s"] <= end)]


def efficiency_metrics(
    data: Any,
    *,
    load_resistance_ohm: float,
    period_s: float,
    cycles: int = 20,
) -> dict[str, float]:
    """由真实波形计算稳态输出功率、输入功率与效率。"""
    window = steady_state_window(data, period_s=period_s, cycles=cycles)
    time = window["time_s"].to_numpy()
    vout = window["out_v"].to_numpy()
    iin = -window["vin_branch_current_a"].to_numpy()  # 电源支路电流取反为输入电流
    integrate = getattr(np, "trapezoid", None) or np.trapz
    p_out = float(integrate(vout * vout / load_resistance_ohm, time) / (time[-1] - time[0]))
    p_in = float(integrate(window["vin_v"].to_numpy() * iin, time) / (time[-1] - time[0]))
    v_mean = float(integrate(vout, time) / (time[-1] - time[0]))
    ripple = float(vout.max() - vout.min())
    return {
        "vout_mean_v": v_mean,
        "vout_ripple_vpp": ripple,
        "pout_w": p_out,
        "pin_w": p_in,
        "efficiency_pct": p_out / p_in * 100.0 if p_in > 0 else float("nan"),
        "input_current_mean_a": float(np.mean(iin)),
        "data_source": "spice_simulation",
    }
