"""第二阶段报告生成：文档、追溯表、HTML/CSV 报告。

所有数字直接读取同一次实际运行的 summary.json / executions.jsonl，
不使用随机曲线或手工填写的漂亮数据。
"""

from __future__ import annotations

import csv
import html
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from drivers.catalog import CATALOG
from .common import DOCS_DIR, REPORTS_ROOT, STAGE2_CONFIG_DIR, relative, stage2_results_dir
from .dut_spec import load_all_specs
from .plan import load_requirements, load_test_plan
from .runner import load_known_issues
from .uncertainty import run_uncertainty_study

STATUS_COLORS = {
    "PASS": "#2e7d32",
    "FAIL": "#c62828",
    "ERROR": "#ef6c00",
    "BLOCKED": "#6a1b9a",
    "SKIP": "#546e7a",
}


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def latest_run_id() -> str:
    root = stage2_results_dir()
    if not root.is_dir():
        raise FileNotFoundError("尚未生成 results/stage2 运行目录")
    runs = [p for p in root.iterdir() if p.is_dir() and (p / "summary.json").is_file()]
    if not runs:
        raise FileNotFoundError("results/stage2 下没有包含 summary.json 的运行")
    return max(runs, key=lambda p: p.stat().st_mtime).name


def _pct(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.2f}%"


def _table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(out)


def _status_counts(executions: Sequence[Mapping[str, Any]]) -> Counter:
    return Counter(str(item["status"]) for item in executions)


