# Makes /Other5Combat/Enemies/L_GunmanLab, a small daylight arena for trying the gunman: open ground, low walls and tall
# blocks to use as cover, navigation over all of it, and Other5Combat's game mode. Rerunnable.
import unreal

EAL = unreal.EditorAssetLibrary
LAB = "/Other5Combat/Enemies/L_GunmanLab"
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Other5Combat", "/Other5Characters"], True)

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
made = levels.load_level(LAB) if EAL.does_asset_exist(LAB) else levels.new_level_from_template(LAB, "/Engine/Maps/Templates/Template_Default")
if not made:
    raise RuntimeError("couldn't make " + LAB)
for actor in actors.get_all_level_actors():
    if isinstance(actor, (unreal.StaticMeshActor, unreal.PlayerStart, unreal.NavMeshBoundsVolume)) and "Sky" not in actor.get_actor_label():
        actors.destroy_actor(actor)

cube = unreal.load_asset("/Engine/BasicShapes/Cube")


def block(name, x, y, sx, sy, sz):
    # A box standing on the ground (sizes in metres).
    a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, sz * 50.0))
    a.static_mesh_component.set_editor_property("static_mesh", cube)
    a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    a.set_actor_label(name)
    return a


floor = block("Floor", 0, 0, 80, 60, 1)
floor.set_actor_location(unreal.Vector(0, 0, -50), False, False)
for i, (x, y) in enumerate([(0, -900), (0, 900), (800, 0), (1600, -1100), (1600, 1100), (-900, -400), (-900, 500)]):
    block("LowWall%d" % (i + 1), x, y, 0.5, 3, 1.1)
for i, (x, y) in enumerate([(400, -1700), (400, 1700), (1400, 300), (2300, -500), (2300, 700), (-300, 200)]):
    block("Pillar%d" % (i + 1), x, y, 1, 2.5, 3)
for i, y in enumerate([-300, 0, 300]):
    start = actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-2800, y, 100))
    start.set_actor_label("Start%d" % (i + 1))
nav = actors.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 200))
nav.set_actor_scale3d(unreal.Vector(42, 32, 5))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Other5Combat/Blueprints/BP_Other5CombatGameMode.BP_Other5CombatGameMode_C"))
levels.save_current_level()
unreal.log_warning("SetupGunman: lab has %d actors" % len(actors.get_all_level_actors()))
