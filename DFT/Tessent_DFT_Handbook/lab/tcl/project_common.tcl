# 平坦实验通用函数。读取 Tcl 字典配置、核查输入文件和工具命令，并保存项目运行记录。

# 预检可用普通 Tcl，扫描和 ATPG 应分别在新的 Tessent 会话中运行。
# 将辅助过程组织在 lab 命名空间，避免与 Tessent 的全局命令重名。
namespace eval lab {
    variable root [file dirname [file dirname [file normalize [info script]]]]
}
# 配置文件返回 Tcl 字典。校验必需字段，按配置目录解析路径，并检查链数量。
proc lab::config {} {
    variable root
    if {![info exists ::env(DFT_PROJECT)] || $::env(DFT_PROJECT) eq ""} {
        error "Set DFT_PROJECT to the absolute path of your project Tcl file"
    }
    set path [file normalize $::env(DFT_PROJECT)]
    if {![file isfile $path]} {error "Missing project configuration: $path"}
    set cfg [source $path]
    foreach key {top run_root clock reset_n scan_enable scan_design_id scan_mode chains libraries scan_input} {
        if {![dict exists $cfg $key] || [dict get $cfg $key] eq ""} {error "Missing configuration key: $key"}
    }
    # 相对输入及输出路径均以配置所在目录为起点。
    set dir [file dirname $path]
    foreach key {run_root scan_input} {
        dict set cfg $key [file normalize [file join $dir [dict get $cfg $key]]]
    }
    set libs {}
    foreach item [dict get $cfg libraries] {
        lappend libs [file normalize [file join $dir $item]]
    }
    dict set cfg libraries $libs
    set chains [dict get $cfg chains]
    if {![string is integer -strict $chains] || $chains < 1} {error "chains must be a positive integer"}
    return $cfg
}
# 检查网表、库和上游登记文件存在且可读。
proc lab::require_files {paths} {
    foreach path $paths {
        if {![file isfile $path] || ![file readable $path]} {error "Unreadable input: $path"}
    }
}
# 在改变设计前确认运行在具备相应 Tessent 指令的会话中。
proc lab::require_commands {commands} {
    foreach c $commands {
        if {![llength [info commands ::$c]]} {error "Missing Tessent command '$c'; launch this stage in Tessent Shell"}
    }
}
# 按项目列表读取当前模式所需的测试库。
proc lab::load_libraries {cfg} {
    foreach path [dict get $cfg libraries] {read_cell_library $path}
}
# 写入文本并确保关闭文件，用于登记已完成的扫描阶段。
proc lab::write_text {path data} {
    set fh [open $path w]
    try {puts $fh $data} finally {close $fh}
}
