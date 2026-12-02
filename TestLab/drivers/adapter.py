"""统一仪器适配器：超时、错误队列、断线重连与安全关闭。"""

from __future__ import annotations

import re
import time
from typing import Any

from .safety import HardwareSafetyError, SafetyLimits


class AdapterError(RuntimeError):
    pass


class AdapterNotConnectedError(AdapterError):
    pass


class AdapterTimeoutError(AdapterError):
    pass


_VOLT = re.compile(r"^(?:VOLT|VOLTAGE)\s+([-+0-9.eE]+)", re.IGNORECASE)
_CURR = re.compile(r"^(?:CURR|CURRENT)\s+([-+0-9.eE]+)", re.IGNORECASE)


class InstrumentAdapter:
    """把不同后端收敛为同一接口。

    真实硬件写入前必须经过 SafetyLimits；仿真后端不需要授权但仍执行同一
    参数量程检查，避免把越界值发送给 PyVISA-sim。
    """

    def __init__(
        self,
        backend: Any,
        role: str,
        *,
        timeout_ms: int = 3000,
        limits: SafetyLimits | None = None,
        retries: int = 1,
    ) -> None:
        if timeout_ms <= 0:
            raise ValueError("timeout_ms 必须为正")
        if retries < 0:
            raise ValueError("retries 不能为负")
        self.backend = backend
        self.role = role
        self.timeout_ms = int(timeout_ms)
        self.limits = limits
        self.retries = int(retries)
        self.session: Any = None

    @property
    def connected(self) -> bool:
        return self.session is not None

    def connect(self) -> "InstrumentAdapter":
        self.session = self.backend.session(self.role)
        if hasattr(self.session, "timeout"):
            self.session.timeout = self.timeout_ms
        else:
            self.session.timeout_ms = self.timeout_ms
        return self

    def discover(self) -> list[str]:
        return self.backend.discover()

    def _require(self) -> Any:
        if self.session is None:
            raise AdapterNotConnectedError("适配器尚未 connect()")
        return self.session

    def _check_write(self, message: str) -> None:
        if self.limits is None:
            return
        match = _VOLT.match(message.strip())
        if match and self.role == "psu":
            self.limits.check_voltage(float(match.group(1)))
        match = _CURR.match(message.strip())
        if match and self.role in {"psu", "load"}:
            self.limits.check_current(float(match.group(1)))

    def write(self, message: str) -> None:
        session = self._require()
        self._check_write(message)
        session.write(message)

    def query(self, message: str) -> str:
        session = self._require()
        for attempt in range(self.retries + 1):
            try:
                return session.query(message).strip()
            except Exception as exc:
                if attempt >= self.retries:
                    if "timeout" in type(exc).__name__.lower() or "timeout" in str(exc).lower():
                        raise AdapterTimeoutError(f"{self.role} 查询超时: {message}") from exc
                    raise AdapterError(f"{self.role} 查询失败: {message}: {exc}") from exc
                time.sleep(0.05)
        raise AdapterError("不可达")

    def read_error_queue(self) -> str:
        return self.query("SYST:ERR?")

    def reconnect(self, *, attempts: int = 2, delay_s: float = 0.2) -> None:
        last: Exception | None = None
        for _ in range(max(attempts, 1)):
            try:
                self.close()
                return self.connect()
            except Exception as exc:  # 记录最后一次异常，继续有限重试
                last = exc
                time.sleep(delay_s)
        raise AdapterError(f"{self.role} 重连失败: {last}")

    def close(self) -> None:
        errors: list[Exception] = []
        if self.session is not None:
            try:
                if self.role == "psu":
                    self.session.write("OUTP OFF")
                elif self.role == "load":
                    self.session.write("INP OFF")
            except Exception as exc:
                errors.append(exc)
            try:
                self.session.close()
            except Exception as exc:
                errors.append(exc)
            self.session = None
        if errors:
            raise AdapterError(f"{self.role} 关闭时发生 {len(errors)} 个错误: {errors[0]}")

    def __enter__(self) -> "InstrumentAdapter":
        return self.connect()

    def __exit__(self, exc_type, exc, tb) -> bool:
        try:
            self.close()
        except Exception:
            if exc_type is None:
                raise
        return False


__all__ = [
    "InstrumentAdapter",
    "AdapterError",
    "AdapterNotConnectedError",
    "AdapterTimeoutError",
    "HardwareSafetyError",
]
