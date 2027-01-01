# Makes (or remakes) the six gunman lessons (Tools > Other5 Guides, Gameplay) in /Other5Combat/Guides, and the check they
# share, BP_CheckGunmanLesson, which asks Content/Python/gunman_lessons.py whether a step is done.
#  1 Add enemies that shoot back    2 Make the gunman yours
#  3 Give an enemy eyes and ears    4 Teach it to decide    5 Make it shoot fairly    6 Teach it to use cover
# Lessons 3 to 6 build one guard's mind from nothing, on the finished gunman's body.
# Rerun after editing: UnrealEditor-Cmd.exe Other5.uproject -run=pythonscript -script="<this file>"
import json

import unreal

PATH = "/Other5Combat/Guides"
ENEMIES = "/Other5Combat/Enemies"
CHECK = PATH + "/BP_CheckGunmanLesson"
SCRIPT = "{PluginDir:Other5Combat}/Content/Python/gunman_lessons.py"
CHARACTERS = "/Other5Characters/Mannequin/Meshes"
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Other5Combat", "/Game/Guides"], True)


def make_check():
    if unreal.EditorAssetLibrary.does_asset_exist(CHECK):
        bp = unreal.load_asset(CHECK)
    else:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", unreal.Other5GuideCheck)
        bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_CheckGunmanLesson", PATH, unreal.Blueprint, factory)
    if "Step" not in [str(n) for n in unreal.BlueprintEditorLibrary.list_member_variable_names(bp)]:
        unreal.BlueprintToolset.add_variable(bp, "Step", "String")
        unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, "Step", True)
    unreal.BlueprintToolset.add_function_graph(bp, "IsDone", None)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    text = """
(fn `IsDone`
  ; Ask gunman_lessons.py what is still missing for this step. Nothing: it is done.
  (bind _ask (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` (`KismetStringLibrary.Concat_StrStr` "__import__('gunman_lessons').check('" (`Other5GuideContext.CreationFolder` Context)) (`KismetStringLibrary.Concat_StrStr` "', '" (`self.Step`))) "')"))
  (bind (_missing _log _ran) (`PythonScriptLibrary.ExecutePythonCommandEx` _ask "EvaluateStatement" "Private"))
  ; Python answers with quote marks round the text: take them off.
  (bind _answer (`KismetStringLibrary.GetSubstring` _missing 1 (- (`KismetStringLibrary.Len` _missing) 2)))
  (return (`KismetTextLibrary.Conv_StringToText` _answer) (and _ran (== (`KismetStringLibrary.Len` _answer) 0))))"""
    result = unreal.ToolsetRegistry.execute_tool("BlueprintToolsets.BlueprintDslToolset", "Write", json.dumps(dict(AssetPath=bp.get_path_name(), Dsl=text.strip())))
    if result.get_editor_property("error"):
        raise RuntimeError(result.get_editor_property("error"))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    unreal.EditorAssetLibrary.save_loaded_asset(bp, False)
    return bp.generated_class()


LESSON_CHECK = make_check()


def soft(path):
    return unreal.load_class(None, path)


def target(tag=None, text=None, widget_type=None, tool_tip=None, tab=None, main_window=False):
    t = unreal.Other5GuideTarget()
    if tool_tip: t.set_editor_property("tool_tip", tool_tip)
    if tag: t.set_editor_property("tag", tag)
    if text: t.set_editor_property("text", text)
    if widget_type: t.set_editor_property("widget_type", widget_type)
    if tab: t.set_editor_property("tab_to_open", tab)
    if main_window: t.set_editor_property("main_window_only", True)
    return t


def setp(obj, key, value):
    # Properties that aren't Blueprint-visible go by their C++ name; bools keep the b (can_skip -> bCanSkip).
    try:
        obj.set_editor_property(key, value)
    except Exception:
        obj.set_editor_property("b" + "".join(w.capitalize() for w in key.split("_")), value)


def new(cls, outer, **props):
    obj = unreal.new_object(cls, outer)
    for key, value in props.items():
        setp(obj, key, value)
    return obj


def step(title, text, highlights=(), checks=(), action=None, can_skip=False):
    s = unreal.Other5GuideStep()
    s.set_editor_property("title", title)
    s.set_editor_property("instructions", text)
    s.set_editor_property("highlights", list(highlights))
    s.set_editor_property("checks", list(checks))
    if action: s.set_editor_property("do_it_for_me", action)
    setp(s, "can_skip", can_skip)
    return s


CONTENT = target(text="Content Drawer", main_window=True)
COMPILE = [target(text="Compile", widget_type="SToolBarButtonBlock"), target(tag="SaveAsset")]
FOLDER = "your plugin's folder in the Content Browser (Content Drawer, bottom left, then Plugins)"


