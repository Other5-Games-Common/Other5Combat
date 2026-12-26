# Builds the general gunman in /Other5Combat/Enemies: its weapons, body, senses, environment queries, StateTree and
# presets. The Blueprint graphs come from Docs/Graphs/Gunman/*.lisp. Rerunnable: it changes existing assets in place.
# Needs two of the engine's toolset plugins, on for this run only (nothing in Other5.uproject changes):
#   UnrealEditor-Cmd Other5.uproject -EnablePlugins=BlueprintToolsets,StateTreeToolset -run=pythonscript -script=<this file>
import json
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.dirname(os.path.abspath(sys.argv[0]))
GRAPHS = os.path.normpath(os.path.join(HERE, "..", "Graphs", "Gunman"))
ROOT = "/Other5Combat/Enemies"
EAL = unreal.EditorAssetLibrary
BT = unreal.BlueprintToolset
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Other5Combat", "/Other5Characters"], True)


def log(text):
    unreal.log_warning("SetupGunman: " + str(text))


def tool(toolset, name, **arguments):
    result = unreal.ToolsetRegistry.execute_tool(toolset, name, json.dumps(arguments))
    if result.get_editor_property("error"):
        raise RuntimeError("%s: %s" % (name, result.get_editor_property("error")))
    return json.loads(result.get_editor_property("value") or "{}").get("returnValue")


def cls(path):
    return unreal.load_class(None, path if path.startswith("/") else "%s/%s.%s_C" % (ROOT, path, path))


def blueprint(name, parent):
    path = "%s/%s" % (ROOT, name)
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", cls(parent))
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, ROOT, unreal.Blueprint, factory)


def variables(bp, rows):
    # (name, type, category, editable)
    have = [str(n) for n in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]
    for name, kind, category, editable in rows:
        if name not in have:
            BT.add_variable(bp, name, kind)
        BT.set_variable_category(bp, name, category)
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, editable)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)


def functions(bp, *names):
    for name in names:
        BT.add_function_graph(bp, name, None)


def graph(bp):
    name = bp.get_name()
    with open(os.path.join(GRAPHS, name + ".lisp"), encoding="utf-8") as f:
        text = f.read()
    result = tool("BlueprintToolsets.BlueprintDslToolset", "Write", AssetPath=bp.get_path_name(), Dsl=text)
    for warning in result.get("warnings") or []:
        if "it was kept" not in warning:
            log("%s: %s" % (name, warning))
    for message in BT.compile_blueprint(bp):
        log("%s: %s" % (name, message))


def defaults(bp, **values):
    cdo = unreal.get_default_object(bp.generated_class())
    for name, value in values.items():
        cdo.set_editor_property(name, value)
    return cdo


def components(bp):
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    return [(h, lib.get_associated_object(lib.get_data(h))) for h in subsystem.k2_gather_subobject_data_for_blueprint(bp)]


def component(bp, class_path, name):
    kind = cls(class_path)
    for _, found in components(bp):
        if found is not None and found.get_class() == kind:
            return found
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    params = unreal.AddNewSubobjectParams(parent_handle=components(bp)[0][0], new_class=kind, blueprint_context=bp)
    handle, reason = subsystem.add_new_subobject(params)
    if not unreal.SubobjectDataBlueprintFunctionLibrary.is_handle_valid(handle):
        raise RuntimeError("couldn't add %s: %s" % (name, reason))
    subsystem.rename_subobject(handle, unreal.Text(name))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    return next(c for _, c in components(bp) if c is not None and c.get_class() == kind)


def own_component(bp, kind):
    # A child Blueprint's own copy of a component it inherits, so a change here doesn't change the parent.
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(bp):
        found = lib.get_object_for_blueprint(lib.get_data(handle), bp)
        if isinstance(found, kind):
            return found
    raise RuntimeError("%s has no %s" % (bp.get_name(), kind))


