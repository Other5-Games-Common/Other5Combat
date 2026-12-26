# What the gunman lessons (Tools > Other5 Guides, Gameplay) do and check, step by step, in the learner's own creation.
#   Do it for me: Run Python "gunman_lessons.py" <creation folder> <step>
#   A step's check: BP_CheckGunmanLesson runs check(<creation folder>, <step>), which answers "" when the step is done and
#   otherwise says what is still missing.
# Editor only, and only what every Creator's project has: no plugin to turn on. Assets are found by name in the
# creation's folder; a step makes what is missing and leaves the learner's other work alone.
import json
import re
import sys

import unreal

ENEMIES = "/Other5Combat/Enemies"
DSL = "BlueprintToolsets.BlueprintDslToolset"
EQS = "AIModuleToolset.EnvironmentQueryToolset"
STATE = unreal.StateTreeStateType.STATE
TICK, DONE = unreal.StateTreeTransitionTrigger.ON_TICK, unreal.StateTreeTransitionTrigger.ON_STATE_COMPLETED
GUARD, BRAIN, TREE = "BP_MyGuard", "BP_MyGuardBrain", "ST_MyGuard"
MOVE, DELAY, BOOL = "/Script/GameplayStateTreeModule.StateTreeMoveToTask", "/Script/StateTreeModule.StateTreeDelayTask", "/Script/StateTreeModule.StateTreeCompareBoolCondition"


# ---- Finding and making things --------------------------------------------------------------------------------------
def find(folder, name):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for data in registry.get_assets_by_path(folder, True):
        if str(data.asset_name).lower() == name.lower():
            return data.get_asset()
    return None


def need(folder, name):
    found = find(folder, name)
    if found is None:
        raise RuntimeError("%s isn't in %s yet: do the earlier steps first" % (name, folder))
    return found


def tool(toolset, name, **arguments):
    result = unreal.ToolsetRegistry.execute_tool(toolset, name, json.dumps(arguments))
    if result.get_editor_property("error"):
        raise RuntimeError("%s: %s" % (name, result.get_editor_property("error")))
    return json.loads(result.get_editor_property("value") or "{}").get("returnValue")


def set_values(obj, **values):
    tool("EditorToolset.ObjectToolset", "SetProperties", Instance={"refPath": obj.get_path_name()}, Values=json.dumps(values))


def make(folder, name, asset_class, factory):
    return find(folder, name) or unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, asset_class, factory)


def blueprint(folder, name, parent):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent)
    return make(folder, name, unreal.Blueprint, factory)


def class_path(asset):
    return asset.get_path_name() + "_C"


def finish(*assets):
    for asset in assets:
        if isinstance(asset, unreal.Blueprint):
            unreal.BlueprintEditorLibrary.compile_blueprint(asset)
        unreal.EditorAssetLibrary.save_loaded_asset(asset, False)


def show(asset):
    unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([asset])


def variables(bp, *rows):
    # (name, type, category, editable on each placed one)
    have = [str(n) for n in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]
    for name, kind, category, editable in rows:
        if name not in have:
            unreal.BlueprintToolset.add_variable(bp, name, kind)
            unreal.BlueprintToolset.set_variable_category(bp, name, category)
            unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, name, editable)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)


def graph(bp, text):
    tool(DSL, "Write", AssetPath=bp.get_path_name(), Dsl=text.strip())
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)


def component(bp, kind, add_as=None):
    # The Blueprint's component of a class; add_as: added under that name when there is none.
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
    for handle in handles:
        found = lib.get_object_for_blueprint(lib.get_data(handle), bp)
        if isinstance(found, kind):
            return found
    if not add_as:
        return None
    handle, reason = subsystem.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=kind.static_class(), blueprint_context=bp))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("couldn't add %s: %s" % (add_as, reason))
    subsystem.rename_subobject(handle, unreal.Text(add_as))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    return component(bp, kind)


# ---- Lessons 1 and 2: the finished gunmen, and one of your own ------------------------------------------------------
def editor_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def level_actors(kind):
    return [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if unreal.MathLibrary.class_is_child_of(a.get_class(), kind)]


def in_front(distance, side=0.0, up=0.0):
    # A spot in front of the first Player Start, and the way back to it.
    starts = level_actors(unreal.PlayerStart)
    base = starts[0].get_actor_transform() if starts else unreal.Transform()
    yaw = base.rotation.rotator().yaw
    spot = unreal.MathLibrary.transform_location(base, unreal.Vector(distance, side, up))
    return spot, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw + 180.0)


def place(kind, distance, side=0.0, up=0.0, turn=0.0, scale=None):
    spot, back = in_front(distance, side, up)
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(kind, spot, unreal.Rotator(roll=0.0, pitch=0.0, yaw=back.yaw + turn))
    if scale:
        actor.set_actor_scale3d(scale)
    return actor


