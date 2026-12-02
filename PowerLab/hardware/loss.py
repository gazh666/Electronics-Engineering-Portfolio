"""器件级损耗与简化电热耦合分析。

模型性质
--------
- 输入参数来自 :mod:`hardware.design` 中标注的数据手册值。
- 所有结果标签为 ``analytical_model``，不是 ngspice 波形，也不是硬件测温。
- 热模型是「单热阻 RθJA + 环境温度」的一维集总模型，不代表 PCB 三维热场。
- 磁芯损耗：现有厂商页面未提供可引用的 Steinmetz 参数与磁芯体积，因此
  基线中不计入，只在敏感性分析里给出 0–50 mW 的假设区间。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from .design import (
    CIN_RMS_A,
    CONTROLLER_IQ_A,
    COUT_RMS_A,
    DCR_OHM,
    DESIGN,
    DIODE_RTH_JA,
    DIODE_VF_1A,
    DIODE_VF_2A,
    ESR_OHM,
    MOSFET_RTH_JA,
    PCB_COPPER_LOSS_W,
    QG_NC,
    RD_ON_25C,
    RD_ON_TEMP_COEFF,
    TF_S,
    TR_S,
    design_calculations,
)

#: 二极管正向压降线性模型：VF = VF0 + RF * IF
DIODE_RF_OHM = (DIODE_VF_2A - DIODE_VF_1A) / 1.0
DIODE_VF0_V = DIODE_VF_1A - DIODE_RF_OHM * 1.0
COPPER_TEMPCO_PER_C = 0.0039
DIODE_VF_TEMPCO_V_PER_C = -0.002


@dataclass(frozen=True)
class LossInputs:
    vin_v: float = 12.0
    iout_a: float = 2.0
    ambient_c: float = 25.0
    fsw_hz: float = 100_000.0

    def __post_init__(self) -> None:
        for name in ("vin_v", "iout_a", "fsw_hz"):
            if not np.isfinite(getattr(self, name)) or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive and finite")
        if not np.isfinite(self.ambient_c):
            raise ValueError("ambient_c must be finite")

    @property
    def duty(self) -> float:
        calc = design_calculations(DESIGN)
        base = calc["duty_loss_included"]
        scale = (DESIGN.vin_nom_v + DIODE_VF_2A) / (self.vin_v + DIODE_VF_2A)
        return float(min(max(base * scale, 0.02), 0.95))


def rds_on_at(temp_c: float) -> float:
    """MOSFET Rds(on) 温度修正（线性近似，0.35%/°C）。"""
    return RD_ON_25C * (1.0 + RD_ON_TEMP_COEFF * (temp_c - 25.0))


def dcr_at(temp_c: float) -> float:
    return DCR_OHM * (1.0 + COPPER_TEMPCO_PER_C * (temp_c - 25.0))


def _losses_at(inputs: LossInputs, tj_q1: float, tj_d1: float, t_l: float) -> dict[str, float]:
    duty = inputs.duty
    iout = inputs.iout_a
    rds = rds_on_at(tj_q1)
    # 高侧开关电流有效值
    i_rms_hs = iout * np.sqrt(duty)
    p_cond = i_rms_hs**2 * rds
    # 开关损耗：线性近似 0.5*Vin*Iout*(tr+tf)*f + 栅极驱动损耗
    p_sw = 0.5 * inputs.vin_v * iout * (TR_S + TF_S) * inputs.fsw_hz
    p_gate = QG_NC * 1e-9 * 10.0 * inputs.fsw_hz
    # 二极管
    i_d = iout * (1.0 - duty)
    vf = DIODE_VF0_V + DIODE_RF_OHM * i_d + DIODE_VF_TEMPCO_V_PER_C * (tj_d1 - 25.0)
    vf = max(vf, 0.05)
    p_diode = vf * i_d
    # 电感
    delta_il = (inputs.vin_v - DESIGN.vout_v) * duty / (47e-6 * inputs.fsw_hz)
    i_rms_l = np.sqrt(iout**2 + delta_il**2 / 12.0)
    p_dcr = i_rms_l**2 * dcr_at(t_l)
    # 电容 ESR
    p_cout = COUT_RMS_A**2 * ESR_OHM
    p_cin = CIN_RMS_A**2 * 0.002
    # 控制器
    p_ctrl = inputs.vin_v * CONTROLLER_IQ_A
    p_pcb = PCB_COPPER_LOSS_W
    total = p_cond + p_sw + p_gate + p_diode + p_dcr + p_cout + p_cin + p_ctrl + p_pcb
    return {
        "mosfet_conduction_w": p_cond,
        "mosfet_switching_w": p_sw,
        "gate_drive_w": p_gate,
        "diode_w": p_diode,
        "inductor_dcr_w": p_dcr,
        "inductor_core_w": 0.0,
        "output_cap_esr_w": p_cout,
        "input_cap_esr_w": p_cin,
        "controller_w": p_ctrl,
        "pcb_copper_w": p_pcb,
        "total_loss_w": total,
    }


def solve_electrothermal(inputs: LossInputs, *, max_iterations: int = 60, tol_c: float = 0.01) -> dict[str, Any]:
    """迭代求解结温与损耗。返回损耗分解与温度。"""
    tj_q1 = inputs.ambient_c
    tj_d1 = inputs.ambient_c
    t_l = inputs.ambient_c
    history: list[dict[str, float]] = []
    losses: dict[str, float] = {}
    for _ in range(max_iterations):
        losses = _losses_at(inputs, tj_q1, tj_d1, t_l)
        new_q1 = inputs.ambient_c + losses["mosfet_conduction_w"] * MOSFET_RTH_JA
        new_d1 = inputs.ambient_c + losses["diode_w"] * DIODE_RTH_JA
        # 电感温升按厂商 Irms 定义估算：40 °C @ 2.9 A
        new_l = inputs.ambient_c + 40.0 * (inputs.iout_a / 2.9) ** 2
        history.append({"tj_q1_c": new_q1, "tj_d1_c": new_d1, "t_l_c": new_l})
        converged = max(abs(new_q1 - tj_q1), abs(new_d1 - tj_d1), abs(new_l - t_l)) < tol_c
        tj_q1, tj_d1, t_l = new_q1, new_d1, new_l
        if converged:
            break
    pout = DESIGN.vout_v * inputs.iout_a
    pin = pout + losses["total_loss_w"]
    result = {
        "vin_v": inputs.vin_v,
        "iout_a": inputs.iout_a,
        "ambient_c": inputs.ambient_c,
        "duty": inputs.duty,
        "pout_w": pout,
        "pin_w": pin,
        "efficiency_pct": pout / pin * 100.0 if pin > 0 else 0.0,
        "tj_q1_c": tj_q1,
        "tj_d1_c": tj_d1,
        "inductor_temp_c": t_l,
        "iterations": len(history),
        **losses,
        "data_source": "analytical_model",
        "note": "一维 Rθ 集总热模型；不是测温、不是三维热仿真",
    }
    return result


def sweep_load(vin_v: float = 12.0, ambient_c: float = 25.0) -> list[dict[str, Any]]:
    loads = np.round(np.arange(0.1, 2.51, 0.1), 3)
    return [solve_electrothermal(LossInputs(vin_v=vin_v, iout_a=float(i), ambient_c=ambient_c)) for i in loads]


def sweep_ambient(vin_v: float = 12.0, iout_a: float = 2.0) -> list[dict[str, Any]]:
    return [
        solve_electrothermal(LossInputs(vin_v=vin_v, iout_a=iout_a, ambient_c=float(t)))
        for t in range(-40, 106, 5)
    ]


def sweep_line(iout_a: float = 2.0, ambient_c: float = 25.0) -> list[dict[str, Any]]:
    return [
        solve_electrothermal(LossInputs(vin_v=float(v), iout_a=iout_a, ambient_c=ambient_c))
        for v in (9.0, 10.8, 12.0, 14.4, 16.0)
    ]


def max_load_for_temperature(
    ambient_c: float,
    *,
    tj_limit_c: float = 125.0,
    inductor_limit_c: float = 125.0,
    vin_v: float = 12.0,
) -> dict[str, Any]:
    """二分搜索满足 Tj 与电感温度上限的最大负载。"""
    lo, hi = 0.1, 3.0
    limiting = "none"
    for _ in range(40):
        mid = (lo + hi) / 2.0
        result = solve_electrothermal(LossInputs(vin_v=vin_v, iout_a=mid, ambient_c=ambient_c))
        ok = (
            result["tj_q1_c"] <= tj_limit_c
            and result["tj_d1_c"] <= tj_limit_c
            and result["inductor_temp_c"] <= inductor_limit_c
        )
        if ok:
            lo = mid
        else:
            hi = mid
    final = solve_electrothermal(LossInputs(vin_v=vin_v, iout_a=lo, ambient_c=ambient_c))
    if final["tj_q1_c"] >= max(final["tj_d1_c"], final["inductor_temp_c"]):
        limiting = "Q1"
    elif final["tj_d1_c"] >= final["inductor_temp_c"]:
        limiting = "D1"
    else:
        limiting = "L1"
    return {
        "ambient_c": ambient_c,
        "max_load_a": lo,
        "limiting_device": limiting,
        "tj_q1_c": final["tj_q1_c"],
        "tj_d1_c": final["tj_d1_c"],
        "inductor_temp_c": final["inductor_temp_c"],
        "data_source": "analytical_model",
    }


def derating_comparison(ambient_c: float = 85.0) -> list[dict[str, Any]]:
    """降额前后对比：默认 Rθ 与改善散热后的 Rθ。"""
    base = max_load_for_temperature(ambient_c, tj_limit_c=150.0, inductor_limit_c=150.0)
    derated = max_load_for_temperature(ambient_c, tj_limit_c=125.0, inductor_limit_c=125.0)
    return [
        {
            "case": "absolute_max_150c",
            "max_load_a": base["max_load_a"],
            "limiting_device": base["limiting_device"],
            "data_source": "analytical_model",
        },
        {
            "case": "derated_125c",
            "max_load_a": derated["max_load_a"],
            "limiting_device": derated["limiting_device"],
            "data_source": "analytical_model",
        },
    ]
