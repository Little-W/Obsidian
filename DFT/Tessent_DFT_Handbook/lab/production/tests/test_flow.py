#!/usr/bin/env python3
"""Exercise the Tcl and shell control flow with a simulated Tessent interface."""
from base64 import b64decode
import json
import os
from pathlib import Path
from shutil import copytree
import subprocess
import tempfile

R = Path(__file__).resolve().parents[1]
cases = []
with tempfile.TemporaryDirectory(prefix="industrial_dft_") as tmp:
    p = Path(tmp) / "flow"
    copytree(R, p, ignore=lambda _, files: {n for n in files if n in {"__pycache__", "output", "Must_check", "tsdb_outdir"}})
    work = p / "block_script"
    for rel in (
        "input/dft_demo_core.mapped.v", "input/dft_demo_chip.mapped.v",
        "technology/standard.tcelllib", "technology/standard.v",
        "technology/sram_1rw.v", "technology/sram_1rw.tcd_memory",
        "config/dc_setup.tcl", "input/post.v", "input/scan.sdc", "input/func.sdc",
        "input/sample.pdl", "input/pre_compile.tcl", "input/sample.proc"
    ):
        f = p/rel
        f.parent.mkdir(exist_ok=True)
        f.write_text("# fixture input\n")
    overlay = p / "test_args.tcl"
    basename = "set TVAR(scan,commands_before_drc) {hooks/reset_inactive.example.tcl}\n"
    path1 = p/"results/dft_demo_core.rtl_mbist.mapped.v"
    path2 = p/"results/dft_demo_core.rtl_edt.mapped.v"
    f = p/"tests"/"mock_tessent.tcl"

    def run(stage, name=None, *, more="", error=None, plain=False, use_cli=False, entry="run_stage.tcl", **variables):
        overlay.write_text(basename + more + "\n")
        env = dict(os.environ, DFT_STAGE=stage, TVAR_SETUP=str(p/"top_setup.tcl"),
                   TVAR_OVERLAY=str(overlay), **variables)
        args = ["tclsh", str(work/entry)] if plain else ["tclsh", str(f), str(work/entry)]
        if use_cli:
            args = ["bash", str(p/"run.sh"), stage]
        result = subprocess.run(args, cwd=work, env=env, timeout=15, capture_output=True, text=True)
        if error is None:
            assert result.returncode == 0, (name, stage, result.stdout, result.stderr)
        else:
            assert result.returncode != 0 and error in result.stderr, (name, stage, result.stdout, result.stderr)
        calls = []
        for line in result.stdout.splitlines():
            if line.startswith("CALL|"):
                _, cmd, *encoded = line.split("|")
                values = [b64decode(x).decode("utf-8") for x in encoded]
                calls.append((cmd, *values))
        cases.append(dict(case=name or stage, calls=len(calls)))
        return calls

    def order(calls, *steps):
        names = [a[0] for a in calls]
        positions = [names.index(s) for s in steps]
        assert positions == sorted(positions), (steps,names)

    def absent(calls, cmd):
        assert not any(t[0]==cmd for t in calls), (cmd,calls)

    c=run("scan","mismatched_entry",entry="2_edt_occ_insert.tcl",error="Invalid DFT_STAGE")
    assert not c
    run("dc_mbist","reject_missing_mbist_receipt",plain=True,error=".mbist.receipt")
    c=run("scan","no_second_pass",error="Missing or unreadable input")
    absent(c,"insert_test_logic")
    c=run("mbist_plan","bad_memory_inventory",more="set TVAR(config,output_dir) fail_plan_out\nset TVAR(config,report_dir) fail_plan_reports",MOCK_MEMORIES="unexpected",error="Memory inventory differs")
    absent(c,"create_dft_specification")
    c=run("mbist_plan",entry="1_bsd_mbist_insert.tcl")
    order(c,"read_cell_library","read_core_descriptions","read_verilog","set_current_design","add_clocks",
          "check_design_rules","report_memory_instances","create_dft_specification","process_dft_specification")
    assert ("set_context","dft","-no_rtl","-design_id","rtl_mbist") in c
    assert ("set_config_value","/DefaultsSpecification(user)/DftSpecification/MemoryBist/max_power_per_step","500") in c
    assert [x for x in c if x[0]=="process_dft_specification"] == [("process_dft_specification","-validate_only")]
    absent(c,"run_synthesis")
    c=run("mbist_pattern_plan")
    order(c,"process_dft_specification","extract_icl","create_patterns_specification")
    absent(c,"process_patterns_specification")
    assert not (p/"output/.mbist.receipt").exists()
    c=run("mbist","unknown_wrapper",more="set TVAR(config,output_dir) fail_pat_out\nset TVAR(config,report_dir) fail_pat_reports\nset TVAR(mbist,pattern_targets) missing",error="found 0")
    absent(c,"process_patterns_specification")
    absent(c,"run_synthesis")
    c=run("mbist","simulation_failure",more="set TVAR(config,output_dir) fail_sim_out\nset TVAR(config,report_dir) fail_sim_reports\nset TVAR(mbist,run_simulation) yes",MOCK_FAIL="run_testbench_simulations",error="Requested tool failure")
    absent(c,"run_synthesis")
    c=run("mbist",more="""
set TVAR(config,dc_before_compile) {input/pre_compile.tcl}
set TVAR(mbist,commands_after_patspec) {hooks/mbist_patterns.example.tcl}
set TVAR(mbist,profile_assignments) {{Patterns(MemoryBist_P1)/AdvancedOptions input/sample.proc}}
set TVAR(mbist,time_multipliers) {{Patterns(MemoryBist_P1)/AdvancedOptions 1.1}}
set TVAR(mbist,run_simulation) yes
""")
    order(c,"create_dft_specification","process_dft_specification","extract_icl","create_patterns_specification","process_patterns_specification",
          "run_testbench_simulations","check_testbench_simulations","run_synthesis")
    assert any(t[0]=="set_config_value" and t[1]=="reduced_address_count" and t[-1]=="off" for t in c)
    assert any(t[:2]==("set_config_value","procfile_name") and t[-1].endswith("sample.proc") for t in c)
    assert any(t[:2]==("set_config_value","test_time_multiplier") and t[-1]=="1.1" for t in c)
    syn = next(t for t in c if t[0]=="run_synthesis")
    assert syn[syn.index("-synthesis_tool")+1]=="dc_shell"
    assert syn[syn.index("-compilation_options")+1]=="-scan"
    assert "pre_compile.tcl" in syn[syn.index("-pre_compilation_commands")+1]
    old = p/"results"/"unverified.v"
    old.parent.mkdir(exist_ok=True)
    old.write_text("module dft_demo_core(); endmodule\n")
    os.utime(old, (1, 1))
    run("accept_dc_mbist","reject_stale_generated_netlist", plain=True,
        more="set TVAR(config,dc_merged_mbist) results/unverified.v",error="older than the associated DFT run")
    old.write_text("/* Commented-out declaration:\nmodule dft_demo_core(); endmodule\n*/\nmodule wrong_top(); endmodule\n")
    run("accept_dc_mbist","reject_wrong_top_and_comment", plain=True,
        more="set TVAR(config,dc_merged_mbist) results/unverified.v",error="has no module dft_demo_core")
    run("dc_mbist","reject_existing_source_netlist", plain=True,
        more="set TVAR(config,dc_merged_mbist) results/unverified.v",error="existing mapped netlist")
    (p/"input/failed_synthesis.sh").write_text("exit 7\n")
    run("dc_mbist","reject_failed_dc_launcher", plain=True,
        more="set TVAR(config,dc_launcher_mbist) input/failed_synthesis.sh",error="DC launcher failed")
    assert not (p/"output/.dc_mbist.receipt").exists()
    run("4", "dc_mbist", use_cli=True, MOCK_DC_RESULT=str(path1))
    manifest=p/"Must_check/dc_mbist/handoff.tcldict"
    assert "method generated_launcher" in manifest.read_text()
    assert "design_id rtl_mbist" in manifest.read_text()
    assert list((p/"logfiles").glob("dc_mbist.*.log"))
    path1.write_text("/* external synthesis output */\nmodule\n\\dft_demo_core (); endmodule\n")
    run("accept_dc_mbist","register_external_merged_netlist", use_cli=True,
        more="set TVAR(config,dc_launcher_mbist) input/failed_synthesis.sh")
    assert "method external" in manifest.read_text()
    path1.write_text(path1.read_text()+"\n// changed\n")
    c=run("edt_plan","changed_dc1_file",error="input has changed")
    absent(c,"create_dft_specification")
    path1.write_text(path1.read_text().replace("\n// changed\n",""))
    c=run("edt_plan","bad_edt_channel_count",more="set TVAR(edt,input_channel_count) 3",error="channel count")
    absent(c,"create_dft_specification")
    c=run("edt_plan",entry="2_edt_occ_insert.tcl")
    assert ("read_design","dft_demo_core","-design_id","rtl_mbist","-no_hdl","-verbose") in c
    assert ("add_dft_signals","scan_en","test_clock","edt_update","-source_nodes","scan_en scan_clk edt_update") in c
    assert any(t[0]=="set_config_value" and t[1]=="clock_intercept_node" and t[-1]=="clk_mem" for t in c)
    ports=[t[-1] for t in c if t[:2]==("set_config_value","port_pin_name")]
    assert ports==[f"{direction}{i}" for direction in ("edt_in", "edt_out") for i in range(4)]
    absent(c,"run_synthesis")
    c=run("edt")
    order(c,"check_design_rules","create_dft_specification","process_dft_specification","extract_icl","run_synthesis")
    synth_dir = work/"synthesis_outdir/dft_demo_core_rtl_edt.synthesis_dc_shell"
    (synth_dir/"file_copy.script").write_text('echo synced > "$MOCK_COPY_FLAG"\n')
    coming = p/"results/complete_pass2.v"
    flag = p/"results/copied_models"
    run("8", "dc_edt", use_cli=True, more="set TVAR(config,dc_merged_edt) results/complete_pass2.v",
        MOCK_DC_RESULT=str(coming), MOCK_COPY_FLAG=str(flag))
    assert flag.read_text().strip()=="synced" and path2.read_bytes()==coming.read_bytes()
    report=(p/"Must_check/dc_edt/handoff.tcldict").read_text()
    assert "design_id rtl_edt" in report and "file_copy.script" in report
    assert coming.as_posix() in report and path2.as_posix() in report

    c=run("scan_plan","wrong_results_root",more="set TVAR(config,report_dir) ambiguous_rep\nset TVAR(config,output_dir) alternate\n",error=".dc_edt.receipt")
    absent(c,"insert_test_logic")
    c=run("scan_plan","multiple_edt_instances",error="Select one exact EDT instance",MOCK_EDT="u_e0 u_e1")
    absent(c,"insert_test_logic")
    (p/"output/scan_plan").rmdir()
    for report in (p/"Must_check/scan_plan").iterdir():
        report.unlink()
    (p/"Must_check/scan_plan").rmdir()
    c=run("scan_plan",more="set TVAR(scan,test_point_num) 0")
    absent(c,"analyze_test_points")
    absent(c,"insert_test_logic")
    c=run("scan")
    assert ("add_scan_mode","edt_mode","-edt_instance","u_edt") in c
    order(c,"add_input_constraints","check_design_rules","analyze_test_points","analyze_scan_chains","insert_test_logic","write_design")
    c=run("atpg_dc",entry="4_scan_atpg.tcl")
    assert ("import_scan_mode","edt_mode") in c and ("set_fault_type","stuck") in c
    order(c,"import_scan_mode","set_system_mode","create_patterns","write_tsdb_data","write_patterns")
    assert len([t for t in c if t[0]=="write_patterns"]) == 4
    c=run("atpg_ac","unreviewed_occ",error="Review OCC")
    absent(c,"create_patterns")
    c=run("atpg_ac",more="set TVAR(atpg,fast_capture_reviewed) yes")
    assert ("import_scan_mode","edt_mode","-fast_capture_mode","on","-verbose") in c
    assert ("set_fault_type","transition") in c
    run("post_import","unreviewed_post_layout",error="Confirm final chain order")
    post = """
set TVAR(layout,design_netlist) input/post.v
set TVAR(atpg_post,scan_sdc) input/scan.sdc
set TVAR(atpg_post,func_sdc) input/func.sdc
set TVAR(atpg_post,scan_modes_reviewed) yes
"""
    c=run("post_import",more=post)
    assert ("write_design","-tsdb","-softlink_netlist","-verbose") in c
    c=run("atpg_post_dc",more=post)
    assert ("read_design","dft_demo_core","-design_id","gate_post","-verbose") in c
    c=run("atpg_post_ac",more=post+"set TVAR(atpg,fast_capture_reviewed) yes")
    assert ("set_fault_type","transition") in c
    c=run("reta","retarget_block_rejected",error="chip project")
    absent(c,"read_patterns")
    c=run("reta",more="""
set TVAR(config,design_wrapper) top
set TVAR(reta,core_instance) u_core
set TVAR(reta,core_module) core
set TVAR(reta,core_mode) atpg_dc
set TVAR(reta,subblock_list) {{core tsdb_outdir gate_scan}}
set TVAR(reta,commands_before_drc) {hooks/reset_inactive.example.tcl}
""")
    order(c,"add_input_constraints","add_core_instances","set_system_mode","read_patterns","write_patterns")
    assert ("read_patterns","-instances","u_core","-fault_type","stuck","-mode","atpg_dc") in c
    chip = """
source [project_path config/chip_overlay.example.tcl]
set TVAR(config,design_mbist) no
"""
    c=run("mbist_plan","chip_boundary_scan",more=chip)
    assert ("set_design_level","chip") in c
    assert ("read_design","dft_demo_core","-design_id","rtl_mbist","-view","interface","-verbose") in c
    assert any(t[:2]==("set_config_value","auxiliary_input_ports") and "scan_en scan_clk edt_update edt_in0 edt_in1 edt_in2 edt_in3" in t for t in c)
    subprocess.run(["bash","-n",str(p/"run.sh")], check=True)
    menu = subprocess.run(["bash",str(p/"run.sh"),"list"], capture_output=True, text=True, check=True).stdout
    assert "mbist_plan" in menu and "atpg_post_ac" in menu
    bad_num = subprocess.run(["bash",str(p/"run.sh"),"99"], capture_output=True, text=True)
    assert bad_num.returncode == 2
    for path in p.rglob("*.tcl"):
        if path.name=="test_args.tcl":
            continue
        syntax = 'set f [open $::env(TCL_FILE)]; set b [read $f]; close $f; if {![info complete $b]} {exit 1}\n'
        subprocess.run(["tclsh"], input=syntax,text=True,env=dict(os.environ,TCL_FILE=str(path)),check=True)
print(json.dumps({"status":"PASS","cases":cases,"case_count":len(cases),
                  "real_tessent_executed":False,"real_dc_executed":False},indent=2))