def walkable(folder):
    volumes = level_actors(unreal.NavMeshBoundsVolume)
    volume = volumes[0] if volumes else place(unreal.NavMeshBoundsVolume, 0.0)
    volume.set_actor_location(unreal.Vector(0.0, 0.0, 200.0), False, False)
    volume.set_actor_rotation(unreal.Rotator(), False)
    volume.set_actor_scale3d(unreal.Vector(50.0, 50.0, 10.0))


def is_walkable(folder):
    volumes = level_actors(unreal.NavMeshBoundsVolume)
    if not volumes:
        return "Your map has no Nav Mesh Bounds Volume yet."
    big = max(v.get_actor_bounds(False)[1].x for v in volumes)
    return "" if big >= 1000.0 else "The Nav Mesh Bounds Volume is too small: set its Scale (in Details) to 50, 50, 10."


def cover_blocks(folder):
    cube = unreal.load_asset("/Engine/BasicShapes/Cube")
    for distance, side in ((500.0, -350.0), (900.0, 450.0), (1500.0, -500.0), (1700.0, 250.0), (2200.0, -150.0), (2300.0, 700.0)):
        block = place(unreal.StaticMeshActor, distance, side, 40.0, scale=unreal.Vector(0.5, 2.5, 2.5))
        block.static_mesh_component.set_editor_property("static_mesh", cube)
        block.set_actor_label("Cover")


def enemy_class(name):
    return unreal.load_class(None, "%s/%s.%s_C" % (ENEMIES, name, name))


def gunmen(folder):
    place(enemy_class("BP_GunmanRifleman"), 1800.0, -350.0)
    place(enemy_class("BP_GunmanRusher"), 2000.0, 450.0)


def has_placed(folder, name):
    bp = find(folder, name)
    if bp is None:
        return "Make %s first." % name
    return "" if level_actors(unreal.load_class(None, class_path(bp))) else "Drag %s from the Content Browser into the level." % name


def place_mine(folder, name, distance, side=0.0, turn=0.0, up=0.0):
    place(need(folder, name).generated_class(), distance, side, up, turn)


def mine_differs(folder, what):
    # Whether BP_MyGunman differs from the Rifleman it is made from: any change the learner likes counts.
    mine = find(folder, "BP_MyGunman")
    if mine is None:
        return "Make BP_MyGunman first."
    a, b = unreal.get_default_object(mine.generated_class()), unreal.get_default_object(enemy_class("BP_GunmanRifleman"))
    if what == "body":
        same = a.get_editor_property("mesh").get_editor_property("skeletal_mesh_asset") == b.get_editor_property("mesh").get_editor_property("skeletal_mesh_asset")
        return "BP_MyGunman still wears the Rifleman's body: pick another Skeletal Mesh Asset on its Mesh." if same else ""
    if what == "gun":
        parent = unreal.load_asset(ENEMIES + "/BP_GunmanRifleman")
        guns = [list(component(bp, unreal.Other5InventoryComponent).get_editor_property("starting_weapons")) for bp in (mine, parent)]
        return "BP_MyGunman still carries the Rifleman's gun: change Starting Weapons on its Inventory." if guns[0] == guns[1] else ""
    if what == "grenades":
        count = component(mine, unreal.Other5InventoryComponent).get_editor_property("starting_grenades")
        return "BP_MyGunman still carries the Rifleman's 2 grenades: change Starting Grenades on its Inventory." if count == 2 else ""
    names = ("ReactSeconds", "AimSeconds", "BurstSeconds", "RestSeconds", "AimError", "AimSettleSeconds", "MaxShooters", "ForgetSeconds", "PatrolRadius", "CampSeconds", "GrenadeEvery", "max_health", "walk_speed", "run_speed")
    same = all(a.get_editor_property(n) == b.get_editor_property(n) for n in names)
    return "All of BP_MyGunman's numbers are still the Rifleman's: change one under Gunman." if same else ""


def my_body(folder):
    mine = need(folder, "BP_MyGunman")
    unreal.get_default_object(mine.generated_class()).get_editor_property("mesh").set_editor_property("skeletal_mesh_asset", unreal.load_asset("/Other5Characters/Mannequin/Meshes/SKM_Quinn"))
    finish(mine)
    show(mine)


def gideon(folder):
    mesh, retargeter = unreal.load_asset("/Other5Gideon/Characters/Heroes/Gideon/Meshes/Gideon"), unreal.load_asset("/Other5Gideon/Rigs/RTG_Mannequin_Gideon")
    if mesh is None or retargeter is None:
        raise RuntimeError("Gideon isn't in this project yet: in the Other5 Launcher open CREATE and press INSTALL next to Other5Gideon")
    mine = need(folder, "BP_MyGunman")
    skin = unreal.Other5CharacterSkin()
    skin.set_editor_property("display_name", "Gideon")
    skin.set_editor_property("retargeted_mesh", mesh)
    skin.set_editor_property("retargeter", retargeter)
    component(mine, unreal.Other5CharacterSkins).set_editor_property("skins", [skin])
    finish(mine)
    show(mine)


