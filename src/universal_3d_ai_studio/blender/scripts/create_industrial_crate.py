"""Procedural industrial crate generator; executed inside Blender."""
import argparse, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

def arguments():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True); p.add_argument("--name",default="industrial_crate")
    p.add_argument("--width",type=float,default=2.0); p.add_argument("--height",type=float,default=1.5)
    p.add_argument("--depth",type=float,default=1.5); p.add_argument("--bevel",type=float,default=.035)
    p.add_argument("--resolution",type=int,default=768)
    return p.parse_args(argv)

def mat(name,color,metallic=0,roughness=.5,emission=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    n=m.node_tree.nodes.get("Principled BSDF"); n.inputs["Base Color"].default_value=(*color,1)
    n.inputs["Metallic"].default_value=metallic; n.inputs["Roughness"].default_value=roughness
    if emission:
        n.inputs["Emission Color"].default_value=(*color,1); n.inputs["Emission Strength"].default_value=emission
    return m

def block(name,loc,size,material,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.dimensions=size; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material: o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Machined bevel","BEVEL"); mod.width=min(bevel,min(size)*.2); mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def unwrap(o):
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.02); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)

def build(a):
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    w,h,d=a.width,a.height,a.depth; b=min(a.bevel,min(w,h,d)*.12)
    armor=mat("Armor | Graphite titanium",(.075,.095,.12),.82,.28)
    recess=mat("Recess | Carbon black",(.018,.025,.032),.35,.42)
    amber=mat("Warning | Safety amber",(.95,.43,.035),.48,.32)
    steel=mat("Hardware | Brushed steel",(.42,.49,.54),.9,.22)
    cyan=mat("Status | Cyan",(.015,.42,.62),.35,.22,2.0)
    parts=[block("Crate | Main armored shell",(0,0,h/2),(w,d,h),armor,b)]
    fy=-d/2-.018
    parts += [
      block("Front | Recessed service panel",(0,fy,h*.53),(w*.56,.045,h*.43),recess,b*.55),
      block("Front | Amber upper stripe",(0,fy-.028,h*.77),(w*.56,.025,h*.045),amber,b*.2),
      block("Front | Amber lower stripe",(0,fy-.028,h*.29),(w*.56,.025,h*.045),amber,b*.2),
      block("Front | Center armored rib",(0,fy-.04,h*.53),(w*.035,.035,h*.35),steel,b*.25)]
    for x in (-w*.43,w*.43):
      for y in (-d*.43,d*.43):
        parts.append(block("Corner | Reinforcement rail",(x,y,h/2),(w*.075,d*.075,h*.92),steel,b*.5))
    parts.append(block("Top | Access hatch",(0,0,h+.018),(w*.48,d*.46,.045),recess,b*.35))
    for x in (-w*.28,w*.28):
      parts.append(block("Top | Hatch locking bar",(x,0,h+.05),(.045,d*.34,.035),amber,b*.2))
    for x in (-w*.32,w*.32):
      parts.append(block("Front | Heavy latch",(x,fy-.065,h*.53),(.12,.055,.2),steel,b*.3))
    for x in (-w*.24,w*.24):
      for z in (h*.36,h*.70):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.035,depth=.025,location=(x,fy-.06,z),rotation=(math.pi/2,0,0))
        o=bpy.context.object; o.name="Hardware | Hex bolt"; o.data.materials.append(steel); parts.append(o)
    parts.append(block("Front | Power status display",(0,fy-.065,h*.53),(.12,.025,.045),cyan,b*.12))
    for o in parts:
      if o.type=="MESH": unwrap(o)
    stage=mat("Stage | Deep slate",(.028,.038,.05),.25,.6)
    block("Stage | Ground",(0,0,-.11),(200,200,.2),stage,.02)
    bpy.ops.object.camera_add(location=(w*2,-d*2.8,h*2))
    cam=bpy.context.object; cam.name="Camera | Product three-quarter"
    target=Vector((0,0,h*.48)); cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"; cam.data.ortho_scale=max(w,d,h)*3.25; bpy.context.scene.camera=cam
    def light(name,loc,power,size,color):
      bpy.ops.object.light_add(type="AREA",location=loc); o=bpy.context.object; o.name=name
      o.data.energy=power; o.data.shape="DISK"; o.data.size=size; o.data.color=color
      o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
    light("Light | Key softbox",(2.5,-3.5,5),950,4,(.72,.84,1))
    light("Light | Warm rim",(-3,1.8,3.8),1100,3,(1,.55,.25))
    light("Light | Front fill",(-1.5,-4,1.8),500,3,(.35,.68,1))
    scene=bpy.context.scene; scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=64; scene.render.resolution_x=a.resolution
    scene.render.resolution_y=a.resolution; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.view_settings.view_transform="AgX"
    scene.world.color=(.025,.025,.025)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    return parts