class Lesson:
    def __init__(self, name, title, summary, order, after=None):
        g = unreal.load_asset(PATH + "/" + name)
        if g is None:
            factory = unreal.DataAssetFactory()
            factory.set_editor_property("data_asset_class", unreal.Other5Guide)
            g = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, PATH, unreal.Other5Guide, factory)
        self.g, self.steps = g, []
        g.set_editor_property("title", title)
        g.set_editor_property("summary", summary)
        g.set_editor_property("category", "Gameplay")
        g.set_editor_property("docs_url", "https://other5.xyz/Creators/Gunmen")
        g.set_editor_property("order", order)
        before = [unreal.load_asset("/Game/Guides/Guide_FirstCreation"), after.g if after else None]
        g.set_editor_property("requires", [b for b in before if b])
        g.set_editor_property("required_plugins", ["Other5Combat"])

    def add(self, *args, **kwargs):
        self.steps.append(step(*args, **kwargs))

    def run(self, name):
        return new(unreal.Other5GuideActionRunPython, self.g, commands=['%s "{CreationFolder}" %s' % (SCRIPT, name)])

    def ask(self, name):
        return new(LESSON_CHECK, self.g, Step=name)

    def calls(self, blueprint_from, owner, function, inputs=()):
        return new(unreal.Other5GuideCheckCallsFunction, self.g, blueprint_from=blueprint_from, function_class=soft(owner) if owner else None, function_name=function, inputs_set=list(inputs))

    def is_made(self, name, parent, key, when_missing):
        return new(unreal.Other5GuideCheckAsset, self.g, asset_class=unreal.Blueprint, parent_class=soft(parent), in_creation_folder=True, name_filter=name, remember_as=key, when_missing=when_missing)

    def is_compiled(self, key):
        return new(unreal.Other5GuideCheckCompiled, self.g, blueprint_from=key)

    def scripted(self, title, name, text, highlights=(), checks=(), **kwargs):
        # A step whose Do it for me, and check, are gunman_lessons.py's.
        self.add(title, text, highlights, list(checks) or [self.ask(name)], self.run(name), **kwargs)

    def create(self, title, name, parent, key, text, why):
        self.add(title, text, [CONTENT, target(text="All Classes")], [self.is_made(name, parent, key, "No %s in your creation's folder yet." % name)],
                 new(unreal.Other5GuideActionCreateBlueprint, self.g, parent_class=soft(parent), asset_name=name, remember_as=key))

    def open_map(self):
        self.add("Open your creation's map",
                 "1. Press Content Drawer, at the bottom left.\n"
                 "2. Open Plugins, then your plugin's folder, then Maps.\n"
                 "3. Double-click your map.",
                 [CONTENT], [new(unreal.Other5GuideCheckMapInPlugin, self.g)], new(unreal.Other5GuideActionOpenMap, self.g))

    def play(self, title, text):
        self.add(title, text + "\n\nPress Esc to stop playing.", [target(tag="LevelToolbarPlay")],
                 [new(unreal.Other5GuideCheckPlayed, self.g)], new(unreal.Other5GuideActionPlay, self.g))

    def save(self):
        self.add("Save everything",
                 "1. Click File, at the very top of the editor.\n"
                 "2. Click Save All.\n"
                 "- Ctrl+Shift+S (Cmd+Shift+S on a Mac) does the same.\n"
                 "3. If a window lists what isn't saved yet, press Save Selected.",
                 [target(text="File", widget_type="SMenuEntryBlock", main_window=True), target(text="Save All", widget_type="SMenuEntryBlock")],
                 [new(unreal.Other5GuideCheckSaved, self.g)], new(unreal.Other5GuideActionSaveAll, self.g))

    def shooter(self):
        combat = unreal.load_class(None, "/Other5Combat/Blueprints/BP_Other5CombatGameMode.BP_Other5CombatGameMode_C")
        self.add("Make your map a shooter",
                 "You need a gun and a health bar for this. Other5Combat's game mode gives every player both.\n"
                 "1. Click the World Settings tab on the right, next to Details. No tab? Click Window at the top, then World Settings.\n"
                 "2. Find GameMode Override (type it in the search box at the top of that panel).\n"
                 "3. Click the box next to it and pick BP_Other5CombatGameMode.",
                 [target(text="World Settings", widget_type="SDockTab"), target(text="GameMode Override", tab="WorldSettingsTab")],
                 [new(unreal.Other5GuideCheckGameMode, self.g, game_mode=combat)], new(unreal.Other5GuideActionSetGameMode, self.g, game_mode=combat))

    def walkable(self):
        self.scripted("Let enemies walk around", "walkable",
                 "Enemies only walk where the map says they can. A Nav Mesh Bounds Volume is a big box that says it: everything inside is fair game.\n"
                 "1. In the Place Actors panel (Window > Place Actors) type nav in the search box.\n"
                 "2. Drag Nav Mesh Bounds Volume into the level and let go.\n"
                 "3. In Details on the right, set Location to 0, 0, 200 and Scale to 50, 50, 10, so it covers your whole map.\n\n"
                 "Click in the level and press P to see it: green ground is where enemies can walk. Press P again to hide it.",
                 [target(text="Nav Mesh Bounds Volume", tab="PlacementBrowser"), target(text="Scale")])

    def finish(self, text, nexts=()):
        self.g.set_editor_property("steps", self.steps)
        self.g.set_editor_property("finished_text", text)
        nexts = [n.g if isinstance(n, Lesson) else unreal.load_asset(n) for n in nexts]
        self.g.set_editor_property("next_guides", [n for n in nexts if n])
        unreal.EditorAssetLibrary.save_loaded_asset(self.g, False)
        unreal.log_warning("MakeGunmanGuides: %s with %d steps" % (self.g.get_path_name(), len(self.steps)))


PUBLISH = ("\n\nPublishing? In the Other5 Tool press Select what the map uses first, so Other5Combat goes out with your creation.")
one = Lesson("Guide_Gunmen", "Add enemies that shoot back", "Put finished gunmen in your map. They patrol, shoot, take cover and come looking for you. No Blueprints to write.", 70)
two = Lesson("Guide_YourGunman", "Make the gunman yours", "Make your own gunman from a finished one: a new body, another gun, and your own numbers for how hard it is.", 71, one)
three = Lesson("Guide_EnemySenses", "Give an enemy eyes and ears", "Start your own enemy's mind: a guard that turns to face you when it sees you, or hears you step on a creaky floor.", 72, one)
four = Lesson("Guide_EnemyDecides", "Teach an enemy to decide", "Give your guard a StateTree: it patrols, goes to look when it notices something, and gives up when nobody is there.", 73, three)
five = Lesson("Guide_EnemyShoots", "Make an enemy shoot fairly", "Write your guard's first tasks: a short warning, a burst, then a reload that gives the player a chance.", 74, four)
six = Lesson("Guide_EnemyCover", "Teach an enemy to use cover", "Ask the map a question with an Environment Query, so your guard hides behind whatever you built.", 75, five)