def my_gun(folder):
    mine = need(folder, "BP_MyGunman")
    component(mine, unreal.Other5InventoryComponent).set_editor_property("starting_weapons", [unreal.load_asset(ENEMIES + "/DA_EnemyShotgun")])
    finish(mine)
    show(mine)


def my_grenades(folder):
    mine = need(folder, "BP_MyGunman")
    component(mine, unreal.Other5InventoryComponent).set_editor_property("starting_grenades", 3)
    finish(mine)
    show(mine)


def my_numbers(folder):
    mine = need(folder, "BP_MyGunman")
    unreal.get_default_object(mine.generated_class()).set_editor_properties(dict(ReactSeconds=0.4, RestSeconds=0.8, max_health=150.0))
    finish(mine)
    show(mine)


def connect(folder):
    guard, brain = need(folder, GUARD), need(folder, BRAIN)
    unreal.get_default_object(guard.generated_class()).set_editor_property("ai_controller_class", brain.generated_class())
    finish(guard)
    show(guard)


def is_connected(folder):
    guard, brain = find(folder, GUARD), find(folder, BRAIN)
    if guard is None or brain is None:
        return "Do the earlier steps first."
    has = unreal.get_default_object(guard.generated_class()).get_editor_property("ai_controller_class")
    return "" if has == brain.generated_class() else "In %s's Class Defaults, set AI Controller Class to %s." % (GUARD, BRAIN)


# ---- Lesson 3: eyes and ears ----------------------------------------------------------------------------------------
def eyes(folder):
    brain = need(folder, BRAIN)
    senses = component(brain, unreal.AIPerceptionComponent, "AIPerception")
    sense(senses, unreal.AISenseConfig_Sight, sight_radius=2500.0, lose_sight_radius=3000.0, peripheral_vision_angle_degrees=60.0)
    finish(brain)
    show(brain)


def ears(folder):
    brain = need(folder, BRAIN)
    senses = component(brain, unreal.AIPerceptionComponent, "AIPerception")
    sense(senses, unreal.AISenseConfig_Hearing, hearing_range=2500.0)
    finish(brain)
    show(brain)


def sense(senses, kind, **values):
    configs = [c for c in senses.get_editor_property("senses_config") if c is not None]
    config = next((c for c in configs if isinstance(c, kind)), None)
    if config is None:
        config = unreal.new_object(kind, outer=senses)
        configs.append(config)
    everyone = unreal.AISenseAffiliationFilter(detect_enemies=True, detect_neutrals=True, detect_friendlies=True)
    config.set_editor_properties(dict(values, detection_by_affiliation=everyone))
    senses.set_editor_property("senses_config", configs)


def has_sense(folder, kind, name):
    brain = find(folder, BRAIN)
    senses = component(brain, unreal.AIPerceptionComponent) if brain else None
    if senses is None:
        return "Add an AI Perception component to %s." % BRAIN
    config = next((c for c in senses.get_editor_property("senses_config") if isinstance(c, kind)), None)
    if config is None:
        return "In AI Perception's Senses Config, add an %s config." % name
    if not config.get_editor_property("detection_by_affiliation").get_editor_property("detect_neutrals"):
        return "Under the %s config's Detection by Affiliation, tick Detect Neutrals." % name
    return ""


NOTICE = """
(event `self.{senses}.OnTargetPerceptionUpdated`
  (params (Actor) (Stimulus))
  ; Something changed: it now senses this actor, or it has just lost it. Only players matter.
  (bind _pawn (cast `Pawn` Actor))
  (bind (_age _expires _strength _where _from _tag _sensed) (break `AIStimulus` Stimulus))
  (if (`Pawn.IsPlayerControlled` _pawn)
{body}))
"""
TURN = """    ; Sensed: turn to face it. Lost: stop looking.
    (if _sensed
      (`AIController.K2_SetFocus` self _pawn)
     (else
      (`AIController.K2_ClearFocus` self)))"""
REMEMBER = """    ; Remember who, where, and whether it can see them right now. A sound from behind a wall is only a clue.
    (set `self.Target` _pawn)
    (set `self.LastKnown` _where)
    (set `self.HasClue` true)
    (set `self.SeesYou` (and _sensed (`self.LineOfSightTo` _pawn)))
    (if (`self.SeesYou`)
      (`AIController.K2_SetFocus` self _pawn)
     (else
      (`AIController.K2_ClearFocus` self)))"""


def notice(folder, body):
    brain = need(folder, BRAIN)
    name = component(brain, unreal.AIPerceptionComponent, "AIPerception").get_name().replace("_GEN_VARIABLE", "")
    graph(brain, NOTICE.format(senses=name, body=body))
    finish(brain)
    show(brain)


def creaky_floor(folder):
    floor = blueprint(folder, "BP_CreakyFloor", unreal.Actor)
    box = component(floor, unreal.BoxComponent, "Box")
    box.set_editor_property("box_extent", unreal.Vector(100.0, 100.0, 50.0))
    box.set_editor_property("hidden_in_game", False)
    graph(floor, """
(event `self.ReceiveActorBeginOverlap`
  (params (OtherActor))
  ; Someone stepped on it: make a noise that enemies can hear.
  (`AISense_Hearing.ReportNoiseEvent` (`Actor.K2_GetActorLocation` OtherActor) 1.0 OtherActor))""")
    finish(floor)
    show(floor)