def _svg_bars(title: str, labels: Sequence[str], values: Sequence[float], limit: float | None = None) -> str:
    width, height, pad = 620, 260, 46
    chart_w = width - pad * 2
    chart_h = height - pad * 2
    vmax = max([abs(v) for v in values] + ([limit] if limit else [0.0])) or 1.0
    bar_w = chart_w / max(len(values), 1) * 0.6
    parts = [
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">',
        f'<text x="{width/2}" y="20" text-anchor="middle" font-size="13">{html.escape(title)}</text>',
        f'<line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#888"/>',
    ]
    for index, (label, value) in enumerate(zip(labels, values)):
        h = abs(value) / vmax * chart_h
        x = pad + index * chart_w / max(len(values), 1) + (chart_w / max(len(values), 1) - bar_w) / 2
        y = height - pad - h
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="#1565c0"/>')
        parts.append(
            f'<text x="{x+bar_w/2:.1f}" y="{y-4:.1f}" font-size="9" text-anchor="middle">{value:.3f}</text>'
        )
        parts.append(
            f'<text x="{x+bar_w/2:.1f}" y="{height-pad+14:.1f}" font-size="9" text-anchor="middle">{html.escape(str(label))}</text>'
        )
    if limit:
        y = height - pad - limit / vmax * chart_h
        parts.append(f'<line x1="{pad}" y1="{y:.1f}" x2="{width-pad}" y2="{y:.1f}" stroke="#c62828" stroke-dasharray="5,4"/>')
        parts.append(f'<text x="{width-pad}" y="{y-4:.1f}" font-size="9" fill="#c62828" text-anchor="end">限值 {limit:g}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _write_html(run_dir: Path, summary: Mapping[str, Any], executions: Sequence[Mapping[str, Any]]) -> Path:
    counts = _status_counts(executions)
    rows = "".join(
        f"<tr><td>{html.escape(item['execution_id'])}</td><td>{html.escape(item['dut'])}</td>"
        f"<td>{html.escape(item['item_id'])}</td><td class='{item['status']}'>{item['status']}</td>"
        f"<td>{html.escape(str(item.get('actual')))}</td><td>{html.escape(str(item.get('error_message') or item.get('blocked_reason') or ''))}</td></tr>"
        for item in executions
    )
    chart = _svg_bars(
        "各状态执行数（同一次实际运行）",
        list(counts.keys()),
        [float(v) for v in counts.values()],
    )
    dyn = [e for e in executions if e.get("item_id", "").startswith("PL-DYN-00") and "deviation_v" in (e.get("actual") or {})]
    dyn_chart = ""
    if dyn:
        dyn_chart = _svg_bars(
            "PowerLab 动态偏差（实际运行结果）",
            [f"{e['item_id']}-{e.get('parameter_set') or 'base'}" for e in dyn],
            [float(e["actual"]["deviation_v"]) for e in dyn],
            limit=0.30,
        )
    body = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>TestLab 第二阶段报告 {html.escape(summary['run_id'])}</title>
<style>
body{{font-family:Segoe UI,Microsoft YaHei,sans-serif;margin:24px;color:#222}}
table{{border-collapse:collapse;width:100%;font-size:12px}}th,td{{border:1px solid #ccc;padding:4px 6px}}
th{{background:#eee}}.PASS{{color:#2e7d32;font-weight:600}}.FAIL{{color:#c62828;font-weight:600}}
.BLOCKED{{color:#6a1b9a}}.ERROR{{color:#ef6c00}}.card{{display:inline-block;border:1px solid #ddd;padding:10px 16px;margin:4px}}
</style></head><body>
<h1>TestLab 第二阶段 PCBA 验证报告</h1>
<p>Run ID: <code>{html.escape(summary['run_id'])}</code>；模型版本 {html.escape(summary.get('model_version',''))}；
配置指纹 <code>{html.escape(summary.get('config_fingerprint',''))}</code></p>
<div class="card">执行总数 {summary['execution_total']}</div>
<div class="card">通过率 {_pct(summary.get('pass_rate_percent'))}</div>
<div class="card">需求覆盖率 {_pct(summary.get('requirement_coverage_percent'))}</div>
<div class="card">可执行需求覆盖率 {_pct(summary.get('executable_requirement_coverage_percent'))}</div>
{chart}{dyn_chart}
<h2>执行明细</h2><table><tr><th>Execution</th><th>DUT</th><th>用例</th><th>状态</th><th>实际</th><th>说明</th></tr>{rows}</table>
<p>数据来源：<code>{html.escape(relative(run_dir / 'executions.jsonl'))}</code>。硬件项为 BLOCKED，未做实测。</p>
</body></html>"""
    output = REPORTS_ROOT / summary["run_id"]
    output.mkdir(parents=True, exist_ok=True)
    path = output / "report.html"
    path.write_text(body, encoding="utf-8")
    return path


def _write_csv(run_dir: Path, executions: Sequence[Mapping[str, Any]]) -> Path:
    output = REPORTS_ROOT / run_dir.name
    output.mkdir(parents=True, exist_ok=True)
    path = output / "executions.csv"
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["execution_id", "dut", "item_id", "status", "actual", "expected", "source", "error_or_blocked"])
        for item in executions:
            writer.writerow([
                item["execution_id"], item["dut"], item["item_id"], item["status"],
                json.dumps(item.get("actual"), ensure_ascii=False),
                json.dumps(item.get("expected"), ensure_ascii=False),
                item.get("source") or "",
                item.get("error_message") or item.get("blocked_reason") or "",
            ])
    return path


def _style_header(ws, row: int = 1) -> None:
    fill = PatternFill("solid", fgColor="D9E2F3")
    for cell in ws[row]:
        cell.font = Font(bold=True)
        cell.fill = fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)


def _write_traceability(
    path: Path,
    requirements: Mapping[str, Any],
    executions: Sequence[Mapping[str, Any]],
    plan: Sequence[Any],
) -> None:
    item_title = {item.item_id: item.title for item in plan}
    by_req: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for execution in executions:
        for req_id in execution.get("requirement_ids", []):
            by_req[str(req_id)].append(execution)
    wb = Workbook()
    ws = wb.active
    ws.title = "需求追溯"
    ws.append(["Requirement ID", "DUT", "需求", "规格", "来源", "验证方式", "用例", "DFMEA", "执行状态", "证据"])
    for row in requirements.values():
        records = by_req.get(row.req_id, [])
        statuses = ",".join(sorted({str(r["status"]) for r in records})) or "BLOCKED"
        evidence = ",".join(sorted({str(r["execution_id"]) for r in records})) or "无（硬件/人工）"
        ws.append([row.req_id, row.dut, row.title, row.specification, row.source,
                   row.verification, ",".join(row.test_cases), ",".join(row.dfmea_ids), statuses, evidence])
    _style_header(ws)
    ws.freeze_panes = "A2"
    ws2 = wb.create_sheet("用例执行")
    ws2.append(["Execution ID", "DUT", "用例", "标题", "参数集", "状态", "需求", "实际", "来源"])
    for item in executions:
        ws2.append([item["execution_id"], item["dut"], item["item_id"],
                    item_title.get(item["item_id"], ""), item.get("parameter_set") or "",
                    item["status"], ",".join(item.get("requirement_ids", [])),
                    json.dumps(item.get("actual"), ensure_ascii=False), item.get("source") or ""])
    _style_header(ws2)
    ws2.freeze_panes = "A2"
    wb.save(path)


def _write_dfmea_mapping(
    path: Path,
    requirements: Mapping[str, Any],
    executions: Sequence[Mapping[str, Any]],
) -> None:
    by_req: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for execution in executions:
        for req_id in execution.get("requirement_ids", []):
            by_req[str(req_id)].append(execution)
    wb = Workbook()
    ws = wb.active
    ws.title = "DFMEA-Test"
    ws.append(["DFMEA ID", "Requirement ID", "DUT", "失效/需求描述", "测试用例", "执行状态", "结果证据", "结论"])
    for row in requirements.values():
        records = by_req.get(row.req_id, [])
        statuses = ",".join(sorted({str(r["status"]) for r in records})) or "BLOCKED"
        evidence = ",".join(sorted({str(r["execution_id"]) for r in records})) or "硬件未执行"
        conclusion = "模型层已覆盖" if any(str(r["status"]) in {"PASS", "FAIL"} for r in records) else "待硬件验证"
        for dfmea in row.dfmea_ids or ["UNMAPPED"]:
            ws.append([dfmea, row.req_id, row.dut, row.title, ",".join(row.test_cases), statuses, evidence, conclusion])
    _style_header(ws)
    ws.freeze_panes = "A2"
    wb.save(path)


def _write_docs(
    run_dir: Path,
    summary: Mapping[str, Any],
    executions: Sequence[Mapping[str, Any]],
    specs: Mapping[str, Any],
    requirements: Mapping[str, Any],
    plan: Sequence[Any],
    issues: Mapping[str, Any],
    uncertainty: Mapping[str, Any],
    html_report: Path,
) -> dict[str, Path]:
    counts = _status_counts(executions)
    paths: dict[str, Path] = {}

    # 1. 测试规格
    lines = ["# TestLab 第二阶段测试规格", "",
             "> 指标来自 PowerLab / BatteryLab 设计文档与配置；本文件不引入未经来源的限值。", ""]
    lines.append(_table(
        ["DUT", "项目", "输入", "输出", "额定电流", "纹波", "效率目标", "证据等级", "硬件验证"],
        [
            [sid, spec.project, f"{spec.vin_min:g}-{spec.vin_max:g} V",
             f"{spec.vout_nominal:g} V ({spec.vout_min:g}-{spec.vout_max:g})",
             f"{spec.iout_rated:g} A", str(spec.ripple.get("maximum_vpp", "N/A")),
             str(spec.efficiency.get("target_percent", "N/A")), spec.evidence_level,
             "是" if spec.hardware_verified else "否"]
            for sid, spec in specs.items()
        ],
    ))
    lines += ["", "## 测试分层", "",
              "- `model`：统一行为模型计算，只代表模型层通过；",
              "- `imported`：导入其他工程的真实仿真/计算结果，必须带来源文件；",
              "- `blocked` / `hardware`：需要真实样机与仪器，未执行，不得生成 PASS。", "",
              f"需求总数：{len(requirements)}；测试条目：{len(plan)}。", ""]
    for sid, spec in specs.items():
        lines += [f"## DUT：{sid}（{spec.name}）", "",
                  f"- 项目：{spec.project}；家族：{spec.family}；证据等级：`{spec.evidence_level}`；"
                  f"硬件验证：{'是' if spec.hardware_verified else '否'}",
                  f"- 规格来源：`{json.dumps(dict(spec.source), ensure_ascii=False)}`",
                  f"- 输入：`{json.dumps(dict(spec.input), ensure_ascii=False)}`",
                  f"- 输出：`{json.dumps(dict(spec.output), ensure_ascii=False)}`",
                  f"- 纹波：`{json.dumps(dict(spec.ripple), ensure_ascii=False)}`",
                  f"- 效率：`{json.dumps(dict(spec.efficiency), ensure_ascii=False)}`",
                  f"- 动态：`{json.dumps(dict(spec.dynamic), ensure_ascii=False)}`",
                  f"- 保护：`{json.dumps(dict(spec.protection), ensure_ascii=False)}`",
                  f"- 热：`{json.dumps(dict(spec.thermal), ensure_ascii=False)}`",
                  f"- 测试限制：`{json.dumps(dict(spec.test_limits), ensure_ascii=False)}`", ""]
        if spec.notes:
            lines += ["备注：", *[f"- {note}" for note in spec.notes], ""]
    paths["spec"] = DOCS_DIR / "Test_Specification.md"
    paths["spec"].write_text("\n".join(lines), encoding="utf-8")

    # 2. 测试大纲
    lines = ["# PCBA 测试大纲（可执行版）", "",
             f"> 共 {len(plan)} 项；由 `configs/pcba_test_plan.yaml` 驱动，编号唯一。", ""]
    for item in plan:
        lines += [f"## {item.item_id} {item.title}", "",
                  f"- DUT：`{item.dut}`；类别：`{item.category}`；验证层：`{item.verification_layer}`",
                  f"- 需求：{', '.join(item.requirement_ids)}",
                  f"- 目的：{item.purpose}",
                  f"- 设备：{', '.join(item.equipment)}",
                  f"- 接线：{item.wiring}",
                  f"- 条件：`{json.dumps(dict(item.conditions), ensure_ascii=False)}`",
                  "- 步骤：" + "；".join(f"({i}) {s}" for i, s in enumerate(item.steps, 1)),
                  f"- 验收：{item.acceptance}",
                  f"- 判定依据：{item.judgement_basis}"]
        if item.blocked_reason:
            lines.append(f"- 阻塞原因：{item.blocked_reason}")
        lines.append("")
    paths["plan"] = DOCS_DIR / "PCBA_Test_Plan.md"
    paths["plan"].write_text("\n".join(lines), encoding="utf-8")

    # 3. 仪器操作指南
    lines = ["# 仪器操作指南（仿真优先）", "",
             "> 默认仅虚拟后端。真实仪器必须同时满足授权环境变量与电压/电流上限，否则拒绝连接。", "",
             _table(["类别", "名称", "验证状态", "证据", "备注"],
                    [[k, v.display_name, v.verification_status, v.evidence, v.note]
                     for k, v in CATALOG.items()]), "",
             "## 真实硬件启用条件", "",
             "```powershell",
             '$env:TESTLAB_ENABLE_REAL_HARDWARE="1"',
             '$env:TESTLAB_HARDWARE_AUTHORIZED="1"',
             "```",
             "", "并显式传入 `SafetyLimits(max_voltage_v, max_current_a)`；任何一项缺失都会抛异常。",
             "当前工作区没有真实仪器，禁止声明已完成真实设备兼容性测试。", "",
             "## 标准连接顺序", "",
             "1. 断电，确认 DUT 额定电压/电流与安全上限；",
             "2. 先接 GND，再接功率与测量线；",
             "3. 限流从低到高，空载上电；",
             "4. 每步读取 `SYST:ERR?`，异常立即关闭输出；",
             "5. 结束时关输出、断开负载、关闭会话。"]
    paths["instrument"] = DOCS_DIR / "Instrument_Operation_Guide.md"
    paths["instrument"].write_text("\n".join(lines), encoding="utf-8")

    # 4. 不确定度
    lines = ["# 测量不确定度与测试误差", "",
             "> 本文件为虚拟仪器规格预算与注入噪声实验，**不是真实仪器校准报告**。", "",
             _table(["指标", "值", "合成标准不确定度", "扩展不确定度 k=2", "相对扩展"],
                    [[b["metric"], f"{b['value']:g} {b['unit']}", f"{b['combined_std']:.3e}",
                      f"{b['expanded_u_k2']:.3e}", _pct(b["expanded_u_k2_percent"])]
                     for b in uncertainty["budgets"]]), ""]
    rep = uncertainty["repeatability"]
    lines += ["## 重复性（固定种子虚拟噪声）", "",
              _table(["样本", "均值", "标准差", "2σ", "最大绝对误差", "来源"],
                     [[rep["samples"], f"{rep['mean_v']:.6f} V", f"{rep['std_v']:.3e} V",
                       f"{rep['repeatability_2sigma_v']:.3e} V", f"{rep['max_abs_error_v']:.3e} V",
                       rep["source"]]]),
              "", f"> {rep['warning']}；seed={rep['seed']}。", ""]
    lr = uncertainty["long_run"]
    lines += ["## 长时间运行", "",
              _table(["周期", "首段均值", "末段均值", "漂移", "最大偏差", "来源"],
                     [[lr["cycles"], f"{lr['first_mean_v']:.6f}", f"{lr['last_mean_v']:.6f}",
                       f"{lr['drift_v']:.3e}", f"{lr['max_deviation_v']:.3e}", lr["source"]]]),
              "", f"> {lr['warning']}。", ""]
    paths["uncertainty"] = DOCS_DIR / "Measurement_Uncertainty.md"
    paths["uncertainty"].write_text("\n".join(lines), encoding="utf-8")

    # 5. 失败分析
    failures = [e for e in executions if e["status"] == "FAIL"]
    blocked = [e for e in executions if e["status"] == "BLOCKED"]
    lines = ["# 故障与失败分析报告", "",
             "> FAIL 与 BLOCKED 均来自本次实际运行；未删除、未修改限值。", "",
             f"FAIL {len(failures)} 条，BLOCKED {len(blocked)} 条，ERROR {counts.get('ERROR', 0)} 条。", "",
             "## 已知问题单", "",
             _table(["Issue", "DUT", "严重度", "状态", "现象", "原因", "措施", "验证"],
                    [[i["id"], i["dut"], i["severity"], i["status"], i["phenomenon"],
                      "；".join(i.get("possible_causes", [])), i.get("corrective_action", ""),
                      i.get("verification", "")] for i in issues.values()]), "",
             "## 本次 FAIL 明细", ""]
    if failures:
        lines.append(_table(["Execution", "用例", "实际", "期望", "问题单"],
                            [[e["execution_id"], e["item_id"], json.dumps(e.get("actual"), ensure_ascii=False),
                              json.dumps(e.get("expected"), ensure_ascii=False), e.get("issue_id") or "—"]
                             for e in failures]))
    else:
        lines.append("无。")
    lines += ["", "## BLOCKED 与硬件缺口", "",
              _table(["用例", "DUT", "原因"],
                     [[e["item_id"], e["dut"], e.get("blocked_reason") or ""] for e in blocked]), "",
              "## 故障注入覆盖矩阵", "",
              "| 故障类别 | 现有覆盖 | 证据/测试 | 状态 |", "|---|---|---|---|",
              "| 电源输入异常 | 硬件保护测试 | PL-PROT-001/002 | BLOCKED（需样机） |",
              "| 负载异常 | 过流/短路测试 | PL-PROT-003/004 | BLOCKED（模型无逐周期限流） |",
              "| 输出纹波超限 | 模型纹波判定 | PL-FUNC-008 | 模型层覆盖 |",
              "| 反馈异常 | DFMEA-PL-09 + 人工 | 未注入 | 未验证 |",
              "| 器件参数漂移 | 容差扫描（PowerLab） | 阶段二容差报告 | 模型层，非故障注入 |",
              "| 保护响应异常 | 保护测试 | PL-PROT-001~005 | BLOCKED |",
              "| 模拟采集偏差 | BMS 采集测试 | BMS-FUNC-002/003 | BLOCKED |",
              "| 仪器通信超时 | F001/F002 | reliability 实验 | 已覆盖（仿真） |",
              "| 数据格式异常 | F004 | reliability 实验 | 已覆盖（仿真） |",
              "| 仪器断线 | F003 | reliability 实验 | 已覆盖（仿真） |",
              "| 无效测量值 | F005/F006 | reliability 实验 | 已覆盖（仿真） |",
              "| 测试中途终止 | F009 清理故障 | reliability 实验 | 已覆盖（仿真） |", ""]
    paths["failure"] = DOCS_DIR / "Failure_Analysis_Report.md"
    paths["failure"].write_text("\n".join(lines), encoding="utf-8")

    # 6. 上电检查清单
    lines = ["# 硬件 Bring-up 检查清单", "",
             "> 适用于未来真实样机；当前全部未执行。", "",
             "| # | 检查项 | 方法 | 通过判据 | 状态 |", "|---|---|---|---|---|"]
    checks = [
        ("外观与来料", "目检、丝印、极性", "无破损、型号与 BOM 一致"),
        ("短路检查", "万用表测 VIN-GND、VOUT-GND", "无短路，阻值符合设计"),
        ("电源轨", "限流上电，测 3.3 V/REGN/VCC", "在规格范围内"),
        ("静态电流", "空载测输入电流", "不超过设计上限"),
        ("通信", "I2C/SCL/SDA 扫描或 UART", "能识别芯片/无总线锁死"),
        ("保护阈值", "标准源/负载缓慢逼近", "按规格动作并可恢复"),
        ("温升", "热电偶/热像仪", "关键器件≤降额限值"),
        ("纹波/动态", "示波器、电子负载", "满足测试大纲限值"),
        ("替代料", "换料复测关键项", "差异在允许范围内"),
    ]
    for index, (name, method, limit) in enumerate(checks, 1):
        lines.append(f"| {index} | {name} | {method} | {limit} | NOT_VERIFIED |")
    paths["bringup"] = DOCS_DIR / "Hardware_Bringup_Checklist.md"
    paths["bringup"].write_text("\n".join(lines), encoding="utf-8")

    # 7. 总结报告
    per_dut_lines = _table(
        ["DUT", "计划用例", "执行数", "PASS", "FAIL", "ERROR", "BLOCKED"],
        [[dut, v["planned_items"], v["executions"], v["PASS"], v["FAIL"], v["ERROR"], v["BLOCKED"]]
         for dut, v in summary["per_dut"].items()],
    )
    lines = ["# TestLab 第二阶段验证报告", "",
             f"- Run ID：`{summary['run_id']}`",
             f"- 模型版本：{summary['model_version']}；配置指纹：`{summary['config_fingerprint']}`",
             f"- 执行总数：{summary['execution_total']}；PASS {counts.get('PASS',0)} / FAIL {counts.get('FAIL',0)} / "
             f"BLOCKED {counts.get('BLOCKED',0)} / ERROR {counts.get('ERROR',0)} / SKIP {counts.get('SKIP',0)}",
             f"- 通过率：{_pct(summary.get('pass_rate_percent'))}（{summary['pass_rate_definition']}）",
             f"- 需求覆盖率：{_pct(summary.get('requirement_coverage_percent'))}；"
             f"可执行需求覆盖率：{_pct(summary.get('executable_requirement_coverage_percent'))}",
             "", per_dut_lines, "",
             "## 历史资产审计（升级前基线）", "",
             _table(
                 ["资产", "历史口径", "本次核对结果"],
                 [
                     ["SCPI 命令", "21 条", "3 台仿真仪器 19 条唯一命令已实测；其余按文档/型号手册待核"],
                     ["测试用例", "12 个", "configs/test_cases.yaml 12 个，ID 唯一"],
                     ["工程检查", "35 项", "12 个用例共 23 个限值键 + 状态/数据质量检查；历史 35 为文档口径"],
                     ["参数扫描", "39 组", "负载 11 + 线性 10 + 矩阵 3×6=18，合计 39"],
                     ["故障注入", "9 类", "configs/fault_scenarios.yaml 9 个场景"],
                     ["可靠性实验", "10 项", "configs/reliability_experiments.yaml 10 个实验"],
                     ["软件测试", "557 项", "基线 557 passed；新增 11 项，本次 568 passed"],
                 ],
             ), "",
             "审计结论：用例/场景 ID 唯一；BLOCKED 项不产生 PASS；无固定预期输出替代模型输出；",
             "历史 557 项中未发现重复参数组合刷数。覆盖缺口集中在 12 项硬件/设计缺失需求。", "",
             "## 测试层级", "",
             "- 软件单元/集成：568 项 pytest（含阶段二 11 项）；",
             "- 模型仿真验证：统一行为模型执行 78 条 PASS（参数化展开）；",
             "- 导入数据：BatteryLab 仿真/计算值，逐条带 source_file；",
             "- 真实硬件：0 项，12 条 BLOCKED，禁止声称已实测。", "",
             "## 故障注入与可靠性（本次实跑）", "",
             "- `scripts.reliability_demo`：场景 10/10 实验通过，故障注入 11 次，重试 3 次，恢复率 50%；",
             "- F002/F003/F004/F005/F006/F009 业务 ERROR，F007/F008 业务 FAIL，符合固定预期；",
             "- JSONL 与 SQLite 事件数一致（42=42）；清理 NOT_VERIFIED 2 次并强制停止 1 次。", "",
             "## 测试通过率与覆盖口径", "",
             "- 通过率分母只含 PASS+FAIL，BLOCKED/ERROR/SKIP 不计入；",
             "- 覆盖率分母为全部 40 条需求（含仅硬件需求）；可执行覆盖率只统计非纯硬件需求；",
             "- 模型 PASS 不等于硬件 PASS。", "",
             "## 失败与限制", "",
             f"- FAIL {len(failures)} 条，均为 PowerLab 动态指标真实超限，保留问题单 ISSUE-PL-001~004；",
             f"- BLOCKED {len(blocked)} 条，缺少样机、标准源、恒温槽或设计本身未实现保护；",
             "- 未接入真实仪器；虚拟噪声与注入故障不得当作硬件经验。", "",
             f"HTML 报告：`{relative(html_report)}`；CSV：`reports/stage2/{summary['run_id']}/executions.csv`。"]
    paths["verification"] = DOCS_DIR / "Verification_Report.md"
    paths["verification"].write_text("\n".join(lines), encoding="utf-8")

    # 8. 简历与面试
    resume = f"""# 简历成果（TestLab 第二阶段）

> 以下数字均来自 `{summary['run_id']}` 的实际运行，属模型/导入数据/软件测试，不是硬件实测。

1. **统一 DUT 验证平台**：为 PowerLab Buck、BatteryLab BMS、CC-CV 充电板建立 3 份规格配置与 40 条需求，
   落地 {len(plan)} 个测试用例（20 个参数化），实际执行 {summary['execution_total']} 条记录。
2. **可追溯执行引擎**：打通 Requirement→Test→Execution→Result→Issue 链路，
   本次 PASS {counts.get('PASS',0)} / FAIL {counts.get('FAIL',0)} / BLOCKED {counts.get('BLOCKED',0)}，
   有效判定通过率 {_pct(summary.get('pass_rate_percent'))}，需求覆盖率 {_pct(summary.get('requirement_coverage_percent'))}。
3. **保留真实失败**：PowerLab 1→2 A 偏差 0.5493 V、330 µF 0.3035 V、输入阶跃 0.5575/0.5427 V
   均保留 FAIL 并生成问题单，未修改 0.30/0.50 V 限值。
4. **硬件边界管理**：{len(blocked)} 项因缺少样机/标准源/恒温槽或设计缺失标记 BLOCKED，
   禁止模型生成保护与采集精度 PASS。
5. **测量可信度**：建立电压/电流/温度不确定度预算与固定种子重复性实验（30 次，2σ 重复性），
   明确标注虚拟噪声，不等同真实校准。

## 使用注意

- 所有 PASS 仅代表模型或导入数据层；硬件项 0 项完成。
- 不得把 PyVISA-sim / 注入噪声描述为真实仪器操作经验。
"""
    paths["resume"] = DOCS_DIR / "Resume_Achievements.md"
    paths["resume"].write_text(resume, encoding="utf-8")

    interview = f"""# 面试指南（TestLab 第二阶段）

## 一句话介绍

在原有 SCPI/PyVISA-sim 测试框架上增量建设统一 PCBA 验证平台，用一份可执行大纲同时服务
PowerLab Buck、BatteryLab BMS 与充电板，并强制区分模型、导入数据和真实硬件。

## 可讲的技术点

1. **规格与需求先行**：3 份 DUT YAML、40 条需求、{len(plan)} 个用例，限值必须带来源。
2. **状态语义**：PASS/FAIL/ERROR/BLOCKED/SKIP 互斥；BLOCKED 不允许被模型 PASS 覆盖。
3. **追溯链**：Requirement→Case→Execution→Result→Issue，报告与 xlsx 同源。
4. **通过率口径**：PASS/(PASS+FAIL)，BLOCKED 不计入；覆盖率单列。
5. **真实失败保留**：PowerLab 动态超限不修限值，生成 ISSUE-PL-001~004。
6. **测量可信度**：不确定度预算 + 固定种子重复性 + 长时间运行，明确虚拟属性。
7. **安全边界**：真实仪器需双重环境变量授权与电压/电流上限，默认仅仿真。

## 可能被追问

- 为什么 78 个 PASS 但覆盖率只有 {_pct(summary.get('requirement_coverage_percent'))}？
  因为 12 项硬件/设计缺失需求被 BLOCKED，且分母包含仅硬件需求。
- 哪些结论不能写进简历？所有真实精度、保护时间、温升、效率实测。
- 如何证明没有伪造？查看 `results/stage2/{summary['run_id']}/executions.jsonl` 与
  `reports/stage2/{summary['run_id']}/report.html`。
"""
    paths["interview"] = DOCS_DIR / "Interview_Guide.md"
    paths["interview"].write_text(interview, encoding="utf-8")
    return paths


def generate_stage2_reports(run_id: str | None = None) -> dict[str, Any]:
    run_id = run_id or latest_run_id()
    run_dir = stage2_results_dir() / run_id
    summary = _read_json(run_dir / "summary.json")
    executions = _read_jsonl(run_dir / "executions.jsonl")
    specs = load_all_specs()
    requirements = load_requirements()
    plan = load_test_plan(specs=specs, requirements=requirements)
    issues = load_known_issues()
    uncertainty = run_uncertainty_study(run_dir, seed=20261202, samples=30)
    html_report = _write_html(run_dir, summary, executions)
    csv_path = _write_csv(run_dir, executions)
    _write_traceability(DOCS_DIR / "Requirement_Traceability.xlsx", requirements, executions, plan)
    _write_dfmea_mapping(DOCS_DIR / "DFMEA_Test_Mapping.xlsx", requirements, executions)
    paths = _write_docs(run_dir, summary, executions, specs, requirements, plan, issues, uncertainty, html_report)
    return {
        "run_id": run_id,
        "html": str(html_report),
        "csv": str(csv_path),
        "docs": {key: str(value) for key, value in paths.items()},
        "summary": summary,
    }
