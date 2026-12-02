"""BOM、替代料、降额与工程变更记录导出。

输出为 .xlsx，可直接用 Excel 打开。所有数值来自 :mod:`hardware.design`，
不在此处新增未经核对的器件参数。
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .design import (
    ALTERNATIVES,
    PRIMARY_BOM,
    derating_checks,
    derating_summary,
    design_calculations,
)

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(bold=True, size=13)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")

CHANGE_LOG: tuple[dict[str, str], ...] = (
    {
        "version": "A",
        "date": "2026-12-02",
        "author": "PowerLab",
        "change": "建立 12 V→5 V/2 A 工程级 BOM 初版，控制器 TPS40200，关键器件附数据手册来源",
        "reason": "车载电源硬件研发流程升级",
        "impact": "新增，不影响既有仿真工程",
        "status": "RELEASED_FOR_REVIEW",
    },
    {
        "version": "A1",
        "date": "2026-12-02",
        "author": "PowerLab",
        "change": "电感由理想 20 mΩ 参数改为 Coilcraft MSS1278T-473MLD（DCR 72.3 mΩ typ）",
        "reason": "原参数无真实器件对应，降额与热分析无法成立",
        "impact": "效率预估下降约 3 个百分点，需在 Verification_Report 中体现",
        "status": "RELEASED_FOR_REVIEW",
    },
    {
        "version": "A2",
        "date": "2026-12-02",
        "author": "PowerLab",
        "change": "输出电容由 100 µF 改为 2×330 µF 聚合物（25SEPF330M 并联）",
        "reason": "单只 330 µF 时负载阶跃 0.303 V 仍略超 0.30 V 指标，需再增加储能",
        "impact": "负载瞬态改善；BOM 由 1 只增至 2 只，成本与体积增加",
        "status": "PENDING_VERIFICATION",
    },
)


def _style_header(ws: Any, row: int, columns: int) -> None:
    for col in range(1, columns + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        cell.border = BORDER


def _autosize(ws: Any, widths: dict[int, int]) -> None:
    for index, width in widths.items():
        ws.column_dimensions[get_column_letter(index)].width = width


def write_bom(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    # ---------------------------------------------------------------- BOM
    ws = wb.active
    ws.title = "BOM"
    ws["A1"] = "PowerLab 车载低压 Buck 参考设计 BOM（工程研究版，非量产）"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}；版本 A2；数据性质：工程估算"
    headers = [
        "位号", "类别", "型号", "制造商", "描述", "封装", "数量",
        "数据手册编号", "版本", "页码说明", "证据等级", "备注",
    ]
    ws.append([])
    ws.append(headers)
    _style_header(ws, 4, len(headers))
    for comp in PRIMARY_BOM:
        ws.append([
            comp.ref,
            comp.category,
            comp.part_number,
            comp.manufacturer,
            comp.description,
            comp.package,
            comp.qty,
            comp.datasheet_doc,
            comp.datasheet_revision,
            comp.datasheet_page_note,
            comp.evidence,
            comp.notes,
        ])
    for row in ws.iter_rows(min_row=5, max_row=ws.max_row, max_col=len(headers)):
        for cell in row:
            cell.border = BORDER
            cell.alignment = WRAP
    _autosize(ws, {1: 14, 2: 18, 3: 30, 4: 22, 5: 46, 6: 22, 7: 8, 8: 20, 9: 24, 10: 40, 11: 20, 12: 50})
    ws.freeze_panes = "A5"

    # ----------------------------------------------------------- 关键参数
    ws2 = wb.create_sheet("关键参数")
    ws2["A1"] = "关键器件额定值与工作点"
    ws2["A1"].font = TITLE_FONT
    ws2.append([])
    ws2.append(["位号", "参数", "值", "单位"])
    _style_header(ws2, 3, 4)
    for comp in PRIMARY_BOM:
        for key, value in comp.ratings.items():
            ws2.append([comp.ref, key, value, ""])
        for key, value in comp.operating.items():
            ws2.append([comp.ref, f"工作点.{key}", value, ""])
    _autosize(ws2, {1: 14, 2: 32, 3: 20, 4: 10})

    # ------------------------------------------------------------- 降额
    ws3 = wb.create_sheet("降额检查")
    ws3["A1"] = "降额检查（规则：应力/额定 ≤ 限值比例）"
    ws3["A1"].font = TITLE_FONT
    ws3.append([])
    ws3.append(["位号", "参数", "实际应力", "额定值", "应力比", "限值比例", "判定", "依据", "数据来源"])
    _style_header(ws3, 3, 9)
    for row in derating_checks():
        ws3.append([
            row["ref"], row["parameter"], row["stress"], row["rating"],
            round(row["stress_ratio"], 4), row["limit_ratio"], row["status"],
            row["basis"], row["data_source"],
        ])
    summary = derating_summary()
    ws3.append([])
    ws3.append(["汇总", f"共 {summary['total']} 项，PASS {summary['passed']}，FAIL {summary['failed']}"])
    _autosize(ws3, {1: 14, 2: 20, 3: 14, 4: 14, 5: 12, 6: 12, 7: 10, 8: 34, 9: 18})

    # ------------------------------------------------------------- 替代料
    ws4 = wb.create_sheet("替代料")
    ws4["A1"] = "关键器件替代候选与认定计划"
    ws4["A1"].font = TITLE_FONT
    ws4.append([])
    ws4.append(["主器件位号", "替代型号", "制造商", "封装", "关键参数", "兼容性", "证据等级", "认定动作"])
    _style_header(ws4, 3, 8)
    for ref, candidates in ALTERNATIVES.items():
        for item in candidates:
            ws4.append([
                ref, item["part_number"], item["manufacturer"], item["package"],
                item["key_parameters"], item["compatibility"], item["evidence"], item["action"],
            ])
    _autosize(ws4, {1: 14, 2: 30, 3: 22, 4: 20, 5: 50, 6: 36, 7: 20, 8: 44})

    # ------------------------------------------------------------- 变更记录
    ws5 = wb.create_sheet("变更记录")
    ws5["A1"] = "工程变更记录（ECN）"
    ws5["A1"].font = TITLE_FONT
    ws5.append([])
    ws5.append(["版本", "日期", "作者", "变更内容", "变更原因", "影响", "状态"])
    _style_header(ws5, 3, 7)
    for entry in CHANGE_LOG:
        ws5.append([entry[k] for k in ("version", "date", "author", "change", "reason", "impact", "status")])
    _autosize(ws5, {1: 10, 2: 12, 3: 12, 4: 60, 5: 46, 6: 50, 7: 22})

    # ------------------------------------------------------------- 说明
    ws6 = wb.create_sheet("说明")
    ws6["A1"] = "BOM 说明与限制"
    ws6["A1"].font = TITLE_FONT
    lines = [
        "1. 本 BOM 是工程研究参考设计，不是量产 BOM，未做 AEC-Q100/Q200 整机认证。",
        "2. 证据等级 VERIFIED_DATASHEET 表示已核对原厂数据手册正文；VENDOR_PAGE 表示厂商产品页；",
        "   GRAPHICAL_ESTIMATE 表示从曲线目视读取；NOT_VERIFIED 表示尚未取得可引用页码。",
        "3. MOSFET 栅极总电荷 Qg 无表格值，按 Figure 11 曲线目视约 60 nC，损耗分析中按 ±50% 做敏感性。",
        "4. 电感磁芯损耗因缺少可引用的 Steinmetz 参数与磁芯体积未纳入基线，仅给 0–50 mW 假设区间。",
        "5. TVS 仅作基础钳位，未按 ISO 7637-2 / ISO 16750-2 做脉冲能量验证。",
        "6. 补偿网络与软启动参数为初始整定值，需以闭环实验与实测 Bode 图为准。",
    ]
    for index, text in enumerate(lines, start=3):
        ws6.cell(row=index, column=1, value=text).alignment = WRAP
    _autosize(ws6, {1: 120})

    wb.save(target)
    return target


def write_alternatives(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "替代料对比"
    ws["A1"] = "关键器件替代料对比表"
    ws["A1"].font = TITLE_FONT
    ws.append([])
    headers = ["位号", "替代型号", "制造商", "封装", "关键参数", "兼容性等级", "证据等级", "认定计划"]
    ws.append(headers)
    _style_header(ws, 3, len(headers))
    for ref, candidates in ALTERNATIVES.items():
        for item in candidates:
            ws.append([
                ref, item["part_number"], item["manufacturer"], item["package"],
                item["key_parameters"], item["compatibility"], item["evidence"], item["action"],
            ])
    for row in ws.iter_rows(min_row=4, max_row=ws.max_row, max_col=len(headers)):
        for cell in row:
            cell.border = BORDER
            cell.alignment = WRAP
    _autosize(ws, {1: 14, 2: 30, 3: 22, 4: 20, 5: 55, 6: 38, 7: 20, 8: 46})

    ws2 = wb.create_sheet("认定等级定义")
    ws2.append(["等级", "含义", "允许的结论"])
    _style_header(ws2, 1, 3)
    rows = [
        ("理论兼容", "引脚/封装/电气等级不冲突，但未仿真", "只能写“候选”，不能写“可用”"),
        ("仿真验证", "已在相同工况下完成 SPICE 或解析对比", "可写“仿真通过”，不能写“硬件验证”"),
        ("硬件认定", "已完成样板替换、温升与动态测试", "可写“认定通过”，需附测试记录"),
    ]
    for row in rows:
        ws2.append(row)
    _autosize(ws2, {1: 16, 2: 50, 3: 46})

    # ------------------------------------------------------- 器件认定检查表
    ws3 = wb.create_sheet("器件认定检查表")
    ws3["A1"] = "器件认定检查表（数据手册 → 封装/降额/热 → 替代料 → 硬件认定）"
    ws3["A1"].font = TITLE_FONT
    ws3.append([])
    headers = [
        "位号", "主型号", "数据手册核对", "封装/引脚核对", "降额检查",
        "热评估", "替代候选", "认定状态", "待办事项",
    ]
    ws3.append(headers)
    _style_header(ws3, 3, len(headers))
    derating_by_ref: dict[str, list[dict[str, Any]]] = {}
    for item in derating_checks():
        derating_by_ref.setdefault(item["ref"], []).append(item)
    evidence_text = {
        "VERIFIED_DATASHEET": "已核对正文",
        "VENDOR_PAGE": "厂商页，页码未核对",
        "GRAPHICAL_ESTIMATE": "曲线目视",
        "NOT_VERIFIED": "未核对",
    }
    for comp in PRIMARY_BOM:
        checks = derating_by_ref.get(comp.ref, [])
        derating_text = (
            f"{sum(1 for item in checks if item['status'] == 'PASS')}/{len(checks)} PASS"
            if checks else "未覆盖（无降额项）"
        )
        thermal = getattr(comp, "thermal", None)
        thermal_text = (
            "有 Rθ 估算"
            if thermal is not None and getattr(thermal, "rth_ja_c_per_w", None)
            else "无 Rθ（按温升电流）"
        )
        alt_text = f"{len(ALTERNATIVES[comp.ref])} 个候选" if comp.ref in ALTERNATIVES else "无"
        needs_datasheet = comp.evidence != "VERIFIED_DATASHEET"
        ws3.append([
            comp.ref,
            comp.part_number,
            evidence_text.get(comp.evidence, comp.evidence),
            "KiCad 封装已放置，未做实物比对",
            derating_text,
            thermal_text,
            alt_text,
            "理论兼容/仿真验证阶段，未硬件认定",
            "补齐数据手册页码；打样后做温升与动态测试" if needs_datasheet else "打样后完成硬件认定",
        ])
    for row in ws3.iter_rows(min_row=4, max_row=ws3.max_row, max_col=len(headers)):
        for cell in row:
            cell.border = BORDER
            cell.alignment = WRAP
    _autosize(ws3, {1: 14, 2: 34, 3: 22, 4: 34, 5: 18, 6: 20, 7: 14, 8: 34, 9: 46})

    wb.save(target)
    return target


def design_summary() -> dict[str, Any]:
    calc = design_calculations()
    return {
        "bom_items": len(PRIMARY_BOM),
        "component_count": sum(item.qty for item in PRIMARY_BOM),
        "derating": derating_summary(),
        "design_calculations": calc,
    }
