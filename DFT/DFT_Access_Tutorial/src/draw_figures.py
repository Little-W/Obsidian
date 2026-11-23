"""Generate editable SVG illustrations and matching PNG exports."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import shutil
import subprocess
from figure_support import ROOT
import draw_jtag_figures
import draw_tap_fsm
import draw_wrapper_figures
import draw_ijtag_figures
import draw_system_figures


def render_png(path):
    target = ROOT / "assets" / "png" / (path.stem + ".png")
    subprocess.run(["inkscape", str(path), "--export-type=png", "--export-width=1800",
                    "--export-filename=" + str(target)], check=True, capture_output=True)
    return {"svg": path.name, "png": target.name, "bytes": target.stat().st_size}


def main():
    records = []
    for module in (draw_jtag_figures, draw_tap_fsm, draw_wrapper_figures,
                   draw_ijtag_figures, draw_system_figures):
        records.extend(module.main())
    records.sort(key=lambda item:item["file"])
    assert len(records) == 21
    (ROOT / "assets" / "png").mkdir(exist_ok=True)
    if shutil.which("inkscape") is None:
        raise RuntimeError("Inkscape is required for PNG exports")
    with ThreadPoolExecutor(max_workers=4) as pool:
        rendered = list(pool.map(render_png, sorted((ROOT / "assets" / "svg").glob("*.svg"))))
    (ROOT / "checks" / "figure_checks.json").write_text(json.dumps(
        {"figure_count": len(records), "figures": records, "png_exports": rendered},
        ensure_ascii=False, indent=2) + "\n")
    print(f"Illustrations: {len(records)} SVG and {len(rendered)} PNG files generated")


if __name__ == "__main__":
    main()