# ---- Lesson 4: deciding ---------------------------------------------------------------------------------------------
def memory(folder):
    brain = need(folder, BRAIN)
    variables(brain, ("Target", "Actor Object Reference", "Memory", False), ("LastKnown", "Vector", "Memory", False),
              ("SeesYou", "Boolean", "Memory", False), ("HasClue", "Boolean", "Memory", False),
              ("Home", "Vector", "Memory", False), ("PatrolSpot", "Vector", "Memory", False))
    finish(brain)
    show(brain)


def patrol_point(folder):
    guard = need(folder, GUARD)
    variables(guard, ("PatrolPoint", "Vector", "Guard", True))
    unreal.get_default_object(guard.generated_class()).set_editor_property("PatrolPoint", unreal.Vector(800.0, 0.0, 0.0))
    finish(guard)
    show(guard)


def remember_home(folder):
    guard, brain = need(folder, GUARD), need(folder, BRAIN)
    graph(brain, """
(event `self.ReceivePossess`
  (params (PossessedPawn))
  ; Where it started is home. Its patrol point is measured from there.
  (bind _guard (cast `%s` PossessedPawn))
  (set `self.Home` (`Actor.K2_GetActorLocation` _guard))
  (set `self.PatrolSpot` (`KismetMathLibrary.TransformLocation` (`Actor.GetTransform` _guard) (`%s.PatrolPoint` _guard))))""" % (guard.get_path_name().split(".")[0], guard.get_path_name().split(".")[0]))
    finish(brain)
    show(brain)


def node_id(node):
    # A task or condition keeps its id to itself, except in its text.
    return unreal.GuidLibrary.parse_string_to_guid(re.search(r"(?<!\w)ID=([0-9A-F]{32})", node.export_text()).group(1))[0]


class Tree:
    """The learner's StateTree. A state is changed by name, so the ones the learner added stay as they are."""

    def __init__(self, folder):
        self.folder = folder
        self.edit = unreal.get_editor_subsystem(unreal.StateTreeEditingSubsystem)
        self.asset = find(folder, TREE)
        if self.asset is None:
            factory = unreal.StateTreeFactory()
            factory.set_editor_property("state_tree_schema_class", unreal.load_class(None, "/Script/GameplayStateTreeModule.StateTreeAIComponentSchema"))
            self.asset = make(folder, TREE, unreal.StateTree, factory)
        self.data = self.edit.get_editor_data(self.asset)
        set_values(self.data.get_editor_property("schema"), AIControllerClass=class_path(need(folder, BRAIN)), ContextActorClass=class_path(need(folder, GUARD)))
        roots = list(self.data.sub_trees)
        self.root = roots[0] if roots else self.data.add_sub_tree("Root", STATE)

    def find(self, name):
        return next((s for s in self.edit.get_states(self.asset) if str(s.get_editor_property("name")).lower() == name.lower()), None)

    def state(self, name, parent=None):
        # The state, made if missing, with its tasks, conditions and transitions cleared to be set again.
        found = self.find(name) or (parent or self.root).add_child_state(name, STATE)
        for node in list(found.tasks):
            found.remove_task(node_id(node))
        for node in list(found.enter_conditions):
            found.remove_enter_condition(node_id(node))
        for transition in list(found.transitions):
            found.remove_transition(transition.id)
        return found

    def bind(self, node, target, source):
        spot = self.data.resolve_binding_path(node, target)
        options = [o for o in self.data.get_binding_options(spot, True, 3) if str(o.path) == source]
        if len(options) != 1:
            raise RuntimeError("no single source %s for %s" % (source, target))
        self.data.set_binding(spot, options[0].binding_path, None)

    def values(self, node, text):
        instanced = self.edit.get_node_instance_data(self.asset, node)
        inner = instanced.get_value()
        inner.import_text(text)
        instanced.set_value(inner)
        self.edit.set_node_instance_data(self.asset, node, instanced)

    def is_true(self, node, variable):
        self.bind(node, "bLeft", variable)
        self.values(node, "(bLeft=False,bRight=True)")

    def only_if(self, state, variable):
        self.is_true(state.add_enter_condition(unreal.find_object(None, BOOL)), variable)

    def leave_when(self, state, variable):
        transition = state.add_transition(TICK, unreal.StateTreeTransitionType.GOTO_STATE, self.root, unreal.GameplayTag())
        self.is_true(state.add_transition_condition(transition, unreal.find_object(None, BOOL)), variable)

    def then(self, state, target):
        state.add_transition(DONE, unreal.StateTreeTransitionType.GOTO_STATE, target, unreal.GameplayTag())

    def move(self, state, variable):
        self.bind(state.add_task(unreal.find_object(None, MOVE)), "Destination", variable)

    def wait(self, state, seconds):
        self.values(state.add_task(unreal.find_object(None, DELAY)), "(Duration=%s)" % seconds)

    def task(self, state, name):
        state.add_blueprint_task(need(self.folder, name).generated_class())

    def first(self, *states):
        for index, state in enumerate(states):
            self.root.move_child_state(state, index)

    def done(self):
        self.edit.mark_as_modified(self.asset)
        result = self.edit.compile_with_result(self.asset)
        if not result.success:
            raise RuntimeError("%s doesn't compile: %s" % (TREE, [str(m.message) for m in result.messages]))
        finish(self.asset)
        show(self.asset)


