"""
Petualangan Mesin Waktu Aceng (9:16) — Blender 3D Pipeline Script
Menerapkan 6 efek visual utama secara prosedural (tanpa aset eksternal):
  1. Procedural Instancing (dedaunan & kubus latar acak via shared mesh/instance)
  2. PBR Texture (procedural Noise/Wave + Bump + Roughness variation)
  3. Planar Reflections (lantai reflektif + SSR / Reflection Plane setup)
  4. Emissive Bloom (lampu gantung + Compositor Glare FOG_GLOW)
  5. Volumetric Light (cone cahaya & Principled Volume scatter)
  6. Color Grading (Filmic/AgX + Compositor Color Balance Lift/Gamma/Gain)

Cara pakai di Blender 3.6 / 4.x:
  1. Buka tab "Scripting" -> New / Open file ini.
  2. Klik "Run Script" (Alt + P).
  3. Tekan Spasi untuk memutar animasi atau Ctrl + F12 untuk render MP4.
"""

import math
import random
import bpy
from mathutils import Vector

# ==============================================================================
# KONFIGURASI GLOBAL (Format Vertikal 9:16)
# ==============================================================================
SEED = 42
RES_X = 1080
RES_Y = 1920
FPS = 30
FRAME_END = 180  # 6 detik preview loop (bisa diperpanjang sesuai durasi audio)

random.seed(SEED)


def clear_scene():
    """Bersihkan semua objek, mesh, material, dan light lama."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_render_engine():
    """Atur engine EEVEE (kompatibel Blender 3.6 & 4.x) dengan resolusi 9:16."""
    scene = bpy.context.scene
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FRAME_END

    # Deteksi nama EEVEE antara Blender 3.6 ('BLENDER_EEVEE') & 4.2+ ('BLENDER_EEVEE_NEXT')
    engine_enum = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
    if 'BLENDER_EEVEE_NEXT' in engine_enum:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    elif 'BLENDER_EEVEE' in engine_enum:
        scene.render.engine = 'BLENDER_EEVEE'
    else:
        scene.render.engine = 'CYCLES'

    # Output format siap upload Reels/TikTok/Shorts
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.filepath = "//aceng_kakek_9x16_upgrade.mp4"

    # Aktifkan SSR & Bloom klasik bila di Blender 3.6
    eevee = getattr(scene, "eevee", None)
    if eevee:
        if hasattr(eevee, "use_ssr"):
            eevee.use_ssr = True
        if hasattr(eevee, "use_ssr_refraction"):
            eevee.use_ssr_refraction = True
        if hasattr(eevee, "use_bloom"):
            eevee.use_bloom = True
            eevee.bloom_intensity = 0.08
            eevee.bloom_threshold = 0.85
            eevee.bloom_radius = 6.5
        if hasattr(eevee, "use_volumetric_lights"):
            eevee.use_volumetric_lights = True
        if hasattr(eevee, "volumetric_tile_size"):
            eevee.volumetric_tile_size = '4'


# ==============================================================================
# 2. PBR TEXTURE (Procedural Noise, Wave, Bump Mapping, Roughness Variation)
# ==============================================================================
def make_pbr_wood_material(name="MAT_Wood_PBR"):
    """Material kayu prosedural dengan albedo, bump, dan variasi roughness."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.08

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.0, 12.0, 2.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 10.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = 6.0
    wave.inputs["Distortion"].default_value = 4.5
    wave.inputs["Detail"].default_value = 4.0

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.2
    ramp_col.color_ramp.elements[0].color = (0.14, 0.055, 0.02, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.85
    ramp_col.color_ramp.elements[1].color = (0.38, 0.16, 0.065, 1.0)

    ramp_rough = nt.nodes.new("ShaderNodeValToRGB")
    ramp_rough.color_ramp.elements[0].position = 0.15
    ramp_rough.color_ramp.elements[0].color = (0.18, 0.18, 0.18, 1.0)
    ramp_rough.color_ramp.elements[1].position = 0.85
    ramp_rough.color_ramp.elements[1].color = (0.52, 0.52, 0.52, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.02

    # Linking
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp_col.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], ramp_rough.inputs["Fac"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])

    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp_rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pbr_simple(name, color, roughness=0.45, metallic=0.0, bump_strength=0.08):
    """Material PBR cepat dengan micro-noise roughness & bump."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 5.0

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = max(0.05, roughness - 0.12)
    map_r.inputs["To Max"].default_value = min(0.95, roughness + 0.12)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_emissive_material(name, color=(1.0, 0.82, 0.45), strength=14.0):
    """Material emissive untuk practical lights & efek bloom."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ==============================================================================
