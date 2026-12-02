"""解析损耗与一维电热模型测试。"""

from __future__ import annotations

import math

import pytest

from hardware.loss import (
    LossInputs,
    derating_comparison,
    max_load_for_temperature,
    solve_electrothermal,
    sweep_load,
)


def test_nominal_efficiency_is_physical():
    result = solve_electrothermal(LossInputs(vin_v=12.0, iout_a=2.0, ambient_c=25.0))
    assert 0.85 < result["efficiency_pct"] / 100.0 < 1.0
    assert result["pout_w"] == pytest.approx(10.0)
    assert result["total_loss_w"] > 0.5
    assert result["iterations"] <= 60
    components = [
        result["mosfet_conduction_w"], result["mosfet_switching_w"], result["diode_w"],
        result["inductor_dcr_w"], result["controller_w"],
    ]
    assert all(value >= 0 for value in components)
    assert sum(components) <= result["total_loss_w"] + 1e-9


def test_temperature_effects_are_directionally_correct():
    cold = solve_electrothermal(LossInputs(iout_a=2.0, ambient_c=25.0))
    hot = solve_electrothermal(LossInputs(iout_a=2.0, ambient_c=85.0))
    # 铜/硅电阻随温度上升，肖特基正向压降随温度下降
    assert hot["inductor_dcr_w"] > cold["inductor_dcr_w"]
    assert hot["mosfet_conduction_w"] > cold["mosfet_conduction_w"]
    assert hot["diode_w"] < cold["diode_w"]
    assert hot["tj_q1_c"] > cold["tj_q1_c"]
    assert abs(hot["efficiency_pct"] - cold["efficiency_pct"]) < 1.5


def test_light_load_is_less_efficient():
    light = solve_electrothermal(LossInputs(iout_a=0.2, ambient_c=25.0))
    full = solve_electrothermal(LossInputs(iout_a=2.0, ambient_c=25.0))
    assert light["efficiency_pct"] < full["efficiency_pct"]


def test_max_load_decreases_with_ambient():
    loads = [max_load_for_temperature(t)["max_load_a"] for t in (25, 65, 85, 105)]
    assert all(a >= b - 1e-9 for a, b in zip(loads, loads[1:]))
    assert loads[0] > 2.0
    assert loads[-1] < 2.0


def test_derating_reduces_max_load():
    rows = derating_comparison(85.0)
    absolute = next(row for row in rows if row["case"] == "absolute_max_150c")
    derated = next(row for row in rows if row["case"] == "derated_125c")
    assert derated["max_load_a"] <= absolute["max_load_a"]


def test_loss_inputs_validate():
    with pytest.raises(ValueError):
        LossInputs(iout_a=0.0)
    with pytest.raises(ValueError):
        LossInputs(vin_v=-1.0)
    with pytest.raises(ValueError):
        LossInputs(ambient_c=math.nan)


def test_sweep_monotonic_load_count():
    rows = sweep_load()
    assert len(rows) == 25
    assert all(math.isfinite(row["efficiency_pct"]) for row in rows)