def weapon(name, source, **values):
    path = "%s/%s" % (ROOT, name)
    if not EAL.does_asset_exist(path) and EAL.duplicate_asset(source, path) is None:
        raise RuntimeError("couldn't copy " + source)
    data = unreal.load_asset(path)
    # Enemies never run out: reloading is free. Their bullet holes are bigger than the player's, to show near misses.
    for key, value in dict(values, max_reserve_ammo=0, damage_effect=cls("GE_GunmanDamage"), impact_decal_size=8.0).items():
        data.set_editor_property(key, value)
    # Whoever holds an enemy gun can also throw, if its inventory has grenades. The player gets its throw from its character.
    entries = [a for a in data.get_editor_property("abilities") if a.get_editor_property("ability") != throw.generated_class()]
    entry = unreal.Other5GrantedAbility()
    entry.set_editor_property("ability", throw.generated_class())
    tag = unreal.GameplayTag()
    tag.import_text('(TagName="InputTag.Weapon.Grenade")')
    entry.set_editor_property("input_tag", tag)
    data.set_editor_property("abilities", entries + [entry])
    EAL.save_loaded_asset(data, False)
    return data


def set_values(obj, **values):
    tool("EditorToolset.ObjectToolset", "SetProperties", Instance={"refPath": obj.get_path_name()}, Values=json.dumps(values))


def step(text):
    log("== " + text)


# ---------------------------------------------------------------------------------------------------------------------
step("weapons")
# The gunman's bullets pass on no damage to other enemies: a damage effect with a "can it apply?" check in Blueprint.
rule = blueprint("BP_NotEnemies", "/Script/GameplayAbilities.GameplayEffectCustomApplicationRequirement")
functions(rule, "CanApplyGameplayEffect")
graph(rule)
damage = blueprint("GE_GunmanDamage", "/Script/Other5.Other5DamageEffect")
unreal.BlueprintEditorLibrary.compile_blueprint(damage)
effect = unreal.get_default_object(damage.generated_class())
check = cls("/Script/GameplayAbilities.CustomCanApplyGameplayEffectComponent")
parts = list(effect.get_editor_property("ge_components"))
part = next((p for p in parts if p is not None and p.get_class() == check), None)
if part is None:
    part = unreal.new_object(check, outer=effect)
    effect.set_editor_property("ge_components", parts + [part])
set_values(part, ApplicationRequirements=[{"refPath": rule.generated_class().get_path_name()}])
EAL.save_loaded_asset(rule, False)
EAL.save_loaded_asset(damage, False)

# Its grenade bounces and blinks instead of exploding when it lands, so there is time to run. It doesn't hurt enemies either.
grenade = blueprint("BP_GunmanGrenade", "/Other5Combat/Weapons/Grenade/B_Other5Grenade.B_Other5Grenade_C")
component(grenade, "/Script/Engine.PointLightComponent", "Blink").set_editor_properties(dict(
    intensity_units=unreal.LightUnits.CANDELAS, intensity=15.0, attenuation_radius=250.0, light_color=unreal.Color(r=255, g=30, b=10, a=255), cast_shadows=False))
graph(grenade)
defaults(grenade, fuse_time=3.0, explode_on_impact=False, explode_on_character_hit=False, damage=45.0, radius=400.0, damage_effect=damage.generated_class())
unreal.BlueprintEditorLibrary.compile_blueprint(grenade)
EAL.save_loaded_asset(grenade, False)
# The player's throw goes a little above where they look. A gunman works out the whole arc itself.
throw = blueprint("GA_GunmanThrow", "/Script/Other5.Other5GrenadeAbility")
throw_defaults = defaults(throw, throw_lift=0.0, throw_speed=1700.0)
unreal.BlueprintEditorLibrary.compile_blueprint(throw)
EAL.save_loaded_asset(throw, False)

# The player's rifle is 12 damage every 0.1 s; an enemy's is there to pressure, not to melt.
rifle = weapon("DA_EnemyRifle", "/Other5Combat/Weapons/Rifle/DA_Rifle", damage=5.0, fire_interval=0.15)
shotgun = weapon("DA_EnemyShotgun", "/Other5Combat/Weapons/Shotgun/DA_Shotgun", damage=3.0)
pistol = weapon("DA_EnemyPistol", "/Other5Combat/Weapons/Pistol/DA_Pistol", damage=6.0)