# 3. PLANAR REFLECTIONS (Lantai Mengilap + Reflection Plane Light Probe)
# ==============================================================================
def setup_planar_reflections(wood_mat):
    """Buat lantai teras kayu + bidang pantul planar di permukaan Y/Z."""
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Floor_Teras_PBR"
    floor.data.materials.append(wood_mat)

    # Tambahkan lapisan gloss clearcoat pada kayu agar pantulan hangat terlihat tajam
    bsdf = wood_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        coat_key = "Coat Weight" if "Coat Weight" in bsdf.inputs else "Clearcoat"
        coat_r = "Coat Roughness" if "Coat Roughness" in bsdf.inputs else "Clearcoat Roughness"
        if coat_key in bsdf.inputs:
            bsdf.inputs[coat_key].default_value = 0.65
        if coat_r in bsdf.inputs:
            bsdf.inputs[coat_r].default_value = 0.08

    # Tambahkan Light Probe: Reflection Plane untuk refleksi planar akurat di EEVEE
    try:
        bpy.ops.object.lightprobe_add(type='PLANE', location=(0.0, 0.0, 0.02))
        probe = bpy.context.active_object
        probe.name = "Planar_Reflection_Plane"
        probe.scale = (9.0, 9.0, 1.0)
        if hasattr(probe.data, "influence_distance"):
            probe.data.influence_distance = 1.5
    except Exception:
        pass
    return floor


