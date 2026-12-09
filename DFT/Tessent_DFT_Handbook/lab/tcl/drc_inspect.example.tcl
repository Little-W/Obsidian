# 规则排查命令。用于已有 DRC 数据的会话，不改动当前设计。

# 运行前先完成 DRC，并用本次会话的实际规则与对象编号替换示例。
# 先确定失败规则及实例分布，再选择一条代表性违规深入分析。
report_drc_rules -fails_summary
# 核对时钟活动边沿、关断状态、时钟域和捕获条件。
report_clocks
# report_drc_rules S1
# report_drc_rules E5-1
# 下面演示观察一个实际记录到的 C6 违规。
# report_drc_rules C6-1
# analyze_drc_violation C6-1
# set_gate_report drc C6-1
# report_gates 123
# 确认驱动门编号后，反向查询信号端点。
# report_gates -endpoints -backward 456
