# PCB 设计评审（KiCad 10）

> 真实状态：板卡已生成、自动布线完成、铺铜完成，KiCad 10 `kicad-cli` DRC
> **0 violations / 0 unconnected**。原理图 ERC **0 violations**。
> 本文同时记录布局/布线弱点与未做的验证（EMI、热、阻抗、实测）。

## 1. 设计输入

| 项目 | 值 |
|---|---|
| 拓扑 | 非同步 Buck，TPS40200 + P-MOSFET + 肖特基 |
| 输入/输出 | 9–16 V（额定 12 V）→ 5 V / 2 A |
| 开关频率 | 100 kHz |
| 板尺寸 | 80 × 50 mm，2 层，FR-4 1.6 mm，1 oz 铜 |
| 最小线宽 | 0.25 mm（DRC 规则） |
| 最小间距 | 0.20 mm（DRC 规则） |
| 过孔 | 0.6 mm 外径 / 0.3 mm 钻孔 |
| 位号/网络 | 22 个器件，12 个网络 |

## 2. 原理图与网表

- 原理图：`hardware/kicad/powerlab_buck.kicad_sch`
- 项目符号库：`hardware/kicad/powerlab.kicad_sym` + `sym-lib-table`
- 网表：`hardware/kicad/powerlab_buck.net`
- ERC 报告：`hardware/kicad/erc_report.rpt`（**0 violations**）

ERC 检查覆盖：电源引脚驱动（PWR_FLAG）、未连接引脚、符号库解析、连接网格。
没有通过降低 ERC 严重级别或隐藏告警来得到 0 违规。

## 3. 布局评审

功率流向从左到右：

```text
J1(VIN/GND) → TVS1 → RISNS → CIN1/CIN2 → Q1 → D1/L1 → COUT1/COUT2 → J2(VOUT/GND)
```

| 检查项 | 结果 | 评价 |
|---|---|---|
| 输入端子与 TVS | 板左侧，TVS 靠近输入 | 合理 |
| 输入旁路电容位置 | CIN1/CIN2 在 Q1 上方约 10–13 mm | **偏大**，高 di/dt 回路电感偏高 |
| 功率电感/续流二极管 | D1 靠近 L1 与 Q1 的 SW 节点 | 合理 |
| 输出电容 | COUT1/COUT2 靠近 L1 输出与 J2 | 合理 |
| 控制器 | U1 放在功率级下方 | 与 SW 节点保持距离 |
| 反馈分压 | RFB1/RFB2 靠近 U1 的 FB 侧 | 合理，走线短 |
| 补偿网络 | RCOMP/CCOMP/CCOMP2 集中在 U1 左侧 | 合理 |
| 栅极驱动 | RG/RGPULL 靠近 Q1 栅极 | 合理 |

**Rev B 改进建议**：把 CIN1/CIN2 移到 Q1 源极与 D1 阴极之间 5 mm 内，
使 VIN→Q1→D1→CIN→GND 的高 di/dt 回路面积最小；当前布局功能正确，
但 EMI/振铃余量不如优化后的布局。

## 4. 布线评审

| 网络 | 线宽 | 说明 |
|---|---:|---|
| VIN / VOUT / SW / GND | 1.0 mm | 功率路径，按 2 A 载流 |
| ISNS | 1.0 mm（局部 0.6/0.8 mm 颈缩） | 电流检测，靠近焊盘处收窄 |
| COMP/COMP_RC/FB/GATE/GDRV/RC/SS | 0.3 mm | 信号/驱动 |

- 共 **143 段走线、5 个过孔**；F.Cu/B.Cu 双面 GND 铺铜，DRC 填充后 0 违规。
- 功率线宽校核（IPC-2221 外层、1 oz、ΔT=10 °C）：2 A 约需 0.79 mm；
  实际 1.0 mm 留有余量。GND 由铺铜承担，回流路径短。
- SW 节点：Q1 漏极—D1 阴极—L1 输入，面积已尽量压缩；未做振铃仿真。
- 反馈走线：FB 从 RFB1/RFB2 分压点到 U1，避开了 L1/SW 区域。

### 4.1 自动布线流程（真实记录）

1. `hardware.kicad_gen` 生成板卡与网表，导出 Specctra DSN。
2. 在 DSN 中把网络拆成 Power / Signal 两类：
   Power 线宽 1.0 mm、间距 0.25 mm；Signal 线宽 0.3 mm、间距 0.2 mm。