# ---------------------------------------------------------------------------------------------------------------------
step("body")
gunman = blueprint("BP_Gunman", "/Script/Other5.Other5Enemy")
inventory = component(gunman, "/Script/Other5.Other5InventoryComponent", "Inventory")
inventory.set_editor_properties(dict(starting_weapons=[rifle], starting_grenades=0, starting_health_packs=0, grenade_class=grenade.generated_class(),
    throw_montage=unreal.load_asset("/Other5Characters/Mannequin/Animations/Actions/AM_MM_Rifle_GrenadeToss")))
component(gunman, "/Script/Other5.Other5AbilityInputComponent", "AbilityInput")
# Another look is one entry in this component's Skins, made as for a player (Other5Characters' Docs/AddingACharacter.md).
# It stays empty here, so the gunman needs no character beyond Manny and Quinn.
component(gunman, "/Script/Other5.Other5CharacterSkins", "Skins")
variables(gunman, [
    ("ReactSeconds", "Float", "Gunman|Fight", True), ("AimSeconds", "Float", "Gunman|Fight", True),
    ("BurstSeconds", "Float", "Gunman|Fight", True), ("RestSeconds", "Float", "Gunman|Fight", True),
    ("AimError", "Float", "Gunman|Fight", True), ("AimSettleSeconds", "Float", "Gunman|Fight", True),
    ("MaxShooters", "Integer", "Gunman|Fight", True), ("ForgetSeconds", "Float", "Gunman|Senses", True),
    ("PatrolRadius", "Float", "Gunman|Patrol", True), ("CampSeconds", "Float", "Gunman|Grenades", True),
    ("GrenadeEvery", "Float", "Gunman|Grenades", True), ("ThrowSpeed", "Float", "Gunman|Grenades", False),
    ("CoverQuery", "EnvQuery Object Reference", "Gunman|Queries", True),
    ("ShootQuery", "EnvQuery Object Reference", "Gunman|Queries", True)])
functions(gunman, "StartFiring", "StopFiring", "Reload", "ThrowGrenade", "SetRunning")
graph(gunman)

# ---------------------------------------------------------------------------------------------------------------------
step("controller")
brain = blueprint("BP_GunmanController", "/Script/AIModule.AIController")
senses = component(brain, "/Script/AIModule.AIPerceptionComponent", "Senses")
tree_component = component(brain, "/Script/GameplayStateTreeModule.StateTreeAIComponent", "StateTree")
variables(brain, [
    ("Gunman", ROOT + "/BP_Gunman.BP_Gunman_C Object Reference", "Gunman", False),
    ("Target", "Actor Object Reference", "Gunman|Target", False), ("HasTarget", "Boolean", "Gunman|Target", False),
    ("CanSeeTarget", "Boolean", "Gunman|Target", False), ("LastKnown", "Vector", "Gunman|Target", False),
    ("LastSeenAt", "Float", "Gunman|Target", False), ("SeenFor", "Float", "Gunman|Target", False),
    ("HasClue", "Boolean", "Gunman|Target", False), ("LastHealth", "Float", "Gunman|Work", False),
    ("AimSide", "Float", "Gunman|Work", False), ("IsShooting", "Boolean", "Gunman|Work", False),
    ("CampSpot", "Vector", "Gunman|Grenades", False), ("CampedSince", "Float", "Gunman|Grenades", False),
    ("LastThrowAt", "Float", "Gunman|Grenades", False), ("CanThrow", "Boolean", "Gunman|Grenades", False)])
functions(brain, "Sense", "IsFighter", "NearestFighter", "WatchTarget", "NoticeHurt", "AimAtTarget", "MayShoot", "MayThrow", "AimThrow")
graph(brain)
sight = next((c for c in senses.get_editor_property("senses_config") if c is not None), None) or unreal.new_object(unreal.AISenseConfig_Sight, outer=senses)
sight.set_editor_properties(dict(sight_radius=3500.0, lose_sight_radius=4500.0, peripheral_vision_angle_degrees=70.0,
    detection_by_affiliation=unreal.AISenseAffiliationFilter(detect_enemies=True, detect_neutrals=True, detect_friendlies=True)))
