"""Run bundled Blender scripts in an isolated background process."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from typing import Any
from universal_3d_ai_studio.blender.detection import detect_blender

SCRIPTS_DIR=Path(__file__).with_name("scripts")

def generate_industrial_crate(output_directory: str|Path, *, name="industrial_crate",
    width=2.0,height=1.5,depth=1.5,bevel=.035,resolution=768,timeout=600)->dict[str,Any]:
    for key,value in (("width",width),("height",height),("depth",depth),("bevel",bevel)):
        if value<=0: raise ValueError(f"{key} must be positive.")
    if not 128<=resolution<=4096: raise ValueError("resolution must be between 128 and 4096.")
    if not name.replace("_","").replace("-","").isalnum():
        raise ValueError("Asset name may contain only letters, numbers, '_' and '-'.")
    info=detect_blender()
    if not info.available or not info.executable: raise RuntimeError(info.error or "Blender unavailable.")
    output=Path(output_directory).expanduser().resolve(); output.mkdir(parents=True,exist_ok=True)
    script=SCRIPTS_DIR/"create_industrial_crate.py"
    cmd=[info.executable,"-b","--factory-startup","--python",str(script),"--",
      "--output-dir",str(output),"--name",name,"--width",str(width),"--height",str(height),
      "--depth",str(depth),"--bevel",str(bevel),"--resolution",str(resolution)]
    try: done=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as exc: raise TimeoutError(f"Blender generation exceeded {timeout}s.") from exc
    output_text=done.stdout+"\n"+done.stderr
    if done.returncode: raise RuntimeError(f"Blender failed ({done.returncode}):\n{output_text[-6000:]}")
    line=next((x for x in output_text.splitlines() if x.startswith("U3D_RESULT=")),None)
    if not line: raise RuntimeError(f"Blender returned no report:\n{output_text[-4000:]}")
    report=json.loads(line.split("=",1)[1])
    for key in ("blend_file","preview_file","glb_file"):
        if not Path(report[key]).is_file(): raise RuntimeError(f"Missing Blender output: {report[key]}")
    if report.get("quality_control", {}).get("status") != "passed":
        raise RuntimeError(f"Asset quality checks failed: {report.get('quality_control', {}).get('issues', [])}")
    return report