def new_tree(folder):
    Tree(folder).done()


def patrol_out(folder):
    t = Tree(folder)
    out = t.state("Walk out", t.find("Patrol") or t.state("Patrol"))
    t.move(out, "PatrolSpot")
    t.done()


def patrol(folder):
    t = Tree(folder)
    walk = t.state("Patrol")
    out, there, home, at_home = [t.state(n, walk) for n in ("Walk out", "Wait there", "Walk home", "Wait at home")]
    t.move(out, "PatrolSpot")
    t.wait(there, 2.0)
    t.move(home, "Home")
    t.wait(at_home, 2.0)
    t.then(out, there)
    t.then(there, home)
    t.then(home, at_home)
    t.then(at_home, t.root)
    if t.find("Investigate"):
        t.leave_when(walk, "HasClue")
    if t.find("Fight"):
        t.leave_when(walk, "SeesYou")
    t.done()


def use_tree(folder):
    brain, tree = need(folder, BRAIN), need(folder, TREE)
    runner = component(brain, unreal.StateTreeAIComponent, "StateTree")
    set_values(runner, StateTreeRef={"StateTree": {"refPath": tree.get_path_name()}})
    finish(brain)
    show(brain)


def forget_clue(folder):
    brain = need(folder, BRAIN)
    task = blueprint(folder, "STT_ForgetClue", unreal.StateTreeTaskBlueprintBase)
    variables(task, ("Brain", brain_type(brain), "Context", True))
    graph(task, """
(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Nobody here. Forget about it, and say this task is finished.
  (set `%s.HasClue` (`self.Brain`) false)
  (`self.FinishTask` true))""" % brain.get_path_name().split(".")[0])
    finish(task)
    show(task)


def brain_type(brain):
    return class_path(brain) + " Object Reference"


def investigate(folder):
    t = Tree(folder)
    look = t.state("Investigate")
    go, around, forget = [t.state(n, look) for n in ("Go and look", "Look round", "Forget it")]
    t.only_if(look, "HasClue")
    t.move(go, "LastKnown")
    t.wait(around, 2.0)
    t.task(forget, "STT_ForgetClue")
    t.then(go, around)
    t.then(around, forget)
    t.then(forget, t.root)
    if t.find("Fight"):
        t.leave_when(look, "SeesYou")
    t.first(look)
    t.leave_when(t.find("Patrol"), "HasClue")
    t.done()


def fight(folder):
    t = Tree(folder)
    fighting = t.state("Fight")
    watch = t.state("Watch you", fighting)
    t.only_if(fighting, "SeesYou")
    t.wait(watch, 0.7)
    t.then(watch, t.root)
    t.first(fighting)
    for name in ("Investigate", "Patrol"):
        t.leave_when(t.find(name), "SeesYou")
    t.done()


# ---- Lesson 5: shooting ---------------------------------------------------------------------------------------------
def shoot_task(folder):
    guard = need(folder, GUARD)
    task = blueprint(folder, "STT_MyShoot", unreal.StateTreeTaskBlueprintBase)
    variables(task, ("Guard", class_path(guard) + " Object Reference", "Context", True))
    graph(task, """
(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Hold the trigger for one short burst, then say this task is finished.
  (`/Other5Combat/Enemies/BP_Gunman.StartFiring` (`self.Guard`))
  (`KismetSystemLibrary.Delay` (`/Other5Combat/Enemies/BP_Gunman.BurstSeconds` (`self.Guard`)))
  (`self.FinishTask` true))

(event `self.ReceiveExitState`
  (params (Transition))
  ; However this ended, let go of the trigger.
  (if (`KismetSystemLibrary.IsValid` (`self.Guard`))
    (`/Other5Combat/Enemies/BP_Gunman.StopFiring` (`self.Guard`))))""")
    finish(task)
    show(task)


def shoot(folder):
    t = Tree(folder)
    fighting = t.find("Fight")
    shooting = t.state("Shoot", fighting)
    t.task(shooting, "STT_MyShoot")
    watch = t.state("Watch you")
    t.wait(watch, 0.7)
    t.then(watch, shooting)
    t.then(shooting, t.root)
    t.done()