def main():
    a=arguments()
    if min(a.width,a.height,a.depth,a.bevel)<=0: raise ValueError("Dimensions and bevel must be positive.")
    if not 128<=a.resolution<=4096: raise ValueError("Resolution must be between 128 and 4096.")
    out=Path(a.output_dir).expanduser().resolve(); out.mkdir(parents=True,exist_ok=True)
    parts=build(a); blend=out/(a.name+".blend"); png=out/(a.name+".png"); glb=out/(a.name+".glb")
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.context.scene.render.filepath=str(png); bpy.ops.render.render(write_still=True)

    # Export only the asset meshes, excluding the presentation stage, camera and lights.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts: obj.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True, export_materials="EXPORT", export_texcoords=True,
        export_normals=True, export_tangents=True)

    mesh_objects=[o for o in parts if o.type=="MESH"]
    material_names=sorted({slot.material.name for obj in mesh_objects for slot in obj.material_slots if slot.material})
    uv_objects=sum(1 for obj in mesh_objects if len(obj.data.uv_layers)>0)
    vertex_count=sum(len(obj.data.vertices) for obj in mesh_objects)
    face_count=sum(len(obj.data.polygons) for obj in mesh_objects)
    normals_valid=all(poly.normal.length > 0 for obj in mesh_objects for poly in obj.data.polygons)
    bounds=[obj.matrix_world @ Vector(corner) for obj in mesh_objects for corner in obj.bound_box]
    actual_dimensions={axis: max(getattr(v, axis) for v in bounds)-min(getattr(v, axis) for v in bounds)
                       for axis in ("x", "y", "z")}
    checks={
      "mesh_objects_present":len(mesh_objects)>0,
      "geometry_present":vertex_count>0 and face_count>0,
      "all_meshes_have_uvs":uv_objects==len(mesh_objects),
      "materials_present":len(material_names)>0,
      "mesh_normals_valid":normals_valid,
      "dimensions_valid":all(math.isfinite(v) and v > 0 for v in actual_dimensions.values()),
      "glb_exported":glb.is_file() and glb.stat().st_size>20,
    }
    report={"asset_name":a.name,"generator":"procedural_industrial_crate","generator_version":"0.2.0",
      "blender_version":bpy.app.version_string,"dimensions":{"width":a.width,"height":a.height,"depth":a.depth},
      "mesh_objects":len(mesh_objects),"vertices":vertex_count,"faces":face_count,
      "actual_mesh_bounds":actual_dimensions,
      "materials":material_names,"uv_unwrapped_objects":uv_objects,
      "quality_control":{"status":"passed" if all(checks.values()) else "failed","checks":checks,
        "issues":[key for key,value in checks.items() if not value]},
      "blend_file":str(blend),"preview_file":str(png),"glb_file":str(glb)}
    (out/(a.name+".report.json")).write_text(json.dumps(report,indent=2)+"\n")
    print("U3D_RESULT="+json.dumps(report))
if __name__=="__main__": main()
