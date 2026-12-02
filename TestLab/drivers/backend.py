"""仪器后端：SimulationBackend 与 RealBackend。

默认 SimulationBackend（PyVISA-sim）。RealBackend 必须同时获得环境变量授权
与显式 SafetyLimits，否则构造即失败；当前工作区没有真实仪器。
"""

from __future__ import annotations

from typing import Any, Mapping

import pyvisa
from pyvisa.resources import MessageBasedResource

from core.paths import CONFIG_DIR
from instruments import InstrumentManager

from .safety import SafetyLimits, require_hardware_authorization


class SimulationBackend:
    """基于 PyVISA-sim 的仿真后端。"""

    kind = "simulation"

    def __init__(self, config_path: Any = None) -> None:
        self.config_path = config_path or (CONFIG_DIR / "instruments.yaml")
        self._manager: InstrumentManager | None = None

    def open(self) -> "SimulationBackend":
        if self._manager is None:
            self._manager = InstrumentManager(self.config_path)
            self._manager.open()
        return self

    def discover(self) -> list[str]:
        return list(self._manager.discover()) if self._manager else []

    def session(self, role: str) -> Any:
        self.open()
        if role == "psu":
            return self._manager.get_power_supply()
        if role == "dmm":
            return self._manager.get_multimeter()
        if role == "load":
            return self._manager.get_electronic_load()
        raise KeyError(f"仿真后端不支持角色: {role}")

    def close(self) -> None:
        if self._manager is not None:
            self._manager.close()
            self._manager = None


class RealBackend:
    """真实 VISA 后端；默认不可用。"""

    kind = "real"

    def __init__(
        self,
        limits: SafetyLimits,
        *,
        environ: Mapping[str, str] | None = None,
        resource_name: str | None = None,
    ) -> None:
        self.limits = require_hardware_authorization(environ, limits)
        self.resource_name = resource_name
        self._rm: pyvisa.ResourceManager | None = None
        self._session: MessageBasedResource | None = None

    def open(self) -> "RealBackend":
        self._rm = pyvisa.ResourceManager()
        return self

    def discover(self) -> list[str]:
        if self._rm is None:
            self.open()
        return list(self._rm.list_resources())

    def session(self, role: str) -> MessageBasedResource:
        if self._session is None:
            if not self.resource_name:
                raise RuntimeError("RealBackend 必须显式给出 resource_name")
            self._session = self._rm.open_resource(self.resource_name)
            self._session.timeout = 3000
        return self._session

    def close(self) -> None:
        if self._session is not None:
            self._session.close()
            self._session = None
        if self._rm is not None:
            self._rm.close()
            self._rm = None


def create_backend(
    *, real: bool = False, limits: SafetyLimits | None = None, **kwargs: Any
) -> SimulationBackend | RealBackend:
    """默认返回仿真后端；真实后端必须显式请求并给安全限值。"""
    if not real:
        return SimulationBackend(**kwargs)
    if limits is None:
        raise ValueError("真实后端必须提供 SafetyLimits")
    return RealBackend(limits, **kwargs)
