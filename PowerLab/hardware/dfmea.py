"""DFMEA 条目与 Excel 导出。

评级方法
--------
采用经典 S/O/D（1–10）与 RPN = S×O×D，仅为工程排序工具。
**不是** AIAG-VDA 正式 DFMEA 认证，也不代表已满足汽车行业审核要求。
RPN 阈值只用于安排改进优先级，不作为量产放行依据。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="7F1D1D")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
RED = PatternFill("solid", fgColor="F8CBAD")
YELLOW = PatternFill("solid", fgColor="FFE699")
GREEN = PatternFill("solid", fgColor="C6EFCE")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")


@dataclass(frozen=True)
class FailureMode:
    item: str
    function: str
    failure_mode: str
    cause: str
    local_effect: str
    system_effect: str
    severity: int
    prevention: str
    detection: str
    occurrence: int
    detection_rating: int
    action: str
    validation: str
    evidence: str = "PENDING"
    simulation: str = "NOT_SIMULATED"

    @property
    def rpn(self) -> int:
        return self.severity * self.occurrence * self.detection_rating

    @property
    def risk(self) -> str:
        if self.severity >= 8 and self.rpn >= 100:
            return "HIGH"
        if self.rpn >= 100 or self.severity >= 7:
            return "MEDIUM"
        return "LOW"

    def to_row(self) -> list[Any]:
        return [
            self.item, self.function, self.failure_mode, self.cause,
            self.local_effect, self.system_effect, self.severity,
            self.prevention, self.detection, self.occurrence,
            self.detection_rating, self.rpn, self.risk, self.action,
            self.validation, self.evidence, self.simulation,
        ]


HEADERS = [
    "项目/功能", "功能要求", "失效模式", "失效原因", "局部影响", "系统影响",
    "严重度S", "现有预防措施", "现有检测措施", "频度O", "探测度D", "RPN",
    "风险等级", "建议改进措施", "验证方法", "已验证证据", "仿真状态",
]


def failure_modes() -> list[FailureMode]:
    return [
        FailureMode(
            item="Q1 主开关 MOSFET",
            function="按占空比将 12 V 输入斩波到 5 V 功率级",
            failure_mode="D-S 短路",
            cause="过压/过热/栅极击穿/雪崩",
            local_effect="输入直接加到电感与负载",
            system_effect="输出过压，下游 5 V 负载可能损坏；输入电源过流",
            severity=9,
            prevention="30 V 器件用于 16 V 最大输入；TVS 钳位；栅极电阻与下拉",
            detection="输出过压比较器（本设计未集成）；输入保险丝",
            occurrence=4,
            detection_rating=7,
            action="增加独立 OVP 比较器与熔断器；评估浪涌与负载突降",
            validation="故障注入台架 + 输出过压保护动作测试",
            simulation="NOT_SIMULATED（现有模型无 MOSFET 短路失效注入）",
        ),
        FailureMode(
            item="Q1 主开关 MOSFET",
            function="按占空比斩波",
            failure_mode="D-S 开路",
            cause="键合线疲劳/焊点开裂/驱动丢失",
            local_effect="无能量传递，输出跌落",
            system_effect="5 V 负载掉电，可能触发下游复位",
            severity=7,
            prevention="AEC-Q101 器件；热设计留裕量；焊盘可制造性检查",
            detection="输出电压欠压监测（本设计未集成）",
            occurrence=3,
            detection_rating=6,
            action="增加输出欠压标志与看门狗；做温度循环焊点评估",
            validation="开路注入 + 欠压检测响应时间",
            simulation="NOT_SIMULATED（模型无开路失效注入）",
        ),
        FailureMode(
            item="D1 续流二极管",
            function="在开关关断期间续流",
            failure_mode="短路",
            cause="反向过压/过热/浪涌电流",
            local_effect="开关节点被钳到地，输入经 Q1 直通",
            system_effect="效率骤降、器件过热，严重时输入短路",
            severity=9,
            prevention="40 V/2 A 器件，实际反向电压 ≤16 V；热铜箔",
            detection="输入电流监测（本设计仅电阻检测，未做比较器）",
            occurrence=3,
            detection_rating=7,
            action="复核 OCP 响应；评估二极管温升与浪涌",
            validation="短路注入 + 输入电流/温升记录",
            simulation="NOT_SIMULATED（模型无二极管短路失效注入）",
        ),
        FailureMode(
            item="D1 续流二极管",
            function="续流",
            failure_mode="开路",
            cause="焊点开裂/浪涌烧断",
            local_effect="电感电流被迫经 MOSFET 体二极管或断流",
            system_effect="效率下降、开关节点过压、输出跌落",
            severity=7,
            prevention="功率降额 56%；回流焊工艺控制",
            detection="效率监测/开关节点过压检测（未集成）",
            occurrence=3,
            detection_rating=7,
            action="增加 SW 节点过压吸收与效率趋势监测",
            validation="开路注入 + SW 节点波形",
            simulation="NOT_SIMULATED",
        ),
        FailureMode(
            item="L1 功率电感",
            function="储能与滤波",
            failure_mode="饱和",
            cause="负载瞬态/短路导致峰值电流超过 Isat",
            local_effect="电感量骤降，电流斜率剧增",
            system_effect="MOSFET 过流、输出纹波恶化、可能热失效",
            severity=8,
            prevention="Isat 4.8 A，峰值 2.34 A（49%）；OCP 设计值约 3 A",
            detection="逐周期电流限制（TPS40200 外部检测电阻）",
            occurrence=4,
            detection_rating=5,
            action="确认 OCP 阈值低于 Isat；做 2 倍过载试验",
            validation="过载/短路台架 + 电感电流波形",
            simulation="PARTIAL（解析：峰值 2.34 A / Isat 4.8 A；SPICE 未建模饱和）",
        ),
        FailureMode(
            item="CIN 输入电容",
            function="吸收开关脉冲电流、稳定输入",
            failure_mode="短路/容量衰减",
            cause="机械裂纹、直流偏压老化、浪涌",
            local_effect="输入纹波增大或输入短路",
            system_effect="EMI 恶化、控制器欠压复位、输入电源过流",
            severity=8,
            prevention="25 V X7R、2 并联、直流偏压降容已计入",
            detection="输入纹波监测（未集成）",
            occurrence=4,
            detection_rating=6,
            action="增加输入纹波测试点；评估 1210 弯曲裂纹风险",
            validation="纹波与温升测试、容值复测",
            simulation="PARTIAL（SPICE 使用 100 µF 理想电容，非真实偏压模型）",
        ),
        FailureMode(
            item="COUT 输出电容",
            function="稳定输出、吸收负载阶跃",
            failure_mode="ESR 增大/开路",
            cause="电解液干涸、焊点开裂、纹波电流过热",
            local_effect="输出纹波与阶跃偏差增大",
            system_effect="5 V 负载瞬态欠压复位、环路不稳定",
            severity=7,
            prevention="聚合物 330 µF，纹波电流 0.35 A vs 2.8 A 额定",
            detection="输出纹波监测（未集成）",
            occurrence=3,
            detection_rating=6,
            action="寿命评估（105 °C 5000 h）；增加纹波测试点",
            validation="高温寿命加速 + 纹波/ESR 复测",
            simulation="PARTIAL（SPICE 使用 330 µF + 14 mΩ 集总模型）",
        ),
        FailureMode(
            item="反馈分压 RFB1",
            function="设定 5 V 输出",
            failure_mode="开路",
            cause="焊点开裂/电阻失效",
            local_effect="反馈电压为 0，控制器占空比饱和",
            system_effect="输出升至接近输入电压，下游过压",
            severity=9,
            prevention="0.1% 薄膜电阻；反馈走线远离 SW 节点",
            detection="输出过压保护（未集成）",
            occurrence=3,
            detection_rating=7,
            action="增加独立 OVP 与反馈开路检测",
            validation="反馈开路注入 + 输出过压记录",
            simulation="ANALYTICAL（Vfb=0 → 占空比饱和 → Vout→Vin；未做 SPICE 注入）",
        ),
        FailureMode(
            item="反馈分压 RFB2",
            function="设定 5 V 输出",
            failure_mode="开路",
            cause="焊点开裂",
            local_effect="反馈比例变为 1:1，输出失控",
            system_effect="输出过压",
            severity=9,
            prevention="0.1% 电阻；布局审查",
            detection="输出过压保护（未集成）",
            occurrence=3,
            detection_rating=7,
            action="同上；反馈网络冗余设计评估",
            validation="反馈开路注入",
            simulation="ANALYTICAL（Vout→Vin）",
        ),
        FailureMode(
            item="U1 PWM 控制器",
            function="产生占空比并稳压",
            failure_mode="占空比卡死最大/最小",
            cause="内部基准漂移、COMP 引脚异常、干扰",
            local_effect="输出过压或欠压",
            system_effect="下游负载过压/掉电",
            severity=8,
            prevention="补偿网络靠近 COMP 引脚；地平面完整性",
            detection="输出过压/欠压监测（未集成）",
            occurrence=4,
            detection_rating=7,
            action="增加独立监控与使能关断",
            validation="COMP 引脚注入干扰 + 输出响应",
            simulation="NOT_SIMULATED（模型为理想 PI 控制器）",
        ),
        FailureMode(
            item="输入电压",
            function="9–16 V 正常供电",
            failure_mode="过压（负载突降）",
            cause="发电机负载突降/跳变启动",
            local_effect="器件耐压与栅极驱动应力上升",
            system_effect="MOSFET/控制器损坏，输出异常",
            severity=8,
            prevention="30 V MOSFET、52 V 控制器、24 V TVS",
            detection="输入过压关断（TPS40200 UVLO 仅欠压）",
            occurrence=4,
            detection_rating=6,
            action="按 ISO 7637-2 评估 TVS 能量；考虑输入 OVP 关断",
            validation="12→16 V 阶跃（已仿真）+ 更高脉冲台架",
            simulation="VERIFIED（SPICE：12→16 V 闭环阶跃，恢复至 5.000 V）",
        ),
        FailureMode(
            item="输入电压",
            function="9–16 V 正常供电",
            failure_mode="欠压（冷启动跌落）",
            cause="发动机启动瞬间电压跌落",
            local_effect="控制器 UVLO、占空比增大",
            system_effect="输出跌落/复位",
            severity=7,
            prevention="控制器 UVLO 4.25 V；输入电容储能",
            detection="欠压标志（未集成）",
            occurrence=5,
            detection_rating=5,
            action="评估 6 V 冷启动工况与输入电容保持时间",
            validation="12→9 V 阶跃（已仿真）；更低电压台架",
            simulation="VERIFIED（SPICE：12→9 V 闭环，终值 4.998 V）",
        ),
        FailureMode(
            item="输出负载",
            function="5 V/0–2 A 供电",
            failure_mode="输出短路",
            cause="线束短路/负载故障",
            local_effect="电感电流快速上升",
            system_effect="器件过流/过热，输入电源跌落",
            severity=9,
            prevention="25 mΩ 检测电阻 + TPS40200 逐周期限流（设计值待验证）",
            detection="控制器 OCP + hiccup（模型未实现）",
            occurrence=3,
            detection_rating=6,
            action="完成 OCP 阈值标定与短路试验；确认 hiccup 行为",
            validation="短路台架 + 电流波形与恢复测试",
            simulation="PARTIAL（SPICE：0.5 Ω 重载使占空比饱和、输出跌落；无 OCP 模型）",
        ),
        FailureMode(
            item="输出负载",
            function="5 V/0–2 A 供电",
            failure_mode="过载（2–3 A）",
            cause="负载异常/误接",
            local_effect="电感峰值电流与温升上升",
            system_effect="热应力累积、寿命下降",
            severity=7,
            prevention="Isat 与 OCP 裕量；电感 40 °C 温升额定 2.9 A",
            detection="输出电流监测（未集成）",
            occurrence=5,
            detection_rating=6,
            action="做 2.5 A 连续与 3 A 短时温升试验",
            validation="过载温升与效率曲线（解析已给出）",
            simulation="ANALYTICAL（损耗/热模型 0.1–2.5 A 扫描）",
        ),
        FailureMode(
            item="器件过热",
            function="在 85 °C 环境下持续 2 A",
            failure_mode="结温超限",
            cause="散热不足/铜箔面积不够/环境超规格",
            local_effect="Rds(on) 上升、损耗正反馈",
            system_effect="热失控或寿命骤降",
            severity=8,
            prevention="RθJA 72 °C/W（Q1）、二极管铜箔散热、125 °C 降额",
            detection="NTC/温度监测（未集成）",
            occurrence=4,
            detection_rating=7,
            action="按热分析增加二极管铜箔；必要时加 NTC 降载",
            validation="热分析 + 热电偶/红外测温（待硬件）",
            simulation="ANALYTICAL（一维 Rθ 电热迭代，非实测）",
        ),
        FailureMode(
            item="PCB 连接",
            function="功率与信号互连",
            failure_mode="焊点/连接器接触不良",
            cause="热循环、振动、端子松动",
            local_effect="接触电阻增大、局部过热",
            system_effect="输出跌落、间歇复位、热失效",
            severity=8,
            prevention="端子额定 17.5 A；功率铜箔宽度按 3 A 设计",
            detection="目视/导通测试（生产）",
            occurrence=4,
            detection_rating=5,
            action="增加振动与温度循环试验；连接器防松",
            validation="振动/热循环/接触电阻测试（待硬件）",
            simulation="NOT_SIMULATED",
        ),
    ]


def write_dfmea(path: str | Path, evidence_map: dict[str, str] | None = None) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "DFMEA"
    ws["A1"] = "PowerLab 12 V→5 V/2 A Buck DFMEA（工程研究版）"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = (
        "评级：S/O/D 1–10，RPN=S×O×D；仅用于优先级排序，不是 AIAG-VDA 正式认证。"
        f" 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    ws.append([])
    ws.append(HEADERS)
    for col in range(1, len(HEADERS) + 1):
        cell = ws.cell(row=4, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        cell.border = BORDER
    evidence_map = evidence_map or {}
    for index, mode in enumerate(failure_modes()):
        row = mode.to_row()
        if mode.item in evidence_map:
            row[15] = evidence_map[mode.item]
        ws.append(row)
        rpn_cell = ws.cell(row=ws.max_row, column=12)
        fill = RED if mode.rpn >= 150 else YELLOW if mode.rpn >= 80 else GREEN
        rpn_cell.fill = fill
        for cell in ws[ws.max_row]:
            cell.border = BORDER
            cell.alignment = WRAP
    widths = [22, 26, 20, 26, 28, 30, 8, 34, 30, 8, 8, 8, 10, 40, 34, 40, 42]
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "A5"

    # 评级说明页
    ws2 = wb.create_sheet("评级说明")
    ws2["A1"] = "评级依据与限制"
    ws2["A1"].font = Font(bold=True, size=12)
    notes = [
        "严重度 S：9=可能造成下游设备损坏或安全风险；7–8=功能丧失/性能严重下降；5–6=性能下降；≤4=轻微。",
        "频度 O：依据本设计的器件降额、拓扑复杂度与同类工程经验做工程估计，未使用现场失效统计。",
        "探测度 D：9–10=无检测手段；6–8=仅靠间接现象；3–5=有专用检测；1–2=在线自动保护。",
        "RPN 仅表示优先级：≥150 高，80–149 中，<80 低。高风险项不代表已经发生，也不代表已通过认证。",
        "本表不包含 ISO 26262 功能安全分析，ASIL 等级未评估。",
        "所有“已验证证据”只对应仿真或解析模型，没有任何硬件实测数据。",
    ]
    for index, text in enumerate(notes, start=3):
        ws2.cell(row=index, column=1, value=text).alignment = WRAP
    ws2.column_dimensions["A"].width = 120
    wb.save(target)
    return target


def summary() -> dict[str, Any]:
    modes = failure_modes()
    high = [m for m in modes if m.risk == "HIGH"]
    return {
        "total": len(modes),
        "high_risk": len(high),
        "max_rpn": max(m.rpn for m in modes),
        "high_risk_items": [m.failure_mode for m in high],
        "data_source": "engineering_judgement",
    }
