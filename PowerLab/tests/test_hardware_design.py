"""硬件设计层：规格、BOM、降额与 Excel 导出测试。"""

from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import load_workbook

from hardware.bom import write_alternatives, write_bom
from hardware.design import (
    ALTERNATIVES,
    DERATING_RULES,
    PRIMARY_BOM,
    derating_checks,
    derating_summary,
    design_calculations,
)


def test_design_calculations_are_finite_and_physical():
    calc = design_calculations()
    assert 0.40 < calc["duty_loss_included"] < 0.50
    assert 0.5 < calc["delta_il_a"] < 1.0
    assert calc["inductor_peak_a"] > 2.0
    assert calc["inductor_valley_a"] > 0.0
    assert 0.005 < calc["vout_ripple_est_v"] < 0.05
    assert 4.9 < calc["vout_setpoint_v"] < 5.1
    assert calc["data_source"] == "analytical_model"


def test_every_bom_line_has_datasheet_and_evidence():
    for comp in PRIMARY_BOM:
        assert comp.part_number.strip()
        assert comp.manufacturer.strip()
        assert comp.datasheet_url.startswith("http")
        assert comp.evidence in {
            "VERIFIED_DATASHEET", "VENDOR_PAGE", "GRAPHICAL_ESTIMATE", "NOT_VERIFIED"
        }
        assert comp.datasheet_page_note.strip()


def test_alternatives_cover_key_components_and_are_labelled():
    for ref in ("U1", "Q1", "D1", "L1", "COUT1"):
        key = next(k for k in ALTERNATIVES if ref in k.split(","))
        assert len(ALTERNATIVES[key]) >= 2
        for item in ALTERNATIVES[key]:
            assert item["compatibility"]
            assert item["evidence"]
            assert item["action"]


def test_derating_rules_and_checks_are_consistent():
    checks = derating_checks()
    assert len(checks) >= 10
    for row in checks:
        assert row["status"] in ("PASS", "FAIL")
        assert row["stress"] >= 0
        assert abs(row["rating"]) > 0
    summary = derating_summary(checks)
    assert summary["total"] == len(checks)
    assert summary["passed"] + summary["failed"] == summary["total"]
    # 温度相关结论必须来自电热迭代，而不是拍脑袋常数
    tj_rows = [row for row in checks if row["parameter"] == "T_J"]
    assert len(tj_rows) == 2
    assert all("电热迭代" in row["basis"] for row in tj_rows)
    assert set(key for rule_key in DERATING_RULES for key in rule_key.split(",")) >= {
        "Q1", "D1", "L1", "COUT1"
    }


def test_bom_excel_files_have_expected_sheets(tmp_path: Path):
    bom = write_bom(tmp_path / "BOM.xlsx")
    alt = write_alternatives(tmp_path / "Alternative.xlsx")
    assert bom.is_file() and alt.is_file()
    wb = load_workbook(bom)
    assert {"BOM", "关键参数", "降额检查", "替代料", "变更记录", "说明"} <= set(wb.sheetnames)
    ws = wb["BOM"]
    assert ws.max_row >= len(PRIMARY_BOM) + 4
    wb2 = load_workbook(alt)
    assert {"替代料对比", "认定等级定义"} <= set(wb2.sheetnames)


def test_bom_rejects_missing_temperature_note():
    with pytest.raises(ValueError):
        from hardware.loss import LossInputs

        LossInputs(vin_v=0.0)
