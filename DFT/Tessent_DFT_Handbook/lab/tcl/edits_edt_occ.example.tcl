# 独立 RTL 路径的第二遍规格片段。用于已建立 EDT/OCC 访问分段且已生成 spec 的会话。

# 指定为 edits2，使用第二遍范围内已生成的 SIB 对象。
# 按照实际测试机通道顺序绑定端口，并核查 OCC 时钟来源。
# 大括号内是 Tessent 规格文本。两个仪器分别通过自己的 SIB 接入，链数与通道数按项目设定。
read_config_data -in $spec -from_string {
    OCC {
        ijtag_host_interface : Sib(occ);
    }
    EDT {
        ijtag_host_interface : Sib(edt);
        Controller(c0) {
            longest_chain_range : 350, 450;
            scan_chain_count : 24;
            input_channel_count : 4;
            output_channel_count : 4;
        }
    }
}
# 为当前时钟域创建控制器并取得配置句柄，随后设置真实时钟截取节点。
set occ [add_config_element OCC/Controller(core0) -in $spec]
set_config_value clock_intercept_node -in $occ $core_clock_node
# 目标通道 wrapper 存在时，可按下列方式写入实际端口名。
# set_config_value port_pin_name \
#     -in ${spec}/EDT/Controller(c0)/Connections/EdtChannelsIn(1) $channel_input
