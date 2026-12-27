"
Anime Cel-Shaded Scene Setup for Blender
Sets up an anime-style Non-Photorealistic (NPR) environment:
- Cel-shaded toon material node tree (ColorRamp step lighting)
- Three-point anime lighting (Warm Key, Cool Fill, Bright Rim/Contour light)
- Freestyle line art / outline settings
- Camera positioned with cinematic anime framing
"

import bpy
import math

def clean_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)

def create_toon_material(name=Anime_CelShader, base_color=(0.95, 0.75, 0.70, 1.0), shadow_color=(0.75, 0.50, 0.55, 1.0)):
    "Creates a custom 2-tone Anime Cel Shading material using Shader to RGB & ColorRamp."
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    # Create Nodes
    output_node = nodes.new(type='ShaderNodeOutputMaterial')
    diffuse_node = nodes.new(type='ShaderNodeBsdfDiffuse')
    shader_to_rgb = nodes.new(type='ShaderNodeShaderToRGB')
    color_ramp = nodes.new(type='ShaderNodeValToRGB')

    # Configure ColorRamp for sharp anime cel bands
    color_ramp.color_ramp.interpolation = 'CONSTANT'
    # Pos 0: Shadow color
    color_ramp.color_ramp.elements[0].position = 0.0
    color_ramp.color_ramp.elements[0].color = shadow_color
    # Pos 1: Highlight / Base color
    color_ramp.color_ramp.elements[1].position = 0.45
    color_ramp.color_ramp.elements[1].color = base_color

    # Link Nodes: Diffuse -> Shader to RGB -> ColorRamp -> Output
    links.new(diffuse_node.outputs['BSDF'], shader_to_rgb.inputs['Shader'])
    links.new(shader_to_rgb.outputs['Color'], color_ramp.inputs['Fac'])
    links.new(color_ramp.outputs['Color'], output_node.inputs['Surface'])

    return mat

def setup_anime_lighting():
    # Key Light (Warm Sunlight)
    sun_data = bpy.data.lights.new(name=AnimeKeySun, type='SUN')
    sun_data.energy = 4.0
    sun_data.color = (1.0, 0.96, 0.90)
    sun_obj = bpy.data.objects.new(name=AnimeKeySun, object_data=sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(45), math.radians(15), math.radians(-30))

    # Rim Light (Cool/Cyan edge contour)
    rim_data = bpy.data.lights.new(name=AnimeRimLight, type='POINT')
    rim_data.energy = 80.0
    rim_data.color = (0.7, 0.85, 1.0)
    rim_obj = bpy.data.objects.new(name=AnimeRimLight, object_data=rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (-1.5, 2.0, 2.5)

def setup_camera():
    cam_data = bpy.data.cameras.new(name=AnimeCamera)
    cam_data.lens = 85.0  # Portrait anime telephoto focal length
    cam_obj = bpy.data.objects.new(name=AnimeCamera, object_data=cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0, -4.5, 1.2)
    cam_obj.rotation_euler = (math.radians(85), 0, 0)
    bpy.context.scene.camera = cam_obj

def setup_demo_mesh(mat):
    # Create sample Suzanne or head sphere to demonstrate anime shader
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.8, location=(0, 0, 1.0))
    obj = bpy.context.active_object
    obj.name = AnimeCharacter_Head
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)

def setup_render_settings():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if hasattr(bpy.app, 'version') and bpy.app.version >= (4, 2) else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    # Enable freestyle for anime outline ink lines if desired
    scene.render.use_freestyle = True
    if hasattr(scene, 'view_layers'):
        vl = scene.view_layers[0]
        if hasattr(vl, 'freestyle_settings'):
            vl.freestyle_settings.as_line_color = (0.1, 0.1, 0.12, 1.0)

def main():
    clean_scene()
    mat = create_toon_material()
    setup_anime_lighting()
    setup_camera()
    setup_demo_mesh(mat)
    setup_render_settings()
    print(Anime scene setup complete!)

if __name__ == __main__:
    main()
