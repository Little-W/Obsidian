# 工艺模型配置。本文件仅设置模型路径，工具在各阶段按需要读取。

# Tessent 的标准单元和 IO 测试模型。使用与映射网表同版本的库。
set TVAR(mbist,celllib) {technology/standard.tcelllib}
# Memory TCD 说明宏端口、时序、合法操作及可用修复资源。
set TVAR(mbist,mem_lvlib) {technology/sram_1rw.tcd_memory}
# SRAM Verilog 用于读取宏边界。仿真阶段需要能正确模拟读写及延迟的模型。
set TVAR(mbist,mem_v) {technology/sram_1rw.v}
# 如果已有硬 IP 需提供外部模型，可按项目域补充列表。
set TVAR(mbist,scan_ip_v) {}
# 图形仿真使用标准单元、IO 和宏的 Verilog 模型。只读取接口的文件不足以完整仿真。
set TVAR(sim,verilog_models) {technology/standard.v technology/sram_1rw.v}
