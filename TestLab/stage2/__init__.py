"""TestLab 第二阶段：电源 PCBA 工程验证与自动化测试升级。

本包在既有 instruments/models/bench/analysis/engine/reliability 之上做增量扩展，
不替换原有阶段一至十的功能。

数据边界
--------
- 全部执行结果来自 PyVISA-sim 虚拟仪器、本包统一行为模型，或从
  PowerLab / BatteryLab 既有真实仿真产物导入的数值；
- `real_hardware` 数据当前不存在，任何真实仪器结论只能是 NOT_VERIFIED；
- 不允许把模型结果写成硬件实测。
"""

from __future__ import annotations

STAGE2_VERSION = "2.0.0"

__all__ = ["STAGE2_VERSION"]
