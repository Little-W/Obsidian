"""Run the handbook Tcl driver against a strict command double.

Checks Tcl execution, file handling, object cardinality, context changes, and call
ordering. No commercial-tool syntax or design correctness is evaluated here.
"""
from __future__ import annotations
import json, os, pathlib, subprocess, tempfile, shutil
from catalog_generated import inspect as inspect_generated

ROOT = pathlib.Path(__file__).resolve().parents[1]
TCL = shutil.which("tclsh")
if TCL is None:
    raise SystemExit("tclsh is required")

def quote(value: object) -> str:
    # Generated test paths contain no unmatched braces; Tcl braces retain spaces.
    text = str(value)
    if "{" in text or "}" in text:
        raise ValueError("unsupported brace in generated test path")
    return "{" + text + "}"

def execute(stage: str, site: pathlib.Path, extra: dict[str,str] | None = None, mock: bool = True):
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("MOCK_") or key.startswith("BIST_"):
            del env[key]
    env.update(BIST_STAGE=stage, BIST_SITE=str(site), MOCK_DRIVER=str(ROOT/"scripts/run_lbist.tcl"))
    env.update(extra or {})
    entry=ROOT/("tools/mock_tessent.tcl" if mock else "scripts/run_lbist.tcl")
    return subprocess.run([TCL,str(entry)],env=env,text=True,capture_output=True,timeout=15)

def make_site(directory: pathlib.Path, overrides: dict[str,object] | None = None) -> pathlib.Path:
    directory.mkdir(parents=True,exist_ok=True)
    for name in ("cells.tcelllib","mapped.v","functional.sdc","cells.v","updated.tcd","ncp.testproc"):
        (directory/name).write_text("# temporary input for driver file-access tests\n")
    (directory/"ncp.dofile").write_text("# temporary generated-dofile placeholder\n")
    (directory/"tsdb").mkdir(exist_ok=True)
    values={
        "top":"soc", "tsdb":directory/"tsdb", "output":directory/"output",
        "libraries":quote(directory/"cells.tcelllib"),
        "gate_files":quote(directory/"mapped.v"),
        "functional_sdc":directory/"functional.sdc",
        "ip_config":ROOT/"config/hybrid_single_clock.dftspec",
        "patterns_config":ROOT/"config/lbist_256.patterns_fragment",
        "ncp_weights":"core_pair 100",
        "ncp_setup_dofile":directory/"ncp.dofile",
        "ncp_testproc":directory/"ncp.testproc",
        "additional_tcd_files":quote(directory/"updated.tcd"),
        "required_ports":"core_clk lbist_shift_clk test_clock scan_en edt_update",
        "simulation_verilog":quote(directory/"cells.v"),
        "run_simulation":"1", "inspected_release":"test-double-only",
    }
    for key in ("ip","scan","fault","patterns"):
        values[key+"_setup_hook"]=ROOT/f"examples/{key}_setup.tcl"
    values.update(overrides or {})
    body="source "+quote(ROOT/"scripts/site_setup.tcl")+"\n"
    for key,value in values.items():
        # List-valued settings above use nested braces as deliberate Tcl list data.
        text=str(value)
        body+=f"set ::lbist_lab::cfg({key}) {{{text}}}\n"
    site=directory/"site.tcl";site.write_text(body)
    return site