senses.set_editor_property("senses_config", [sight])
senses.set_editor_property("dominant_sense", unreal.AISense_Sight)
# It aims by itself, so standing still must not turn its aim back to where its body points.
defaults(brain, set_control_rotation_from_pawn_orientation=False)
unreal.BlueprintEditorLibrary.compile_blueprint(brain)

# ---------------------------------------------------------------------------------------------------------------------
step("environment queries")
context = blueprint("EQC_GunmanTarget", "/Script/AIModule.EnvQueryContext_BlueprintBase")
functions(context, "ProvideSingleActor")
graph(context)
EAL.save_loaded_asset(context, False)
EQS = "AIModuleToolset.EnvironmentQueryToolset"


def query(name, seen, nearest, farthest):
    """A grid of spots round the gunman, near first, whose view of the target is open (seen) or blocked."""
    path = "%s/%s" % (ROOT, name)
    if not EAL.does_asset_exist(path):
        tool(EQS, "CreateEnvironmentQuery", FolderPath={"path": ROOT}, AssetName=name)
    asset = unreal.load_asset(path)
    ref = {"refPath": asset.get_path_name()}
    for old in tool(EQS, "GetOptionGraphNodes", Query=ref):
        tool(EQS, "RemoveOption", Option=old)
    option = tool(EQS, "AddOption", Query=ref, GeneratorClass={"refPath": "/Script/AIModule.EnvQueryGenerator_SimpleGrid"})
    grid = unreal.load_object(None, tool(EQS, "GetGenerator", Option=option)["refPath"])
    set_values(grid, GridSize={"DefaultValue": 1100.0}, SpaceBetween={"DefaultValue": 110.0})

    def test(kind, **values):
        node = tool(EQS, "AddTest", Option=option, TestClass={"refPath": "/Script/AIModule.EnvQueryTest_" + kind})
        set_values(unreal.load_object(None, tool(EQS, "GetTestInstance", Test=node)["refPath"]), **values)

    target = cls("EQC_GunmanTarget").get_path_name()
    test("Distance", DistanceTo=target, TestPurpose="Filter", FilterType="Range",
         FloatValueMin={"DefaultValue": nearest}, FloatValueMax={"DefaultValue": farthest})
    test("Pathfinding", TestMode="PathExist", TestPurpose="Filter", BoolValue={"DefaultValue": True})
    # A line from a standing gunman's chest to the target. On the Camera channel, which enemies don't block: on Visibility
    # the gunman's own body counts as cover, and it hides behind itself.
    test("Trace", TraceData={"traceChannel": "TraceTypeQuery2", "serializedChannel": "ECC_Camera"}, Context=target, TestPurpose="Filter", BoolValue={"DefaultValue": not seen},
         ItemHeightOffset={"DefaultValue": 130.0}, ContextHeightOffset={"DefaultValue": 50.0})
    test("Distance", TestPurpose="Score", ScoringEquation="InverseLinear")
    return asset


cover = query("EQS_FindCover", seen=False, nearest=400.0, farthest=3500.0)
shoot = query("EQS_FindShootSpot", seen=True, nearest=600.0, farthest=2500.0)
close_in = query("EQS_CloseIn", seen=True, nearest=250.0, farthest=700.0)
for asset in (cover, shoot, close_in):
    EAL.save_loaded_asset(asset, False)

# ---------------------------------------------------------------------------------------------------------------------
step("StateTree tasks")
TASKS = {"STT_GunmanPatrol": [], "STT_GunmanReact": [], "STT_GunmanMove": [("Query", "EnvQuery Object Reference", "Input", True), ("Active", "Boolean", "Work", False)],
         "STT_GunmanShoot": [("Aiming", "Boolean", "Work", False)], "STT_GunmanThrow": [("Aiming", "Boolean", "Work", False)], "STT_GunmanRest": [], "STT_GunmanSearch": []}
for name, extra in TASKS.items():
    task = blueprint(name, "/Script/StateTreeModule.StateTreeTaskBlueprintBase")
    # A "Context" variable of the controller's type is filled in by the StateTree.
    variables(task, [("Brain", ROOT + "/BP_GunmanController.BP_GunmanController_C Object Reference", "Context", True)] + extra)
    if name == "STT_GunmanSearch":
        functions(task, "TurnBy")
    graph(task)
    EAL.save_loaded_asset(task, False)

