# Use as edits2 after the SIBs are created. This is a sizing and OCC example.
# Complete channel connections and verify clocks for the current design.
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
set occ [add_config_element OCC/Controller(core0) -in $spec]
set_config_value clock_intercept_node -in $occ $core_clock_node
# In a design with the corresponding channel wrapper already present:
# set_config_value port_pin_name \
#     -in ${spec}/EDT/Controller(c0)/Connections/EdtChannelsIn(1) $channel_input
