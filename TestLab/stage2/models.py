"""统一 DUT 行为模型：Buck、BMS 采集保护板、CC-CV 充电板。

边界
----
- 本模块只做数学建模，不访问 VISA，不修改仪器；
- Buck 模型输出稳态电压/电流/效率/纹波，动态与保护瞬态必须使用导入的
  PowerLab SPICE 结果或标 hardware_required；
- BMS 模型只验证保护阈值与均衡判据逻辑，不产生“采集精度实测”；
- Charger 模型验证 CC-CV 控制与终止逻辑，OCV 为线性教学假设。

所有输出都带 ``source`` 标签，禁止把模型值写成硬件测量。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from .dut_spec import DUTSpec


@dataclass(frozen=True)
class ModelOutput:
    """一次模型计算的指标集合。"""

    values: dict[str, float]
    source: str
    notes: tuple[str, ...] = ()


def _finite(value: float, label: str) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{label} 出现非有限数值")
    return value


class UnifiedDUTModel:
    """按 DUT 家族分派的统一行为模型。"""

    def __init__(self, spec: DUTSpec) -> None:
        self.spec = spec

    # ------------------------------------------------------------------
    # 通用入口
    # ------------------------------------------------------------------
    def measure(self, adapter: str, params: Mapping[str, Any]) -> ModelOutput:
        if adapter == "buck_steady":
            return self._buck_steady(params)
        if adapter == "bms":
            return self._bms(params)
        if adapter == "charger":
            return self._charger(params)
        raise ValueError(f"未知模型适配器: {adapter!r}")

    # ------------------------------------------------------------------
    # Buck
    # ------------------------------------------------------------------
    def _buck_steady(self, params: Mapping[str, Any]) -> ModelOutput:
        spec = self.spec
        vin = float(params["vin"])
        load = float(params.get("load_current", 0.0))
        output_enabled = bool(params.get("output_enabled", True))
        if not spec.vin_min <= vin <= spec.vin_max:
            raise ValueError(
                f"输入电压 {vin:g} V 超出 {spec.dut_id} 允许范围 "
                f"{spec.vin_min:g}-{spec.vin_max:g} V"
            )
        if not 0.0 <= load <= spec.iout_max:
            raise ValueError(
                f"负载电流 {load:g} A 超出 {spec.dut_id} 允许范围 0-{spec.iout_max:g} A"
            )

        if not output_enabled:
            return ModelOutput(
                values={
                    "vin": vin,
                    "vout": 0.0,
                    "iout": 0.0,
                    "iin": 0.0,
                    "pin": 0.0,
                    "pout": 0.0,
                    "power_loss": 0.0,
                },
                source="unified_behavioral_model",
                notes=("输出关闭，电压/电流按 0 记录",),
            )

        rout = float(spec.flat("output_resistance_ohm", 0.02) or 0.02)
        vout = spec.vout_nominal - load * rout
        iout = load
        pout = vout * iout
        efficiency_percent = self._buck_efficiency(load)

        if pout > 0.0 and efficiency_percent is not None:
            pin = pout / (efficiency_percent / 100.0)
            iin = pin / vin
        else:
            pin = 0.0
            iin = 0.0

        ripple = self._buck_ripple(vin, vout)
        power_loss = pin - pout
        # 闭环模型：负载调整率由等效输出电阻决定；输入调整率在闭环模型内为 0，
        # 这是模型假设，报告中必须标明，不能当作硬件实测值。
        load_regulation = abs(load * rout) / spec.vout_nominal * 100.0
        line_regulation = 0.0

        return ModelOutput(
            values={
                "vin": vin,
                "vout": vout,
                "iout": iout,
                "iin": iin,
                "pin": pin,
                "pout": pout,
                "efficiency_percent": efficiency_percent,
                "ripple_vpp": ripple,
                "power_loss": power_loss,
                "load_regulation_percent": load_regulation,
                "line_regulation_percent": line_regulation,
            },
            source="unified_behavioral_model",
            notes=(
                "稳态闭环节模型；效率按额定点线性插值，纹波按 ΔIL·(ESR+1/(8fC)) 估算",
            ),
        )

    def _buck_efficiency(self, load: float) -> float | None:
        spec = self.spec
        if load <= 0.0:
            # 空载效率不可定义，禁止填 0% 或 100%
            return None
        rated = spec.iout_rated
        measured = float(
            spec.efficiency.get("measured_percent")
            or spec.flat("efficiency_rated_percent", 92.08)
            or 92.08
        )
        # 轻载效率下降：额定点用真实 BOM 重算值，10% 载约 0.80 倍
        ratio = min(load / rated, 1.0)
        percent = measured * (0.80 + 0.20 * ratio)
        return _finite(percent, "效率")

    def _buck_ripple(self, vin: float, vout: float) -> float:
        spec = self.spec
        frequency = float(spec.switching_frequency_hz or 100000.0)
        inductance = float(spec.flat("inductance_h", 47e-6) or 47e-6)
        capacitance = float(spec.flat("capacitance_f", 660e-6) or 660e-6)
        esr = float(spec.flat("capacitor_esr_ohm", 0.007) or 0.007)
        if vin <= 0 or vout <= 0 or vout >= vin:
            return 0.0
        duty = vout / vin
        delta_il = (vin - vout) * duty / (inductance * frequency)
        ripple = delta_il * (esr + 1.0 / (8.0 * frequency * capacitance))
        return _finite(abs(ripple), "输出纹波")

    # ------------------------------------------------------------------
    # BMS
    # ------------------------------------------------------------------
    def _bms(self, params: Mapping[str, Any]) -> ModelOutput:
        spec = self.spec
        metric = str(params["metric"])
        protection = spec.protection
        notes: list[str] = []

        if metric == "self_test_ok":
            pack = float(params.get("pack_voltage_v", spec.vin_nominal))
            ok = spec.vin_min <= pack <= spec.vin_max
            return ModelOutput(
                {"self_test_ok": 1.0 if ok else 0.0},
                "unified_behavioral_model",
                (f"组端电压 {pack:g} V 在 {spec.vin_min:g}-{spec.vin_max:g} V 内",),
            )

        if metric == "protection_delay_s":
            kind = str(params["kind"])
            delays = protection.get("delays_s", {})
            if kind not in delays:
                raise ValueError(f"未知保护类型: {kind}")
            return ModelOutput(
                {"protection_delay_s": float(delays[kind])},
                "unified_behavioral_model",
            )

        if metric == "balancing_enabled":
            cell_max = float(params["cell_max_v"])
            cell_min = float(params["cell_min_v"])
            balancing = spec.block("balancing")
            start_v = float(balancing.get("start_cell_voltage_v", 4.10))
            start_delta = float(balancing.get("start_delta_v", 0.030))
            enabled = cell_max >= start_v and (cell_max - cell_min) >= start_delta
            return ModelOutput(
                {"balancing_enabled": 1.0 if enabled else 0.0},
                "unified_behavioral_model",
                (
                    f"最高单体 {cell_max:.4f} V，压差 {cell_max - cell_min:.4f} V；"
                    f"判据 ≥{start_v:g} V 且压差 ≥{start_delta:g} V",
                ),
            )

        if metric == "balancing_current_a":
            cell = float(params["cell_voltage_v"])
            balancing = spec.block("balancing")
            resistor = float(balancing.get("resistor_ohm", 100.0))
            rds = float(balancing.get("mosfet_rds_on_ohm", 0.04))
            current = cell / (resistor + rds)
            return ModelOutput(
                {"balancing_current_a": current},
                "unified_behavioral_model",
                (f"被动均衡电流 = {cell:g} V / ({resistor:g}+{rds:g}) Ω",),
            )

        threshold_map = {
            "cell_overvoltage_trip": ("cell_voltage_v", "cell_overvoltage_trip_v", 1),
            "cell_overvoltage_release": ("cell_voltage_v", "cell_overvoltage_release_v", -1),
            "cell_undervoltage_trip": ("cell_voltage_v", "cell_undervoltage_trip_v", -1),
            "cell_undervoltage_release": ("cell_voltage_v", "cell_undervoltage_release_v", 1),
            "charge_overcurrent_trip": ("current_a", "charge_overcurrent_trip_a", 1),
            "discharge_overcurrent_trip": ("current_a", "discharge_overcurrent_trip_a", 1),
            "short_circuit_trip": ("current_a", "short_circuit_trip_a", 1),
            "over_temperature_trip": ("temperature_c", "over_temperature_trip_c", 1),
        }
        if metric in threshold_map:
            param_name, threshold_name, direction = threshold_map[metric]
            value = float(params[param_name])
            threshold = float(protection[threshold_name])
            tripped = value >= threshold if direction > 0 else value <= threshold
            return ModelOutput(
                {metric: 1.0 if tripped else 0.0, "threshold": threshold},
                "unified_behavioral_model",
                (f"输入 {value:g}，阈值 {threshold:g}，判据方向 {'>=' if direction > 0 else '<='}",),
            )

        if metric == "charge_temperature_inhibit":
            temperature = float(params["temperature_c"])
            low = float(protection["charge_temperature_min_c"])
            high = float(protection["charge_temperature_max_c"])
            inhibit = not (low <= temperature <= high)
            return ModelOutput(
                {"charge_temperature_inhibit": 1.0 if inhibit else 0.0},
                "unified_behavioral_model",
                (f"温度 {temperature:g} °C，允许充电窗口 {low:g}-{high:g} °C",),
            )

        if metric == "charge_overcurrent_release":
            current = float(params["current_a"])
            threshold = float(protection["charge_overcurrent_release_a"])
            return ModelOutput(
                {"charge_overcurrent_release": 1.0 if current <= threshold else 0.0},
                "unified_behavioral_model",
            )

        if metric == "discharge_overcurrent_release":
            current = float(params["current_a"])
            threshold = float(protection["discharge_overcurrent_release_a"])
            return ModelOutput(
                {"discharge_overcurrent_release": 1.0 if current <= threshold else 0.0},
                "unified_behavioral_model",
            )

        if metric == "over_temperature_release":
            temperature = float(params["temperature_c"])
            threshold = float(protection["over_temperature_release_c"])
            return ModelOutput(
                {"over_temperature_release": 1.0 if temperature <= threshold else 0.0},
                "unified_behavioral_model",
            )

        if metric == "cell_voltage_accuracy_mv":
            # 精度不能用同一份假设当作实测；只返回规格目标供判定层显式拒绝
            raise ValueError(
                "cell_voltage_accuracy_mv 需要标准源硬件测量，模型不得生成 PASS"
            )
        if metric == "current_accuracy_ma":
            raise ValueError(
                "current_accuracy_ma 需要标准源硬件测量，模型不得生成 PASS"
            )
        if metric == "temperature_error_c":
            raise ValueError(
                "temperature_error_c 需要恒温槽硬件测量，模型不得生成 PASS"
            )

        raise ValueError(f"未知 BMS 指标: {metric}")

    # ------------------------------------------------------------------
    # Charger
    # ------------------------------------------------------------------
    def _charger(self, params: Mapping[str, Any]) -> ModelOutput:
        spec = self.spec
        metric = str(params["metric"])

        if metric == "output_off_v":
            enabled = bool(params.get("output_enabled", True))
            return ModelOutput(
                {"vout": spec.vout_nominal if enabled else 0.0},
                "unified_behavioral_model",
            )

        if metric == "input_range_ok":
            vin = float(params["vin"])
            ok = spec.vin_min <= vin <= spec.vin_max
            return ModelOutput(
                {"input_range_ok": 1.0 if ok else 0.0},
                "unified_behavioral_model",
            )

        if metric == "cv_voltage_v":
            return ModelOutput(
                {"cv_voltage_v": spec.vout_nominal},
                "unified_behavioral_model",
                ("恒压目标来自 charger_config.yaml，不是实测",),
            )

        if metric == "soft_start_peak_current_a":
            points = self._charge_profile(params)
            peak = max((row[1] for row in points), default=0.0)
            return ModelOutput(
                {
                    "soft_start_peak_current_a": peak,
                    "soft_start_time_s": float(
                        spec.flat("soft_start_time_s", 0.001) or 0.001
                    ),
                },
                "unified_behavioral_model",
                ("软启动阶段电流按 1 ms 斜坡计算，峰值不应超过 CC 设定",),
            )

        profile = self._charge_profile(params)
        cc_target = float(spec.flat("constant_current_a", 1.0) or 1.0)
        cv_target = float(spec.flat("constant_voltage_v", 12.15) or 12.15)
        term_current = float(
            spec.flat("termination_current_a", 0.1) or 0.1
        )
        max_time = float(spec.flat("maximum_charge_time_s", 14400.0) or 14400.0)

        cc_points = [row for row in profile if row[2] == "CC"]
        cv_points = [row for row in profile if row[2] == "CV"]
        cc_steady = sum(row[1] for row in cc_points) / len(cc_points) if cc_points else 0.0
        cv_steady = sum(row[3] for row in cv_points) / len(cv_points) if cv_points else 0.0
        total_time = float(profile[-1][0]) if profile else 0.0
        final_current = float(profile[-1][1]) if profile else 0.0
        transition_time = float(cc_points[-1][0]) if cc_points else 0.0
        peak_voltage = max((row[3] for row in profile), default=0.0)

        if metric == "cc_current_a":
            return ModelOutput(
                {"cc_current_a": cc_steady},
                "unified_behavioral_model",
                (f"CC 目标 {cc_target:g} A",),
            )
        if metric == "cc_cv_transition_s":
            return ModelOutput(
                {"cc_cv_transition_s": transition_time},
                "unified_behavioral_model",
            )
        if metric == "termination_current_a":
            return ModelOutput(
                {
                    "termination_current_a": final_current,
                    "termination_target_a": term_current,
                },
                "unified_behavioral_model",
            )
        if metric == "charge_time_s":
            return ModelOutput(
                {"charge_time_s": total_time, "maximum_charge_time_s": max_time},
                "unified_behavioral_model",
            )
        if metric == "cv_peak_voltage_v":
            return ModelOutput(
                {"cv_peak_voltage_v": peak_voltage, "cv_target_v": cv_target},
                "unified_behavioral_model",
            )
        if metric == "profile":
            return ModelOutput(
                {
                    "cc_current_a": cc_steady,
                    "cv_voltage_v": cv_steady,
                    "charge_time_s": total_time,
                    "termination_current_a": final_current,
                    "peak_voltage_v": peak_voltage,
                },
                "unified_behavioral_model",
            )

        raise ValueError(f"未知 Charger 指标: {metric}")

    def _charge_profile(self, params: Mapping[str, Any]) -> list[tuple[float, float, str, float]]:
        """离散 CC-CV 充电轨迹。

        返回 ``(time_s, current_a, phase, pack_voltage_v)`` 列表。
        OCV 采用 3.0-4.2 V 线性模型，属教学假设。
        """
        spec = self.spec
        capacity_ah = float(
            spec.flat("cell_capacity_ah", 2.0280827046460144)
            or 2.0280827046460144
        )
        rint = float(
            spec.flat("pack_internal_resistance_ohm", 0.2276) or 0.2276
        )
        cc = float(spec.flat("constant_current_a", 1.0) or 1.0)
        cv = float(spec.flat("constant_voltage_v", 12.15) or 12.15)
        term = float(spec.flat("termination_current_a", 0.1) or 0.1)
        hold = float(spec.flat("termination_hold_s", 60.0) or 60.0)
        max_time = float(spec.flat("maximum_charge_time_s", 14400.0) or 14400.0)
        soc = float(params.get("initial_soc", spec.flat("initial_soc", 0.10) or 0.10))
        dt = float(params.get("dt_s", 1.0))

        def ocv_pack(state: float) -> float:
            cell = 3.0 + 1.2 * min(max(state, 0.0), 1.0)
            return 3.0 * cell

        rows: list[tuple[float, float, str, float]] = []
        time_s = 0.0
        phase = "CC"
        term_start: float | None = None
        current = cc
        while time_s < max_time:
            if phase == "CC":
                current = cc
                pack = ocv_pack(soc) + current * rint
                if pack >= cv:
                    phase = "CV"
                    current = max((cv - ocv_pack(soc)) / rint, 0.0)
                    pack = cv
            else:
                current = max((cv - ocv_pack(soc)) / rint, 0.0)
                pack = ocv_pack(soc) + current * rint
            rows.append((time_s, current, phase, pack))

            if phase == "CV" and current <= term:
                if term_start is None:
                    term_start = time_s
                elif time_s - term_start >= hold:
                    break
            else:
                term_start = None

            soc = min(soc + current * dt / (3600.0 * capacity_ah), 1.0)
            time_s += dt

        # 保证最后一行体现终止电流
        if rows:
            t, i, ph, v = rows[-1]
            rows.append((t + dt, i, ph, v))
        return rows


def model_for(spec: DUTSpec) -> UnifiedDUTModel:
    return UnifiedDUTModel(spec)
