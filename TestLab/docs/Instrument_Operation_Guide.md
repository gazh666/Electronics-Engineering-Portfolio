# 仪器操作指南（仿真优先）

> 默认仅虚拟后端。真实仪器必须同时满足授权环境变量与电压/电流上限，否则拒绝连接。

| 类别 | 名称 | 验证状态 | 证据 | 备注 |
|---|---|---|---|---|
| power_supply | 可编程直流电源 | simulation_verified | configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测） | 角色 psu -> PS001 |
| multimeter | 数字万用表 | simulation_verified | configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测） | 角色 dmm -> DMM001；MEAS 读数当前为 static_mock |
| electronic_load | 可编程电子负载 | simulation_verified | configs/instruments.yaml + docs/03_scpi_protocol.md（PyVISA-sim 0.7.1 实测） | 角色 load -> LOAD001 |
| oscilloscope | 数字示波器 | manual_reference_required | 通用 SCPI 示波器命令集；当前工作区无示波器编程手册与设备 | 禁止声明与任何具体型号兼容；接入前必须逐条核对手册 |
| signal_generator | 信号发生器 | manual_reference_required | 通用 SCPI 信号源命令集；无手册与设备 | 未验证 |
| lcr_meter | 数字电桥（LCR 表） | manual_reference_required | 通用 SCPI LCR 命令集；无手册与设备 | 未验证 |
| temperature | 温度采集设备 | manual_reference_required | 通用 SCPI 温度采集命令集；无手册与设备 | 未验证 |

## 真实硬件启用条件

```powershell
$env:TESTLAB_ENABLE_REAL_HARDWARE="1"
$env:TESTLAB_HARDWARE_AUTHORIZED="1"
```

并显式传入 `SafetyLimits(max_voltage_v, max_current_a)`；任何一项缺失都会抛异常。
当前工作区没有真实仪器，禁止声明已完成真实设备兼容性测试。

## 标准连接顺序

1. 断电，确认 DUT 额定电压/电流与安全上限；
2. 先接 GND，再接功率与测量线；
3. 限流从低到高，空载上电；
4. 每步读取 `SYST:ERR?`，异常立即关闭输出；
5. 结束时关输出、断开负载、关闭会话。