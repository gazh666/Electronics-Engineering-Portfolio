"""行为级同步/非同步 Buck 对照电路。

为什么需要这个模块
------------------
:mod:`circuits.sync_buck` 用两个 Level-1 MOSFET 构建同步 Buck，在 100 kHz、
毫秒级瞬态下 ngspice 反复出现 ``Timestep too small ... gate_hs / m2``，
无法稳定完成对比。为了得到可运行的拓扑对照，这里用 ngspice 电压控制开关
（S 元件，RON=20 mΩ）代替 MOSFET：

- 同步：高侧 S1 + 低侧 S2
- 非同步：高侧 S1 + 肖特基二极管 D1（教学二极管模型）

**模型边界**：S 元件只包含导通电阻，不含栅极电荷、开关损耗、结电容与体二极管
反向恢复。因此本对照只比较「续流路径」的导通损耗差异，效率绝对值高于
:mod:`circuits.nonideal_buck` 的 Model E，不能与历史 94.89% 直接比较。
"""

from __future__ import annotations

from dataclasses import dataclass

from PySpice.Spice.Netlist import Circuit

from .nonideal_config import NonidealBuckConfig

NODE_INPUT = "vin"
NODE_INPUT_SW = "vin_sw"
NODE_SWITCH = "sw"
NODE_LX = "lx"
NODE_DCR = "l_dcr"
NODE_OUTPUT = "out"
NODE_CAP_ESR = "c_esr"
NODE_CAP_INTERNAL = "cap_internal"

HS_RON_OHM = 0.020
LS_RON_OHM = 0.020


@dataclass(frozen=True)
class BehavioralResultMeta:
    synchronous: bool
    dead_time_s: float


def _pulse(
    circuit: Circuit,
    name: str,
    node: str,
    *,
    delay_s: float,
    width_s: float,
    period_s: float,
    rise_s: float = 100e-9,
    fall_s: float = 100e-9,
) -> None:
    source = circuit.PulseVoltageSource(
        name,
        node,
        circuit.gnd,
        initial_value=0.0,
        pulsed_value=10.0,
        pulse_width=width_s,
        period=period_s,
        delay_time=delay_s,
        rise_time=rise_s,
        fall_time=fall_s,
    )


def build_behavioral_buck(
    config: NonidealBuckConfig,
    *,
    synchronous: bool,
    dead_time_s: float = 200e-9,
    title: str = "PowerLab behavioral buck",
) -> Circuit:
    if not isinstance(config, NonidealBuckConfig):
        raise ValueError("config must be NonidealBuckConfig")
    period = config.period_s
    duty = config.duty_cycle
    if not 0.05 < duty < 0.95:
        raise ValueError("duty_cycle out of range")
    if not 0 < dead_time_s < 0.05 * period:
        raise ValueError("dead_time_s out of range")

    circuit = Circuit(title)
    circuit.V("IN", NODE_INPUT, circuit.gnd, config.input_voltage_v)
    circuit.V("DSENSE", NODE_INPUT, NODE_INPUT_SW, 0.0)

    # 电压控制开关：RON 代表 MOSFET 导通电阻，ROFF 提供关断隔离。
    circuit.raw_spice += (
        f".model SW_HS SW (RON={HS_RON_OHM} ROFF=1e6 VT=5 VH=0.2)\n"
        f".model SW_LS SW (RON={LS_RON_OHM} ROFF=1e6 VT=5 VH=0.2)\n"
    )
    circuit.raw_spice += f"S1 {NODE_INPUT_SW} {NODE_SWITCH} gate_hs 0 SW_HS\n"
    _pulse(
        circuit, "PWM_HS", "gate_hs",
        delay_s=config.gate_driver.delay_s,
        width_s=duty * period - 2e-9,
        period_s=period,
    )

    diode = config.diode
    circuit.raw_spice += (
        f".model D_FREE D (IS={diode.saturation_current_a} N={diode.ideality_factor} "
        f"RS={diode.series_resistance_ohm} CJO={diode.junction_capacitance_f} "
        f"VJ={diode.junction_potential_v} M={diode.grading_coefficient} TT={diode.transit_time_s})\n"
    )
    if synchronous:
        circuit.raw_spice += f"S2 {NODE_SWITCH} 0 gate_ls 0 SW_LS\n"
        # 低侧开关的体二极管：死区期间为电感电流提供续流路径，否则会因断流产生
        # 数十 kV 的数值尖峰。真实同步 Buck 同样依赖体二极管度过死区。
        circuit.raw_spice += f"D2 0 {NODE_SWITCH} D_FREE\n"
        _pulse(
            circuit, "PWM_LS", "gate_ls",
            delay_s=config.gate_driver.delay_s + duty * period + dead_time_s,
            width_s=(1.0 - duty) * period - 2.0 * dead_time_s - 2e-9,
            period_s=period,
        )
    else:
        circuit.raw_spice += f"D1 0 {NODE_SWITCH} D_FREE\n"

    circuit.V("LSENSE", NODE_SWITCH, NODE_LX, 0.0)
    circuit.L("1", NODE_LX, NODE_DCR, config.inductor.inductance_h)
    circuit.R("DCR", NODE_DCR, NODE_OUTPUT, config.inductor.dcr_ohm)
    circuit.V("CSENSE", NODE_OUTPUT, NODE_CAP_ESR, 0.0)
    circuit.R("ESR", NODE_CAP_ESR, NODE_CAP_INTERNAL, config.capacitor.esr_ohm)
    circuit.C("1", NODE_CAP_INTERNAL, circuit.gnd, config.capacitor.capacitance_f)
    circuit.R("LOAD", NODE_OUTPUT, circuit.gnd, config.load_resistance_ohm)
    return circuit