# ---- 1 --------------------------------------------------------------------------------------------------------------
l = one
l.open_map()
l.shooter()
l.walkable()
l.scripted("Give everyone something to hide behind", "cover_blocks",
    "A gunfight on an empty floor is over fast. Walls make it a game.\n"
    "1. In the Place Actors panel click Basic (or Shapes), then drag Cube into the level.\n"
    "2. In Details set its Scale to 0.5, 2.5, 2.5: a wall as tall as a person.\n"
    "3. Click the wall and press Ctrl+D to copy it, then drag the arrows to move the copy. Make at least six, spread out in front of "
    "your Player Start.\n\nAnything solid works as cover, so use your own props if you have them.",
    [target(text="Cube", tab="PlacementBrowser"), target(text="Scale")],
    [new(unreal.Other5GuideCheckActorsPlaced, l.g, actor_class=unreal.StaticMeshActor, min_count=6, ignore_meshes_under=["/Engine/MapTemplates"], noun="walls or props")])
l.scripted("Put in two gunmen", "gunmen",
    "Other5Combat has three finished ones:\n"
    "- BP_GunmanRifleman keeps its distance and shoots in bursts.\n"
    "- BP_GunmanRusher runs right up to you with a shotgun.\n"
    "- BP_GunmanGuard stays near its post with a pistol.\n\n"
    "1. In the Content Browser open Plugins, Other5Combat Content, then Enemies.\n"
    "2. Drag BP_GunmanRifleman into the level, behind one of your walls.\n"
    "3. Drag in BP_GunmanRusher too, a little further away.",
    [CONTENT], [new(unreal.Other5GuideCheckActorsPlaced, l.g, actor_class=soft(ENEMIES + "/BP_Gunman.BP_Gunman_C"), min_count=2, noun="gunmen")])
l.play("Fight them",
    "Press the green Play button. Left click shoots. Watch what they do: they warn you by aiming first, never all shoot at once, and hide "
    "to reload. Break away behind a wall and they come looking.")
l.save()
l.finish("You have a firefight. Move the walls and the gunmen around and play again: where you put them matters as much as how good they are." + PUBLISH, [two, three])

# ---- 2 --------------------------------------------------------------------------------------------------------------
l = two
l.open_map()
l.create("Make your own gunman", "BP_MyGunman", ENEMIES + "/BP_GunmanRifleman.BP_GunmanRifleman_C", "Gunman",
    "A child Blueprint starts out the same as its parent, and you only change what you want different. When the parent gets better, so does yours.\n"
    "1. In the Content Browser open Plugins, Other5Combat Content, then Enemies.\n"
    "2. Right-click BP_GunmanRifleman and pick Create Child Blueprint Class.\n"
    "3. Type BP_MyGunman and press Enter.\n"
    "4. Drag it onto " + FOLDER + " and pick Move Here.", "")
l.scripted("Change its body", "body",
    "1. Double-click BP_MyGunman to open it. If it opens as a plain list, click Open Full Blueprint Editor at the top.\n"
    "2. In the Components panel (top left) click Mesh.\n"
    "3. In Details on the right find Skeletal Mesh Asset, click the box and pick SKM_Quinn.\n"
    "4. Press Compile (top left), then Save next to it.",
    [target(text="Skeletal Mesh Asset")] + COMPILE)
l.add("Make it look like someone else (optional)",
    "Manny and Quinn share a skeleton, so swapping them is easy. Any other humanoid needs a retargeter: it lets a different skeleton play the "
    "same animations. Gideon comes with one, in the Other5Gideon plugin (in the Other5 Launcher open CREATE and press INSTALL next to it).\n"
    "1. In BP_MyGunman's Components panel click Skins.\n"
    "2. In Details press the + next to Skins and open the new entry.\n"
    "3. Set Display Name to Gideon, Retargeted Mesh to Gideon and Retargeter to RTG_Mannequin_Gideon.\n"
    "4. Press Compile, then Save.\n\n"
    "A character of your own from Fab works the same way: the guide Add a character from Fab makes its retargeter. Happy with Quinn? Skip this.",
    [target(text="Skins")], [new(unreal.Other5GuideCheckCharacterSkins, l.g, character_from="Gunman")], l.run("gideon"), can_skip=True)
l.scripted("Give it another gun", "gun",
    "1. In BP_MyGunman's Components panel click Inventory.\n"
    "2. In Details open Starting Weapons.\n"
    "3. Click the box at Index [ 0 ] and pick DA_EnemyShotgun or DA_EnemyPistol. The Enemy ones do less damage than yours and never run out.\n"
    "4. Press Compile, then Save.",
    [target(text="Starting Weapons")] + COMPILE)
l.scripted("Choose its grenades", "grenades",
    "A gunman throws a grenade when you stay in one place too long. It blinks red and takes a moment to go off, so you can run.\n"
    "1. In BP_MyGunman's Components panel click Inventory.\n"
    "2. In Details find Starting Grenades. It has 2.\n"
    "3. Type another number, up to 3, or 0 for none. Press Compile, then Save.\n\n"
    "How long is too long? That's Camp Seconds, one of the numbers in the next step.",
    [target(text="Starting Grenades")] + COMPILE)
