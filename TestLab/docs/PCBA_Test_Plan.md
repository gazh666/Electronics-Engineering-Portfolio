# PCBA 测试大纲（可执行版）

> 共 55 项；由 `configs/pcba_test_plan.yaml` 驱动，编号唯一。

## PL-FUNC-001 上电与关断

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-01
- 目的：验证使能后输出建立、关断后输出归零
- 设备：可编程直流电源, 数字万用表
- 接线：电源 VIN→DUT VIN；DUT VOUT→电子负载；DMM 并在 VOUT/GND
- 条件：`{"vin": 12.0, "load_current": 1.0, "ambient_temperature_c": 25.0}`
- 步骤：(1) 设定 VIN=12 V、限流 3 A，关闭输出；(2) 打开电源输出，等待 100 ms，读取 VOUT；(3) 关闭电源输出，读取 VOUT
- 验收：使能时 4.75-5.25 V；关断时 ≤0.1 V
- 判定依据：输出建立/关断功能判定，限值来自 Design_Specification 第 2 节

## PL-FUNC-002 输入电压范围

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-01
- 目的：验证 9-16 V 输入范围内均能稳压
- 设备：可编程直流电源, 数字万用表
- 接线：同 PL-FUNC-001
- 条件：`{"load_current": 1.0, "ambient_temperature_c": 25.0}`
- 步骤：(1) 分别在 9 V / 12 V / 16 V 输入下设置负载 1 A；(2) 每个点稳定后读取 VOUT
- 验收：4.75-5.25 V
- 判定依据：输入范围下限/标称/上限三点，限值来自 REQ-PL-01

## PL-FUNC-003 输出电压精度

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-01, REQ-PL-02
- 目的：验证不同负载下输出电压在 ±5% 内
- 设备：可编程直流电源, 电子负载, 数字万用表
- 接线：同 PL-FUNC-001
- 条件：`{"vin": 12.0, "ambient_temperature_c": 25.0}`
- 步骤：(1) 设置 VIN=12 V；(2) 分别在 0.5 A / 1.0 A / 2.0 A 下读取 VOUT
- 验收：4.75-5.25 V
- 判定依据：三点负载，限值来自 REQ-PL-02

## PL-FUNC-004 空载性能

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-01
- 目的：验证空载时输出稳定且输出电流为零
- 设备：可编程直流电源, 数字万用表
- 接线：DUT VOUT 接 DMM，电子负载输入关闭
- 条件：`{"vin": 12.0, "load_current": 0.0}`
- 步骤：(1) 设置 VIN=12 V，关闭电子负载输入；(2) 读取 VOUT 与 IOUT
- 验收：4.75-5.25 V；IOUT=0 A；空载效率记 N/A
- 判定依据：空载效率不可定义，不参与效率判定

## PL-FUNC-005 满载性能

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-01
- 目的：验证 2 A 满载时输出与效率
- 设备：可编程直流电源, 电子负载, 数字万用表
- 接线：同 PL-FUNC-001
- 条件：`{"vin": 12.0, "load_current": 2.0}`
- 步骤：(1) 设置 VIN=12 V、负载 2 A；(2) 稳定后读取 VOUT、IOUT、效率
- 验收：4.75-5.25 V；效率 ≥88%
- 判定依据：满载点来自 REQ-PL-01/REQ-PL-04

## PL-FUNC-006 输入调整率

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-16
- 目的：验证输入电压变化时输出变化量
- 设备：可编程直流电源, 数字万用表
- 接线：同 PL-FUNC-001
- 条件：`{"load_current": 1.0}`
- 步骤：(1) 在 9-16 V 范围扫描输入；(2) 记录 VOUT 极差并折算百分比
- 验收：≤1%
- 判定依据：闭环模型输入调整率，限值为测试工程限值（REQ-PL-16）

## PL-FUNC-007 负载调整率

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-16
- 目的：验证 0→2 A 输出变化量
- 设备：可编程直流电源, 电子负载, 数字万用表
- 接线：同 PL-FUNC-001
- 条件：`{"vin": 12.0}`
- 步骤：(1) 记录空载 VOUT；(2) 加载 2 A 后记录 VOUT；(3) 按 |ΔV|/5.0 V×100% 计算
- 验收：≤1%
- 判定依据：分母为标称 5.0 V（AGENTS 约定）

