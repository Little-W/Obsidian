# 芯片层设置覆盖。通过 TVAR_OVERLAY 加载，所有值均应替换为当前芯片的真实接口和交付。

# top 使第一遍使用芯片层级，并启用相应边界扫描和 TAP 控制。
set TVAR(config,design_wrapper) top
set TVAR(config,design_name) dft_demo_chip
set TVAR(config,design_netlist) input/dft_demo_chip.mapped.v
set TVAR(config,func_sdc) input/dft_demo_chip.mapped.sdc
# 芯片使用独立 TSDB、报告、产物和综合目录，不覆盖物理块的交付结果。
set TVAR(config,tsdb_dir) chip_run/tsdb_outdir
set TVAR(config,output_dir) chip_run/output
set TVAR(config,report_dir) chip_run/Must_check
set TVAR(config,synthesis_outdir) chip_run/synthesis_outdir
# 这个核以 interface 视图在父层读取，保持分层测试职责。换核时同时更新模块、数据库和 design ID。
set TVAR(config,subblock_list) {{dft_demo_core tsdb_outdir rtl_mbist interface}}
# 将 TAP 角色与物理端口对应，方括号和层次路径需遵守 Tcl 引用规则。
set TVAR(mbist,tap_ports) {{tck TCK} {tms TMS} {tdi TDI} {tdo TDO} {trst TRST_N}}
# 确认 TAP 本身以及工程指定的其他引脚不重复插入边界扫描单元。
set TVAR(mbist,unbsdl_port) {TCK TMS TDI TDO TRST_N}
set TVAR(mbist,expected_instances) {u_top_sram}
# 打开功能引脚复用。第一遍创建相应辅助节点，第二遍查询并连接 EDT。
set TVAR(edt,shared_pad_channels) yes
# 为芯片独立登记两遍合并输出，不能把物理块的完整网表当成芯片输入。
set TVAR(edt,input_netlist) results/dft_demo_chip.rtl_mbist.mapped.v
set TVAR(edt,mapped_netlist) results/dft_demo_chip.rtl_edt.mapped.v
