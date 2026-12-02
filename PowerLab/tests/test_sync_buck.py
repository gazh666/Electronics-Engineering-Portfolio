"""同步/非同步 Buck 电路构建与真实短时仿真测试。"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from circuits.behavioral_buck import build_behavioral_buck
from circuits.nonideal_config import load_nonideal_buck_config
from circuits.sync_buck import build_sync_buck
from simulations.behavioral_runner import efficiency_metrics, run_behavioral_buck


def test_sync_buck_netlist_contains_low_side_switch():
    config = load_nonideal_buck_config()
    circuit = build_sync_buck(config)
    netlist = str(circuit)
    assert "M1" in netlist
    assert "M2" in netlist
    assert "PWM_LS" in netlist


def test_sync_buck_rejects_excessive_dead_time():
    config = load_nonideal_buck_config()
    try:
        build_sync_buck(config, dead_time_s=config.period_s)
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("dead time above 10% of period must raise")


def test_behavioral_buck_topologies_build_distinct_netlists():
    config = load_nonideal_buck_config()
    sync = str(build_behavioral_buck(config, synchronous=True))
    async_ = str(build_behavioral_buck(config, synchronous=False))
    assert "S2" in sync
    assert "D_FREE" in async_
    assert "S2" not in async_


def test_behavioral_sync_buck_short_transient_is_physical():
    config = load_nonideal_buck_config()
    result = run_behavioral_buck(
        config.with_duty(0.43),
        synchronous=True,
        end_time_s=1.0e-3,
        step_time_s=5.0e-8,
        max_step_time_s=5.0e-8,
    )
    data = result.data
    assert len(data) > 1000
    assert np.isfinite(data["out_v"]).all()
    assert data["out_v"].iloc[-1] > 1.0
    metrics = efficiency_metrics(
        data,
        load_resistance_ohm=config.load_resistance_ohm,
        period_s=config.period_s,
        cycles=8,
    )
    assert 0.0 < metrics["efficiency_pct"] < 100.0


def test_behavioral_async_buck_is_less_efficient_than_sync():
    config = load_nonideal_buck_config()
    sync = run_behavioral_buck(
        config.with_duty(0.42), synchronous=True,
        end_time_s=1.5e-3, step_time_s=5.0e-8, max_step_time_s=5.0e-8,
    )
    async_ = run_behavioral_buck(
        config.with_duty(0.45), synchronous=False,
        end_time_s=1.5e-3, step_time_s=5.0e-8, max_step_time_s=5.0e-8,
    )
    eta_sync = efficiency_metrics(
        sync.data, load_resistance_ohm=config.load_resistance_ohm,
        period_s=config.period_s, cycles=8,
    )["efficiency_pct"]
    eta_async = efficiency_metrics(
        async_.data, load_resistance_ohm=config.load_resistance_ohm,
        period_s=config.period_s, cycles=8,
    )["efficiency_pct"]
    assert eta_sync > eta_async
