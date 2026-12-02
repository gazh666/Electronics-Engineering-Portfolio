"""生成 KiCad 8/10 可打开的原理图（标签互连形式）。

说明
----
- 使用自定义最小符号库，每个器件一个符号；引脚通过短导线 + 全局标签互连。
- 这是为 ERC / 网表一致性生成的真实可编辑原理图，不是手工绘制的生产图。
- 元件位号、封装、网络名与 kicad_gen.PLACEMENT 完全一致。
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from .kicad_gen import PLACEMENT, PROJECT

SCHEMATIC_PATH = PROJECT / "powerlab_buck.kicad_sch"
SYMBOL_LIBRARY_PATH = PROJECT / "powerlab.kicad_sym"
SYM_LIB_TABLE_PATH = PROJECT / "sym-lib-table"
PROJECT_NAME = "powerlab_buck"

PIN_TYPES = {
    "VDD": "power_in",
    "GND": "power_in",
    "GDRV": "output",
    "FB": "input",
    "ISNS": "input",
    "COMP": "passive",
    "SS": "passive",
    "RC": "passive",
}

IC_PINS = [
    ("1", "RC", -7.62, -5.08, 0),
    ("2", "SS", -7.62, -2.54, 0),
    ("3", "COMP", -7.62, 0.0, 0),
    ("4", "FB", -7.62, 2.54, 0),
    ("5", "GND", 7.62, 2.54, 180),
    ("6", "GDRV", 7.62, 0.0, 180),
    ("7", "ISNS", 7.62, -2.54, 180),
    ("8", "VDD", 7.62, -5.08, 180),
]


def _uid() -> str:
    return str(uuid4())


def _pin(number: str, name: str, x: float, y: float, angle: int, etype: str = "passive") -> str:
    return (
        f'        (pin {etype} line (at {x} {y} {angle}) (length 2.54) '
        f'(name "{name}" (effects (font (size 1.27 1.27)))) '
        f'(number "{number}" (effects (font (size 1.27 1.27)))))\n'
    )


def _symbol_def(lib_id: str, pin_count: int, *, library_prefix: bool = True) -> str:
    body_h = 7.62 if pin_count > 2 else 2.54
    body_w = 5.08 if pin_count > 2 else 1.016
    pins = []
    if pin_count == 2:
        pins.append(_pin("1", "~", -5.08, 0, 0))
        pins.append(_pin("2", "~", 5.08, 0, 180))
    else:
        for number, name, x, y, angle in IC_PINS:
            pins.append(_pin(number, name, x, y, angle, PIN_TYPES.get(name, "passive")))
    name = lib_id.split(":")[1]
    symbol_id = lib_id if library_prefix else name
    return (
        f'    (symbol "{symbol_id}" (pin_numbers hide) (pin_names (offset 0.254)) '
        f'(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        f'      (property "Reference" "U" (at 0 {body_h + 2.54} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Value" "Value" (at 0 {-body_h - 2.54} 0) (effects (font (size 1.27 1.27))))\n'
        f'      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'      (symbol "{name}_0_1"\n'
        f'        (rectangle (start {-body_w} {-body_h}) (end {body_w} {body_h}) '
        f'(stroke (width 0.254) (type default)) (fill (type none)))\n'
        f'      )\n'
        f'      (symbol "{name}_1_1"\n'
        + "".join(pins)
        + f'      )\n'
        f'    )\n'
    )


def _pwr_flag_def(*, library_prefix: bool = True) -> str:
    symbol_id = "PL:PWR_FLAG" if library_prefix else "PWR_FLAG"
    return (
        f'    (symbol "{symbol_id}" (power) (pin_numbers hide) (pin_names (offset 0)) '
        '(exclude_from_sim no) (in_bom yes) (on_board yes)\n'
        '      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))\n'
        '      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))\n'
        '      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        '      (symbol "PWR_FLAG_0_1"\n'
        '        (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) '
        '(number "1" (effects (font (size 1.27 1.27)))))\n'
        '      )\n'
        '    )\n'
    )


def _write_symbol_library() -> Path:
    """写出项目符号库，使 ERC 能解析 ``PL`` 库，而不是只靠内嵌副本。"""
    library = ["(kicad_symbol_lib (version 20231120) (generator \"eeschema\") (generator_version \"8.0\")\n"]
    for lib_id, count in (
        ("PL:R", 2), ("PL:C", 2), ("PL:L", 2), ("PL:D", 2),
        ("PL:Q_PMOS", 2), ("PL:CONN2", 2), ("PL:TVS", 2), ("PL:IC8", 8),
    ):
        library.append(_symbol_def(lib_id, count, library_prefix=False))
    library.append(_pwr_flag_def(library_prefix=False))
    library.append(")\n")
    SYMBOL_LIBRARY_PATH.write_text("".join(library), encoding="utf-8")
    SYM_LIB_TABLE_PATH.write_text(
        '(sym_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "PL")(type "KiCad")(uri "${KIPRJMOD}/powerlab.kicad_sym")(options "")'
        '(descr "PowerLab project symbols"))\n'
        ')\n',
        encoding="utf-8",
    )
    return SYMBOL_LIBRARY_PATH


def _instance(
    lib_id: str, ref: str, value: str, x: float, y: float, pin_count: int,
    footprint: str = "",
) -> str:
    pins = "\n".join(
        f'    (pin "{i}" (uuid "{_uid()}"))' for i in range(1, pin_count + 1)
    )
    return (
        f'  (symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1) '
        f'(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{_uid()}")\n'
        f'    (property "Reference" "{ref}" (at {x} {y - 12.7:.3f} 0) (effects (font (size 1.27 1.27))))\n'
        f'    (property "Value" "{value}" (at {x} {y + 12.7:.3f} 0) (effects (font (size 1.27 1.27))))\n'
        f'    (property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'    (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) hide))\n'
        f'{pins}\n'
        f'    (instances (project "{PROJECT_NAME}" (path "/" (reference "{ref}") (unit 1))))\n'
        f'  )\n'
    )


def _wire_and_label(x1: float, y1: float, x2: float, y2: float, net: str, angle: int) -> str:
    wire = (
        f'  (wire (pts (xy {x1} {y1}) (xy {x2} {y2})) '
        f'(stroke (width 0) (type default)) (uuid "{_uid()}"))\n'
    )
    label = (
        f'  (global_label "{net}" (shape passive) (at {x2} {y2} {angle}) '
        f'(effects (font (size 1.27 1.27)) (justify left)) (uuid "{_uid()}"))\n'
    )
    return wire + label


def build_schematic() -> Path:
    PROJECT.mkdir(parents=True, exist_ok=True)
    _write_symbol_library()
    body = []
    body.append('(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")\n')
    body.append(f'  (uuid "{_uid()}")\n')
    body.append('  (paper "A4")\n')
    body.append('  (lib_symbols\n')
    body.append(_symbol_def("PL:R", 2))
    body.append(_symbol_def("PL:C", 2))
    body.append(_symbol_def("PL:L", 2))
    body.append(_symbol_def("PL:D", 2))
    body.append(_symbol_def("PL:Q_PMOS", 2))
    body.append(_symbol_def("PL:CONN2", 2))
    body.append(_symbol_def("PL:TVS", 2))
    body.append(_symbol_def("PL:IC8", 8))
    body.append(_pwr_flag_def())
    body.append('  )\n')

    for index, (ref, lib, name, x, y, rotation, value, pad_map) in enumerate(PLACEMENT):
        if ref == "U1":
            lib_id, pin_count = "PL:IC8", 8
        elif ref.startswith(("CIN", "COUT", "CCOMP", "CSS", "CRC")):
            lib_id, pin_count = "PL:C", 2
        elif ref == "L1":
            lib_id, pin_count = "PL:L", 2
        elif ref == "D1":
            lib_id, pin_count = "PL:D", 2
        elif ref == "Q1":
            lib_id, pin_count = "PL:Q_PMOS", 2
        elif ref.startswith("J"):
            lib_id, pin_count = "PL:CONN2", 2
        elif ref.startswith("TVS"):
            lib_id, pin_count = "PL:TVS", 2
        else:
            lib_id, pin_count = "PL:R", 2

        # 每行 4 个；坐标全部落在 1.27 mm 连接网格上，避免 ERC off-grid 告警
        sx = 38.1 + (index % 4) * 44.45
        sy = 38.1 + (index // 4) * 31.75
        body.append(_instance(lib_id, ref, value, sx, sy, pin_count, footprint=f"{lib}:{name}"))

        if pin_count == 2:
            body.append(_wire_and_label(sx - 5.08, sy, sx - 10.16, sy, pad_map["1"], 0))
            body.append(_wire_and_label(sx + 5.08, sy, sx + 10.16, sy, pad_map["2"], 180))
        else:
            for number, net in pad_map.items():
                pin = next(p for p in IC_PINS if p[0] == number)
                px, py = sx + pin[2], sy - pin[3]
                dx = -5.08 if pin[2] < 0 else 5.08
                body.append(_wire_and_label(px, py, px + dx, py, net, 0 if dx < 0 else 180))

    # PWR_FLAG：给 VIN 与 GND 提供电源驱动，避免 ERC 的 power_in 无驱动告警
    for flag_index, net in enumerate(("VIN", "GND")):
        fx = 30.48 + flag_index * 40.64
        fy = 209.55
        body.append(
            f'  (symbol (lib_id "PL:PWR_FLAG") (at {fx} {fy} 0) (unit 1) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{_uid()}")\n'
            f'    (property "Reference" "#FLG{flag_index + 1:02d}" (at {fx} {fy - 2.54} 0) '
            f'(effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Value" "PWR_FLAG" (at {fx} {fy + 2.54} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (pin "1" (uuid "{_uid()}"))\n'
            f'    (instances (project "{PROJECT_NAME}" (path "/" (reference "#FLG{flag_index + 1:02d}") (unit 1))))\n'
            f'  )\n'
        )
        body.append(
            f'  (wire (pts (xy {fx} {fy}) (xy {fx} {fy - 7.62})) '
            f'(stroke (width 0) (type default)) (uuid "{_uid()}"))\n'
        )
        body.append(
            f'  (global_label "{net}" (shape passive) (at {fx} {fy - 7.62} 180) '
            f'(effects (font (size 1.27 1.27)) (justify left)) (uuid "{_uid()}"))\n'
        )

    body.append('  (sheet_instances (path "/" (page "1")))\n')
    body.append(')\n')
    SCHEMATIC_PATH.write_text("".join(body), encoding="utf-8")
    return SCHEMATIC_PATH


if __name__ == "__main__":
    print(build_schematic())