l.scripted("Make it harder, or easier", "numbers",
    "Difficulty is mostly time: how long you get before it shoots, and how long it rests.\n"
    "1. In BP_MyGunman click Class Defaults on the toolbar.\n"
    "2. In Details find Gunman.\n"
    "3. Change one number, press Compile, then Save. To begin with, try:\n"
    "- React Seconds: how long it takes to notice you.\n"
    "- Rest Seconds: how long it stays behind cover.\n"
    "- Aim Error: how badly it aims at first, in degrees.\n"
    "- Max Shooters: how many gunmen may shoot at once.\n\n"
    "Max Health is there too, further down.",
    [target(text="Class Defaults"), target(text="React Seconds")] + COMPILE)
l.scripted("Put it in your map", "place_gunman", "Drag BP_MyGunman from the Content Browser into the level, a good way in front of your Player Start.", [CONTENT])
l.play("Meet your gunman", "Press the green Play button and see whether it feels right. Too hard or too easy? Stop, change one number, and play again. One at a time, so you know what did it.")
l.save()
l.finish("That's your own enemy, with no logic to write. Next, build a mind of your own from nothing." + PUBLISH, [three, "/Game/Guides/Guide_OtherCharacters", "/Game/Guides/Guide_FabCharacter"])

# ---- 3 --------------------------------------------------------------------------------------------------------------
l = three
l.open_map()
l.shooter()
l.create("Make a body", "BP_MyGuard", ENEMIES + "/BP_Gunman.BP_Gunman_C", "Guard",
    "An enemy has two parts: a body, and a mind that drives it. You'll borrow the finished gunman's body (its model, health and gun) and "
    "write the mind yourself.\n"
    "1. Open " + FOLDER + ".\n"
    "2. Right-click an empty spot and pick Blueprint Class.\n"
    "3. Click All Classes at the bottom of the window, type BP_Gunman, click it, and press Select.\n"
    "4. Type BP_MyGuard and press Enter.", "")
l.create("Make a mind", "BP_MyGuardBrain", "/Script/AIModule.AIController", "Brain",
    "Unreal calls a mind an AI Controller: it drives a character the way a player's controller does.\n"
    "1. In the same folder, right-click an empty spot and pick Blueprint Class.\n"
    "2. Click All Classes, type AIController, click AIController and press Select.\n"
    "3. Type BP_MyGuardBrain and press Enter.", "")
l.scripted("Put the mind in the body", "connect",
    "1. Double-click BP_MyGuard. If it opens as a plain list, click Open Full Blueprint Editor.\n"
    "2. Click Class Defaults on the toolbar.\n"
    "3. In Details type AI Controller in the search box.\n"
    "4. Click the box next to AI Controller Class and pick BP_MyGuardBrain.\n"
    "5. Press Compile, then Save.",
    [target(text="Class Defaults"), target(text="AI Controller Class")] + COMPILE)
l.scripted("Give it eyes", "eyes",
    "AI Perception is a component that tells the mind what it senses.\n"
    "1. Double-click BP_MyGuardBrain to open it.\n"
    "2. In the Components panel (top left) press Add, type AI Perception and click it.\n"
    "3. In Details press the + next to Senses Config, open Index [ 0 ], click its box and pick AI Sight config.\n"
    "4. Open that, then Detection by Affiliation, and tick all three boxes. (Everyone counts as Neutral until you make teams, so without this it sees nobody.)\n"
    "5. Press Compile, then Save.",
    [target(text="Senses Config"), target(text="Detection by Affiliation")] + COMPILE)
l.scripted("Turn to face what it sees", "turn",
    "Now say what to do about it. In BP_MyGuardBrain:\n"
    "1. In the Components panel click AIPerception. At the bottom of Details press the + next to On Target Perception Updated. A red event appears "
    "in the Event Graph: it runs when the guard notices someone, and again when it loses them.\n"
    "2. Drag from the event's Actor pin, let go, type Cast To Pawn and pick it. Then drag from As Pawn, type Is Player Controlled and pick it. "
    "Drag from its red pin and pick Branch. Now other enemies don't count.\n"
    "3. Drag from the event's Stimulus pin and pick Break AIStimulus. Drag from Successfully Sensed and pick Branch.\n"
    "4. Connect the white pins in a row: event, Cast, first Branch, then its True to the second Branch.\n"
    "5. From the second Branch's True, add SetFocus (the one under AI) and connect As Pawn to New Focus. From False, add ClearFocus.\n"
    "6. Press Compile, then Save.\n\n"
    "Do it for me builds the same graph, laid out, if you'd rather read it than wire it.",
    [target(text="On Target Perception Updated")] + COMPILE,
    [l.calls("Brain", "/Script/AIModule.AIController", "K2_SetFocus", ["NewFocus"]), l.calls("Brain", "/Script/AIModule.AIController", "K2_ClearFocus"), l.is_compiled("Brain")])
l.scripted("Put it in your map", "place_guard", "Drag BP_MyGuard from the Content Browser into the level, in front of your Player Start and facing it. (Press E and drag the blue ring to turn it.)", [CONTENT])
l.play("Walk around it", "Press the green Play button and walk past the guard. It turns to keep facing you. Run round behind it before it notices: it can't see you there.")
l.scripted("Give it ears", "ears",
    "Same component, second sense.\n"
    "1. Open BP_MyGuardBrain and click AIPerception in the Components panel.\n"
    "2. In Details press the + next to Senses Config again. Open Index [ 1 ], click its box and pick AI Hearing config.\n"
    "3. Open it, then Detection by Affiliation, and tick all three boxes.\n"
    "4. Set Hearing Range to 2500 (that's 25 metres).\n"
    "5. Press Compile, then Save.",
    [target(text="Senses Config"), target(text="Hearing Range")] + COMPILE)
