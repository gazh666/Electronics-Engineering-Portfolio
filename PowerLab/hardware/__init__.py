"""PowerLab 车载电源硬件工程升级层。

本包在既有 PowerLab 仿真工程之上做增量扩展，不修改 circuits/simulations/analysis
的历史行为。内容分为：

- :mod:`hardware.design`   设计规格、器件数据库、降额规则
- :mod:`hardware.bom`      BOM / 替代料 / 变更记录导出
- :mod:`hardware.loss`     器件级损耗与电热耦合分析（解析模型）
- :mod:`hardware.dfmea`    DFMEA 条目与 Excel 导出

数据来源标注：
- ``spice_simulation``    真实 ngspice 求解
- ``analytical_model``    基于数据手册参数的解析计算，不是实测
- ``datasheet``           原厂数据手册标称值
"""

__all__ = ["design", "bom", "loss", "dfmea"]
