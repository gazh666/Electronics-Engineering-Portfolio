"""仪器类别与 SCPI 能力清单。

验证状态
--------
- ``simulation_verified``：已在 PyVISA-sim 0.7.1 实测通过；
- ``manual_reference_required``：命令集来自通用 SCPI 习惯，尚未与具体型号
  编程手册逐条核对，禁止声明兼容；
- ``not_connected``：当前工作区没有该设备，未做任何通信验证。

任务要求“根据实际可获得的仪器编程手册核查 SCPI 命令”。当前工作区只有
电源/DMM/电子负载三台虚拟仪器的 YAML 与在 0.7.1 上的实测记录；示波器、
信号发生器、数字电桥、温度采集设备没有可获得的编程手册，因此只能标记为
``manual_reference_required``，不能声明已验证。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InstrumentCapability:
    kind: str
    display_name: str
    scpi_commands: tuple[str, ...]
    verification_status: str
    evidence: str
    note: str = ""


CATALOG: dict[str, InstrumentCapability] = {
    "power_supply": InstrumentCapability(
        kind="power_supply",
        display_name="可编程直流电源",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "*CLS",
            "VOLT",
            "VOLT?",
            "CURR",
            "CURR?",
            "OUTP",
            "OUTP?",
            "SYST:ERR?",
        ),
        verification_status="simulation_verified",
        evidence="configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测）",
        note="角色 psu -> PS001",
    ),
    "multimeter": InstrumentCapability(
        kind="multimeter",
        display_name="数字万用表",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "*CLS",
            "CONF:VOLT:DC",
            "CONF:CURR:DC",
            "MEAS:VOLT?",
            "MEAS:CURR?",
            "MEAS:RES?",
            "SYST:ERR?",
        ),
        verification_status="simulation_verified",
        evidence="configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测）",
        note="角色 dmm -> DMM001；MEAS 读数当前为 static_mock",
    ),
    "electronic_load": InstrumentCapability(
        kind="electronic_load",
        display_name="可编程电子负载",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "*CLS",
            "MODE",
            "MODE?",
            "CURR",
            "CURR?",
            "INP",
            "INP?",
            "SYST:ERR?",
        ),
        verification_status="simulation_verified",
        evidence="configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测）",
        note="角色 load -> LOAD001",
    ),
    "oscilloscope": InstrumentCapability(
        kind="oscilloscope",
        display_name="数字示波器",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "CHANnel<n>:SCALe",
            "CHANnel<n>:OFFSet",
            "TIMebase:SCALe",
            "TRIGger:MODE",
            "TRIGger:EDGE:SOURce",
            "TRIGger:EDGE:LEVel",
            "RUN",
            "STOP",
            "SINGle",
            "WAVeform:FORMat",
            "WAVeform:DATA?",
            "WAVeform:PREamble?",
            "SYST:ERR?",
        ),
        verification_status="manual_reference_required",
        evidence="通用 SCPI 示波器命令集；当前工作区无示波器编程手册与设备",
        note="禁止声明与任何具体型号兼容；接入前必须逐条核对手册",
    ),
    "signal_generator": InstrumentCapability(
        kind="signal_generator",
        display_name="信号发生器",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "SOURce:FUNCtion",
            "SOURce:FREQuency",
            "SOURce:VOLTage:LEVel",
            "OUTPut:STATe",
            "OUTPut:LOAD",
            "SYST:ERR?",
        ),
        verification_status="manual_reference_required",
        evidence="通用 SCPI 信号源命令集；无手册与设备",
        note="未验证",
    ),
    "lcr_meter": InstrumentCapability(
        kind="lcr_meter",
        display_name="数字电桥（LCR 表）",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "FUNCtion:IMPe",
            "FREQuency",
            "VOLTage:LEVel",
            "FETCh?",
            "SYST:ERR?",
        ),
        verification_status="manual_reference_required",
        evidence="通用 SCPI LCR 命令集；无手册与设备",
        note="未验证",
    ),
    "temperature": InstrumentCapability(
        kind="temperature",
        display_name="温度采集设备",
        scpi_commands=(
            "*IDN?",
            "*RST",
            "CONF:TEMP",
            "MEAS:TEMP?",
            "SENS:TEMP:TRAN",
            "SYST:ERR?",
        ),
        verification_status="manual_reference_required",
        evidence="通用 SCPI 温度采集命令集；无手册与设备",
        note="未验证",
    ),
}


def capability(kind: str) -> InstrumentCapability:
    if kind not in CATALOG:
        raise KeyError(f"未知仪器类别: {kind}")
    return CATALOG[kind]


def verified_kinds() -> tuple[str, ...]:
    return tuple(
        kind
        for kind, item in CATALOG.items()
        if item.verification_status == "simulation_verified"
    )