def reload_task(folder):
    guard = need(folder, GUARD)
    task = blueprint(folder, "STT_MyReload", unreal.StateTreeTaskBlueprintBase)
    variables(task, ("Guard", class_path(guard) + " Object Reference", "Context", True))
    graph(task, """
(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Reload and catch its breath: the player's chance.
  (`/Other5Combat/Enemies/BP_Gunman.Reload` (`self.Guard`))
  (`KismetSystemLibrary.Delay` (`/Other5Combat/Enemies/BP_Gunman.RestSeconds` (`self.Guard`)))
  (`self.FinishTask` true))""")
    finish(task)
    show(task)


def reload(folder):
    t = Tree(folder)
    resting = t.state("Reload and rest", t.find("Fight"))
    t.task(resting, "STT_MyReload")
    t.then(resting, t.root)
    shooting = t.state("Shoot")
    t.task(shooting, "STT_MyShoot")
    t.then(shooting, resting)
    t.done()


def know_when_won(folder):
    brain = need(folder, BRAIN)
    graph(brain, """
(event `self.ReceiveTick`
  (params (DeltaSeconds))
  ; Its target is dead or gone: stop fighting, and forget the clue too.
  (if (and (`self.SeesYou`) (<= (`Other5CombatLibrary.GetHealth` (`self.Target`)) 0.0))
    (set `self.SeesYou` false)
    (set `self.HasClue` false)
    (`AIController.K2_ClearFocus` self)))""")
    finish(brain)
    show(brain)


# ---- Lesson 6: cover ------------------------------------------------------------------------------------------------
def cover_context(folder):
    brain = need(folder, BRAIN)
    context = blueprint(folder, "EQC_MyTarget", unreal.EnvQueryContext_BlueprintBase)
    unreal.BlueprintToolset.add_function_graph(context, "ProvideSingleActor", None)
    path = brain.get_path_name().split(".")[0]
    graph(context, """
(fn `ProvideSingleActor`
  ; The question is asked by the guard's body. Its brain knows who it is fighting.
  (bind (_brain _ok) (cast `%s` (`Pawn.GetController` (cast `Pawn` QuerierActor :!pure true)) :!pure true))
  (return (`%s.Target` _brain)))""" % (path, path))
    finish(context)
    show(context)


def cover_query(folder, stage):
    # stage 1: the grid; 2: hidden from you; 3: somewhere it can walk to; 4: the nearest one.
    query = find(folder, "EQS_MyCover")
    if query is None:
        tool(EQS, "CreateEnvironmentQuery", FolderPath={"path": folder}, AssetName="EQS_MyCover")
        query = need(folder, "EQS_MyCover")
    ref = {"refPath": query.get_path_name()}
    for old in tool(EQS, "GetOptionGraphNodes", Query=ref):
        tool(EQS, "RemoveOption", Option=old)
    option = tool(EQS, "AddOption", Query=ref, GeneratorClass={"refPath": "/Script/AIModule.EnvQueryGenerator_SimpleGrid"})
    set_values(unreal.load_object(None, tool(EQS, "GetGenerator", Option=option)["refPath"]), GridSize={"DefaultValue": 1000.0}, SpaceBetween={"DefaultValue": 100.0})

    def test(kind, **values):
        node = tool(EQS, "AddTest", Option=option, TestClass={"refPath": "/Script/AIModule.EnvQueryTest_" + kind})
        set_values(unreal.load_object(None, tool(EQS, "GetTestInstance", Test=node)["refPath"]), **values)

    if stage >= 2:
        test("Trace", TraceData={"traceChannel": "TraceTypeQuery2", "serializedChannel": "ECC_Camera"}, Context=class_path(need(folder, "EQC_MyTarget")),
             TestPurpose="Filter", BoolValue={"DefaultValue": True}, ItemHeightOffset={"DefaultValue": 130.0}, ContextHeightOffset={"DefaultValue": 50.0})
    if stage >= 3:
        test("Pathfinding", TestMode="PathExist", TestPurpose="Filter", BoolValue={"DefaultValue": True})
    if stage >= 4:
        test("Distance", TestPurpose="Score", ScoringEquation="InverseLinear")
    finish(query)
    show(query)


def cover_tests(folder):
    query = find(folder, "EQS_MyCover")
    if query is None:
        return None
    options = tool(EQS, "GetOptionGraphNodes", Query={"refPath": query.get_path_name()})
    return [unreal.load_object(None, tool(EQS, "GetTestInstance", Test=n)["refPath"]) for o in options for n in tool(EQS, "GetTestGraphNodes", Option=o)]


def has_cover_test(folder, kind, missing):
    tests = cover_tests(folder)
    if tests is None:
        return "Make the Environment Query EQS_MyCover first."
    found = next((t for t in tests if t.get_class().get_name() == "EnvQueryTest_" + kind), None)
    if found is None:
        return missing
    if kind == "Trace":
        values = json.loads(tool("EditorToolset.ObjectToolset", "GetProperties", Instance={"refPath": found.get_path_name()}, Properties=["Context", "TraceData"]))
        if "EQC_MyTarget" not in json.dumps(values):
            return "In the Trace test, set Context to EQC_MyTarget."
        if "ECC_Camera" not in json.dumps(values):
            return "In the Trace test, set Trace Channel to Camera (on Visibility, the guard hides behind itself)."
    return ""


