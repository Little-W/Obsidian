# 四位平坦扫描实验的项目设置。复制后修改为实际 Tessent 测试库与已映射网表的路径。
# 该文件返回 Tcl 字典，路径按本文件所在目录解析。扫描和 ATPG 应使用同一份配置。
# clock、reset_n、scan_enable 指向真实端口。复位低有效，扫描示例建立两条链。

# 项目配置样例，使用前为映射网表与测试库填写实际路径。
# 相对路径以本文件目录为起点。
return [dict create \
    top dft_demo_top \
    run_root ../runs/flat_demo \
    clock clk \
    reset_n rst_n \
    scan_enable scan_en \
    scan_design_id scan_gate \
    scan_mode flat_scan \
    chains 2 \
    libraries [list ./technology/example.tcelllib] \
    scan_input ./mapped/dft_demo_top.v]
