"""第二阶段一键执行：PCBA 大纲 → 执行 → 不确定度 → 文档/报告。"""

from __future__ import annotations

import argparse
import json

from .common import timestamp_slug
from .report import generate_stage2_reports
from .runner import PCBAValidator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TestLab 第二阶段统一验证")
    parser.add_argument("--run-id", default=None, help="指定运行 ID；默认按时间生成")
    parser.add_argument("--dut", action="append", default=None, help="只运行指定 DUT，可重复")
    parser.add_argument("--item", action="append", default=None, help="只运行指定用例，可重复")
    parser.add_argument("--repeats", type=int, default=1, help="重复次数（≥1）")
    args = parser.parse_args(argv)

    run_id = args.run_id or f"stage2_{timestamp_slug()}"
    artifacts = PCBAValidator().run(
        run_id=run_id,
        dut_filter=args.dut,
        item_filter=args.item,
        repeats=args.repeats,
        write=True,
    )
    print(json.dumps(artifacts.summary["counts"], ensure_ascii=False))
    print(f"pass_rate={artifacts.summary['pass_rate_percent']:.2f}% "
          f"coverage={artifacts.summary['requirement_coverage_percent']:.2f}%")
    result = generate_stage2_reports(run_id)
    print(f"report={result['html']}")
    for key, path in result["docs"].items():
        print(f"doc[{key}]={path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