## PL-FUNC-008 电源纹波

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-03
- 目的：验证输出纹波不超过 50 mVpp
- 设备：可编程直流电源, 电子负载, 示波器
- 接线：示波器 20 MHz 带宽、探头弹簧地接 VOUT/GND
- 条件：`{"load_current": 2.0, "ambient_temperature_c": 25.0}`
- 步骤：(1) 分别在 9 V / 12 V / 16 V 输入、2 A 负载下测量 Vpp；(2) 记录峰峰值
- 验收：≤50 mVpp
- 判定依据：ΔIL·(ESR+1/(8fC)) 模型估算；限值来自 REQ-PL-03

## PL-FUNC-009 转换效率

- DUT：`powerlab_buck`；类别：`basic`；验证层：`model`
- 需求：REQ-PL-04
- 目的：验证 2 A 满载效率不低于 88%
- 设备：可编程直流电源, 电子负载, 数字万用表
- 接线：电源侧测 VIN/IIN，负载侧测 VOUT/IOUT
- 条件：`{"vin": 12.0}`
- 步骤：(1) 设置 VIN=12 V、负载 2 A；(2) 测输入/输出功率并计算 Pout/Pin×100
- 验收：2 A 点 ≥88%
- 判定依据：效率公式与限值来自 REQ-PL-04 与 analysis/metrics.py；轻载效率不设强制下限

## PL-DYN-001 软启动过冲

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-07
- 目的：验证 2 ms 软启动过冲不超过 10%
- 设备：可编程直流电源, 电子负载, 示波器
- 接线：示波器 CH1 VOUT、CH2 电感电流探头
- 条件：`{"vin": 12.0, "soft_start": "2 ms"}`
- 步骤：(1) 从 PowerLab 已完成的软启动 SPICE 运行导入波形指标；(2) 计算峰值相对目标电压的过冲百分比
- 验收：≤10%
- 判定依据：导入 PowerLab 真实仿真结果，不重新生成数据

## PL-DYN-002 启动峰值电流

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-07
- 目的：验证软启动峰值电感/输入电流不超过 4 A
- 设备：可编程直流电源, 电流探头, 示波器
- 接线：电流探头夹在电感与输入电容支路
- 条件：`{"vin": 12.0, "soft_start": "2 ms"}`
- 步骤：(1) 读取导入的峰值电感电流与峰值输入电流
- 验收：≤4.0 A
- 判定依据：PowerLab transient_limits.yaml soft_start 段

## PL-DYN-003 负载突加 1→2 A（历史 100 µF 配置）

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-05
- 目的：保留历史真实失败结果，验证问题单可追溯
- 设备：可编程电子负载, 示波器
- 接线：电子负载动态模式 1 A↔2 A，示波器测 VOUT
- 条件：`{"vin": 12.0, "capacitance": "100 uF"}`
- 步骤：(1) 导入 PowerLab 100 µF 配置的负载阶跃结果；(2) 按 ≤0.30 V 判定
- 验收：最大偏差 ≤0.30 V
- 判定依据：PowerLab transient_limits.yaml；历史结果不得删除或改限值

## PL-DYN-004 负载突加 1→2 A（330 µF 候选）

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-05
- 目的：验证 330 µF 候选是否满足 0.30 V 限值
- 设备：可编程电子负载, 示波器
- 接线：同 PL-DYN-003
- 条件：`{"vin": 12.0, "capacitance": "330 uF"}`
- 步骤：(1) 导入 330 µF 真实仿真结果；(2) 按 ≤0.30 V 判定
- 验收：≤0.30 V
- 判定依据：结果 0.3035 V，超限值 0.0035 V，保留 FAIL

## PL-DYN-005 负载突加 1→2 A（当前 660 µF BOM）

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-05
- 目的：验证当前 BOM 负载阶跃满足限值
- 设备：可编程电子负载, 示波器
- 接线：同 PL-DYN-003
- 条件：`{"vin": 12.0, "capacitance": "660 uF"}`
- 步骤：(1) 导入 660 µF 真实仿真结果；(2) 按 ≤0.30 V 判定
- 验收：≤0.30 V
- 判定依据：PowerLab Verification_Report 当前 BOM 结果

## PL-DYN-006 负载突卸 2→1 A（当前 660 µF BOM）

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-05
- 目的：验证突卸过冲不超过 0.60 V
- 设备：可编程电子负载, 示波器
- 接线：电子负载 2 A→1 A 阶跃
- 条件：`{"vin": 12.0, "capacitance": "660 uF"}`
- 步骤：(1) 导入突卸结果；(2) 按 ≤0.60 V 判定
- 验收：≤0.60 V
- 判定依据：transient_limits.yaml load_step_generic