# ==============================================================================
# 1. PROCEDURAL INSTANCING (Dedaunan & Kubus Timeline Melayang)
# ==============================================================================
def setup_procedural_instancing():
    """Buat instance kubus daun & partikel kubus tanpa menggandakan mesh data."""
    col = bpy.data.collections.new("Instanced_Environment")
    bpy.context.scene.collection.children.link(col)

    # Master mesh untuk daun blocky
    bpy.ops.mesh.primitive_cube_add(size=0.58, location=(0, 0, -50))
    master_leaf = bpy.context.active_object
    leaf_mesh = master_leaf.data
    leaf_mat = make_pbr_simple("MAT_Leaf_Blocky", (0.11, 0.42, 0.14), roughness=0.68, bump_strength=0.14)
    leaf_mesh.materials.append(leaf_mat)
    bpy.data.objects.remove(master_leaf, do_unlink=True)

    # Sebar 90 instance daun di belakang karakter
    for i in range(90):
        inst = bpy.data.objects.new(f"Leaf_Inst_{i:03d}", leaf_mesh)
        inst.location = (
            random.uniform(-4.8, 5.2),
            random.uniform(2.2, 3.8),
            random.uniform(0.9, 4.2),
        )
        s = random.uniform(0.65, 1.25)
        inst.scale = (s, s, s)
        inst.rotation_euler = (0.0, 0.0, random.uniform(-0.22, 0.22))
        col.objects.link(inst)

    # Master mesh untuk kubus energi warna-warni melayang (ala scene Teori Evolusi)
    bpy.ops.mesh.primitive_cube_add(size=0.16, location=(0, 0, -50))
    master_cube = bpy.context.active_object
    cube_mesh = master_cube.data
    cube_mat = make_emissive_material("MAT_Cube_Float", (0.35, 0.72, 1.0), strength=2.6)
    cube_mesh.materials.append(cube_mat)
    bpy.data.objects.remove(master_cube, do_unlink=True)

    for i in range(45):
        inst = bpy.data.objects.new(f"FloatCube_Inst_{i:02d}", cube_mesh)
        base_z = random.uniform(1.4, 5.0)
        inst.location = (random.uniform(-3.8, 3.8), random.uniform(3.8, 6.2), base_z)
        inst.rotation_euler = (random.random() * 3, random.random() * 3, 0)
        col.objects.link(inst)

        # Animasi melayang lembut
        inst.keyframe_insert(data_path="location", frame=1)
        inst.location.z = base_z + random.uniform(0.18, 0.45)
        inst.keyframe_insert(data_path="location", frame=FRAME_END // 2)
        inst.location.z = base_z
        inst.keyframe_insert(data_path="location", frame=FRAME_END)


# ==============================================================================
# KARAKTER SEDERHANA (Aceng Stick-Figure & Kakek Blocky Toy)
# ==============================================================================
def build_characters():
    mat_white = make_pbr_simple("MAT_White_Gloss", (0.94, 0.95, 0.98), roughness=0.22, bump_strength=0.02)
    mat_red = make_pbr_simple("MAT_Aceng_Red", (0.82, 0.14, 0.12), roughness=0.38)
    mat_black = make_pbr_simple("MAT_Pipe_Black", (0.04, 0.04, 0.05), roughness=0.45)
    mat_green = make_pbr_simple("MAT_Kakek_Green", (0.08, 0.40, 0.20), roughness=0.58)
    mat_skin = make_pbr_simple("MAT_Kakek_Skin", (0.88, 0.66, 0.48), roughness=0.52)
    mat_pants = make_pbr_simple("MAT_Kakek_Pants", (0.34, 0.17, 0.07), roughness=0.72)

    # --- ACENG (kiri) ---
    aceng_root = bpy.data.objects.new("CHAR_Aceng", None)
    aceng_root.location = (-0.95, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(aceng_root)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.58, location=(-0.95, 0.0, 1.98))
    a_head = bpy.context.active_object
    a_head.data.materials.append(mat_white)
    a_head.parent = aceng_root
    a_head.matrix_parent_inverse = aceng_root.matrix_world.inverted()

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=(-0.95, 0.0, 1.05))
    a_body = bpy.context.active_object
    a_body.scale = (0.95, 0.85, 1.32)
    a_body.data.materials.append(mat_red)
    a_body.parent = aceng_root
    a_body.matrix_parent_inverse = aceng_root.matrix_world.inverted()

    for lx in (-0.18, 0.18):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.62, location=(-0.95 + lx, 0.0, 0.36))
        leg = bpy.context.active_object
        leg.data.materials.append(mat_black)
        leg.parent = aceng_root
        leg.matrix_parent_inverse = aceng_root.matrix_world.inverted()

    # Idle sway Aceng
    aceng_root.location.z = 0.0
    aceng_root.keyframe_insert(data_path="location", frame=1)
    aceng_root.location.z = 0.06
    aceng_root.keyframe_insert(data_path="location", frame=45)
    aceng_root.location.z = 0.0
    aceng_root.keyframe_insert(data_path="location", frame=90)
    aceng_root.location.z = 0.06
    aceng_root.keyframe_insert(data_path="location", frame=135)
    aceng_root.location.z = 0.0
    aceng_root.keyframe_insert(data_path="location", frame=FRAME_END)

    # --- KAKEK (kanan) ---
    kakek_root = bpy.data.objects.new("CHAR_Kakek", None)
    kakek_root.location = (0.95, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(kakek_root)

    bpy.ops.mesh.primitive_cube_add(size=0.88, location=(0.95, 0.0, 2.15))
    k_head = bpy.context.active_object
    k_head.data.materials.append(mat_skin)
    k_head.parent = kakek_root
    k_head.matrix_parent_inverse = kakek_root.matrix_world.inverted()

    bpy.ops.mesh.primitive_cylinder_add(radius=0.46, depth=0.40, location=(0.95, 0.0, 2.75))
    k_peci = bpy.context.active_object
    k_peci.data.materials.append(mat_white)
    k_peci.parent = kakek_root
    k_peci.matrix_parent_inverse = kakek_root.matrix_world.inverted()

    bpy.ops.mesh.primitive_cube_add(size=0.96, location=(0.95, 0.0, 1.25))
    k_body = bpy.context.active_object
    k_body.scale = (1.05, 0.65, 1.0)
    k_body.data.materials.append(mat_green)
    k_body.parent = kakek_root
    k_body.matrix_parent_inverse = kakek_root.matrix_world.inverted()

    for lx in (-0.24, 0.24):
        bpy.ops.mesh.primitive_cube_add(size=0.42, location=(0.95 + lx, 0.0, 0.40))
        k_leg = bpy.context.active_object
        k_leg.scale = (0.9, 0.9, 1.75)
        k_leg.data.materials.append(mat_pants)
        k_leg.parent = kakek_root
        k_leg.matrix_parent_inverse = kakek_root.matrix_world.inverted()

    # Idle head nod Kakek
    k_head.rotation_euler = (0.0, 0.0, 0.0)
    k_head.keyframe_insert(data_path="rotation_euler", frame=1)
    k_head.rotation_euler = (0.08, 0.0, -0.1)
    k_head.keyframe_insert(data_path="rotation_euler", frame=90)
    k_head.rotation_euler = (0.0, 0.0, 0.0)
    k_head.keyframe_insert(data_path="rotation_euler", frame=FRAME_END)


# ==============================================================================
# 4. EMISSIVE BLOOM & PRACTICAL LIGHTS
# ==============================================================================
def setup_emissive_bloom_lights():
    """Tambahkan rangkaian lampu gantung hangat sebagai sumber bloom."""
    bulb_mat = make_emissive_material("MAT_Bulb_Warm", (1.0, 0.78, 0.42), strength=18.0)
    bar_mat = make_pbr_simple("MAT_Beam_Dark", (0.12, 0.05, 0.03), roughness=0.75)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.4, 3.9))
    bar = bpy.context.active_object
    bar.scale = (9.5, 0.14, 0.16)
    bar.data.materials.append(bar_mat)

    for i in range(-3, 4):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(i * 1.25, 1.4, 3.68))
        bulb = bpy.context.active_object
        bulb.name = f"Practical_Bulb_{i + 3}"
        bulb.data.materials.append(bulb_mat)

        # Point light kecil agar memantul di lantai planar
        bpy.ops.object.light_add(type='POINT', location=(i * 1.25, 1.25, 3.55))
        pt = bpy.context.active_object
        pt.data.energy = 38.0
        pt.data.color = (1.0, 0.74, 0.42)
        pt.data.shadow_soft_size = 0.25