def main():
    checks=[]
    with tempfile.TemporaryDirectory(prefix="lbist driver ") as temp:
        path=pathlib.Path(temp)
        site=make_site(path/"normal")
        stages=("environment","ip_inspect","ip","scan_inspect","scan","fault_inspect","fault","patterns_inspect","patterns")
        outputs={}
        for stage in stages:
            result=execute(stage,site)
            assert result.returncode==0,(stage,result.stderr,result.stdout)
            assert f"DRIVER_STAGE_COMPLETED {stage}" in result.stdout
            outputs[stage]=result.stdout
            checks.append({"name":f"stage_{stage}","passed":True})
        for stage,forbidden in (("ip_inspect","process_dft_specification"),("scan_inspect","insert_test_logic"),("fault_inspect","simulate_patterns"),("patterns_inspect","process_patterns_specification")):
            assert "MOCK_CALL "+forbidden not in outputs[stage]
            checks.append({"name":f"{stage}_does_not_execute_generation","passed":True})
        fault=outputs["fault"]
        assert fault.index("MOCK_CALL read_core_descriptions") < fault.index("MOCK_CALL import_scan_mode")
        assert fault.index("MOCK_CALL simulate_patterns") < fault.index("MOCK_CALL write_tsdb_data")
        assert "MOCK_CALL create_patterns " not in fault
        checks.append({"name":"lbist_fault_data_order_and_source","passed":True})
        negative=[
            ("bad_stage","unsupported",{},{} ,"Unknown BIST_STAGE"),
            ("missing_top","ip",{"top":""},{},"Project setting is required: top"),
            ("missing_library","ip",{"libraries":str(path/"absent.lib")},{},"Unreadable libraries"),
            ("missing_hook","ip",{"ip_setup_hook":""},{},"Project hook is required"),
            ("bad_weights","fault",{"ncp_weights":"core_pair 90"},{},"sum to 100"),
            ("duplicate_ncp","fault",{"ncp_weights":"core_pair 50 core_pair 50"},{},"unique"),
            ("missing_object","scan",{}, {"MOCK_MISSING_OBJECT":"1"},"expected 1, found 0"),
            ("missing_command","fault",{}, {"MOCK_OMIT_COMMAND":"simulate_patterns"},"Required Tessent command is unavailable"),
            ("bad_pattern_count","fault",{"pattern_count":"0"},{},"positive integer"),
        ]
        for name,stage,overrides,extra,message in negative:
            other=make_site(path/name,overrides)
            result=execute(stage,other,extra)
            assert result.returncode!=0,(name,result.stdout)
            assert message in result.stderr,(name,result.stderr)
            checks.append({"name":name,"passed":True})
        result=execute("environment",site,mock=False)
        assert result.returncode==0 and "TESSENT_COMMAND_AVAILABLE 0" in result.stdout
        checks.append({"name":"real_tclsh_environment_without_tessent","passed":True})
        # Exercise the OST branch separately from normal observation scan settings.
        ost=make_site(path/"ost",{"enable_ost":"1"})
        result=execute("scan",ost)
        assert result.returncode==0 and "-capture_per_cycle_observe_points on" in result.stdout
        checks.append({"name":"ost_stage_branch","passed":True})
        positional=make_site(path/"positional export",{"test_point_dofile_form":"positional"})
        result=execute("scan",positional)
        assert result.returncode==0,(result.stderr,result.stdout)
        export_call=[line for line in result.stdout.splitlines() if line.startswith("MOCK_CALL write_test_point_dofile ")]
        assert len(export_call)==1 and "-output_file" not in export_call[0]
        assert "test_points.dofile" in export_call[0] and export_call[0].endswith(" -replace")
        checks.append({"name":"positional_test_point_export_form","passed":True})
        # All library sources belong to one complete tool configuration call.
        libs=path/"simulation source settings"
        model_dir_a=libs/"model directory A"
        model_dir_b=libs/"model directory B"
        model_dir_a.mkdir(parents=True);model_dir_b.mkdir(parents=True)
        other_model=libs/"memory_models.v";other_model.write_text("module memory_model; endmodule\n")
        sim_site=make_site(libs,{
            "simulation_verilog":quote(libs/"cells.v")+" "+quote(other_model),
            "simulation_library_dirs":quote(model_dir_a)+" "+quote(model_dir_b),
        })
        result=execute("patterns",sim_site)
        assert result.returncode==0,(result.stderr,result.stdout)
        source_calls=[line for line in result.stdout.splitlines() if line.startswith("MOCK_CALL set_simulation_library_sources ")]
        assert len(source_calls)==1,source_calls
        source_call=source_calls[0]
        assert source_call.count(" -v ")==2 and source_call.count(" -y ")==2
        assert "cells.v" in source_call and "memory_models.v" in source_call
        assert "model directory A" in source_call and "model directory B" in source_call
        assert source_call.count(" -extensions v")==1
        checks.append({"name":"simulation_library_sources_submitted_together","passed":True})
        # Declaration locations are useful when a generated file starts with blank lines.
        generated=path/"generated files";generated.mkdir()
        (generated/"modes.sdc").write_text("\n\nproc mode_shift {} {\n}\n")
        (generated/"operations.pdl").write_text("\n  iProc run_lbist {} {\n}\n")
        (generated/"notes.txt").write_text("proc ignored {} {}\n")
        inventory=inspect_generated(generated)
        assert inventory["file_count"]==2
        by_name={item["path"]:item for item in inventory["files"]}
        assert by_name["modes.sdc"]["declarations"]==[{"kind":"proc","name":"mode_shift","line":3}]
        assert by_name["operations.pdl"]["declarations"]==[{"kind":"iProc","name":"run_lbist","line":2}]
        assert all(len(item["sha256"])==64 for item in inventory["files"])
        catalog_output=path/"catalog.json"
        catalog=subprocess.run([shutil.which("python") or "python",str(ROOT/"tools/catalog_generated.py"),str(generated),"--output",str(catalog_output)],text=True,capture_output=True,timeout=15)
        assert catalog.returncode==0,catalog.stderr
        assert json.loads(catalog_output.read_text())==inventory
        checks.append({"name":"generated_declarations_lines_and_catalog_cli","passed":True})
    report={"scope":"Tcl driver and command-double execution only","commercial_tessent_executed":False,
            "hdl_simulation_executed":False,"test_count":len(checks),"passed":all(c["passed"] for c in checks),"checks":checks}
    dest=ROOT/"results/driver_selftest.json";dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":main()
