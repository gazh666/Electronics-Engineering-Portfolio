"""行为级 Buck 瞬态仿真与效率提取。"""

from __future__ import annotations

from typing import Any

import numpy as np

from circuits.behavioral_buck import build_behavioral_buck
from circuits.nonideal_config import NonidealBuckConfig
from simulations.buck_runner import time_step_statistics
from simulations.runner import SimulationRunner


def run_behavioral_buck(
    config: NonidealBuckConfig,
    *,
    synchronous: bool,
    dead_time_s: float = 200e-9,
    end_time_s: float = 5e-3,
    step_time_s: float = 5e-8,
    max_step_time_s: float = 5e-8,
    temperature_c: float = 25.0,
) -> Any:
    circuit = build_behavioral_buck(
        config, synchronous=synchronous, dead_time_s=dead_time_s
    )
    circuit.raw_spice += ".options method=gear reltol=0.001 abstol=1e-9 vntol=1e-4\n"
    runner = SimulationRunner(temperature_c=temperature_c)
    result = runner.run_transient(
        circuit,
        step_time_s,
        end_time_s,
        0.0,
        max_time=max_step_time_s,
        parameters={
            "topology": "behavioral_synchronous" if synchronous else "behavioral_asynchronous",
            "duty_cycle": config.duty_cycle,
            "dead_time_s": dead_time_s,
        },
    )
    result.metadata["time_step_statistics"] = time_step_statistics(
        result.data["time_s"].to_numpy(), configured_max_step_s=max_step_time_s
    )
    result.metadata["data_source"] = "spice_simulation"
    result.metadata["model_level"] = "behavioral_switch"
    return result


def efficiency_metrics(
    data: Any,
    *,
    load_resistance_ohm: float,
    period_s: float,
    cycles: int = 20,
) -> dict[str, float]:
    end = float(data["time_s"].iloc[-1])
    start = max(end - cycles * period_s, float(data["time_s"].iloc[0]))
    window = data[(data["time_s"] >= start) & (data["time_s"] <= end)]
    time = window["time_s"].to_numpy()
    vout = window["out_v"].to_numpy()
    iin = -window["vin_branch_current_a"].to_numpy()
    integrate = getattr(np, "trapezoid", None) or np.trapz
    span = time[-1] - time[0]
    p_out = float(integrate(vout * vout / load_resistance_ohm, time) / span)
    p_in = float(integrate(window["vin_v"].to_numpy() * iin, time) / span)
    return {
        "vout_mean_v": float(integrate(vout, time) / span),
        "vout_ripple_vpp": float(vout.max() - vout.min()),
        "pout_w": p_out,
        "pin_w": p_in,
        "efficiency_pct": p_out / p_in * 100.0 if p_in > 0 else float("nan"),
        "input_current_mean_a": float(np.mean(iin)),
        "data_source": "spice_simulation",
    }