# ==============================================================================
# 5. VOLUMETRIC LIGHT & ATMOSPHERIC SCATTERING
# ==============================================================================
def setup_volumetric_light():
    """Atur World Principled Volume tipis + key/rim/volumetric spot light."""
    world = bpy.data.worlds.new("WORLD_Warm_Night")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.04, 0.05, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Color"].default_value = (0.78, 0.84, 1.0, 1.0)
    vol.inputs["Density"].default_value = 0.018
    vol.inputs["Anisotropy"].default_value = 0.62

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Softbox Key Light (hangat)
    bpy.ops.object.light_add(type='AREA', location=(3.6, -3.5, 5.2))
    key = bpy.context.active_object
    key.name = "Key_Softbox_Warm"
    key.data.energy = 420.0
    key.data.color = (1.0, 0.82, 0.62)
    key.data.size = 3.2
    key.rotation_euler = (math.radians(52), 0.0, math.radians(40))

    # Cool Rim Light (kontras biru dingin)
    bpy.ops.object.light_add(type='AREA', location=(-4.0, 3.2, 4.0))
    rim = bpy.context.active_object
    rim.name = "Rim_Cool_Blue"
    rim.data.energy = 260.0
    rim.data.color = (0.45, 0.72, 1.0)
    rim.data.size = 2.6
    rim.rotation_euler = (math.radians(125), 0.0, math.radians(-140))

    # Volumetric Spot Shaft (berkas cahaya atas)
    bpy.ops.object.light_add(type='SPOT', location=(0.0, 1.2, 7.2))
    spot = bpy.context.active_object
    spot.name = "Volumetric_Beam_Spot"
    spot.data.energy = 1200.0
    spot.data.color = (1.0, 0.88, 0.68)
    spot.data.spot_size = math.radians(42)
    spot.data.spot_blend = 0.65
    spot.rotation_euler = (math.radians(12), 0.0, 0.0)