l.scripted("Make a creaky floor", "creaky_floor",
    "Ears need something to hear. A noise in Unreal is just an event you report. The sound you hear is separate.\n"
    "1. In your plugin's folder make a Blueprint Class again. This time pick Actor, and call it BP_CreakyFloor.\n"
    "2. Open it. In Components press Add, type Box Collision and click it. In Details set Box Extent to 100, 100, 50 and untick Hidden in Game, so you can see it while you test.\n"
    "3. In the Event Graph find Event ActorBeginOverlap (or right-click an empty spot and type it).\n"
    "4. Drag from its white pin, type Report Noise Event and pick it.\n"
    "5. Drag from Other Actor, pick Get Actor Location, and connect it to Noise Location. Connect Other Actor to Instigator as well.\n"
    "6. Press Compile, then Save.",
    [target(text="Box Extent")] + COMPILE,
    [l.is_made("BP_CreakyFloor", "/Script/Engine.Actor", "Floor", "No BP_CreakyFloor in your creation's folder yet."),
     l.calls("Floor", "/Script/AIModule.AISense_Hearing", "ReportNoiseEvent", ["NoiseLocation", "Instigator"]), l.is_compiled("Floor")])
l.scripted("Put the floor down", "place_floor", "Drag BP_CreakyFloor from the Content Browser onto the ground a few steps from your Player Start. Then turn your guard round (press E, drag the blue ring) so it faces away from you.", [CONTENT])
l.play("Sneak up on it", "Press the green Play button. The guard has its back to you. Step on the creaky floor: it hears you and turns round.")
l.save()
l.finish("Your guard notices things. It doesn't do anything about them yet: that's next.", [four])

# ---- 4 --------------------------------------------------------------------------------------------------------------
l = four
BIND = "click the small drop-down arrow at the right end of that row, open AIController and pick "
l.open_map()
l.scripted("Give it a memory", "memory",
    "To decide anything, the guard has to remember what it noticed. That's what variables are for.\n"
    "1. Double-click BP_MyGuardBrain to open it.\n"
    "2. In the My Blueprint panel (bottom left) press the + next to Variables, type the name and press Enter. Then pick its type in Details, next to Variable Type.\n"
    "3. Make these six:\n"
    "- Target: Actor > Object Reference. Who it noticed.\n"
    "- LastKnown: Vector. Where that was.\n"
    "- SeesYou: Boolean. Whether it can see them right now.\n"
    "- HasClue: Boolean. Whether there's something to go and look at.\n"
    "- Home: Vector. Where it started.\n"
    "- PatrolSpot: Vector. Where it walks to.\n"
    "4. Press Compile, then Save.",
    [target(tag="AddNewVariable"), target(text="Variable Type")] + COMPILE)
l.scripted("Remember what it noticed", "remember",
    "Fill the memory in from lesson 3's event. In BP_MyGuardBrain's Event Graph:\n"
    "1. Drag Target from My Blueprint into the graph and pick Set Target. Connect As Pawn to it.\n"
    "2. Do the same for LastKnown, and connect Stimulus Location (from Break AIStimulus) to it.\n"
    "3. Do the same for HasClue, and tick its box.\n"
    "4. Do the same for SeesYou. Drag from its red pin and pick AND Boolean. Connect Successfully Sensed to one side. For the other, right-click an empty "
    "spot, add Line Of Sight To, and connect As Pawn to its Other. A noise behind a wall is a clue, but it isn't seeing you.\n"
    "5. Put the four Set nodes in a row on the white wire, between the two Branches, and connect SeesYou to the second Branch's Condition.\n"
    "6. Press Compile, then Save.",
    [target(tag="AddNewVariable")] + COMPILE,
    [l.is_made("BP_MyGuardBrain", "/Script/AIModule.AIController", "Brain", "Do lesson 3 first: it makes BP_MyGuardBrain."),
     l.calls("Brain", "/Script/Engine.Controller", "LineOfSightTo", ["Other"]), l.is_compiled("Brain")])
l.scripted("Give each guard a place to walk to", "patrol_point",
    "This one belongs on the body, so every guard you place can have its own.\n"
    "1. Double-click BP_MyGuard to open it.\n"
    "2. Add a variable called PatrolPoint, of type Vector.\n"
    "3. In Details tick Instance Editable and Show 3D Widget. That gives you a handle to drag in the level.\n"
    "4. Press Compile. Now set its Default Value to 800, 0, 0: eight metres in front of the guard.\n"
    "5. Press Compile again, then Save.",
    [target(tag="AddNewVariable"), target(text="Instance Editable"), target(text="Show 3D Widget")] + COMPILE)
l.scripted("Remember where home is", "remember_home",
    "In BP_MyGuardBrain's Event Graph:\n"
    "1. Right-click an empty spot, type On Possess and pick Event On Possess. It runs when the mind gets its body.\n"
    "2. Drag from Possessed Pawn and pick Cast To BP_MyGuard.\n"
    "3. Drag Home in as Set Home. Drag from As BP My Guard, pick Get Actor Location, and connect it.\n"
    "4. Drag PatrolSpot in as Set Patrol Spot. Drag from As BP My Guard and pick Get Actor Transform. Drag from that and pick Transform Location, and connect "
    "it to Patrol Spot. For its Location, drag from As BP My Guard and pick Get Patrol Point. (Patrol Point is measured from the guard. This turns it into a place in the map.)\n"
    "5. Connect the white pins in a row, then press Compile and Save.",
    COMPILE,
    [l.calls("Brain", "/Script/Engine.KismetMathLibrary", "TransformLocation"), l.is_compiled("Brain")])
