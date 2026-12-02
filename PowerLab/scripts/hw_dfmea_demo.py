"""生成 DFMEA Excel。支持把已验证的仿真证据写入“已验证证据”列。"""

from __future__ import annotations

import argparse

from hardware.dfmea import failure_modes, summary, write_dfmea
from hardware.reporting import PROJECT_ROOT, new_run_dir, write_json


EVIDENCE = {
    "输入电压": "SPICE 闭环 12→9 V / 12→16 V 阶跃，见 results/hardware_loop_*",
    "输出负载": "SPICE 0.5 Ω 重载解析（占空比饱和，无 OCP 模型）",
    "器件过热": "解析电热模型，见 results/hardware_thermal_*",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(PROJECT_ROOT / "docs" / "DFMEA.xlsx"))
    args = parser.parse_args()
    path = write_dfmea(args.output, EVIDENCE)
    run_dir = new_run_dir("hardware_dfmea")
    write_json(run_dir / "dfmea_summary.json", summary())
    print(f"DFMEA: {path}")
    print(summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