## PL-DYN-007 动态恢复时间

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-05
- 目的：验证 1→2 A 后恢复到 ±50 mV 的时间
- 设备：示波器
- 接线：同 PL-DYN-005
- 条件：`{"vin": 12.0, "tolerance_v": 0.05}`
- 步骤：(1) 导入 660 µF 负载阶跃恢复时间
- 验收：≤10 ms
- 判定依据：transient_limits.yaml load_step 1→2 A

## PL-DYN-008 输入电压突变 12→9 V

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-06
- 目的：验证输入下跌时输出偏差
- 设备：可编程直流电源, 示波器
- 接线：电源阶跃输出，示波器测 VOUT
- 条件：`{"vin_initial": 12.0, "vin_final": 9.0}`
- 步骤：(1) 导入 PowerLab 输入阶跃结果；(2) 按最大偏差 ≤0.50 V 判定
- 验收：≤0.50 V
- 判定依据：transient_limits.yaml line_step；实测最低 4.4425 V

## PL-DYN-009 输入电压突变 12→16 V

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-06
- 目的：验证输入上升时输出过冲
- 设备：可编程直流电源, 示波器
- 接线：同 PL-DYN-008
- 条件：`{"vin_initial": 12.0, "vin_final": 16.0}`
- 步骤：(1) 导入 PowerLab 输入阶跃结果；(2) 按最大偏差 ≤0.50 V 判定
- 验收：≤0.50 V
- 判定依据：transient_limits.yaml line_step；实测最高 5.5427 V

## PL-DYN-010 相位裕度

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`imported`
- 需求：REQ-PL-08
- 目的：验证平均模型相位裕度 ≥45°
- 设备：频率响应分析仪（未接入）
- 接线：注入 10 Hz-100 kHz 扰动到反馈节点
- 条件：`{"capacitance": "660 uF"}`
- 步骤：(1) 导入 PowerLab 平均模型环路结果
- 验收：≥45°
- 判定依据：transient_limits.yaml average_model_stability

## PL-DYN-011 增益裕度

- DUT：`powerlab_buck`；类别：`dynamic`；验证层：`blocked`
- 需求：REQ-PL-09
- 目的：确认增益裕度是否可解析
- 设备：频率响应分析仪（未接入）
- 接线：同 PL-DYN-010
- 条件：`{"capacitance": "660 uF"}`
- 步骤：(1) 检查导入的环路结果是否包含 -180° 穿越
- 验收：≥6 dB
- 判定依据：PowerLab 结果中 gain_margin_db 为空，属 NOT_RESOLVED，禁止判 PASS
- 阻塞原因：扫描频段内无 -180° 穿越，增益裕度无法确定（PowerLab P3）

## PL-THERM-001 关键器件结温

- DUT：`powerlab_buck`；类别：`thermal`；验证层：`imported`
- 需求：REQ-PL-10
- 目的：验证 85 °C/2 A 下 Q1、D1 结温不超过 125 °C
- 设备：热箱, 热电偶/热像仪
- 接线：热电偶贴 Q1、D1 散热焊盘
- 条件：`{"ambient_temperature_c": 85.0, "load_current": 2.0}`
- 步骤：(1) 导入 PowerLab 一维热模型结果；(2) 与 125 °C 降额目标比较
- 验收：≤125 °C（模型）
- 判定依据：PowerLab Verification_Report 第 3.2 节；不是实测结温

## PL-PROT-001 输入欠压保护

- DUT：`powerlab_buck`；类别：`protection`；验证层：`hardware`
- 需求：REQ-PL-11
- 目的：验证 VIN 低于 UVLO 时输出关闭
- 设备：可编程直流电源, 示波器
- 接线：VIN 可调，VOUT 接示波器
- 条件：`{"vin_sweep": "3.0-5.0", "load_current": 0.5}`
- 步骤：(1) 缓慢下调 VIN，记录输出关断点；(2) 恢复 VIN，确认自恢复
- 验收：4.25 V ±0.2 V 关断
- 判定依据：TPS40200 UVLO 为器件特性，未在本项目实验验证
- 阻塞原因：需要真实样机与可编程电源；模型无法可靠复现 UVLO 迟滞与启动行为

