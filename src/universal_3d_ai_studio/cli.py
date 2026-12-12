"""Command-line interface used by humans and Remote Desktop Commander."""
from __future__ import annotations
import argparse, json, os, platform, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from universal_3d_ai_studio import __version__
from universal_3d_ai_studio.blender.detection import detect_blender
from universal_3d_ai_studio.blender.process_runner import generate_industrial_crate
from universal_3d_ai_studio.core.job_manager import create_job, get_job, update_job
from universal_3d_ai_studio.core.project_manager import create_project, read_project

def runtime_dir():
    return Path(os.environ.get("U3D_RUNTIME_DIR","./runtime")).expanduser().resolve()

def parser():
    p=argparse.ArgumentParser(prog="u3d",description="Universal 3D AI Studio local CLI")
    p.add_argument("--json",action="store_true",help="Print machine-readable JSON output")
    commands=p.add_subparsers(dest="command",required=True)
    commands.add_parser("status",help="Inspect Python and Blender availability")
    project=commands.add_parser("project",help="Manage projects")
    pc=project.add_subparsers(dest="project_command",required=True)
    create=pc.add_parser("create",help="Create a project workspace")
    create.add_argument("--name",required=True); create.add_argument("--output-directory",default="./projects")
    asset=commands.add_parser("asset",help="Generate and inspect assets")
    ac=asset.add_subparsers(dest="asset_command",required=True)
    gen=ac.add_parser("create",help="Generate a procedural industrial crate")
    gen.add_argument("--project-path",required=True); gen.add_argument("--name",default="industrial_crate")
    gen.add_argument("--type",choices=["procedural_crate"],default="procedural_crate")
    gen.add_argument("--width",type=float,default=2.0); gen.add_argument("--height",type=float,default=1.5)
    gen.add_argument("--depth",type=float,default=1.5); gen.add_argument("--bevel",type=float,default=.035)
    gen.add_argument("--resolution",type=int,default=768)
    job=commands.add_parser("job",help="Inspect background jobs")
    jc=job.add_subparsers(dest="job_command",required=True)
    status=jc.add_parser("status",help="Get a job status"); status.add_argument("--id",required=True)
    return p

def create_asset(args):
    project_path=Path(args.project_path).expanduser().resolve()
    manifest=read_project(project_path)
    asset_id=f"asset_{uuid.uuid4().hex[:12]}"
    payload={"asset_id":asset_id,"project_id":manifest["project_id"],"name":args.name,
      "asset_type":args.type,"parameters":{"width":args.width,"height":args.height,
      "depth":args.depth,"bevel":args.bevel,"resolution":args.resolution}}
    job=create_job(runtime_dir(), "asset_generation", payload)
    update_job(runtime_dir(),job["job_id"],"running")
    try:
        result=generate_industrial_crate(project_path/"assets"/args.name,name=args.name,
          width=args.width,height=args.height,depth=args.depth,bevel=args.bevel,resolution=args.resolution)
        asset={"asset_id":asset_id,**payload,"status":"generated","created_at":datetime.now(timezone.utc).isoformat(),
          "files":result}
        manifest["assets"].append(asset)
        manifest["updated_at"]=datetime.now(timezone.utc).isoformat()
        (project_path/"project.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
        update_job(runtime_dir(),job["job_id"],"completed",result={"asset_id":asset_id,**result})
        return {"success":True,"job_id":job["job_id"],**asset}
    except Exception as exc:
        update_job(runtime_dir(),job["job_id"],"failed",error=str(exc))
        raise

def main():
    args=parser().parse_args()
    try:
        if args.command=="status":
            info=detect_blender()
            data={"success":True,"application":"Universal 3D AI Studio","version":__version__,
              "platform":platform.platform(),"host_python":sys.version.split()[0],
              "blender":info.to_dict(),"runtime_directory":str(runtime_dir())}
        elif args.command=="project" and args.project_command=="create":
            data=create_project(args.name,args.output_directory)
        elif args.command=="asset" and args.asset_command=="create":
            data=create_asset(args)
        elif args.command=="job" and args.job_command=="status":
            data={"success":True,**get_job(runtime_dir(),args.id)}
        else: raise ValueError("Unsupported command.")
        print(json.dumps(data,indent=2,ensure_ascii=False))
        if not data.get("success",False): raise SystemExit(1)
    except (OSError,ValueError,RuntimeError,TimeoutError) as exc:
        print(json.dumps({"success":False,"error":str(exc)},indent=2),file=sys.stderr)
        raise SystemExit(2) from exc

if __name__=="__main__": main()
