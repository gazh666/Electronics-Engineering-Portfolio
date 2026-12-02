"""车载低压 Buck 参考设计规格、器件数据库与降额规则。

设计对象：12 V 标称（9–16 V）输入、5 V/2 A 输出、100 kHz 非同步 Buck，
控制器采用 TI TPS40200（高侧 P 沟道 MOSFET 驱动）。

重要边界
--------
- 本模块中的器件参数来自原厂数据手册或厂商产品页，标明了证据等级。
- ``GRAPHICAL_ESTIMATE`` 表示从数据手册曲线目视读取，不是表格标称值。
- ``NOT_VERIFIED`` 表示尚未取得可引用的原始页码/行，不得当作已验证参数。
- 所有设计计算是解析工程估算，不是硬件实测，也不是 SPICE 结果。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

#: 证据等级
VERIFIED = "VERIFIED_DATASHEET"
VENDOR = "VENDOR_PAGE"
GRAPHICAL = "GRAPHICAL_ESTIMATE"
NOT_VERIFIED = "NOT_VERIFIED"


@dataclass(frozen=True)
class DesignSpec:
    """电气与热设计规格（项目自定，不是车规量产规格）。"""

    name: str = "12V-5V/2A automotive auxiliary buck (engineering reference)"
    vin_min_v: float = 9.0
    vin_nom_v: float = 12.0
    vin_max_v: float = 16.0
    vout_v: float = 5.0
    iout_max_a: float = 2.0
    iout_min_a: float = 0.0
    fsw_hz: float = 100_000.0
    vout_tolerance_pct: float = 5.0
    vout_ripple_max_v: float = 0.050
    efficiency_target_pct: float = 88.0
    ambient_min_c: float = -40.0
    ambient_max_c: float = 85.0
    tj_max_c: float = 125.0
    isolation: str = "non-isolated"
    qualification_note: str = (
        "engineering reference only; not an AEC-Q100/Q200 qualified product, "
        "no ISO 16750 / ISO 7637-2 validation performed"
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "input_voltage_v": [self.vin_min_v, self.vin_nom_v, self.vin_max_v],
            "output_voltage_v": self.vout_v,
            "output_current_a": self.iout_max_a,
            "switching_frequency_hz": self.fsw_hz,
            "vout_tolerance_pct": self.vout_tolerance_pct,
            "vout_ripple_max_v": self.vout_ripple_max_v,
            "efficiency_target_pct": self.efficiency_target_pct,
            "ambient_c": [self.ambient_min_c, self.ambient_max_c],
            "tj_max_c": self.tj_max_c,
            "isolation": self.isolation,
            "qualification_note": self.qualification_note,
            "data_source": "analytical_model",
        }


@dataclass(frozen=True)
class Thermal:
    """封装热阻。rth_ja 为空表示没有可引用的结到环境热阻。"""

    rth_ja_c_per_w: float | None = None
    rth_jc_c_per_w: float | None = None
    rth_ja_note: str = ""
    board_area_note: str = ""


@dataclass(frozen=True)
class DeratingRule:
    """单条降额规则。"""

    parameter: str
    limit_ratio: float
    basis: str
    note: str = ""


@dataclass(frozen=True)
class Component:
    """一个真实器件条目。"""

    ref: str
    category: str
    part_number: str
    manufacturer: str
    description: str
    package: str
    qty: int
    datasheet_doc: str
    datasheet_revision: str
    datasheet_url: str
    datasheet_page_note: str
    evidence: str
    ratings: dict[str, float | str] = field(default_factory=dict)
    operating: dict[str, float | str] = field(default_factory=dict)
    thermal: Thermal = field(default_factory=Thermal)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ref": self.ref,
            "category": self.category,
            "part_number": self.part_number,
            "manufacturer": self.manufacturer,
            "description": self.description,
            "package": self.package,
            "qty": self.qty,
            "datasheet": {
                "document": self.datasheet_doc,
                "revision": self.datasheet_revision,
                "url": self.datasheet_url,
                "page_note": self.datasheet_page_note,
                "evidence_level": self.evidence,
            },
            "ratings": dict(self.ratings),
            "operating": dict(self.operating),
            "thermal": {
                "rth_ja_c_per_w": self.thermal.rth_ja_c_per_w,
                "rth_jc_c_per_w": self.thermal.rth_jc_c_per_w,
                "rth_ja_note": self.thermal.rth_ja_note,
                "board_area_note": self.thermal.board_area_note,
            },
            "notes": self.notes,
        }


# ---------------------------------------------------------------- components
#: 关键设计参数（用于损耗/热分析）。数值来源见各器件条目。
DESIGN = DesignSpec()

#: 设计使用的无源参数。器件标称值与小信号模型参数分开记录。
L_H = 47e-6
DCR_OHM = 72.3e-3
COUT_F = 660e-6      # 2 x 330 uF 并联
ESR_OHM = 7e-3       # 2 x 14 mOhm 并联
CIN_F_EFFECTIVE = 44e-6  # 2 x 47 uF X7R，12 V 直流偏压后约 -50%
RD_ON_25C = 8e-3       # DMP3010LK3 VGS=-10 V 最大值
RD_ON_TEMP_COEFF = 0.0035  # 每 °C 相对增量（约 1.35x @100 °C，见手册 Fig.5/6）
QG_NC = 60.0           # 数据手册 Fig.11 曲线目视读取，非表格值
TR_S = 50e-9           # 驱动能力与栅荷估算的设计值
TF_S = 50e-9
DIODE_VF_2A = 0.45     # SBR2A40P1 typ @2 A
DIODE_VF_1A = 0.38
DIODE_RTH_JA = 100.0   # PowerDI123 无铜箔参考值（估算，NOT_VERIFIED）
MOSFET_RTH_JA = 72.0   # DMP3010LK3 数据手册 Fig.12/14
CONTROLLER_IQ_A = 1.5e-3
PCB_COPPER_LOSS_W = 0.020
COUT_RMS_A = 0.25
CIN_RMS_A = 0.995


PRIMARY_BOM: tuple[Component, ...] = (
    Component(
        ref="U1",
        category="PWM 控制器",
        part_number="TPS40200DR",
        manufacturer="Texas Instruments",
        description="4.5–52 V 宽输入非同步 Buck 控制器，内置 200 mA 高侧 P-FET 驱动器",
        package="SOIC-8 (D)",
        qty=1,
        datasheet_doc="SLUS659G",
        datasheet_revision="FEB 2006 – rev. NOV 2014",
        datasheet_url="https://www.ti.com/document-viewer/TPS40200/datasheet",
        datasheet_page_note="特性表与 8.2 节应用设计（PDF 页码未逐页核对）",
        evidence=VERIFIED,
        ratings={
            "vin_min_v": 4.5,
            "vin_max_v": 52.0,
            "fsw_min_hz": 35_000.0,
            "fsw_max_hz": 500_000.0,
            "vref_v": 0.7,
            "vref_accuracy_pct": 1.0,
            "driver_current_ma": 200.0,
            "uvlo_v": 4.25,
        },
        operating={"vin_v": 12.0, "fsw_hz": 100_000.0, "vref_v": 0.7},
        notes="官方 8–16 V→5 V/2.5 A 参考设计报告效率约 94%（手册 8.2.1 节，非本板实测）。",
    ),
    Component(
        ref="Q1",
        category="主开关 MOSFET",
        part_number="DMP3010LK3Q-13",
        manufacturer="Diodes Incorporated",
        description="30 V P 沟道增强型 MOSFET，AEC-Q101",
        package="TO-252 (DPAK)",
        qty=1,
        datasheet_doc="DS35716",
        datasheet_revision="Rev. 5-2, JUL 2013",
        datasheet_url="https://www.mouser.com/datasheet/2/115/DMP3010LK3-219280.pdf",
        datasheet_page_note="第 1 页产品摘要；第 5 页热阻 Figure 12/14；第 4 页 Figure 11 栅荷曲线",
        evidence=VERIFIED,
        ratings={
            "vds_v": -30.0,
            "id_25c_a": -17.0,
            "rds_on_10v_mohm": 8.0,
            "rds_on_4v5_mohm": 10.2,
            "vgs_th_min_v": -1.1,
            "vgs_th_max_v": -2.1,
            "vgss_v": 20.0,
            "aec_q101": "yes",
        },
        operating={"vds_max_v": 16.0, "id_peak_a": 2.4, "vgs_drive_v": 10.0},
        thermal=Thermal(
            rth_ja_c_per_w=72.0,
            rth_ja_note="数据手册 Figure 12/14 单脉冲 RθJA = 72 °C/W",
            board_area_note="实际 RθJA 随铜箔面积变化，72 °C/W 为手册参考条件",
        ),
        notes="Qg 无表格值，Figure 11 曲线目视约 60 nC，已标注为 GRAPHICAL_ESTIMATE。",
    ),
    Component(
        ref="D1",
        category="续流二极管",
        part_number="SBR2A40P1Q-7",
        manufacturer="Diodes Incorporated",
        description="40 V / 2 A Super Barrier Rectifier，AEC-Q101",
        package="PowerDI123",
        qty=1,
        datasheet_doc="SBR2A40P1",
        datasheet_revision="Rev. 2010-04",
        datasheet_url="https://www.mouser.com/ds/2/115/SBR2A40P1-93859.pdf",
        datasheet_page_note="第 1–2 页最大额定值与正向压降表（页码未逐页核对）",
        evidence=VERIFIED,
        ratings={
            "vr_v": 40.0,
            "if_avg_a": 2.0,
            "ifsm_a": 50.0,
            "vf_1a_v": 0.38,
            "vf_2a_v": 0.45,
            "vf_2a_max_v": 0.50,
        },
        operating={"vr_max_v": 16.0, "if_avg_a": 1.12, "if_peak_a": 2.4},
        thermal=Thermal(
            rth_ja_c_per_w=100.0,
            rth_ja_note="PowerDI123 无铜箔估算值，数据手册未提取到 RθJA 表格",
            board_area_note="PowerDI123 需要 ≥100 mm² 铜箔散热",
        ),
        notes="RθJA=100 °C/W 为保守估算（NOT_VERIFIED），热分析已给出敏感性。",
    ),
    Component(
        ref="L1",
        category="功率电感",
        part_number="MSS1278T-473MLD",
        manufacturer="Coilcraft",
        description="47 µH ±20% 屏蔽功率电感，AEC-Q200 Grade 1",
        package="12.5 × 12.5 × 8.0 mm SMT",
        qty=1,
        datasheet_doc="MSS1278T series",
        datasheet_revision="厂商产品页（2026-12 访问）",
        datasheet_url="https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/mss-mos/mss1278t/mss1278t-473/",
        datasheet_page_note="厂商规格表：47 µH / DCR / Isat / Irms 行",
        evidence=VENDOR,
        ratings={
            "inductance_uh": 47.0,
            "tolerance_pct": 20.0,
            "dcr_typ_ohm": 72.3e-3,
            "dcr_max_ohm": 80.4e-3,
            "isat_10pct_a": 4.8,
            "irms_20c_rise_a": 2.0,
            "irms_40c_rise_a": 2.9,
            "srf_mhz": 7.5,
            "aec_q200": "Grade 1 (-40..125 °C)",
        },
        operating={"i_dc_a": 2.0, "i_peak_a": 2.34, "i_rms_a": 2.02},
        thermal=Thermal(
            rth_ja_note="Irms 定义为 20/40 °C 温升电流，未给出 Rθ 数值",
        ),
        notes="40 °C 温升电流 2.9 A 对应 85 °C 环境时器件约 125 °C，需实测确认。",
    ),
    Component(
        ref="CIN1,CIN2",
        category="输入电容",
        part_number="GRM32ER71E476KA12L",
        manufacturer="Murata",
        description="47 µF 25 V X7R 1210 陶瓷电容（2 并联）",
        package="1210",
        qty=2,
        datasheet_doc="GRM32ER71E476KA12L",
        datasheet_revision="厂商目录（未取得完整 PDF 页码）",
        datasheet_url="https://www.murata.com/",
        datasheet_page_note="具体型号页未逐项核对",
        evidence=NOT_VERIFIED,
        ratings={
            "capacitance_uf": 47.0,
            "voltage_v": 25.0,
            "dielectric": "X7R",
            "tolerance_pct": 10.0,
        },
        operating={"vdc_v": 16.0, "effective_cap_uf": 22.0},
        notes="12 V 直流偏压下有效容量约降 50%，已按 44 µF 总量计算输入纹波。",
    ),
    Component(
        ref="COUT1,COUT2",
        category="输出电容",
        part_number="25SEPF330M",
        manufacturer="Panasonic",
        description="330 µF 25 V 导电聚合物铝固体电容（2 并联）",
        package="径向 6.3 × 6.0 mm",
        qty=2,
        datasheet_doc="SEPF series",
        datasheet_revision="AAB8000C250（页码未逐页核对）",
        datasheet_url="https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C250.pdf",
        datasheet_page_note="SEPF 系列规格表；ESR 与纹波电流行",
        evidence=VENDOR,
        ratings={
            "capacitance_uf": 330.0,
            "voltage_v": 25.0,
            "esr_mohm": 14.0,
            "ripple_current_ma": 2800.0,
            "temp_min_c": -55.0,
            "temp_max_c": 105.0,
        },
        operating={"vdc_v": 5.0, "ripple_current_rms_a": 0.18},
        notes="两只并联满足负载阶跃；ESR 并联后约 7 mΩ。需要 SMD 版本时选 25SVPF330M。",
    ),
    Component(
        ref="RFB1",
        category="反馈电阻（上）",
        part_number="TNPW080561K9BEEA",
        manufacturer="Vishay",
        description="61.9 kΩ 0.1% 25 ppm/°C 薄膜电阻",
        package="0805",
        qty=1,
        datasheet_doc="TNPW e3 series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.vishay.com/",
        datasheet_page_note="系列规格，具体型号页未核对",
        evidence=NOT_VERIFIED,
        ratings={"resistance_ohm": 61_900.0, "tolerance_pct": 0.1, "power_w": 0.125, "tempco_ppm_c": 25.0},
        operating={"voltage_v": 4.33, "power_w": 0.0003},
    ),
    Component(
        ref="RFB2",
        category="反馈电阻（下）",
        part_number="TNPW080510K0BEEA",
        manufacturer="Vishay",
        description="10.0 kΩ 0.1% 25 ppm/°C 薄膜电阻",
        package="0805",
        qty=1,
        datasheet_doc="TNPW e3 series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.vishay.com/",
        datasheet_page_note="系列规格，具体型号页未核对",
        evidence=NOT_VERIFIED,
        ratings={"resistance_ohm": 10_000.0, "tolerance_pct": 0.1, "power_w": 0.125, "tempco_ppm_c": 25.0},
        operating={"voltage_v": 0.7, "power_w": 0.00005},
    ),
    Component(
        ref="RCOMP,CCOMP,CCOMP2",
        category="补偿网络",
        part_number="RC0603FR-0710KL / C0603C103J5RAC / C0603C101J5RAC",
        manufacturer="Yageo / KEMET",
        description="Type-II 补偿：10 kΩ + 10 nF + 100 pF",
        package="0603",
        qty=3,
        datasheet_doc="series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.yageo.com/",
        datasheet_page_note="初始整定值，需按实际功率级复核",
        evidence=NOT_VERIFIED,
        ratings={"rc_ohm": 10_000.0, "cc_f": 10e-9, "cp_f": 100e-12},
        operating={},
        notes="补偿初值来自解析设计，最终以实验 Bode/阶跃为准。",
    ),
    Component(
        ref="RSS,CSS",
        category="软启动",
        part_number="RC0603FR-07100KL / C0603C103J5RAC",
        manufacturer="Yageo / KEMET",
        description="软启动电阻 100 kΩ + 电容 10 nF",
        package="0603",
        qty=2,
        datasheet_doc="series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.yageo.com/",
        datasheet_page_note="TPS40200 SS 引脚公式未在提取文本中核对",
        evidence=NOT_VERIFIED,
        ratings={"r_ohm": 100_000.0, "c_f": 10e-9},
        operating={},
        notes="10 nF 为初始值，启动时间需按数据手册公式与实测确认。",
    ),
    Component(
        ref="RRC,CRC",
        category="开关频率设定",
        part_number="RC0603FR-07100KL / C0603C102J5RAC",
        manufacturer="Yageo / KEMET",
        description="RC 引脚频率设定网络：100 kΩ + 1 nF",
        package="0603",
        qty=2,
        datasheet_doc="series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.yageo.com/",
        datasheet_page_note="TPS40200 RC 引脚公式未在提取文本中核对",
        evidence=NOT_VERIFIED,
        ratings={"r_ohm": 100_000.0, "c_f": 1e-9},
        operating={"target_fsw_hz": 100_000.0},
        notes="按 100 kHz 目标的初始整定值，需按数据手册公式与实测频率确认。",
    ),
    Component(
        ref="RG",
        category="栅极电阻",
        part_number="RC0603FR-0710RL",
        manufacturer="Yageo",
        description="10 Ω 栅极串联电阻，抑制 di/dt 与振铃",
        package="0603",
        qty=1,
        datasheet_doc="RC series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.yageo.com/",
        datasheet_page_note="系列规格",
        evidence=NOT_VERIFIED,
        ratings={"resistance_ohm": 10.0, "power_w": 0.1},
        operating={"peak_gate_current_a": 0.3},
        notes="与 Qg 和驱动能力共同决定开关速度，需示波器复核。",
    ),
    Component(
        ref="RGPULL",
        category="栅极下拉/上拉",
        part_number="RC0603FR-07100KL",
        manufacturer="Yageo",
        description="100 kΩ 栅源上拉，确保驱动失效时 P-FET 关断",
        package="0603",
        qty=1,
        datasheet_doc="RC series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.yageo.com/",
        datasheet_page_note="系列规格",
        evidence=NOT_VERIFIED,
        ratings={"resistance_ohm": 100_000.0, "power_w": 0.1},
        operating={"voltage_v": 0.0},
        notes="安全失效导向：驱动开路时 Vgs=0，P-FET 关断。",
    ),
    Component(
        ref="RISNS",
        category="过流检测电阻",
        part_number="WSL2512R0250FEA",
        manufacturer="Vishay Dale",
        description="25 mΩ 1% 1 W 电流检测电阻",
        package="2512",
        qty=1,
        datasheet_doc="WSL series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.vishay.com/",
        datasheet_page_note="具体型号页未核对",
        evidence=NOT_VERIFIED,
        ratings={"resistance_ohm": 0.025, "tolerance_pct": 1.0, "power_w": 1.0},
        operating={"current_a": 2.0, "power_w": 0.1},
        notes="25 mΩ 对应约 3 A 检测点；阈值需按 TPS40200 数据手册公式确认。",
    ),
    Component(
        ref="TVS1",
        category="输入瞬态抑制",
        part_number="SMBJ24A",
        manufacturer="Littelfuse",
        description="24 V 单向 TVS，400 W 峰值脉冲",
        package="SMB",
        qty=1,
        datasheet_doc="SMBJ series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.littelfuse.com/",
        datasheet_page_note="系列规格，未做 ISO 7637-2 波形核对",
        evidence=NOT_VERIFIED,
        ratings={"standoff_v": 24.0, "clamp_v": 38.9, "peak_power_w": 400.0},
        operating={"working_v": 16.0},
        notes="仅作基础钳位；不声称满足 ISO 7637-2 / ISO 16750-2 全部脉冲。",
    ),
    Component(
        ref="J1,J2",
        category="连接器",
        part_number="MKDS 1,5/2-5,08",
        manufacturer="Phoenix Contact",
        description="2 位 5.08 mm 螺钉端子，300 V / 17.5 A",
        package="THT 5.08 mm",
        qty=2,
        datasheet_doc="MKDS 1,5 series",
        datasheet_revision="厂商目录",
        datasheet_url="https://www.phoenixcontact.com/",
        datasheet_page_note="系列规格，未核对具体页码",
        evidence=NOT_VERIFIED,
        ratings={"voltage_v": 300.0, "current_a": 17.5, "pitch_mm": 5.08},
        operating={"voltage_v": 16.0, "current_a": 2.0},
    ),
)


#: 关键器件替代候选。兼容性分为理论兼容 / 需仿真复核 / 需硬件认定。
ALTERNATIVES: dict[str, tuple[dict[str, Any], ...]] = {
    "U1": (
        {
            "part_number": "TPS40200QDRQ1",
            "manufacturer": "Texas Instruments",
            "package": "SOIC-8",
            "key_parameters": "AEC-Q100 Grade 1 版本，电气特性与 TPS40200 相同",
            "compatibility": "理论兼容（同芯片汽车级）",
            "evidence": VENDOR,
            "action": "直接替换；需重新确认 AEC-Q100 等级与供货状态",
        },
        {
            "part_number": "LM3489MM/NOPB",
            "manufacturer": "Texas Instruments",
            "package": "VSSOP-8",
            "key_parameters": "6–35 V 滞环 P-FET 控制器，无需外部补偿",
            "compatibility": "需重新设计（控制方式不同，需仿真与硬件认定）",
            "evidence": NOT_VERIFIED,
            "action": "仅作备选；需重做环路与纹波评估",
        },
    ),
    "Q1": (
        {
            "part_number": "DMP3010LPS-13",
            "manufacturer": "Diodes Incorporated",
            "package": "PowerDI5060-8",
            "key_parameters": "同 30 V P 沟道芯片，8 mΩ @ -10 V，贴片功率封装",
            "compatibility": "理论兼容（需改 PCB 封装与散热焊盘）",
            "evidence": VENDOR,
            "action": "PCB 重新布局并复核热阻",
        },
        {
            "part_number": "DMPH3010LK3-13",
            "manufacturer": "Diodes Incorporated",
            "package": "TO-252",
            "key_parameters": "AEC-Q101 30 V P 沟道，与 DMP3010LK3 同族",
            "compatibility": "理论兼容（引脚兼容）",
            "evidence": VENDOR,
            "action": "可直接替换，需核对 Rds(on) 分档",
        },
    ),
    "D1": (
        {
            "part_number": "PMEG4020ER",
            "manufacturer": "Nexperia",
            "package": "SOD123W",
            "key_parameters": "40 V / 2 A 肖特基，VF 约 0.44 V @ 2 A",
            "compatibility": "理论兼容（封装更小，需核对散热）",
            "evidence": NOT_VERIFIED,
            "action": "热仿真与温升实测后认定",
        },
        {
            "part_number": "SBR2A40SA-13",
            "manufacturer": "Diodes Incorporated",
            "package": "SMA",
            "key_parameters": "40 V / 2 A SBR，引脚兼容性需改封装",
            "compatibility": "理论兼容",
            "evidence": NOT_VERIFIED,
            "action": "封装变更，需重新做热与布局检查",
        },
    ),
    "L1": (
        {
            "part_number": "MSS1278T-683MLD",
            "manufacturer": "Coilcraft",
            "package": "12.5 × 12.5 × 8.0 mm",
            "key_parameters": "68 µH，降低电流纹波，DCR 更高",
            "compatibility": "理论兼容（同封装系列，感值变更）",
            "evidence": VENDOR,
            "action": "需复算纹波、峰值电流与环路",
        },
        {
            "part_number": "XAL1010-473",
            "manufacturer": "Coilcraft",
            "package": "10 × 10 mm",
            "key_parameters": "47 µH 低 DCR 模压电感，额定电流更高",
            "compatibility": "需仿真复核（DCR 与尺寸均变化）",
            "evidence": VENDOR,
            "action": "用于效率提升评估，需硬件认定",
        },
    ),
    "COUT1,COUT2": (
        {
            "part_number": "25SVPF330M",
            "manufacturer": "Panasonic",
            "package": "SMD 8 × 8 mm",
            "key_parameters": "330 µF 25 V 贴片聚合物，ESR 约 14 mΩ",
            "compatibility": "理论兼容（贴片化，需改 PCB）",
            "evidence": VENDOR,
            "action": "优先用于量产板，需复核纹波电流",
        },
        {
            "part_number": "A750MS337M1EAAE014",
            "manufacturer": "KEMET",
            "package": "径向",
            "key_parameters": "330 µF 25 V 聚合物，ESR 约 14 mΩ",
            "compatibility": "理论兼容",
            "evidence": NOT_VERIFIED,
            "action": "需核对尺寸与纹波电流",
        },
    ),
}


# ------------------------------------------------------------------ derating
DERATING_RULES: dict[str, tuple[DeratingRule, ...]] = {
    "Q1": (
        DeratingRule("vds_v", 0.80, "V_DS ≤ 80% 额定", "开关节点振铃需留额外余量"),
        DeratingRule("id_peak_a", 0.80, "I_D ≤ 80% 额定（25 °C）", "高温下额定电流下降"),
        DeratingRule("tj_c", 0.80, "T_J ≤ 80% 绝对最大结温（150 °C）", "本项目另设 125 °C 上限"),
    ),
    "D1": (
        DeratingRule("vr_v", 0.80, "V_R ≤ 80% 额定", ""),
        DeratingRule("if_avg_a", 0.80, "I_F(AV) ≤ 80% 额定", ""),
        DeratingRule("tj_c", 0.80, "T_J ≤ 80% 绝对最大结温（150 °C）", ""),
    ),
    "L1": (
        DeratingRule("i_peak_a", 0.80, "I_peak ≤ 80% Isat(10% 降感)", ""),
        DeratingRule("i_rms_a", 0.80, "I_rms ≤ 80% Irms(40 °C 温升)", ""),
    ),
    "CIN1,CIN2": (
        DeratingRule("vdc_v", 0.80, "V_DC ≤ 80% 额定电压", "陶瓷电容还需考虑直流偏压降容"),
    ),
    "COUT1,COUT2": (
        DeratingRule("vdc_v", 0.80, "V_DC ≤ 80% 额定电压", ""),
        DeratingRule("ripple_current_rms_a", 0.80, "I_ripple ≤ 80% 额定纹波电流（每只）", ""),
    ),
}


def _component_index() -> dict[str, Component]:
    return {item.ref: item for item in PRIMARY_BOM}


def design_calculations(spec: DesignSpec = DESIGN) -> dict[str, float]:
    """关键功率级解析计算（不是仿真、不是实测）。"""
    d_ideal = spec.vout_v / spec.vin_nom_v
    # 含二极管、MOSFET 与 DCR 压降的占空比估算
    vd = DIODE_VF_2A
    drop = spec.iout_max_a * (DCR_OHM + RD_ON_25C)
    duty = (spec.vout_v + vd + drop) / (spec.vin_nom_v + vd)
    delta_il = (spec.vin_nom_v - spec.vout_v) * duty / (L_H * spec.fsw_hz)
    i_peak = spec.iout_max_a + delta_il / 2.0
    i_valley = spec.iout_max_a - delta_il / 2.0
    i_rms_l = (spec.iout_max_a**2 + delta_il**2 / 12.0) ** 0.5
    vout_ripple = delta_il * (ESR_OHM + 1.0 / (8.0 * spec.fsw_hz * COUT_F))
    cin_ripple = spec.iout_max_a * duty * (1.0 - duty) / (spec.fsw_hz * CIN_F_EFFECTIVE)
    cin_rms = spec.iout_max_a * (duty * (1.0 - duty)) ** 0.5
    vout_set = 0.696 * (1.0 + 61_900.0 / 10_000.0)
    return {
        "duty_ideal": d_ideal,
        "duty_loss_included": duty,
        "delta_il_a": delta_il,
        "inductor_peak_a": i_peak,
        "inductor_valley_a": i_valley,
        "inductor_rms_a": i_rms_l,
        "vout_ripple_est_v": vout_ripple,
        "cin_ripple_est_v": cin_ripple,
        "cin_rms_a": cin_rms,
        "vout_setpoint_v": vout_set,
        "data_source": "analytical_model",
        "note": "解析估算，不是 SPICE 求解，也不是硬件实测",
    }


def derating_checks() -> list[dict[str, Any]]:
    """按规则检查关键器件降额，返回逐条结论。"""
    comps = _component_index()
    checks: list[dict[str, Any]] = []

    def add(ref: str, parameter: str, stress: float, rating: float, limit: float, basis: str) -> None:
        rating_abs = abs(rating) if rating else 0.0
        ratio = stress / rating_abs if rating_abs else float("inf")
        checks.append(
            {
                "ref": ref,
                "parameter": parameter,
                "stress": stress,
                "rating": rating,
                "stress_ratio": ratio,
                "limit_ratio": limit,
                "status": "PASS" if ratio <= limit else "FAIL",
                "basis": basis,
                "data_source": "analytical_model",
            }
        )

    # 结温取自电热迭代结果，避免降额表与热分析使用不同损耗假设。
    from .loss import LossInputs, solve_electrothermal  # 延迟导入避免循环

    thermal = solve_electrothermal(LossInputs(vin_v=16.0, iout_a=2.0, ambient_c=85.0))

    q1 = comps["Q1"]
    add("Q1", "V_DS", 16.0, float(q1.ratings["vds_v"]), 0.80, "最大输入 16 V")
    add("Q1", "I_D_peak", 2.40, float(q1.ratings["id_25c_a"]), 0.80, "2 A + 纹波")
    add("Q1", "T_J", thermal["tj_q1_c"], 150.0, 0.80, "16 V/2 A/85 °C 电热迭代")

    d1 = comps["D1"]
    add("D1", "V_R", 16.0, float(d1.ratings["vr_v"]), 0.80, "最大输入 16 V")
    add("D1", "I_F_avg", 1.12, float(d1.ratings["if_avg_a"]), 0.80, "占空比 0.45 下的平均值")
    add("D1", "T_J", thermal["tj_d1_c"], 150.0, 0.80, "16 V/2 A/85 °C 电热迭代")

    l1 = comps["L1"]
    add("L1", "I_peak", 2.34, float(l1.ratings["isat_10pct_a"]), 0.80, "Isat 按 10% 降感")
    add("L1", "I_rms", 2.02, float(l1.ratings["irms_40c_rise_a"]), 0.80, "Irms 按 40 °C 温升")

    cin = comps["CIN1,CIN2"]
    add("CIN1,CIN2", "V_DC", 16.0, float(cin.ratings["voltage_v"]), 0.80, "最大输入 16 V")
    cout = comps["COUT1,COUT2"]
    add("COUT1,COUT2", "V_DC", 5.0, float(cout.ratings["voltage_v"]), 0.80, "5 V 输出")
    add("COUT1,COUT2", "I_ripple", 0.18, float(cout.ratings["ripple_current_ma"]) / 1000.0, 0.80, "每只纹波电流估算")

    return checks


def derating_summary(checks: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    rows = derating_checks() if checks is None else checks
    failed = [row for row in rows if row["status"] != "PASS"]
    return {
        "total": len(rows),
        "passed": len(rows) - len(failed),
        "failed": len(failed),
        "failed_items": failed,
        "data_source": "analytical_model",
    }