## PL-PROT-002 输出过压保护

- DUT：`powerlab_buck`；类别：`protection`；验证层：`blocked`
- 需求：REQ-PL-12
- 目的：验证输出过压时保护动作
- 设备：可编程直流电源, 电子负载, 示波器
- 接线：反馈注入或输出叠加电源
- 条件：`{"vin": 12.0}`
- 步骤：(1) 检查设计是否存在独立 OVP
- 验收：设计要求；当前设计缺失
- 判定依据：Design_Specification 第 6 节明确无独立 OVP，DFMEA 高风险
- 阻塞原因：设计未实现输出过压保护，任何 PASS 都是伪造

## PL-PROT-003 输出过流保护

- DUT：`powerlab_buck`；类别：`protection`；验证层：`hardware`
- 需求：REQ-PL-13
- 目的：验证过流限值动作
- 设备：可编程电子负载, 示波器
- 接线：电子负载 CC 模式逐步加载
- 条件：`{"vin": 12.0}`
- 步骤：(1) 从 2 A 逐步加载至 3.5 A；(2) 记录限流/关断点
- 验收：按 TPS40200 公式确认后的阈值
- 判定依据：阈值未确认（Design_Specification 第 6 节）
- 阻塞原因：过流阈值依赖手册公式与实测，模型无逐周期限流

## PL-PROT-004 输出短路保护

- DUT：`powerlab_buck`；类别：`protection`；验证层：`hardware`
- 需求：REQ-PL-14
- 目的：验证短路后无损坏并可恢复
- 设备：电子负载, 示波器, 热像仪
- 接线：电子负载 CR/短路模式
- 条件：`{"vin": 12.0}`
- 步骤：(1) 输出短路 5 s；(2) 移除短路，检查恢复与器件温升
- 验收：无器件损坏，可恢复
- 判定依据：设计要求；模型无短路能量与热应力
- 阻塞原因：短路能量、器件应力与恢复行为必须硬件验证

## PL-PROT-005 过温保护

- DUT：`powerlab_buck`；类别：`protection`；验证层：`blocked`
- 需求：REQ-PL-15
- 目的：验证过温关断与恢复
- 设备：热箱, 热电偶
- 接线：整板置于热箱
- 条件：`{"ambient_temperature_c": "85-125"}`
- 步骤：(1) 检查是否存在 NTC/关断电路
- 验收：设计要求；当前设计缺失
- 判定依据：Design_Specification 第 6 节明确无过温关断
- 阻塞原因：设计未实现过温保护，不能生成 PASS

## BMS-FUNC-001 上电自检与组端电压窗口

- DUT：`batterylab_bms`；类别：`basic`；验证层：`model`
- 需求：REQ-BMS-01
- 目的：验证组端电压在 9.0-12.6 V 内自检通过、超范围拒绝
- 设备：电芯模拟器, 数字万用表
- 接线：三路电芯模拟器接 VC1-VC3；组端接 DMM
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 设置组端 11.1 V，读取自检标志；(2) 设置组端 8.0 V，读取自检标志
- 验收：11.1 V 通过；8.0 V 不通过
- 判定依据：BatteryLab battery_system.yaml 组端范围

## BMS-FUNC-002 电压采集精度

- DUT：`batterylab_bms`；类别：`bms`；验证层：`hardware`
- 需求：REQ-BMS-02
- 目的：用标准源验证单体电压采集误差
- 设备：标准电压源, 高精度数字万用表
- 接线：标准源逐通道注入 3.0-4.2 V，读 BMS 上报值
- 条件：`{"ambient_temperature_c": 25.0, "points": [3.6, 3.8, 4.0]}`
- 步骤：(1) 逐点注入并记录 BMS 读数；(2) 计算误差并与 ±5 mV 比较
- 验收：±5 mV@25 °C（Datasheet）
- 判定依据：BQ76922 Datasheet p.7；3.837 mV 是外部前端模型，不是直采实测
- 阻塞原因：需标准电压源与校准设备；模型不得生成采集精度 PASS

## BMS-FUNC-003 电流采集精度

