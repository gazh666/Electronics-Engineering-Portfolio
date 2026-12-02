"""同步 Buck 对照电路（教学等效模型）。

拓扑::

    VIN ── VDSENSE ── drain ── M1(HS) ── sw ── VLSENSE ── L ── DCR ── out
                                        │                              │
                                        ├── M2(LS) ── GND              ├── RLOAD
                                        │                              │
                                      LSENSE                         CSENSE ── ESR ── C

与 :mod:`circuits.nonideal_buck` 的 Model E 使用同一套教学 NMOS 参数，
唯一区别是用低侧 MOSFET 代替肖特基二极管，因此两者差异只反映「同步整流
与非同步整流」的拓扑差别，不是真实器件对比。

高侧 M1 使用浮动驱动（源极接 sw），低侧 M2 使用对地驱动，并留出死区。
"""

from __future__ import annotations

from dataclasses import replace

from PySpice.Spice.Netlist import Circuit

from .gate_driver import add_floating_gate_driver, add_ground_referenced_gate_drive
from .mosfet_models import add_educational_nmos, add_mosfet_parasitic_capacitors
from .nonideal_config import NonidealBuckConfig
from .passive_models import add_capacitor_with_esr, add_inductor_with_dcr
from .pwm import PWMParameters

NODE_INPUT = "vin"
NODE_DRAIN = "drain"
NODE_SWITCH = "sw"
NODE_GATE_HS = "gate_hs"
NODE_GATE_LS = "gate_ls"
NODE_DRIVE_HS = "drv_hs"
NODE_INDUCTOR = "lx"
NODE_DCR = "l_dcr"
NODE_OUTPUT = "out"
NODE_CAP_ESR = "c_esr"
NODE_CAP_INTERNAL = "cap_internal"

DEFAULT_DEAD_TIME_S = 200e-9


def _low_side_pwm(config: NonidealBuckConfig, dead_time_s: float) -> PWMParameters:
    period = config.period_s
    duty = 1.0 - config.duty_cycle
    on_time = duty * period - 2.0 * dead_time_s
    if on_time <= 0:
        raise ValueError("dead time is too large for the low-side on-time")
    effective_duty = on_time / period
    return PWMParameters(
        frequency_hz=config.switching_frequency_hz,
        duty_cycle=effective_duty,
        low_voltage_v=config.gate_driver.low_voltage_v,
        high_voltage_v=config.gate_driver.drive_voltage_v,
        rise_time_s=config.gate_driver.rise_time_s,
        fall_time_s=config.gate_driver.fall_time_s,
        delay_s=config.gate_driver.delay_s + config.duty_cycle * period + dead_time_s,
    )


def build_sync_buck(
    config: NonidealBuckConfig,
    *,
    dead_time_s: float = DEFAULT_DEAD_TIME_S,
    title: str = "PowerLab Synchronous Buck (educational)",
) -> Circuit:
    """构建同步 Buck 教学电路（不执行仿真）。"""
    if not isinstance(config, NonidealBuckConfig):
        raise ValueError("config must be NonidealBuckConfig")
    if not 0.0 < dead_time_s < 0.1 * config.period_s:
        raise ValueError("dead_time_s must be positive and below 10% of the period")

    circuit = Circuit(title)
    circuit.V("IN", NODE_INPUT, circuit.gnd, config.input_voltage_v)
    circuit.V("DSENSE", NODE_INPUT, NODE_DRAIN, 0.0)

    add_educational_nmos(
        circuit, config.mosfet, NODE_DRAIN, NODE_GATE_HS, NODE_SWITCH,
        name="1", model_name="NMOS_EDU_HS",
    )
    add_mosfet_parasitic_capacitors(
        circuit, config.mosfet, NODE_DRAIN, NODE_GATE_HS, NODE_SWITCH
    )
    add_floating_gate_driver(
        circuit,
        config.pwm,
        config.gate_driver,
        source_node=NODE_SWITCH,
        gate_node=NODE_GATE_HS,
        drive_node=NODE_DRIVE_HS,
    )

    # 低侧 MOSFET：漏极接 sw，源极/体端接地，体二极管方向正确。
    add_educational_nmos(
        circuit, config.mosfet, NODE_SWITCH, NODE_GATE_LS, circuit.gnd,
        name="2", model_name="NMOS_EDU_LS",
    )
    add_ground_referenced_gate_drive(
        circuit, _low_side_pwm(config, dead_time_s), NODE_GATE_LS, name="PWM_LS"
    )

    circuit.V("LSENSE", NODE_SWITCH, NODE_INDUCTOR, 0.0)
    # 高阻泄放：为开关节点提供直流路径，避免两管同时关断时节点悬浮导致不收敛。
    # 10 kΩ 在 12 V 下仅 1.2 mA，对效率影响约 14 mW，不作为真实负载。
    circuit.R("SWBLEED", NODE_SWITCH, circuit.gnd, 10e3)
    add_inductor_with_dcr(
        circuit, config.inductor, NODE_INDUCTOR, NODE_OUTPUT, internal_node=NODE_DCR
    )
    circuit.V("CSENSE", NODE_OUTPUT, NODE_CAP_ESR, 0.0)
    add_capacitor_with_esr(
        circuit,
        config.capacitor,
        NODE_CAP_ESR,
        circuit.gnd,
        internal_node=NODE_CAP_INTERNAL,
    )
    circuit.R("LOAD", NODE_OUTPUT, circuit.gnd, config.load_resistance_ohm)
    return circuit


def with_duty(config: NonidealBuckConfig, duty_cycle: float) -> NonidealBuckConfig:
    return replace(config, duty_cycle=float(duty_cycle))