# ---------------------------------------------------------------------------------------------------------------------
step("StateTree")
trees = unreal.get_editor_subsystem(unreal.StateTreeEditingSubsystem)
TREE = ROOT + "/ST_Gunman"
if EAL.does_asset_exist(TREE):
    tree = unreal.load_asset(TREE)
else:
    factory = unreal.StateTreeFactory()
    factory.set_editor_property("state_tree_schema_class", cls("/Script/GameplayStateTreeModule.StateTreeAIComponentSchema"))
    tree = unreal.AssetToolsHelpers.get_asset_tools().create_asset("ST_Gunman", ROOT, unreal.StateTree, factory)
data = trees.get_editor_data(tree)
schema = data.get_editor_property("schema")
set_values(schema, AIControllerClass=cls("BP_GunmanController").get_path_name(), ContextActorClass=cls("BP_Gunman").get_path_name())
for old in list(data.sub_trees):
    data.remove_sub_tree(old)
STATE, GROUP = unreal.StateTreeStateType.STATE, unreal.StateTreeStateType.GROUP
TICK, DONE = unreal.StateTreeTransitionTrigger.ON_TICK, unreal.StateTreeTransitionTrigger.ON_STATE_COMPLETED
GOTO = unreal.StateTreeTransitionType.GOTO_STATE
NO_TAG = unreal.GameplayTag()


def bind(node, target, source):
    # Fills a node's property from a variable of the gunman or its controller.
    spot = data.resolve_binding_path(node, target)
    options = [o for o in data.get_binding_options(spot, True, 3) if str(o.path) == source]
    if len(options) != 1:
        raise RuntimeError("no single source %s for %s: %s" % (source, target, [str(o.path) for o in data.get_binding_options(spot, True, 3)][:60]))
    data.set_binding(spot, options[0].binding_path, None)


def compare(node, variable, wanted):
    # A Bool Compare condition: the controller's variable is (or isn't) true.
    bind(node, "bLeft", variable)
    trees.set_node_instance_data(tree, node, with_text(trees.get_node_instance_data(tree, node), "(bLeft=False,bRight=%s)" % wanted))


def with_text(instanced, text):
    inner = instanced.get_value()
    inner.import_text(text)
    instanced.set_value(inner)
    return instanced


BOOL = unreal.find_object(None, "/Script/StateTreeModule.StateTreeCompareBoolCondition")


def only_if(state, variable, wanted=True):
    compare(state.add_enter_condition(BOOL), variable, wanted)


def leave_when(state, variable, wanted, target):
    transition = state.add_transition(TICK, GOTO, target, NO_TAG)
    compare(state.add_transition_condition(transition, BOOL), variable, wanted)


def then(state, target):
    state.add_transition(DONE, GOTO, target, NO_TAG)


root = data.add_sub_tree("Root", STATE)
fight = root.add_child_state("Fight", STATE)
react = fight.add_child_state("Spot you", STATE)
step_out = fight.add_child_state("Step out", STATE)
throwing = fight.add_child_state("Throw grenade", STATE)
shooting = fight.add_child_state("Shoot", STATE)
to_cover = fight.add_child_state("Take cover", STATE)
rest = fight.add_child_state("Reload and rest", STATE)
search = root.add_child_state("Search", STATE)
patrol = root.add_child_state("Patrol", STATE)

only_if(fight, "HasTarget")
only_if(search, "HasClue")
only_if(throwing, "CanThrow")
for state, task in ((react, "React"), (shooting, "Shoot"), (throwing, "Throw"), (rest, "Rest"), (search, "Search"), (patrol, "Patrol")):
    state.add_blueprint_task(cls("STT_Gunman" + task))
for state, wanted in ((step_out, "ShootQuery"), (to_cover, "CoverQuery")):
    bind(state.add_blueprint_task(cls("STT_GunmanMove")), "Query", wanted)