l.scripted("Make a StateTree", "new_tree",
    "A StateTree is a list of things an enemy could be doing. It's read from the top, and the first one that fits is what it does.\n"
    "1. In your plugin's folder right-click an empty spot and pick Artificial Intelligence, then StateTree.\n"
    "2. Pick StateTree AI Component, type ST_MyGuard and press Enter.\n"
    "3. Double-click it. In Asset Details open Schema. Set AI Controller Class to BP_MyGuardBrain and Context Actor Class to BP_MyGuard, so the tree can read their variables.\n"
    "4. Press Compile, then Save.",
    [CONTENT, target(text="AI Controller Class")])
l.scripted("Its first state: walk", "patrol_out",
    "In ST_MyGuard:\n"
    "1. Right-click Root, pick Add State, then Add Child State. Press F2 and name it Patrol.\n"
    "2. Do the same on Patrol, and name that one Walk out.\n"
    "3. With Walk out selected, press the + next to Tasks and pick Move To. A task is what a state does.\n"
    "4. Open the task. On the Destination row " + BIND + "PatrolSpot. That's a binding: the task now reads the guard's memory.\n"
    "5. Press Compile, then Save.",
    [target(text="Add State", widget_type="SPositiveActionButton"), target(tool_tip="Add new Task"), target(text="Destination")])
l.scripted("Walk back again", "patrol",
    "Give Patrol three more child states, the same way:\n"
    "- Wait there: the task Delay Task, with Duration 2.\n"
    "- Walk home: Move To, with Destination bound to Home.\n"
    "- Wait at home: Delay Task, with Duration 2.\n\n"
    "Then say what follows what. A transition is how a tree leaves a state.\n"
    "1. Click Walk out. Press the + next to Transitions, leave Trigger on On State Completed, and set Transition To to Wait there.\n"
    "2. Do the same for Wait there (to Walk home), Walk home (to Wait at home) and Wait at home (to Root). Going to Root means: start again and pick from the top.\n"
    "3. Press Compile, then Save.",
    [target(tool_tip="Add new Task"), target(tool_tip="Add new Transition")])
l.scripted("Run the tree", "use_tree",
    "1. Open BP_MyGuardBrain. In Components press Add, type StateTree AI and pick StateTree AI Component.\n"
    "2. In Details click the box next to State Tree and pick ST_MyGuard.\n"
    "3. Press Compile, then Save.",
    [target(text="State Tree")] + COMPILE)
l.walkable()
l.play("Watch it patrol", "Press the green Play button. The guard walks out and back. If you left Show 3D Widget ticked, stop, click the guard in the level and drag its diamond handle to choose where it goes.")
l.scripted("Write a task: forget it", "forget_clue",
    "The ready-made tasks can walk and wait, but not change your guard's memory. So write one that does. It's two nodes.\n"
    "1. In your plugin's folder make a Blueprint Class. Under All Classes pick StateTreeTaskBlueprintBase, and call it STT_ForgetClue.\n"
    "2. Open it. Add a variable called Brain, of type BP My Guard Brain > Object Reference. In Details tick Instance Editable and type Context as its Category. "
    "That word is special: the tree fills in anything in the Context category for you.\n"
    "3. In the Event Graph right-click and add Event EnterState (not the one marked Deprecated).\n"
    "4. Drag Brain in as Get Brain, drag from it and pick Set Has Clue. Leave the box unticked.\n"
    "5. Drag from its white pin and pick Finish Task, and tick Succeeded.\n"
    "6. Press Compile, then Save.",
    [target(tag="AddNewVariable"), target(text="Category")] + COMPILE,
    [l.is_made("STT_ForgetClue", "/Script/StateTreeModule.StateTreeTaskBlueprintBase", "Forget", "No STT_ForgetClue in your creation's folder yet."), l.ask("forget_clue"),
     l.calls("Forget", "/Script/StateTreeModule.StateTreeTaskBlueprintBase", "FinishTask"), l.is_compiled("Forget")])
l.scripted("Go and look", "investigate",
    "In ST_MyGuard:\n"
    "1. Click Root, add a child state called Investigate, and drag it above Patrol. The tree reads from the top, so a clue now beats a walk.\n"
    "2. With Investigate selected press the + next to Enter Conditions and pick Bool Compare. For Left, " + BIND + "HasClue. Tick Right. It only goes in when that's true.\n"
    "3. Give it three child states: Go and look (Move To, Destination bound to LastKnown), Look round (Delay Task, Duration 2) and Forget it (STT_ForgetClue).\n"
    "4. Add their transitions: Go and look to Look round, Look round to Forget it, Forget it to Root.\n"
    "5. Click Patrol and add a transition to Root. Set its Trigger to On Tick, and give it a Bool Compare condition: Left bound to HasClue, Right ticked. That's what interrupts the walk.\n"
    "6. Press Compile, then Save.",
    [target(tool_tip="Add new Enter Condition"), target(tool_tip="Add new Transition")])
l.scripted("Stop when it sees you", "fight",
    "1. Click Root, add a child state called Fight, and drag it to the top.\n"
    "2. Give it an Enter Condition: Bool Compare, Left bound to SeesYou, Right ticked.\n"
    "3. Give it a child state called Watch you, with a Delay Task of 0.7. Add its transition to Root.\n"
    "4. Click Investigate and add a transition to Root: Trigger On Tick, with a Bool Compare condition on SeesYou. Do the same on Patrol.\n"
    "5. Press Compile, then Save.\n\n"
    "It only stands and watches for now. The next lesson gives it something to do.",
    [target(tool_tip="Add new Enter Condition"), target(tool_tip="Add new Transition")])
l.play("Hide from it", "Press the green Play button and let the guard see you. It stops and watches. Hide behind a wall: it comes to where it last saw you, looks round, gives up and goes back to its patrol.")
l.save()
l.finish("Three states, one rule (the first that fits wins), and it already looks like it's thinking.", [five])