- DUT：`batterylab_bms`；类别：`bms`；验证层：`hardware`
- 需求：REQ-BMS-03
- 目的：用标准电流源验证充放电电流采集误差
- 设备：可编程直流电源, 电子负载, 高精度分流器
- 接线：标准电流回路串入 BMS Shunt
- 条件：`{"points_a": [-2.0, 0.0, 2.0]}`
- 步骤：(1) 逐点加载并记录 BMS 读数；(2) 与标准表比较
- 验收：按当前 BOM ≤±1% FS（36.666 mA 模型值仅作参考）
- 判定依据：current_sensing.yaml + 阶段二精度报告
- 阻塞原因：需标准电流源与分流器；当前 BOM Shunt 为 F 档 ±1.0%

## BMS-FUNC-004 电芯均衡启动判据

- DUT：`batterylab_bms`；类别：`bms`；验证层：`model`
- 需求：REQ-BMS-04
- 目的：验证 ≥4.10 V 且压差 ≥30 mV 才开启均衡
- 设备：电芯模拟器
- 接线：三路电芯模拟器独立可调
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 设置不同单体组合，读取均衡标志
- 验收：满足判据开启，否则关闭
- 判定依据：protection_config.yaml balancing 段

## BMS-FUNC-005 均衡电流

- DUT：`batterylab_bms`；类别：`bms`；验证层：`model`
- 需求：REQ-BMS-04
- 目的：验证 100 Ω 被动均衡电流
- 设备：电芯模拟器, 数字万用表
- 接线：DMM 串入均衡电阻支路
- 条件：`{"cell_voltage_v": 4.2}`
- 步骤：(1) 强制开启均衡，测量均衡电流
- 验收：30-50 mA
- 判定依据：I=V/(100+0.04) Ω；限值为工程判定范围

## BMS-FUNC-006 温度采样

- DUT：`batterylab_bms`；类别：`bms`；验证层：`hardware`
- 需求：REQ-BMS-05
- 目的：验证 0-60 °C 温度采样误差
- 设备：恒温槽, 标准温度计
- 接线：NTC 置于恒温槽，读 BMS 温度
- 条件：`{"points_c": [0, 25, 45, 60]}`
- 步骤：(1) 逐点稳定 10 min 后读数；(2) 与标准温度计比较
- 验收：≤±2 °C
- 判定依据：ntc_config.yaml 量程 0-60 °C；容差为测试工程限值
- 阻塞原因：需恒温槽与标准温度计；模型不能替代温度采样实测

## BMS-PROT-001 单体过压触发

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-06
- 目的：验证 4.25 V 过压触发（含边界与异常值）
- 设备：电芯模拟器
- 接线：单体通道注入可调电压
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 分别注入 4.24 / 4.25 / 4.26 V；(2) 读取保护标志
- 验收：≥4.25 V 触发；<4.25 V 不触发
- 判定依据：protection_config.yaml cell_overvoltage_trip_v

## BMS-PROT-002 单体过压恢复

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-06
- 目的：验证 4.15 V 释放阈值
- 设备：电芯模拟器
- 接线：同 BMS-PROT-001
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 4.16 / 4.15 / 4.10 V；(2) 读取保护标志
- 验收：≤4.15 V 释放
- 判定依据：protection_config.yaml cell_overvoltage_release_v

## BMS-PROT-003 单体欠压触发

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-07
- 目的：验证 2.80 V 欠压触发
- 设备：电芯模拟器
- 接线：同 BMS-PROT-001
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 2.81 / 2.80 / 2.70 V
- 验收：≤2.80 V 触发
- 判定依据：protection_config.yaml cell_undervoltage_trip_v

## BMS-PROT-004 单体欠压恢复

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-07
- 目的：验证 3.00 V 释放阈值
- 设备：电芯模拟器
- 接线：同 BMS-PROT-001
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 2.99 / 3.00 / 3.10 V
- 验收：≥3.00 V 释放
- 判定依据：protection_config.yaml cell_undervoltage_release_v

## BMS-PROT-005 充电过流保护

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-08
- 目的：验证 1.50 A 充电过流触发
- 设备：可编程直流电源
- 接线：充电电流回路串入 BMS
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 1.49 / 1.50 / 1.60 A
- 验收：≥1.50 A 触发
- 判定依据：protection_config.yaml charge_overcurrent_trip_a

## BMS-PROT-006 放电过流保护

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-09
- 目的：验证 4.00 A 放电过流触发
- 设备：电子负载
- 接线：放电回路串入 BMS
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 3.99 / 4.00 / 4.50 A
- 验收：≥4.00 A 触发
- 判定依据：protection_config.yaml discharge_overcurrent_trip_a

