# The weapon flashlight (BP_WeaponFlashlight): makes its input assets and the Blueprint shell. Rerunnable; the graph is
# written from Docs/Graphs/BP_WeaponFlashlight.dsl (BlueprintTools.write_graph_dsl over Unreal MCP).
#   IA_WeaponFlashlight: player-mappable ("WeaponFlashlight", "Weapon Flashlight", category Combat), so it shows in
#   Settings > Controls. IMC_WeaponFlashlight: L on the keyboard; no gamepad default (the D-pad is taken), a player can bind one.
import unreal

EAL = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def make(path, cls, factory):
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, cls, factory)


action = make("/Other5Combat/Input/Actions/IA_WeaponFlashlight", unreal.InputAction, unreal.InputAction_Factory())
action.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
settings = unreal.new_object(unreal.PlayerMappableKeySettings, outer=action)
settings.set_editor_property("name", "WeaponFlashlight")
settings.set_editor_property("display_name", "Weapon Flashlight")
settings.set_editor_property("display_category", "Combat")
action.set_editor_property("player_mappable_key_settings", settings)
EAL.save_loaded_asset(action, only_if_is_dirty=False)

context = make("/Other5Combat/Input/Mappings/IMC_WeaponFlashlight", unreal.InputMappingContext, unreal.InputMappingContext_Factory())
context.unmap_all()
for key in ("L",):
    k = unreal.Key()
    k.set_editor_property("key_name", key)
    context.map_key(action, k)
EAL.save_loaded_asset(context, only_if_is_dirty=False)

bp_path = "/Other5Combat/Blueprints/Weapons/BP_WeaponFlashlight"
if not EAL.does_asset_exist(bp_path):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.Actor)
    tools.create_asset("BP_WeaponFlashlight", "/Other5Combat/Blueprints/Weapons", unreal.Blueprint, factory)
unreal.log("SetupWeaponFlashlight: done")

# Its light: a Spot Light component named Spot (the graph moves it onto the weapon in hand on each machine).
bp = unreal.load_asset(bp_path)
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
names = [str(lib.get_variable_name(lib.get_data(h))) for h in handles]
if "Spot" not in names:
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.SpotLightComponent, blueprint_context=bp)
    handle, fail = subsystem.add_new_subobject(params)
    subsystem.rename_subobject(handle, unreal.Text("Spot"))
    handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
for h in handles:
    data = lib.get_data(h)
    if str(lib.get_variable_name(data)) == "Spot":
        spot = lib.get_object(data)
        spot.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        spot.set_editor_property("intensity", 60.0)
        spot.set_editor_property("outer_cone_angle", 22.0)
        spot.set_editor_property("inner_cone_angle", 10.0)
        spot.set_editor_property("attenuation_radius", 3000.0)
        spot.set_editor_property("light_color", unreal.Color(r=255, g=244, b=224, a=255))
        spot.set_editor_property("cast_shadows", True)
        spot.set_editor_property("visible", False)
        # Lights the world and players (Other5's dungeon lighting uses channel 1 for players).
        spot.set_editor_property("lighting_channels", unreal.LightingChannels(channel0=True, channel1=True, channel2=False))

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("replicates", True)
cdo.set_editor_property("replicate_movement", False)
cdo.set_editor_property("net_use_owner_relevancy", True)
unreal.EditorAssetLibrary.save_loaded_asset(bp, only_if_is_dirty=False)
unreal.log("SetupWeaponFlashlight: Blueprint shell ready")