def cover_task(folder):
    guard, query = need(folder, GUARD), need(folder, "EQS_MyCover")
    task = blueprint(folder, "STT_MyTakeCover", unreal.StateTreeTaskBlueprintBase)
    variables(task, ("Guard", class_path(guard) + " Object Reference", "Context", True))
    graph(task, """
(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Ask the query for a spot. The answer comes a moment later, to the CoverFound event.
  (bind _query (`EnvQueryManager.RunEQSQuery` "%s" (`self.Guard`) "SingleResult"))
  (add `EnvQueryInstanceBlueprintWrapper.OnQueryFinishedEvent` _query (delegate `CoverFound`)))

(event `CoverFound`
  (params (QueryInstance :type "EnvQueryInstanceBlueprintWrapper Object Reference") (QueryStatus :type "EEnvQueryStatus Enum"))
  ; Run there. No cover anywhere near: carry on from here.
  (bind (_spots _found) (`EnvQueryInstanceBlueprintWrapper.GetQueryResultsAsLocations` QueryInstance))
  (if _found
    (`/Other5Combat/Enemies/BP_Gunman.SetRunning` (`self.Guard`) true)
    (`|AIMoveTo` :`Pawn` (`self.Guard`) :`Destination` (`KismetArrayLibrary.Array_Get` _spots 0) :`AcceptanceRadius` 40.0
      (:`then`)
      (:`OnSuccess` (`self.FinishTask` true))
      (:`OnFail` (`self.FinishTask` false)))
   (else
    (`self.FinishTask` false))))

(event `self.ReceiveExitState`
  (params (Transition))
  (if (`KismetSystemLibrary.IsValid` (`self.Guard`))
    (`/Other5Combat/Enemies/BP_Gunman.SetRunning` (`self.Guard`) false)))""" % query.get_path_name())
    finish(task)
    show(task)
    finish(task)  # opening it refreshes the CoverFound event, which counts as a change


def cover(folder):
    t = Tree(folder)
    hide = t.state("Take cover", t.find("Fight"))
    t.task(hide, "STT_MyTakeCover")
    t.then(hide, t.find("Reload and rest"))
    shooting = t.state("Shoot")
    t.task(shooting, "STT_MyShoot")
    t.then(shooting, hide)
    t.done()


# ---- Checks of the tree ---------------------------------------------------------------------------------------------
def has_variables(folder, asset, *names):
    bp = find(folder, asset)
    if bp is None:
        return "Do the earlier steps first."
    have = [str(n) for n in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]
    missing = [n for n in names if n not in have]
    return "%s has no variable called %s yet." % (asset, missing[0]) if missing else ""


def tree_has(folder, *wanted):
    """wanted: (state, its parent, part of its task's name, what its task or conditions read, the state it goes on to)."""
    tree = find(folder, TREE)
    if tree is None:
        return "Make the StateTree %s first." % TREE
    edit = unreal.get_editor_subsystem(unreal.StateTreeEditingSubsystem)
    data = edit.get_editor_data(tree)
    states = {str(s.get_editor_property("name")).lower(): s for s in edit.get_states(tree)}
    reads = " ".join(b.export_text() if hasattr(b, "export_text") else str(b) for b in data.get_bindings())
    for name, parent, task, variable, goes_to in wanted:
        state = states.get(name.lower())
        if state is None:
            return "%s has no state called %s yet." % (TREE, name)
        above = state.get_editor_property("parent")
        if parent and (above is None or str(above.get_editor_property("name")).lower() != parent.lower()):
            return "Drag %s onto %s, so it sits inside it." % (name, parent)
        nodes = " ".join(n.export_text() for n in list(state.tasks))
        if task and task not in nodes:
            return "Give the state %s its task." % name
        if variable and variable not in reads:
            return "Nothing in %s reads %s yet: use the drop-down at the right of the value to pick it." % (TREE, variable)
        going = [t.export_text() for t in list(state.transitions)]
        if goes_to and not any('Name="%s"' % goes_to.lower() in t.lower().replace('name="', 'Name="') for t in going):
            return "Give %s a transition to %s." % (name, goes_to)
    return ""


def runs_tree(folder):
    brain = find(folder, BRAIN)
    runner = component(brain, unreal.StateTreeAIComponent) if brain else None
    if runner is None:
        return "Add a StateTree AI component to %s." % BRAIN
    values = tool("EditorToolset.ObjectToolset", "GetProperties", Instance={"refPath": runner.get_path_name()}, Properties=["StateTreeRef"])
    return "" if TREE.lower() in json.dumps(values).lower() else "Set the StateTree AI component's State Tree to %s." % TREE


