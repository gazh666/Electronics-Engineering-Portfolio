# 故障与失败分析报告

> FAIL 与 BLOCKED 均来自本次实际运行；未删除、未修改限值。

FAIL 4 条，BLOCKED 12 条，ERROR 0 条。

## 已知问题单

| Issue | DUT | 严重度 | 状态 | 现象 | 原因 | 措施 | 验证 |
|---|---|---|---|---|---|---|---|
| ISSUE-PL-001 | powerlab_buck | MAJOR | CLOSED | VOUT 下陷 0.5493 V，恢复时间 7.285 ms | 输出电容储能不足，瞬态电荷由电容提供；环路带宽偏低，恢复依赖误差放大器 | 输出电容改为 660 µF（当前 BOM） | PL-DYN-005 660 µF 结果 0.2031 V PASS；原 FAIL 结果保留 |
| ISSUE-PL-002 | powerlab_buck | MINOR | CLOSED | 仅超限 3.5 mV，但按固定限值仍判 FAIL | 330 µF 处于限值临界，容差与温度会放大风险 | 不采用 330 µF，改用 660 µF | PL-DYN-005 PASS；本 FAIL 保留作为选型证据 |
| ISSUE-PL-003 | powerlab_buck | MAJOR | OPEN | 输入下跌时输出瞬时低于 4.75 V | 输入电容储能不足；环路对输入扰动响应偏慢；占空比饱和后恢复延迟 | 待设计评审：增大输入电容或提高环路带宽 | 尚未复测；状态保持 OPEN |
| ISSUE-PL-004 | powerlab_buck | MAJOR | OPEN | 输入上升时输出瞬时过冲 | 环路对输入前馈不足；输出电容 ESR 与补偿网络相位裕度不足 | 待设计评审：增加输入前馈或调整补偿 | 尚未复测；状态保持 OPEN |
| ISSUE-BMS-001 | batterylab_bms | MAJOR | OPEN | 无法给出真实采集精度 | 缺少标准电压源与校准设备 | 硬件台架搭建后执行 | NOT_VERIFIED |
| ISSUE-CHG-001 | batterylab_charger | MAJOR | OPEN | 保护动作时序不可验证 | PCB 的 VCC/CE/ACDRV/BATDRV/STAT 网络为单端 | 修订 PCB 并搭建硬件台架 | NOT_VERIFIED |

## 本次 FAIL 明细

| Execution | 用例 | 实际 | 期望 | 问题单 |
|---|---|---|---|---|
| stage2_v3_20261202-PL-DYN-003 | PL-DYN-003 | {"deviation_v": 0.5492807356893383, "recovery_s": 0.007285004783805487, "final_mean_v": 4.998901296954332} | {"deviation_v": {"min": 0.0, "max": 0.3}} | ISSUE-PL-001 |
| stage2_v3_20261202-PL-DYN-004 | PL-DYN-004 | {"deviation_v": 0.3034786407661576, "recovery_s": 0.006595003832461988, "final_mean_v": 5.000013210328813} | {"deviation_v": {"min": 0.0, "max": 0.3}} | ISSUE-PL-002 |
| stage2_v3_20261202-PL-DYN-008 | PL-DYN-008 | {"vout_final_v": 4.989701650233835, "vout_min_v": 4.442476570450087, "deviation_v": 0.557523429549913} | {"deviation_v": {"min": 0.0, "max": 0.5}} | ISSUE-PL-003 |
| stage2_v3_20261202-PL-DYN-009 | PL-DYN-009 | {"vout_final_v": 5.002076910434663, "vout_max_v": 5.542650086312619, "deviation_v": 0.542650086312619} | {"deviation_v": {"min": 0.0, "max": 0.5}} | ISSUE-PL-004 |

## BLOCKED 与硬件缺口

| 用例 | DUT | 原因 |
|---|---|---|
| PL-DYN-011 | powerlab_buck | 扫描频段内无 -180° 穿越，增益裕度无法确定（PowerLab P3） |
| PL-PROT-001 | powerlab_buck | 需要真实样机与可编程电源；模型无法可靠复现 UVLO 迟滞与启动行为 |
| PL-PROT-002 | powerlab_buck | 设计未实现输出过压保护，任何 PASS 都是伪造 |
| PL-PROT-003 | powerlab_buck | 过流阈值依赖手册公式与实测，模型无逐周期限流 |
| PL-PROT-004 | powerlab_buck | 短路能量、器件应力与恢复行为必须硬件验证 |
| PL-PROT-005 | powerlab_buck | 设计未实现过温保护，不能生成 PASS |
| BMS-FUNC-002 | batterylab_bms | 需标准电压源与校准设备；模型不得生成采集精度 PASS |
| BMS-FUNC-003 | batterylab_bms | 需标准电流源与分流器；当前 BOM Shunt 为 F 档 ±1.0% |
| BMS-FUNC-006 | batterylab_bms | 需恒温槽与标准温度计；模型不能替代温度采样实测 |
| CHG-PROT-001 | batterylab_charger | 需真实充电板；模型只有工作范围判断，无保护动作时序 |
| CHG-PROT-002 | batterylab_charger | 反接应力与保护器件行为必须硬件验证 |
| CHG-PROT-003 | batterylab_charger | 设计未给出电池过压保护阈值，需先完成设计评审 |

## 故障注入覆盖矩阵

| 故障类别 | 现有覆盖 | 证据/测试 | 状态 |
|---|---|---|---|
| 电源输入异常 | 硬件保护测试 | PL-PROT-001/002 | BLOCKED（需样机） |
| 负载异常 | 过流/短路测试 | PL-PROT-003/004 | BLOCKED（模型无逐周期限流） |
| 输出纹波超限 | 模型纹波判定 | PL-FUNC-008 | 模型层覆盖 |
| 反馈异常 | DFMEA-PL-09 + 人工 | 未注入 | 未验证 |
| 器件参数漂移 | 容差扫描（PowerLab） | 阶段二容差报告 | 模型层，非故障注入 |
| 保护响应异常 | 保护测试 | PL-PROT-001~005 | BLOCKED |
| 模拟采集偏差 | BMS 采集测试 | BMS-FUNC-002/003 | BLOCKED |
| 仪器通信超时 | F001/F002 | reliability 实验 | 已覆盖（仿真） |
| 数据格式异常 | F004 | reliability 实验 | 已覆盖（仿真） |
| 仪器断线 | F003 | reliability 实验 | 已覆盖（仿真） |
| 无效测量值 | F005/F006 | reliability 实验 | 已覆盖（仿真） |
| 测试中途终止 | F009 清理故障 | reliability 实验 | 已覆盖（仿真） |