# ---- 5 --------------------------------------------------------------------------------------------------------------
l = five
TASK = "/Script/StateTreeModule.StateTreeTaskBlueprintBase"
GUARD_VARIABLE = ("Add a variable called Guard, of type BP My Guard > Object Reference. In Details tick Instance Editable and type Context as its Category, "
                  "so the tree fills it in.")
l.open_map()
l.scripted("Write a task: shoot", "shoot_task",
    "1. In your plugin's folder make a Blueprint Class from StateTreeTaskBlueprintBase, and call it STT_MyShoot.\n"
    "2. Open it. " + GUARD_VARIABLE + "\n"
    "3. Right-click the Event Graph and add Event EnterState. Drag Guard in, drag from it and pick Start Firing. The body already knows how to hold its gun's trigger.\n"
    "4. Drag from the white pin and pick Delay. For its Duration, drag from Guard and pick Get Burst Seconds.\n"
    "5. After the Delay add Finish Task, and tick Succeeded.\n"
    "6. Now add Event ExitState. From it, drag from Guard and pick Stop Firing, with an Is Valid in between. ExitState runs however the state ends, so the trigger is always let go.\n"
    "7. Press Compile, then Save.",
    [target(tag="AddNewVariable"), target(text="Category")] + COMPILE,
    [l.is_made("STT_MyShoot", TASK, "Shoot", "No STT_MyShoot in your creation's folder yet."), l.ask("shoot_task"), l.calls("Shoot", None, "StartFiring"),
     l.calls("Shoot", None, "StopFiring"), l.calls("Shoot", TASK, "FinishTask"), l.is_compiled("Shoot")])
l.scripted("Shoot after a warning", "shoot",
    "In ST_MyGuard:\n"
    "1. Click Fight and add a child state called Shoot, below Watch you. Give it the task STT_MyShoot, and a transition to Root.\n"
    "2. Click Watch you and change its transition to go to Shoot.\n"
    "3. Press Compile, then Save.\n\n"
    "Watch you is now the warning: 0.7 seconds of a gun pointed at you before the first bullet. That's what makes it fair.",
    [target(tool_tip="Add new Task"), target(tool_tip="Add new Transition")])
l.play("Get shot at", "Press the green Play button. The guard warns you, then fires a burst, again and again. It never stops for long, which isn't much fun yet.")
l.scripted("Write a task: reload", "reload_task",
    "1. Make another task Blueprint called STT_MyReload.\n"
    "2. Open it. " + GUARD_VARIABLE + "\n"
    "3. From Event EnterState, drag from Guard and pick Reload.\n"
    "4. Then a Delay, with Guard's Get Rest Seconds as its Duration, then Finish Task with Succeeded ticked.\n"
    "5. Press Compile, then Save.",
    [target(tag="AddNewVariable")] + COMPILE,
    [l.is_made("STT_MyReload", TASK, "Reload", "No STT_MyReload in your creation's folder yet."), l.ask("reload_task"), l.calls("Reload", None, "Reload"),
     l.calls("Reload", TASK, "FinishTask"), l.is_compiled("Reload")])
l.scripted("Give the player a chance", "reload",
    "In ST_MyGuard:\n"
    "1. Give Fight a third child state, Reload and rest, below Shoot, with the task STT_MyReload and a transition to Root.\n"
    "2. Change Shoot's transition to go to Reload and rest.\n"
    "3. Press Compile, then Save.\n\n"
    "Warning, burst, rest. The rest is when the player gets to move or shoot back.",
    [target(tool_tip="Add new Task"), target(tool_tip="Add new Transition")])
l.scripted("Know when it has won", "know_when_won",
    "Right now it would keep shooting at a player who's already down. In BP_MyGuardBrain's Event Graph:\n"
    "1. Find Event Tick (or right-click and add it). It runs every frame.\n"
    "2. Right-click and add Get Health, and connect Target to it. Drag from its result, pick Less Equal, and leave the other side at 0.\n"
    "3. Drag from that and pick AND Boolean, with SeesYou as the other side. Drag from the AND and pick Branch, and connect the white wire from Event Tick.\n"
    "4. From True: Set SeesYou (unticked), Set HasClue (unticked), then ClearFocus.\n"
    "5. Press Compile, then Save.",
    COMPILE,
    [l.is_made("BP_MyGuardBrain", "/Script/AIModule.AIController", "Brain", "Do lesson 3 first: it makes BP_MyGuardBrain."),
     l.calls("Brain", "/Script/Other5.Other5CombatLibrary", "GetHealth"), l.is_compiled("Brain")])
l.play("Fight it properly",
    "Press the green Play button. Count the rhythm: warning, burst, rest. Shoot back while it rests.\n\n"
    "Want it harder or easier? Open BP_MyGuard, click Class Defaults, and change Burst Seconds or Rest Seconds under Gunman.")
l.save()
l.finish("You wrote two tasks, and your guard fights by the rules. One thing left: it stands in the open while it reloads.", [six])

# ---- 6 --------------------------------------------------------------------------------------------------------------
l = six
l.open_map()
l.create("Say who to hide from", "EQC_MyTarget", "/Script/AIModule.EnvQueryContext_BlueprintBase", "Context",
    "You're about to ask the map a question: where near me can they not see me? This is the \"they\".\n"
    "1. In your plugin's folder make a Blueprint Class. Under All Classes pick EnvQueryContext_BlueprintBase, and call it EQC_MyTarget.", "")
