"""DFMEA 条目完整性与 Excel 导出测试。"""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from hardware.dfmea import HEADERS, failure_modes, summary, write_dfmea


def test_each_failure_mode_is_complete():
    modes = failure_modes()
    assert len(modes) >= 16
    for mode in modes:
        assert mode.function and mode.failure_mode and mode.cause
        assert mode.local_effect and mode.system_effect
        assert 1 <= mode.severity <= 10
        assert 1 <= mode.occurrence <= 10
        assert 1 <= mode.detection_rating <= 10
        assert mode.rpn == mode.severity * mode.occurrence * mode.detection_rating
        assert mode.risk in ("HIGH", "MEDIUM", "LOW")
        assert mode.action and mode.validation


def test_required_failure_coverage():
    names = " ".join(mode.failure_mode + mode.item for mode in failure_modes())
    for keyword in ("短路", "开路", "饱和", "过压", "欠压", "过载", "过热", "焊点"):
        assert keyword in names


def test_dfmea_excel_export(tmp_path: Path):
    path = write_dfmea(tmp_path / "DFMEA.xlsx", {"输入电压": "SPICE 验证"})
    assert path.is_file()
    wb = load_workbook(path)
    ws = wb["DFMEA"]
    assert ws.max_row >= len(failure_modes()) + 4
    assert ws.cell(row=4, column=1).value == HEADERS[0]


def test_summary_counts_match():
    payload = summary()
    assert payload["total"] == len(failure_modes())
    assert payload["high_risk"] <= payload["total"]
    assert payload["max_rpn"] >= 1