## BMS-PROT-007 短路保护

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-10
- 目的：验证 8.00 A 短路阈值
- 设备：电子负载, 示波器
- 接线：低阻短路回路，分流器接示波器
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 注入 7.99 / 8.00 / 9.00 A
- 验收：≥8.00 A 触发
- 判定依据：protection_config.yaml short_circuit_trip_a

## BMS-PROT-008 过温保护

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-11
- 目的：验证 65 °C 过温触发
- 设备：恒温槽
- 接线：NTC 置于恒温槽
- 条件：`{"points_c": [64.9, 65.0, 70.0]}`
- 步骤：(1) 逐点升温并读取保护标志
- 验收：≥65 °C 触发
- 判定依据：protection_config.yaml over_temperature_trip_c（需外推）

## BMS-PROT-009 过温恢复

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-11
- 目的：验证 55 °C 释放
- 设备：恒温槽
- 接线：同 BMS-PROT-008
- 条件：`{"points_c": [56.0, 55.0]}`
- 步骤：(1) 注入 56 / 55 °C
- 验收：≤55 °C 释放
- 判定依据：protection_config.yaml over_temperature_release_c

## BMS-PROT-010 充电温度窗口

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-12
- 目的：验证 0-45 °C 外禁止充电
- 设备：恒温槽
- 接线：同 BMS-PROT-008
- 条件：`{"points_c": [-1.0, 0.0, 45.0, 46.0]}`
- 步骤：(1) 逐点读取充电禁止标志
- 验收：窗口外禁止充电
- 判定依据：protection_config.yaml charge_temperature_min/max_c

## BMS-PROT-011 保护确认延时

- DUT：`batterylab_bms`；类别：`protection`；验证层：`model`
- 需求：REQ-BMS-13
- 目的：验证各保护延时配置与去抖逻辑
- 设备：电芯模拟器, 示波器
- 接线：保护触发信号接示波器
- 条件：`{"ambient_temperature_c": 25.0}`
- 步骤：(1) 分别读取 OV/UV/OCP/SC/OT 延时
- 验收：OV 50 ms、UV 100 ms、放电 OCP 200 ms、充电 OCP 500 ms、SC 5 ms、OT 2 s
- 判定依据：protection_config.yaml timing 段（允许 ±1 ms 配置误差）

## CHG-FUNC-001 上电与关断

- DUT：`batterylab_charger`；类别：`basic`；验证层：`model`
- 需求：REQ-CHG-01
- 目的：验证使能/关闭时充电输出状态
- 设备：可编程直流电源, 电子负载
- 接线：18 V 输入，输出接 3S 电池模拟负载
- 条件：`{"vin": 18.0}`
- 步骤：(1) 使能充电，读取输出电压；(2) 关闭使能，读取输出电压
- 验收：使能 12.15 V；关闭 0 V
- 判定依据：charger_config.yaml 控制逻辑

## CHG-FUNC-002 输入电压工作范围

- DUT：`batterylab_charger`；类别：`basic`；验证层：`model`
- 需求：REQ-CHG-02
- 目的：验证 16-20 V 工作、15 V 不工作
- 设备：可编程直流电源
- 接线：VIN 可调
- 条件：`{"points_v": [15.0, 16.0, 18.0, 20.0]}`
- 步骤：(1) 逐点设置输入并读取工作标志
- 验收：16-20 V 工作；15 V 不工作
- 判定依据：charger_config.yaml 设计工作范围

## CHG-FUNC-003 恒压充电精度

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-03
- 目的：验证 CV 阶段电压 12.15 V ±0.5%
- 设备：电池模拟器, 数字万用表
- 接线：输出接 3S 电池模拟器
- 条件：`{"vin": 18.0, "initial_soc": 0.85}`
- 步骤：(1) 运行 CC-CV 模型至 CV 阶段；(2) 统计 CV 阶段平均/峰值电压
- 验收：12.09-12.21 V
- 判定依据：charger_config.yaml CV 目标 + BQ24610 VFB ±0.5%

## CHG-FUNC-004 恒流充电精度

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-04
- 目的：验证 CC 阶段电流 1.0 A ±5%
- 设备：电池模拟器, 数字万用表
- 接线：同 CHG-FUNC-003
- 条件：`{"vin": 18.0, "initial_soc": 0.1}`
- 步骤：(1) 运行 CC-CV 模型；(2) 统计 CC 阶段平均电流
- 验收：0.95-1.05 A
- 判定依据：charger_config.yaml constant_current_a；±5% 为测试工程容差