# ==============================================================================
# 6. COLOR GRADING & COMPOSITOR BLOOM (GLARE)
# ==============================================================================
def setup_color_grading_and_compositor():
    """Konfigurasi Color Management + Compositor Glare & Color Balance."""
    scene = bpy.context.scene
    vs = scene.view_settings
    # Gunakan AgX (Blender 4.x) jika tersedia, fallback ke Filmic (3.6)
    vs_transforms = scene.view_settings.bl_rna.properties['view_transform'].enum_items.keys()
    vs.view_transform = 'AgX' if 'AgX' in vs_transforms else 'Filmic'
    vs.exposure = 0.15

    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'HIGH'
    glare.mix = -0.35
    glare.threshold = 0.9
    glare.size = 7

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = 'LIFT_GAMMA_GAIN'
    # Lift: bayangan biru dingin tipis, Gamma: netral hangat, Gain: highlight keemasan
    cb.lift = (0.97, 0.98, 1.03)
    cb.gamma = (1.02, 1.00, 0.98)
    cb.gain = (1.06, 1.02, 0.96)

    comp = nt.nodes.new("CompositorNodeComposite")

    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], cb.inputs["Image"])
    nt.links.new(cb.outputs["Image"], comp.inputs["Image"])


# ==============================================================================
# KAMERA 9:16 + SLOW PUSH-IN & ORBIT
# ==============================================================================
def setup_camera():
    bpy.ops.object.camera_add(location=(0.0, -7.2, 2.05))
    cam = bpy.context.active_object
    cam.name = "Camera_9x16_Hero"
    cam.data.lens = 38.0
    bpy.context.scene.camera = cam

    # Arahkan kamera ke tengah antara Aceng & Kakek
    target = bpy.data.objects.new("Camera_Target", None)
    target.location = (0.0, 0.0, 1.55)
    bpy.context.scene.collection.objects.link(target)

    track = cam.constraints.new(type='TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    # Slow push-in + slight orbit
    cam.location = (0.0, -7.2, 2.05)
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location = (0.9, -6.1, 1.92)
    cam.keyframe_insert(data_path="location", frame=FRAME_END)


# ==============================================================================
# EKSEKUSI UTAMA
# ==============================================================================
def main():
    clear_scene()
    configure_render_engine()
    wood_mat = make_pbr_wood_material()
    setup_planar_reflections(wood_mat)     # 3. Planar Reflections
    setup_procedural_instancing()          # 1. Procedural Instancing
    build_characters()                     # 2. PBR Texture pada karakter
    setup_emissive_bloom_lights()          # 4. Emissive Bloom
    setup_volumetric_light()               # 5. Volumetric Light
    setup_color_grading_and_compositor()   # 6. Color Grading + Compositor Glow
    setup_camera()
    print("[OK] Scene Petualangan Mesin Waktu Aceng (6 efek utama) siap dirender!")


if __name__ == "__main__":
    main()