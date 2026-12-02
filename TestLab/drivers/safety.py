"""真实硬件授权与安全限制。

默认只允许虚拟测试。连接真实仪器必须同时满足：
1. 环境变量 ``TESTLAB_ENABLE_REAL_HARDWARE=1``；
2. 环境变量 ``TESTLAB_HARDWARE_AUTHORIZED=1``；
3. 显式提供电压/电流上限（不允许无限值）。

任何一项不满足都抛异常，禁止“悄悄连上真实设备”。
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Mapping


class HardwareNotAuthorizedError(RuntimeError):
    """未获得连接真实仪器的授权。"""


class HardwareSafetyError(RuntimeError):
    """真实仪器设定值超过安全限制。"""


@dataclass(frozen=True)
class SafetyLimits:
    max_voltage_v: float
    max_current_a: float

    def __post_init__(self) -> None:
        for label, value in (
            ("max_voltage_v", self.max_voltage_v),
            ("max_current_a", self.max_current_a),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{label} 必须是数字")
            if not math.isfinite(float(value)) or float(value) <= 0:
                raise ValueError(f"{label} 必须是有限正数")

    def check_voltage(self, voltage: float) -> None:
        if not math.isfinite(voltage) or voltage > self.max_voltage_v:
            raise HardwareSafetyError(
                f"电压设定 {voltage:g} V 超过安全上限 {self.max_voltage_v:g} V"
            )

    def check_current(self, current: float) -> None:
        if not math.isfinite(current) or current > self.max_current_a:
            raise HardwareSafetyError(
                f"电流设定 {current:g} A 超过安全上限 {self.max_current_a:g} A"
            )


def require_hardware_authorization(
    environ: Mapping[str, str] | None = None,
    limits: SafetyLimits | None = None,
) -> SafetyLimits:
    """校验授权环境变量与安全限值；失败时不返回任何后端。"""
    env = os.environ if environ is None else environ
    if env.get("TESTLAB_ENABLE_REAL_HARDWARE") != "1":
        raise HardwareNotAuthorizedError(
            "真实硬件默认关闭：未设置 TESTLAB_ENABLE_REAL_HARDWARE=1"
        )
    if env.get("TESTLAB_HARDWARE_AUTHORIZED") != "1":
        raise HardwareNotAuthorizedError(
            "真实硬件未授权：未设置 TESTLAB_HARDWARE_AUTHORIZED=1"
        )
    if limits is None:
        raise HardwareNotAuthorizedError(
            "连接真实仪器必须显式提供电压/电流安全上限"
        )
    return limits