3. 使用 FreeRouting **1.9.0** 在纯 ASCII 工作目录运行：
   `-de powerlab_buck.dsn -do powerlab_buck.ses -mp 20 -mt 1`。
   - FreeRouting 2.0.0 在 Java 26 下可完成布线，但会尝试 BigQuery 遥测并挂起，
     不能可靠写出 SES；1.9.0 可用，但启动时会弹“非 ANSI 字符”和
     “Autorouter 即将开始”对话框，需要在 GUI 中确认（本次已实际点击/关闭）。
   - 布线 1.31 s，优化 14.69 s（改善约 46%），SES 12,275 bytes。
4. 回导 SES，添加双面 GND 铺铜并填充，再跑 DRC。

### 4.2 DRC 结果

`hardware/kicad/drc_report.rpt`：

```text
** Found 0 DRC violations **
** Found 0 unconnected pads **
** Found 0 Footprint errors **
```

报告中的 “Ignored checks” 是 KiCad 默认未启用的检查项（如封装缺少 courtyard、
过孔端点未居中），不是本项目为通过 DRC 而关闭的规则；本项目未修改任何 DRC
严重级别，也未删除网络。

## 5. 地回流与信号完整性

- GND 在 F.Cu/B.Cu 双面铺铜，功率地与信号地为同一网络（单点概念在 2 层板上
  由铺铜实现），没有人为分割造成回流断裂。
- 高 di/dt 回路：VIN 电容→Q1→D1→GND。当前 CIN 距离偏大，是主要改进点。
- 栅极回路：RG/RGPULL 靠近 Q1，GATE 走线 0.3 mm，未做栅极振铃仿真。
- 反馈/补偿为小信号，远离 SW 与电感；未做串扰/阻抗仿真。

## 6. 可制造性与装配

| 项目 | 状态 |
|---|---|
| Gerber | `hardware/kicad/gerber/`（26 个文件，含 F/B Cu、Mask、Silk、Edge） |
| 钻孔 | `hardware/kicad/gerber/powerlab_buck.drl` |
| 坐标文件 | `hardware/kicad/powerlab_buck.pos`（CSV, mm） |
| 装配 BOM | `hardware/kicad/powerlab_buck_bom.csv` |
| 工程 BOM | `hardware/BOM.xlsx` |

已知装配注意项：

1. KiCad 装配 BOM 对不含数字后缀的位号（CCOMP、RCOMP、RG、RISNS 等）显示为
   `CCOMP?` 形式；这是 KiCad 注释规则（位号需以数字结尾）导致的显示问题，
   不是缺件。PCB 与工程 BOM 中的位号是完整的，投产前需在 BOM 工具中映射。
2. 未放置独立测试点（TP）。当前可用的调试点：J1/J2 端子、CIN/COUT 焊盘、
   SW 节点焊盘。Rev B 建议增加 TP1–TP6（VIN、VOUT、SW、GND、FB、COMP）。
3. 连接器为 THT 端子块，其余为 SMT；未做拼板、钢网与回流焊工艺文件。

## 7. 未做的验证（必须与结果一起引用）

- 未做 EMI 预兼容扫描、传导/辐射发射、振铃与热成像。
- 未做阻抗控制/传输线分析（100 kHz 功率级不需要，但 SW 边沿高频分量未评估）。
- 未做 3D 热仿真；结温来自一维 Rθ 模型。
- 未做 DFM 工厂审核、未下单打样、无实测数据。
- 自动布线器版本与 Java 26 存在兼容性告警；换 Java 17/21 或 KiCad 内置路由器
  可能更稳定，但这不影响当前 DRC 结果。

## 8. 复现命令

```powershell
$env:PYTHONPATH="."
# 生成板卡 + DSN（含 Power/Signal 网络类）
python -m hardware.kicad_gen --stage board
python -m hardware.kicad_gen --stage dsn

# 自动布线（需要 GUI 确认；输出 SES）
python -m hardware.kicad_gen --stage route --passes 20
python -m hardware.kicad_gen --stage ses
python -m hardware.kicad_gen --stage zones

# 校验与导出
kicad-cli sch erc  -o hardware/kicad/erc_report.rpt hardware/kicad/powerlab_buck.kicad_sch
kicad-cli pcb drc  -o hardware/kicad/drc_report.rpt hardware/kicad/powerlab_buck.kicad_pcb
kicad-cli pcb export gerbers -o hardware/kicad/gerber hardware/kicad/powerlab_buck.kicad_pcb
kicad-cli pcb export drill   -o hardware/kicad/gerber hardware/kicad/powerlab_buck.kicad_pcb
kicad-cli pcb export pos -o hardware/kicad/powerlab_buck.pos --format csv --units mm hardware/kicad/powerlab_buck.kicad_pcb
```
