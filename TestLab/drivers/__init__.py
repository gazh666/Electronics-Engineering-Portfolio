"""统一仪器适配层（第二阶段）。

模块边界
--------
- ``catalog``：仪器类别与 SCPI 能力清单，逐条标注验证状态；
- ``safety``：真实硬件授权与电压/电流安全限制；
- ``backend``：SimulationBackend（PyVISA-sim）与 RealBackend（真实 VISA）；
- ``adapter``：统一连接、超时、异常、错误队列、重连与安全关闭。

真实硬件默认关闭：未设置授权环境变量时，RealBackend 直接拒绝连接。
"""

from __future__ import annotations

from .adapter import InstrumentAdapter
from .backend import RealBackend, SimulationBackend, create_backend
from .catalog import CATALOG, InstrumentCapability, capability
from .safety import (
    HardwareNotAuthorizedError,
    HardwareSafetyError,
    SafetyLimits,
    require_hardware_authorization,
)

__all__ = [
    "InstrumentAdapter",
    "SimulationBackend",
    "RealBackend",
    "create_backend",
    "CATALOG",
    "InstrumentCapability",
    "capability",
    "SafetyLimits",
    "HardwareNotAuthorizedError",
    "HardwareSafetyError",
    "require_hardware_authorization",
]
