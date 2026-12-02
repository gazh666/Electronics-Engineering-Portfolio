"""生成 KiCad 10 工程：真实封装放置、网络分配、DSN 导出、FreeRouting 布线、SES 回导。

运行环境要求：
- KiCad 10 安装目录（默认 `%LOCALAPPDATA%\Programs\KiCad\10.0`，可用 `KICAD_HOME` 覆盖）
- Java（FreeRouting）
- 本脚本使用 pcbnew Python 绑定，仅支持能加载 _pcbnew.pyd 的 Python 3.x

注意：本脚本只生成 PCB；原理图是独立文件。布线由 FreeRouting 完成，
DRC 由 kicad-cli 执行，结果如实记录，不做规则放宽。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

KICAD_HOME = Path(
    os.environ.get(
        "KICAD_HOME",
        str(Path.home() / "AppData" / "Local" / "Programs" / "KiCad" / "10.0"),
    )
)
FOOTPRINTS = KICAD_HOME / "share" / "kicad" / "footprints"
PROJECT = Path(__file__).resolve().parent / "kicad"
BOARD_PATH = PROJECT / "powerlab_buck.kicad_pcb"
DSN_PATH = PROJECT / "powerlab_buck.dsn"
SES_PATH = PROJECT / "powerlab_buck.ses"
FREEROUTING_JAR = Path(
    os.environ.get(
        "FREEROUTING_JAR",
        str(Path.home() / ".local" / "share" / "freerouting" / "freerouting-1.9.0.jar"),
    )
)
#: FreeRouting 对非 ASCII 路径会弹窗/挂起；在纯 ASCII 工作目录运行后回拷 SES。
FREEROUTING_WORK = Path(
    os.environ.get(
        "FREEROUTING_WORK",
        str(Path.home() / ".local" / "share" / "freerouting" / "work"),
    )
)

# (ref, lib, footprint, x_mm, y_mm, rotation_deg, value, pad->net)
# 布局约束：功率级沿板子上半部从左到右，控制/补偿集中在右下；所有封装 courtyard
# 互不重叠，且与板边保持 >=1.5 mm。坐标由 build_board -> kicad-cli DRC 实际验证。
PLACEMENT: tuple[tuple, ...] = (
    ("J1", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal", 7.0, 25.0, 0, "VIN/GND", {"1": "VIN", "2": "GND"}),
    ("TVS1", "Diode_SMD", "D_SMB-SMC_Universal_Handsoldering", 7.0, 12.0, 90, "SMBJ24A", {"1": "VIN", "2": "GND"}),
    ("RISNS", "Resistor_SMD", "R_2512_6332Metric", 16.0, 8.0, 0, "25mR", {"1": "VIN", "2": "ISNS"}),
    ("CIN1", "Capacitor_SMD", "C_1210_3225Metric", 23.0, 6.0, 0, "47uF", {"1": "VIN", "2": "GND"}),
    ("CIN2", "Capacitor_SMD", "C_1210_3225Metric", 28.5, 6.0, 0, "47uF", {"1": "VIN", "2": "GND"}),
    ("Q1", "Package_TO_SOT_SMD", "TO-252-2", 26.0, 19.0, 0, "DMP3010LK3", {"1": "GATE", "2": "SW", "3": "ISNS"}),
    ("D1", "Diode_SMD", "D_PowerDI-123", 34.5, 25.0, 90, "SBR2A40P1", {"1": "SW", "2": "GND"}),
    ("L1", "Inductor_SMD", "L_12x12mm_H8mm", 43.0, 18.0, 0, "47uH", {"1": "SW", "2": "VOUT"}),
    ("COUT1", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", 54.0, 13.0, 0, "330uF", {"1": "VOUT", "2": "GND"}),
    ("COUT2", "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", 62.0, 13.0, 0, "330uF", {"1": "VOUT", "2": "GND"}),
    ("J2", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal", 72.0, 12.0, 0, "VOUT/GND", {"1": "VOUT", "2": "GND"}),
    ("U1", "Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", 42.0, 38.0, 0, "TPS40200", {
        "1": "RC", "2": "SS", "3": "COMP", "4": "FB",
        "5": "GND", "6": "GDRV", "7": "ISNS", "8": "VIN",
    }),
    ("RFB1", "Resistor_SMD", "R_0805_2012Metric", 52.0, 33.0, 90, "61.9k", {"1": "VOUT", "2": "FB"}),
    ("RFB2", "Resistor_SMD", "R_0805_2012Metric", 52.0, 38.0, 90, "10k", {"1": "FB", "2": "GND"}),
    ("RCOMP", "Resistor_SMD", "R_0603_1608Metric", 24.0, 34.0, 0, "10k", {"1": "COMP", "2": "COMP_RC"}),
    ("CCOMP", "Capacitor_SMD", "C_0603_1608Metric", 30.0, 34.0, 0, "10nF", {"1": "COMP_RC", "2": "FB"}),
    ("CCOMP2", "Capacitor_SMD", "C_0603_1608Metric", 24.0, 38.0, 0, "100pF", {"1": "COMP", "2": "FB"}),
    ("CSS", "Capacitor_SMD", "C_0603_1608Metric", 30.0, 38.0, 0, "10nF", {"1": "SS", "2": "GND"}),
    ("RRC", "Resistor_SMD", "R_0603_1608Metric", 36.0, 44.0, 0, "100k", {"1": "VIN", "2": "RC"}),
    ("CRC", "Capacitor_SMD", "C_0603_1608Metric", 41.0, 44.0, 0, "1nF", {"1": "RC", "2": "GND"}),
    ("RG", "Resistor_SMD", "R_0603_1608Metric", 17.0, 31.0, 0, "10R", {"1": "GDRV", "2": "GATE"}),
    ("RGPULL", "Resistor_SMD", "R_0603_1608Metric", 16.0, 35.0, 90, "100k", {"1": "ISNS", "2": "GATE"}),
)

NETS = (
    "VIN", "ISNS", "SW", "VOUT", "GND", "FB", "COMP", "COMP_RC",
    "SS", "RC", "GDRV", "GATE",
)

BOARD_W = 80.0
BOARD_H = 50.0
EDGE_MARGIN = 1.5


def _setup_pcbnew():
    if not (KICAD_HOME / "bin").is_dir():
        raise RuntimeError(f"KiCad not found at {KICAD_HOME}")
    os.add_dll_directory(str(KICAD_HOME / "bin"))
    sys.path.insert(0, str(KICAD_HOME / "bin" / "Lib" / "site-packages"))
    import pcbnew  # noqa: PLC0415

    return pcbnew


def _footprint(pcbnew, lib: str, name: str, ref: str, value: str):
    path = FOOTPRINTS / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(path), name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {lib}/{name}")
    fp.SetReference(ref)
    fp.SetValue(value)
    return fp


def _add_outline(pcbnew, board) -> None:
    points = [
        (0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, 0.0),
    ]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        segment = pcbnew.PCB_SHAPE(board)
        segment.SetShape(pcbnew.SHAPE_T_SEGMENT)
        segment.SetStart(pcbnew.VECTOR2I_MM(x1, y1))
        segment.SetEnd(pcbnew.VECTOR2I_MM(x2, y2))
        segment.SetLayer(pcbnew.Edge_Cuts)
        segment.SetWidth(pcbnew.FromMM(0.1))
        board.Add(segment)


def build_board() -> Path:
    pcbnew = _setup_pcbnew()
    PROJECT.mkdir(parents=True, exist_ok=True)
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    settings = board.GetDesignSettings()
    settings.m_TrackMinWidth = pcbnew.FromMM(0.25)
    settings.m_ViasMinSize = pcbnew.FromMM(0.6)
    settings.m_MinClearance = pcbnew.FromMM(0.2)

    nets = {}
    for name in NETS:
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        nets[name] = item

    for ref, lib, name, x, y, rotation, value, pad_map in PLACEMENT:
        fp = _footprint(pcbnew, lib, name, ref, value)
        fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        fp.SetOrientationDegrees(rotation)
        board.Add(fp)
        for pad in fp.Pads():
            number = pad.GetNumber()
            if number in pad_map:
                pad.SetNet(nets[pad_map[number]])

    _add_outline(pcbnew, board)
    pcbnew.SaveBoard(str(BOARD_PATH), board)
    return BOARD_PATH


POWER_NETS = ("VIN", "VOUT", "SW", "GND", "ISNS")
SIGNAL_NETS = ("COMP", "COMP_RC", "FB", "GATE", "GDRV", "RC", "SS")
POWER_WIDTH_UM = 1000
SIGNAL_WIDTH_UM = 300
POWER_CLEARANCE_UM = 250


def _inject_net_classes(dsn_path: Path) -> None:
    """把单默认网络类拆成 Power / Signal 两类，让布线器按电流能力选线宽。

    KiCad DSN 导出默认只有一个 0.2 mm 类；2 A 的 VIN/VOUT/SW/GND 必须加宽，
    否则即使 DRC 通过也不满足载流与温升要求。这里只改布线规则输入，
    不放宽 KiCad DRC 的最小线宽/间距。
    """
    text = dsn_path.read_text(encoding="utf-8")
    marker = "    (class kicad_default"
    start = text.find(marker)
    if start < 0:
        raise RuntimeError("DSN class block not found")
    end = text.find("\n    )", start)
    if end < 0:
        raise RuntimeError("DSN class block end not found")
    end += len("\n    )")
    block = (
        f'    (class power {" ".join(POWER_NETS)}\n'
        '      (circuit\n'
        '        (use_via "Via[0-1]_600:300_um")\n'
        '      )\n'
        '      (rule\n'
        f'        (width {POWER_WIDTH_UM})\n'
        f'        (clearance {POWER_CLEARANCE_UM})\n'
        '      )\n'
        '    )\n'
        f'    (class signal {" ".join(SIGNAL_NETS)}\n'
        '      (circuit\n'
        '        (use_via "Via[0-1]_600:300_um")\n'
        '      )\n'
        '      (rule\n'
        f'        (width {SIGNAL_WIDTH_UM})\n'
        '        (clearance 200)\n'
        '      )\n'
        '    )'
    )
    dsn_path.write_text(text[:start] + block + text[end:], encoding="utf-8")


def export_dsn() -> Path:
    pcbnew = _setup_pcbnew()
    board = pcbnew.LoadBoard(str(BOARD_PATH))
    ok = pcbnew.ExportSpecctraDSN(board, str(DSN_PATH))
    if not ok:
        raise RuntimeError("ExportSpecctraDSN returned False")
    _inject_net_classes(DSN_PATH)
    return DSN_PATH


def run_freerouting(passes: int = 100) -> subprocess.CompletedProcess:
    if not FREEROUTING_JAR.is_file():
        raise RuntimeError(f"FreeRouting jar not found: {FREEROUTING_JAR}")
    FREEROUTING_WORK.mkdir(parents=True, exist_ok=True)
    local_dsn = FREEROUTING_WORK / f"{BOARD_PATH.stem}.dsn"
    local_ses = FREEROUTING_WORK / f"{BOARD_PATH.stem}.ses"
    shutil.copyfile(DSN_PATH, local_dsn)
    if local_ses.exists():
        local_ses.unlink()
    if SES_PATH.exists():
        SES_PATH.unlink()
    cmd = [
        "java", "-jar", str(FREEROUTING_JAR),
        "-de", str(local_dsn), "-do", str(local_ses),
        "-mp", str(passes), "-mt", "1",
    ]
    completed = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=1800, cwd=str(FREEROUTING_WORK),
    )
    if local_ses.is_file():
        shutil.copyfile(local_ses, SES_PATH)
    return completed


def import_ses() -> Path:
    pcbnew = _setup_pcbnew()
    board = pcbnew.LoadBoard(str(BOARD_PATH))
    ok = pcbnew.ImportSpecctraSES(board, str(SES_PATH))
    if not ok:
        raise RuntimeError("ImportSpecctraSES returned False")
    pcbnew.SaveBoard(str(BOARD_PATH), board)
    return BOARD_PATH


def add_ground_zones() -> Path:
    """在已布线板上添加 GND 铺铜（双面），并重新填充。"""
    pcbnew = _setup_pcbnew()
    board = pcbnew.LoadBoard(str(BOARD_PATH))
    gnd = board.FindNet("GND")
    if gnd is None:
        raise RuntimeError("GND net not found")
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(gnd)
        zone.SetLocalClearance(pcbnew.FromMM(0.3))
        zone.SetMinThickness(pcbnew.FromMM(0.25))
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in ((1.0, 1.0), (BOARD_W - 1.0, 1.0),
                     (BOARD_W - 1.0, BOARD_H - 1.0), (1.0, BOARD_H - 1.0)):
            outline.Append(pcbnew.VECTOR2I_MM(x, y))
        board.Add(zone)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(BOARD_PATH), board)
    return BOARD_PATH


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage", choices=["board", "dsn", "route", "ses", "zones", "all"], default="all"
    )
    parser.add_argument("--passes", type=int, default=100)
    args = parser.parse_args()

    if args.stage in ("board", "all"):
        print("board:", build_board())
    if args.stage in ("dsn", "all"):
        print("dsn:", export_dsn())
    if args.stage in ("route", "all"):
        completed = run_freerouting(args.passes)
        print("freerouting returncode:", completed.returncode)
        print((completed.stdout or "")[-2000:])
        print((completed.stderr or "")[-2000:])
        if completed.returncode != 0:
            return completed.returncode
    if args.stage in ("ses", "all"):
        print("ses imported:", import_ses())
    if args.stage in ("zones", "all"):
        print("zones added:", add_ground_zones())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