## CHG-FUNC-005 CV 阶段电压峰值

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-03
- 目的：验证充电全过程电压不超 12.21 V
- 设备：电池模拟器, 示波器
- 接线：同 CHG-FUNC-003
- 条件：`{"vin": 18.0, "initial_soc": 0.1}`
- 步骤：(1) 运行全充电轨迹并取峰值
- 验收：≤12.21 V
- 判定依据：CV 目标 +0.5% 上限

## CHG-FUNC-006 CC→CV 切换

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-05
- 目的：验证 CC 到 CV 的有序切换
- 设备：电池模拟器, 数据记录仪
- 接线：同 CHG-FUNC-003
- 条件：`{"vin": 18.0, "initial_soc": 0.1}`
- 步骤：(1) 记录切换时刻与电流/电压连续性
- 验收：切换时间在 (0, 14400] s 内且无电压断开
- 判定依据：charger_config.yaml 控制逻辑 + 103_system_design_review

## CHG-FUNC-007 充电终止

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-06
- 目的：验证电流降至 0.1 A 并保持 60 s 后终止
- 设备：电池模拟器, 数据记录仪
- 接线：同 CHG-FUNC-003
- 条件：`{"vin": 18.0, "initial_soc": 0.1}`
- 步骤：(1) 运行完整充电轨迹；(2) 读取终止时刻电流
- 验收：终止电流 ≤0.11 A
- 判定依据：charger_config.yaml termination_current_a/hold

## CHG-FUNC-008 最大充电时间

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-07
- 目的：验证充电时间不超过 4 h
- 设备：电池模拟器, 数据记录仪
- 接线：同 CHG-FUNC-003
- 条件：`{"vin": 18.0, "initial_soc": 0.1}`
- 步骤：(1) 运行完整充电轨迹并记录总时间
- 验收：≤14400 s
- 判定依据：charger_config.yaml maximum_charge_time_s

## CHG-FUNC-009 软启动

- DUT：`batterylab_charger`；类别：`charging`；验证层：`model`
- 需求：REQ-CHG-08
- 目的：验证 1 ms 软启动峰值不超过 CC 设定
- 设备：示波器, 电流探头
- 接线：电流探头测充电电流
- 条件：`{"vin": 18.0}`
- 步骤：(1) 读取软启动峰值电流与软启动时间
- 验收：峰值 ≤1.05 A；时间 1 ms
- 判定依据：charger_config.yaml soft_start_time_s

## CHG-PROT-001 输入欠压/过压保护

- DUT：`batterylab_charger`；类别：`protection`；验证层：`hardware`
- 需求：REQ-CHG-09
- 目的：验证输入异常时充电停止
- 设备：可编程直流电源
- 接线：VIN 可调
- 条件：`{"vin_sweep": "0-30"}`
- 步骤：(1) 下调至 UV 点、上调至 OV 点，记录动作与恢复
- 验收：按 BQ24610 器件规格动作
- 判定依据：器件工作范围不是本项目实测保护动作
- 阻塞原因：需真实充电板；模型只有工作范围判断，无保护动作时序

## CHG-PROT-002 电池反接保护

- DUT：`batterylab_charger`；类别：`protection`；验证层：`hardware`
- 需求：REQ-CHG-10
- 目的：验证电池反接无损坏
- 设备：可编程直流电源, 电池模拟器
- 接线：电池端反接
- 条件：`{}`
- 步骤：(1) 反接电池端 30 s，检查电流与器件温度
- 验收：无损坏、无反灌
- 判定依据：PCB 评审要求；无硬件不可验证
- 阻塞原因：反接应力与保护器件行为必须硬件验证

## CHG-PROT-003 电池过压保护

- DUT：`batterylab_charger`；类别：`protection`；验证层：`blocked`
- 需求：REQ-CHG-11
- 目的：验证电池过压时停止充电
- 设备：电池模拟器, 示波器
- 接线：电池模拟器可调
- 条件：`{"points_v": [12.6, 12.75, 13.0]}`
- 步骤：(1) 逐点升高电池电压，记录充电停止点
- 验收：设计要求；当前配置未给出阈值
- 判定依据：charger_config.yaml 未定义电池 OVP，禁止判 PASS
- 阻塞原因：设计未给出电池过压保护阈值，需先完成设计评审