l.scripted("Point it at the guard's target", "cover_context",
    "1. Open EQC_MyTarget. In My Blueprint hover over Functions, press Override and pick Provide Single Actor.\n"
    "2. Drag from Querier Actor (the guard who's asking) and pick Cast To Pawn. From As Pawn pick Get Controller. From that pick Cast To BP_MyGuardBrain.\n"
    "3. From As BP My Guard Brain pick Get Target, and connect it to Resulting Actor on the Return Node.\n"
    "4. Connect the white pins in a row, then press Compile and Save.",
    [target(text="Override")] + COMPILE,
    [l.calls("Context", "/Script/Engine.Pawn", "GetController"), l.is_compiled("Context")])
l.scripted("Make a query: a grid of spots", "cover_grid",
    "An Environment Query lays out some spots, then crosses off the bad ones.\n"
    "1. In your plugin's folder right-click an empty spot, pick Artificial Intelligence, then Environment Query. Call it EQS_MyCover.\n"
    "2. Double-click it. Drag from the bottom of ROOT, let go, and pick Points: Grid.\n"
    "3. Click the new node. In Details set GridHalfSize to 1000 and Space Between to 100: a spot every metre, for ten metres each way.\n"
    "4. Press Save.",
    [CONTENT, target(text="Space Between")])
l.scripted("Cross off spots they can see", "cover_hidden",
    "1. Right-click the grid (it's called SimpleGrid now), pick Add Test, then Trace. It draws a line from every spot to your target.\n"
    "2. Click the test (the new line inside the node). In Details open Trace Data and set Trace Channel to Camera. Below it, set Context to EQC_MyTarget.\n"
    "3. Open Advanced, just below. Set Item Height Offset to 130 (chest height) and Context Height Offset to 50.\n"
    "4. Set Test Purpose to Filter Only, and tick Bool Match. A line that hits something is what you want: there's a wall in the way.\n"
    "5. Press Save.\n\n"
    "Why Camera? On Visibility the guard's own body blocks the line, and it tries to hide behind itself.",
    [target(text="Trace Channel"), target(text="Bool Match")])
l.scripted("Cross off spots it can't reach", "cover_walk",
    "1. Right-click the grid, pick Add Test, then Pathfinding.\n"
    "2. Click the test. Set Test Mode to Path Exist and Test Purpose to Filter Only, and tick Bool Match.\n"
    "3. Press Save.",
    [target(text="Test Mode")])
l.scripted("Pick the nearest one", "cover_near",
    "Whatever's left is good cover. Now score it, so the closest wins.\n"
    "1. Right-click the grid, pick Add Test, then Distance.\n"
    "2. Click the test. Set Test Purpose to Score Only and Scoring Equation to Inverse Linear: the shorter the walk, the higher the score.\n"
    "3. Press Save.",
    [target(text="Scoring Equation")])
l.scripted("Write a task: take cover", "cover_task",
    "1. Make a task Blueprint called STT_MyTakeCover (a Blueprint Class from StateTreeTaskBlueprintBase, as before).\n"
    "2. Open it. " + GUARD_VARIABLE + "\n"
    "3. From Event EnterState add Run EQSQuery. Set Query Template to EQS_MyCover, connect Guard to Querier, and set Run Mode to Single Best Item.\n"
    "4. Drag from its Return Value and pick Assign On Query Finished. The answer takes a moment, and arrives at the red event that makes.\n"
    "5. From that event, drag from Query Instance and pick Get Query Results As Locations. Connect its Return Value to a Branch.\n"
    "6. True: drag from Guard and pick Set Running, ticked. Then add AI MoveTo, with Guard as Pawn. Drag from Result Locations and pick Get (a copy), and connect it to Destination. "
    "From On Success add Finish Task, with Succeeded ticked.\n"
    "7. Add a Finish Task to the Branch's False and to On Fail too, not ticked. A task that never finishes leaves the guard stuck.\n"
    "8. Add Event ExitState, and from it Is Valid on Guard, then Set Running, not ticked.\n"
    "9. Press Compile, then Save.",
    [target(tag="AddNewVariable")] + COMPILE,
    [l.is_made("STT_MyTakeCover", TASK, "Cover", "No STT_MyTakeCover in your creation's folder yet."), l.ask("cover_task"),
     l.calls("Cover", "/Script/AIModule.EnvQueryManager", "RunEQSQuery"), l.calls("Cover", TASK, "FinishTask"), l.is_compiled("Cover")])
l.scripted("Hide, then reload", "cover",
    "In ST_MyGuard:\n"
    "1. Click Fight and add a child state called Take cover. Drag it between Shoot and Reload and rest.\n"
    "2. Give it the task STT_MyTakeCover, and a transition to Reload and rest.\n"
    "3. Change Shoot's transition to go to Take cover.\n"
    "4. Press Compile, then Save.",
    [target(tool_tip="Add new Task"), target(tool_tip="Add new Transition")])
l.scripted("Build some cover", "cover_blocks",
    "It can only hide behind what's there. If your map is bare, add at least six walls near the guard: drag in a Cube from Place Actors, set its Scale to 0.5, 2.5, 2.5, "
    "and copy it with Ctrl+D.",
    [target(text="Cube", tab="PlacementBrowser")],
    [new(unreal.Other5GuideCheckActorsPlaced, l.g, actor_class=unreal.StaticMeshActor, min_count=6, ignore_meshes_under=["/Engine/MapTemplates"], noun="walls or props")])
l.play("Flush it out",
    "Press the green Play button. The guard shoots, runs behind a wall and reloads there. Then it steps out to look for you.\n\n"
    "You never told it to step out. From behind the wall it can't see you, but it has a clue, so the tree picks Investigate. Small rules add up.")
l.save()
l.finish("You built an enemy that sees, hears, decides, shoots and hides. The finished gunman in Other5Combat works the same way: open ST_Gunman and BP_GunmanController to "
         "see how it shares turns with others and aims worse at first." + PUBLISH, [two])
