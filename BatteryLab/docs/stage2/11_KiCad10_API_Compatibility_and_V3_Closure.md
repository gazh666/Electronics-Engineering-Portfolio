# KiCad 10 Python API 兼容性修复与 V3 PCB 收尾记录

> 日期：2026-12-02
> 范围：BatteryLab V3（BMS / Charger）原理图—网表—PCB—BOM 一致性、PCB 收尾与 KiCad 10 pcbnew 兼容性。
> 结论边界：全部为 EDA/脚本级验证；**没有硬件实测、没有来料认定、没有制造验证**。

## 1. 问题现象与根因

### 1.1 现象

运行 PCB 检查/补线脚本时反复弹出：

```
pcb_track.cpp(387): assert "false" failed in GetWidth()
Warning: PCB_VIA::GetWidth called without a layer argument
```

进程以 `0x80000003` 中止，PCB 修改任务被中断。

### 1.2 根因

KiCad 10 中 `PCB_VIA` 继承自 `PCB_TRACK`，但过孔的直径属于 **padstack 几何**，
`PCB_VIA::GetWidth()` 必须传入铜层参数。对过孔调用无参 `GetWidth()` 会命中
`pcb_track.cpp(387)` 的断言。

触发点不在正式审计模块（`board_routing_audit.py` / `board_metrics.py` 原本已先排除过孔），
而在本次收尾期间新增的临时检查脚本：遍历 `GetTracks()` 后对 `PCB_VIA` 直接调用了
`GetWidth()`。已按 KiCad 10 API 修正并统一收敛到兼容层。

### 1.3 KiCad 10 API 实测结论（本机 KiCad 10.0）

| 对象 | 正确调用 | 错误调用（会断言） |
|---|---|---|
| `PCB_TRACK` / `PCB_ARC` | `GetWidth()` | — |
| `PCB_VIA` 直径 | `GetWidth(layer)` | `GetWidth()` |
| `PCB_VIA` 钻孔 | `GetDrillValue()` / `GetPrimaryDrillSize()` | `GetDrill(layer)` 不存在 |
| `PCB_VIA` 起止层 | `TopLayer()` / `BottomLayer()` / `GetLayerPair()` | 不能假设 F.Cu |
| 过孔设置直径 | `SetWidth(width)` 可用；`SetWidth(layer, width)` 也可用 | — |

判定顺序必须是：`PCB_VIA` → `PCB_ARC` → `PCB_TRACK`（三者是继承关系）。

## 2. 代码修改

### 2.1 新增统一兼容层

- `eda_tools/kicad_compat.py`
  - `split_connectivity()`：先过孔、再圆弧、最后普通走线；
  - `track_width_mm()`：仅普通走线可用，对过孔显式抛出 TypeError；
  - `via_layers()` / `via_widths_mm()` / `via_width_mm()`：逐铜层读取 padstack 直径，不强制 F.Cu；
  - `via_drill_mm()`：使用无参 `GetDrillValue()`；
  - `via_geometry()` / `connectivity_summary()`：输出过孔类型、层对、逐层直径、钻孔。

### 2.2 接入兼容层的模块

| 文件 | 修改 |
|---|---|
| `eda_tools/board_routing_audit.py` | 使用 `split_connectivity()`；新增过孔钻孔/直径/类型/逐层直径字段 |
| `eda_tools/board_metrics.py` | 同上；走线宽度统一走 `track_width_mm()` |
| `stage2/pcb_review.py` | 使用 `split_connectivity()` 与 `track_width_mm()` |
| `scripts/kicad_api_regression.py` | 新增：真实 PCB 对象级 API 回归 + 保存/重载 + ERC/DRC |

### 2.3 其他工程修改（V3 收尾）

| 文件 | 修改 |
|---|---|
| `scripts/build_eda_schematic.py` | RS1 改四端 Kelvin 符号；R101–R105 改 2512 封装 |
| `scripts/layout_eda_pcb_v2.py` | 增加 V3 布局映射；四端分流器/新增 18 器件/去耦位置 |
| `scripts/route_power_eda.py` | 2.5 A 路径 1.2 mm；PACK_NEG 1.5 mm；RS1 接 pin4 |
| `scripts/export_dsn.py` | In1.Cu 标记为 power 层，保持完整 GND 平面 |
| `scripts/run_freerouting.py` | 支持线程数参数 |
| `hardware/eda/BatteryLab_*_V3/*.kicad_dru` | 0.18 mm 信号线、QFN 0.15 mm 内间距、SENSE_N 0.15 mm |
| `stage2/bom.py` | V3 release 路径；RS1=WSK2512R0100FEA；47 Ω=RC2512 1 W；新增支持料规则 |
| `stage2/thermal.py` | 分流器改 WSK2512；均衡电阻按 1 W 降额 |
| `stage2/accuracy.py` | 新增 `selected_shunt_wsk2512` 误差预算 |

### 2.4 临时脚本