# The fight goes round: step out, shoot, take cover, rest, step out... Now and then it throws a grenade instead of shooting:
# the first transition whose state may be entered wins.
then(react, step_out)
then(step_out, throwing)
then(step_out, shooting)
then(throwing, to_cover)
then(shooting, to_cover)
then(to_cover, rest)
then(rest, step_out)
# Going back to Root picks again from the top: Fight if there is a target, Search if there is a clue, else Patrol.
leave_when(fight, "HasTarget", False, root)
leave_when(search, "HasTarget", True, root)
leave_when(patrol, "HasTarget", True, root)
leave_when(patrol, "HasClue", True, root)
then(search, root)
then(patrol, root)
trees.mark_as_modified(tree)
result = trees.compile_with_result(tree)
for message in result.messages:
    log("ST_Gunman: %s" % message.message)
if not result.success:
    raise RuntimeError("ST_Gunman doesn't compile")
EAL.save_loaded_asset(tree, False)

# ---------------------------------------------------------------------------------------------------------------------
step("put together")
tree_component = component(brain, "/Script/GameplayStateTreeModule.StateTreeAIComponent", "StateTree")
set_values(tree_component, StateTreeRef={"StateTree": {"refPath": tree.get_path_name()}})
unreal.BlueprintEditorLibrary.compile_blueprint(brain)
EAL.save_loaded_asset(brain, False)

# The same body set-up as the player's character: the gun's own Animation Blueprint animates it.
cdo = defaults(gunman, max_health=80.0, walk_speed=220.0, run_speed=450.0, xp_reward=15, ai_controller_class=brain.generated_class(),
    ReactSeconds=0.7, AimSeconds=0.4, BurstSeconds=0.8, RestSeconds=1.6, AimError=9.0, AimSettleSeconds=2.0, MaxShooters=2,
    ForgetSeconds=6.0, PatrolRadius=900.0, CampSeconds=7.0, GrenadeEvery=10.0, ThrowSpeed=throw_defaults.get_editor_property("throw_speed"), CoverQuery=cover, ShootQuery=shoot)
mesh = cdo.get_editor_property("mesh")
mesh.set_editor_property("skeletal_mesh_asset", unreal.load_asset("/Other5Characters/Mannequin/Meshes/SKM_Manny"))
mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
mesh.set_editor_property("anim_class", unreal.load_class(None, "/Other5Characters/Mannequin/Animations/ABP_Mannequin_Base1.ABP_Mannequin_Base1_C"))
mesh.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, -89.0))
mesh.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=270.0))
# It faces where it aims and walks any way, instead of turning to where it walks.
move = cdo.get_editor_property("character_movement")
move.set_editor_property("orient_rotation_to_movement", False)
move.set_editor_property("use_controller_desired_rotation", True)
unreal.BlueprintEditorLibrary.compile_blueprint(gunman)
EAL.save_loaded_asset(gunman, False)


def preset(name, gun, mesh_name, grenades=0, **values):
    # A kind of gunman: a child of BP_Gunman with another gun, body and settings. No new logic.
    bp = blueprint(name, "BP_Gunman")
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    kind = defaults(bp, **values)
    kind.get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", unreal.load_asset("/Other5Characters/Mannequin/Meshes/" + mesh_name))
    own_component(bp, unreal.Other5InventoryComponent).set_editor_properties(dict(starting_weapons=[gun], starting_grenades=grenades))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    EAL.save_loaded_asset(bp, False)


step("presets")
preset("BP_GunmanRifleman", rifle, "SKM_Manny", grenades=2)
preset("BP_GunmanRusher", shotgun, "SKM_Quinn", ShootQuery=close_in, max_health=60.0, run_speed=560.0, BurstSeconds=0.2, RestSeconds=0.8, AimSettleSeconds=1.0)
preset("BP_GunmanGuard", pistol, "SKM_Quinn", max_health=50.0, PatrolRadius=250.0, ReactSeconds=1.0, BurstSeconds=0.3, RestSeconds=2.0)
for name in ("BP_Gunman", "BP_GunmanRifleman", "BP_GunmanRusher", "BP_GunmanGuard"):
    log("%s carries %s" % (name, [w.get_name() for w in own_component(unreal.load_asset(ROOT + "/" + name), unreal.Other5InventoryComponent).get_editor_property("starting_weapons")]))
log("done")