STEPS = {
    # step: (do it for me, what is still missing)
    "walkable": (walkable, is_walkable),
    "cover_blocks": (cover_blocks, None),
    "gunmen": (gunmen, None),
    "place_gunman": (lambda f: place_mine(f, "BP_MyGunman", 1500.0), lambda f: has_placed(f, "BP_MyGunman")),
    "body": (my_body, lambda f: mine_differs(f, "body")),
    "gideon": (gideon, None),
    "gun": (my_gun, lambda f: mine_differs(f, "gun")),
    "grenades": (my_grenades, lambda f: mine_differs(f, "grenades")),
    "numbers": (my_numbers, lambda f: mine_differs(f, "numbers")),
    "connect": (connect, is_connected),
    "place_guard": (lambda f: place_mine(f, GUARD, 1300.0), lambda f: has_placed(f, GUARD)),
    "place_floor": (lambda f: place_mine(f, "BP_CreakyFloor", 300.0, 250.0, 0.0, -50.0), lambda f: has_placed(f, "BP_CreakyFloor")),
    "eyes": (eyes, lambda f: has_sense(f, unreal.AISenseConfig_Sight, "AI Sight")),
    "turn": (lambda f: notice(f, TURN), None),
    "ears": (ears, lambda f: has_sense(f, unreal.AISenseConfig_Hearing, "AI Hearing")),
    "creaky_floor": (creaky_floor, None),
    "memory": (memory, lambda f: has_variables(f, BRAIN, "Target", "LastKnown", "SeesYou", "HasClue", "Home", "PatrolSpot")),
    "remember": (lambda f: notice(f, REMEMBER), None),
    "patrol_point": (patrol_point, lambda f: has_variables(f, GUARD, "PatrolPoint")),
    "remember_home": (remember_home, None),
    "new_tree": (new_tree, lambda f: tree_has(f)),
    "patrol_out": (patrol_out, lambda f: tree_has(f, ("Walk out", "Patrol", "MoveTo", "PatrolSpot", None))),
    "patrol": (patrol, lambda f: tree_has(f, ("Walk out", "Patrol", "MoveTo", "PatrolSpot", "Wait there"), ("Wait there", "Patrol", "Delay", None, "Walk home"),
                                          ("Walk home", "Patrol", "MoveTo", "Home", "Wait at home"), ("Wait at home", "Patrol", "Delay", None, "Root"))),
    "use_tree": (use_tree, runs_tree),
    "forget_clue": (forget_clue, lambda f: has_variables(f, "STT_ForgetClue", "Brain")),
    "investigate": (investigate, lambda f: tree_has(f, ("Go and look", "Investigate", "MoveTo", "LastKnown", "Look round"), ("Look round", "Investigate", "Delay", None, "Forget it"),
                                                    ("Forget it", "Investigate", "STT_ForgetClue", None, "Root"), ("Patrol", None, None, "HasClue", "Root"))),
    "fight": (fight, lambda f: tree_has(f, ("Watch you", "Fight", "Delay", "SeesYou", None), ("Investigate", None, None, None, "Root"), ("Patrol", None, None, None, "Root"))),
    "shoot_task": (shoot_task, lambda f: has_variables(f, "STT_MyShoot", "Guard")),
    "shoot": (shoot, lambda f: tree_has(f, ("Watch you", "Fight", "Delay", None, "Shoot"), ("Shoot", "Fight", "STT_MyShoot", None, None))),
    "reload_task": (reload_task, lambda f: has_variables(f, "STT_MyReload", "Guard")),
    "reload": (reload, lambda f: tree_has(f, ("Shoot", "Fight", "STT_MyShoot", None, None), ("Reload and rest", "Fight", "STT_MyReload", None, "Root"))),
    "know_when_won": (know_when_won, None),
    "cover_context": (cover_context, None),
    "cover_grid": (lambda f: cover_query(f, 1), lambda f: "" if cover_tests(f) is not None else "Make the Environment Query EQS_MyCover."),
    "cover_hidden": (lambda f: cover_query(f, 2), lambda f: has_cover_test(f, "Trace", "Add a Trace test to the grid.")),
    "cover_walk": (lambda f: cover_query(f, 3), lambda f: has_cover_test(f, "Pathfinding", "Add a Pathfinding test to the grid.")),
    "cover_near": (lambda f: cover_query(f, 4), lambda f: has_cover_test(f, "Distance", "Add a Distance test to the grid.")),
    "cover_task": (cover_task, lambda f: has_variables(f, "STT_MyTakeCover", "Guard")),
    "cover": (cover, lambda f: tree_has(f, ("Shoot", "Fight", "STT_MyShoot", None, "Take cover"), ("Take cover", "Fight", "STT_MyTakeCover", None, "Reload and rest"))),
}


def check(folder, step):
    try:
        return STEPS[step][1](folder)
    except Exception as error:
        return str(error).split("\n")[0]


def run(folder, step):
    STEPS[step][0](folder)
    unreal.log("Gunman lessons: did %s in %s" % (step, folder))


if __name__ == "__main__" and len(sys.argv) >= 3:
    run(sys.argv[1], sys.argv[2])