`.tmp/inspect_net.py`、`.tmp/area_dump.py` 曾直接对过孔调用 `GetWidth()`，已改为
`PCB_VIA` 分支（本次回归通过后删除中间脚本）。临时脚本不属于交付物。

## 3. 实际回归结果

执行：

```powershell
& "<KiCad>\bin\python.exe" -B scripts/kicad_api_regression.py BatteryLab_BMS_V3 BatteryLab_Charger_V3
& "<KiCad>\bin\python.exe" -B -m scripts.verify_final_pcb BatteryLab_BMS_V3
& "<KiCad>\bin\python.exe" -B -m scripts.verify_final_pcb BatteryLab_Charger_V3
```

| 项目 | BMS V3 | Charger V3 |
|---|---:|---:|
| 普通走线 | 361 | 376 |
| 圆弧 | 0 | 0 |
| 过孔 | 63 | 58 |
| 走线宽度 (mm) | 0.15 / 0.18 / 0.25 / 1.2 / 1.5 | 0.18 / 0.25 / 1.2 / 1.5 |
| 过孔钻孔 (mm) | 0.3 | 0.3 |
| 过孔直径 (mm) | 0.6（F/In1/In2/B 四层一致） | 0.6（四层一致） |
| 过孔类型 | through | through |
| 保存→重载对象数一致 | 是 | 是 |
| ERC | 59 warning，0 error；`isolated_pin_label`=0 | 43 warning，0 error；`isolated_pin_label`=0 |
| DRC | 0 error，1 warning，0 unconnected | 0 error，1 warning，**1 unconnected** |
| 引脚审计 | 33 项，0 mismatch（3 项允许悬空） | 25 项，0 mismatch |
| wxWidgets Debug Alert | 无 | 无 |

DRC 唯一 warning 为 `lib_footprint_mismatch`（封装库版本提示），不是网络/间距问题。
ERC warning 为 `endpoint_off_grid` 与 `lib_symbol_issues`，不是网络缺失。

回归 JSON：`results/stage2/kicad_api_regression.json`。

## 4. 网络收尾

- **DSG_GATE（BMS）已修复**：保留 I2C_SDA 等既有布线，仅将 CHG_GATE 过孔移出逃逸通道，
  DSG 由 U1.30 经 In2.Cu 下到 Q1.4。最终 BMS **0 unconnected**。
- **HIDRV_GATE（Charger）仍 OPEN**。当前 Charger 为 **0 DRC error / 1 unconnected (HIDRV_GATE)**，
  干净状态来自 SES 导入后回退，未保留任何失败补线。本轮按 KiCad 10 API 重新做了完整几何核查，
  结论是**在现有 U2 扇出与 0.6/0.3 mm 过孔规则下不存在合法单过孔逃逸位置**，原因如下。

#### 4.1 精确冲突几何（mm，KiCad 板坐标）

| 对象 | 坐标/尺寸 | 影响 |
|---|---|---|
| U2.21 HIDRV_GATE 焊盘 | 中心 (38.25, 44.038)，0.25 × 0.825，y 43.625–44.45 | 只能向北逃逸（南侧为 QFN 本体） |
| U2 顶排焊盘节距 | 0.5 mm，焊盘宽 0.25 mm | 相邻焊盘间净空仅 0.25 mm，无法横向穿越 |
| U2 EP 热焊盘 | (38.0, 46.0)，2.7 × 2.7 | 北侧下方被封闭 |
| GND 热过孔 | (37.4/38.6, 45.4/46.6)，Ø0.6/0.3 | 南侧无逃逸通道 |
| BATDRV_GATE 水平段 | y = 42.500，x 37.25–42.675 | 北侧第一道墙 |
| PHASE 水平段 | y = 43.311/43.324，x 39.025–48.704 | 北侧第二道墙 |
| GND F.Cu 绑扎段 | y = 42.000，x 34.775–40.55 | 北侧第三道墙 |
| ACDRV_GATE 水平段 | y = 41.121，x 35.944–38.554 | 更北一道墙 |
| BTST 过孔 | (38.25, 43.123)，Ø0.6/0.3 | 正压在 HIDRV 唯一逃逸柱上 |
| LODRV 过孔 | (40.183, 43.902)，Ø0.6/0.3 | 限制东侧绕行 |

#### 4.2 为什么方案 A/B/C/D 均未通过

1. **唯一可通行走廊**：BATDRV（y=42.500）与 PHASE（y=43.311）之间仅 0.811 mm；
   两条 0.18 mm 走线需 1.08 mm，一条走线需 0.36 mm，因此该走廊只容**一条**走线。
   HIDRV 与 BTST 都需要从顶排放射，二者不能共用。
2. **过孔放不下**：本板最小过孔钻径 0.3 mm（Design Settings），过孔直径 0.6 mm。
   在 x∈[37.25,38.75]、y∈[42.5,43.625] 的口袋内，0.6 mm 过孔对 BATDRV 竖段
   （x=37.25）与 HIDRV 逃逸柱（x=38.25）各需 0.57 mm 中心距，而两墙间距 1.0 mm，
   几何上无解；实测外围可行点（如 x≈43.15, y≈42.15）可达但必须穿过唯一走廊，
   与 BTST 冲突。
