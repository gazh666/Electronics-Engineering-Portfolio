"""生成工程 BOM、替代料表与降额检查结果。"""

from __future__ import annotations

from pathlib import Path

from hardware.bom import design_summary, write_alternatives, write_bom
from hardware.design import PRIMARY_BOM, design_calculations, derating_checks
from hardware.reporting import PROJECT_ROOT, new_run_dir, write_json


def main() -> int:
    bom_path = write_bom(PROJECT_ROOT / "hardware" / "BOM.xlsx")
    alt_path = write_alternatives(PROJECT_ROOT / "hardware" / "Alternative_Parts.xlsx")
    run_dir = new_run_dir("hardware_bom")
    payload = {
        "bom_path": str(bom_path.relative_to(PROJECT_ROOT)),
        "alternatives_path": str(alt_path.relative_to(PROJECT_ROOT)),
        "component_lines": len(PRIMARY_BOM),
        "total_quantity": sum(item.qty for item in PRIMARY_BOM),
        "design_calculations": design_calculations(),
        "derating": derating_checks(),
        "summary": design_summary(),
        "data_source": "analytical_model",
    }
    write_json(run_dir / "bom_summary.json", payload)
    print(f"BOM: {bom_path}")
    print(f"替代料: {alt_path}")
    print(f"结果: {run_dir}")
    print(f"降额: {payload['summary']['derating']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
