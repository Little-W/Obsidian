#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd -P)

STAGES=(
    "mbist_plan|第一遍预览：检查 MBIST / 边界扫描规格（不写正式输出）"
    "mbist_pattern_plan|第一遍预览：生成 MBIST 初始向量规格以获取真实路径"
    "mbist|第一遍正式插入：MBIST、边界扫描、ICL、向量与第一遍 DC 脚本"
    "dc_mbist|第一次 DC 综合：运行第一遍综合脚本并交接完整网表"
    "accept_dc_mbist|第一次综合登记：登记外部构建系统生成的第一遍合并网表"
    "edt_plan|第二遍预览：检查 EDT 通道与 OCC 时钟截取点规格"
    "edt|第二遍正式插入：EDT 与 OCC 硬件、ICL 与第二遍 DC 脚本"
    "dc_edt|第二次 DC 综合：运行第二遍综合脚本并交接完整网表"
    "accept_dc_edt|第二次综合登记：登记外部构建系统生成的第二遍合并网表"
    "scan_plan|扫描预览：计算规划扫描链并输出 DRC 报告"
    "scan|扫描正式插入：替换并连接扫描链，保存 gate_scan"
    "atpg_dc|固定型故障 ATPG：生成 Stuck-at 向量与覆盖率报告"
    "atpg_ac|转换故障 ATPG：生成 Transition 向量（需先评审 OCC）"
    "reta|芯片级重定向：将子核测试向量映射到芯片顶层引脚"
    "post_import|布线后导入：关联布线后最终网表并建立 gate_post"
    "atpg_post_dc|布线后固定型复验：基于 gate_post 复验 Stuck-at"
    "atpg_post_ac|布线后转换型复验：基于 gate_post 复验 Transition"
)

print_menu() {
    printf '用法: ./run.sh <编号 1-%d | 阶段名 | list>\n' "${#STAGES[@]}"
    printf '示例: ./run.sh 1   （等同于 ./run.sh mbist_plan）\n\n'
    printf '%-4s %-20s %s\n' '编号' '阶段名' '说明'
    printf '%-4s %-20s %s\n' '----' '--------------------' '----------------------------------------'
    local i=1 entry name desc
    for entry in "${STAGES[@]}"; do
        name=${entry%%|*}
        desc=${entry#*|}
        printf '%-4d %-20s %s\n' "$i" "$name" "$desc"
        i=$((i + 1))
    done
}

resolve_stage() {
    local arg=$1
    if [[ "$arg" =~ ^[0-9]+$ ]]; then
        local idx=$((10#$arg))
        if (( idx >= 1 && idx <= ${#STAGES[@]} )); then
            local entry=${STAGES[$((idx - 1))]}
            printf '%s' "${entry%%|*}"
            return 0
        fi
        return 1
    fi
    local entry name
    for entry in "${STAGES[@]}"; do
        name=${entry%%|*}
        if [[ "$arg" == "$name" ]]; then
            printf '%s' "$name"
            return 0
        fi
    done
    return 1
}

arg=${1:-}
if [[ "$arg" == "-h" || "$arg" == "--help" || "$arg" == "list" || "$arg" == "--list" ]]; then
    print_menu
    exit 0
fi

if [[ -z "$arg" ]]; then
    if [[ -t 0 ]]; then
        print_menu
        printf '\n请输入阶段编号 (1-%d) 或阶段名（直接回车退出）: ' "${#STAGES[@]}"
        read -r arg || exit 0
        [[ -z "$arg" ]] && exit 0
    else
        print_menu >&2
        exit 2
    fi
fi

if ! stage=$(resolve_stage "$arg"); then
    printf '错误: 无效的阶段编号或阶段名: %s\n\n' "$arg" >&2
    print_menu >&2
    exit 2
fi

if [[ -n ${TVAR_SETUP:-} ]]; then
    export TVAR_SETUP="$(realpath -- "$TVAR_SETUP")"
fi
if [[ -n ${TVAR_OVERLAY:-} ]]; then
    export TVAR_OVERLAY="$(realpath -- "$TVAR_OVERLAY")"
fi
export DFT_STAGE=$stage
printf '[run.sh] 启动阶段: %s\n' "$stage"
cd -- "$root/block_script"
mkdir -p ../logfiles
log="../logfiles/$stage.$(date -u +%Y%m%dT%H%M%S).$$.log"
case "$stage" in
    dc_mbist|dc_edt|accept_dc_mbist|accept_dc_edt)
        tclsh run_stage.tcl 2>&1 | tee -a "$log"
        ;;
    *)
        exec "${TESSENT_BIN:-tessent}" -shell -log "$log" -replace -dofile run_stage.tcl
        ;;
esac