3. **若把 BTST 过孔外移**：西侧被 BATDRV 斜段/竖段封闭，东侧被 PHASE 竖段/斜段封闭，
   0.6 mm 过孔均无合法落点（详见上表）；改小过孔会违反 0.3 mm 最小钻径或破坏环宽。
4. **此前两次短路**：第一次把 BTST 过孔移到 (37.2, 42.9)，其 F.Cu 斜段与 BATDRV 斜段
   （37.943,42.5)–(37.25,43.193）交叉；第二次同类冲突。两次均已回退，未写入最终 PCB。

#### 4.3 人工调整建议（需设计评审，不在本轮自动执行）

- **方案 C-1（推荐）**：把 R217（BATDRV 下拉，0603）与 R216（ACDRV 下拉）整体移到 U2 左上方
  空白区，使 BATDRV/ACDRV 不再横穿 y=42.5/41.1 的整条走廊；随后 BTST 与 HIDRV 可各占
  一条独立走廊，HIDRV 经 In2.Cu 下到 Q3.4。
- **方案 C-2**：把 BTST 改为“先沿唯一走廊东行至 x≈43.1，再下 B.Cu”，HIDRV 改为
  “重新扇出到 U2 右侧空旷区”，需要同时移动 R217/R216 或 PHASE 的一段。
- **方案 D**：删除冗余的 GND F.Cu 绑扎段（y=42.0，C208.2 可由 F.Cu/In1 GND 铺铜连接），
  可在 ACDRV 与 BATDRV 之间开出第二条走廊；改后必须重新铺铜并跑 DRC/连通性。
- **不建议**：改 0.2 mm 激光微孔或降低间距规则——属于放宽制造/安全边界，需硬件负责人书面批准，
  本轮不采用。

冲突坐标与修改前备份：`.tmp/p0_backup_20261202/Charger_V3_before_hidrv.kicad_pcb`。
本节结论为**OPEN**，不得据此宣称 Charger V3 可制造或可上电。

## 5. PCB 当前状态

| 板卡 | 布局 | 布线 | ERC | DRC | 未连接 | 制造候选 |
|---|---|---|---|---|---|---|
| BMS V3 | 完成 | 完成 | 0 error | 0 error | 0 | Gerber/钻孔/BOM 已导出，**禁止直接投板** |
| Charger V3 | 完成 | 99.7% | 0 error | 0 error | 1 (HIDRV_GATE) | Gerber/钻孔已导出，**不可投板** |

V3 制造文件目录：`hardware/eda/BatteryLab_BMS_V3/release/`、`BatteryLab_Charger_V3/release/`。
两块板均标注 `ENGINEERING DESIGN PROTOTYPE / NOT HARDWARE VALIDATED /
NOT APPROVED FOR MANUFACTURING`。

## 6. 缺陷闭环数据（P0）

| 缺陷 | 原状态 | V3 措施 | 结果 |
|---|---|---|---|
| Shunt TCR 110 ppm/°C | FAIL | 改 Vishay WSK2512R0100FEA（10 mΩ，±1%，±35 ppm/°C，1 W，四端） | PASS（35 ≤ 50 ppm/°C） |
| 电流误差预算 | 36.67 mA（1%/110 ppm） | 按 ±1%/±35 ppm 重算 | **31.98 mA 最坏情况，25.19 mA RSS** |
| 47 Ω 1206 功耗 200.6 mW | FAIL（80.2% of 0.25 W） | 改 2512 1 W（Yageo RC2512FK-0747RL） | PASS（20.1% of 1 W） |
| 去耦距离 10–17 mm | OPEN | C104/C105 移到 U1 REG18/REG1 引脚旁 | 布局已缩短（几何审查） |
| In1 地平面开槽 192 mm | OPEN | In1.Cu 设为 power 层，信号只走 F/In2/B | V3 In1 无信号走线；BMS 0 unconnected |
| 2.5 A 走线 1.0 mm | OPEN | 主功率路径 1.2 mm，返回 1.5 mm | 满足 IPC-2221 10 °C 温升 ≥1.063 mm |

说明：31.98 mA 是 `stage2/accuracy.py` 的 WCCA 线性叠加结果，不是实测；
WSK2512 数据来自 Vishay WSK2512（Doc 30108）与选型表 VMN-SG0107-1602，本地未归档 PDF。

## 7. 剩余风险

1. Charger HIDRV_GATE 1 条网络未布通，V3 Charger 不能投板。
2. V3 四端分流器与 2512 电阻**未做来料检验、未上板实测**。
3. BMS/Charger DRC 的 `lib_footprint_mismatch` 需在 KiCad GUI 中确认封装库版本。
4. V3 仅完成 EDA/脚本级验证；热、EMI、安规、寿命均未验证。
5. WSK2512 为四端器件，PCB 焊盘与钢网需按 Vishay 推荐焊盘图复核。
