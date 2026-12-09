#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
stage=${1:-}
case "$stage" in
    mbist_plan|mbist_pattern_plan|mbist|dc_mbist|accept_dc_mbist|edt_plan|edt|dc_edt|accept_dc_edt|scan_plan|scan|atpg_dc|atpg_ac|reta|post_import|atpg_post_dc|atpg_post_ac) ;;
    *) printf '%s\n' 'Usage: ./run.sh {mbist_plan|mbist_pattern_plan|mbist|dc_mbist|accept_dc_mbist|edt_plan|edt|dc_edt|accept_dc_edt|scan_plan|scan|atpg_dc|atpg_ac|reta|post_import|atpg_post_dc|atpg_post_ac}' >&2; exit 2 ;;
esac
if [[ -n ${TVAR_SETUP:-} ]]; then
    export TVAR_SETUP="$(realpath -- "$TVAR_SETUP")"
fi
if [[ -n ${TVAR_OVERLAY:-} ]]; then
    export TVAR_OVERLAY="$(realpath -- "$TVAR_OVERLAY")"
fi
export DFT_STAGE=$stage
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
