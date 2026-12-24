# Builds BP_WeaponFlashlight's variables and graph over the editor's Blueprint tools (run with execute_python after
# SetupWeaponFlashlight.py). Rerunnable: existing variables are kept, the graph is written again from
# Docs/Graphs/BP_WeaponFlashlight.lisp.
BP = "/Other5Combat/Blueprints/Weapons/BP_WeaponFlashlight"
REF = {"refPath": BP + ".BP_WeaponFlashlight"}
T = "BlueprintToolsets.BlueprintToolset."
out = []
have = str(await call_tool(T + "ListVariables", blueprint=REF))
VARS = [
    ("bOn", "Boolean", None, "RepNotify", False, "Flashlight", "Whether the light is on (the server switches it; it replicates)."),
    ("Offset", "Vector Structure", "(X=30.000000,Y=0.000000,Z=5.000000)", None, True, "Flashlight", "Where the light sits on the weapon, from the weapon's origin."),
    ("Weapon", "Actor Object Reference", None, None, False, "Flashlight|Work", "The weapon actor the light rides on, on this machine."),
    ("bInputReady", "Boolean", None, None, False, "Flashlight|Work", "The player's input is set up (their own machine)."),
]
for name, typ, default, rep, editable, cat, tip in VARS:
    if '"' + name + '"' not in have and "'" + name + "'" not in have:
        opts = {"category": cat, "tooltip": tip}
        if default is not None:
            opts["defaultValue"] = default
        await call_tool(T + "AddVariable", blueprint=REF, variableName=name, typeName=typ, options=opts)
    if rep:
        await call_tool(T + "SetVariableReplication", blueprint=REF, variableName=name, replication=rep)
    if editable:
        await call_tool(T + "SetVariableInstanceEditable", blueprint=REF, variableName=name, bInstanceEditable=True)
for name, path, tip in [("ToggleContext", "/Other5Combat/Input/Mappings/IMC_WeaponFlashlight.IMC_WeaponFlashlight", "The mapping context added for the player (its key is remappable)."),]:
    if name not in have:
        await call_tool(T + "AddObjectVariable", blueprint=REF, variableName=name, objectClass={"refPath": "/Script/EnhancedInput.InputMappingContext"}, options={"category": "Flashlight", "tooltip": tip, "defaultValue": path})
    await call_tool(T + "SetVariableInstanceEditable", blueprint=REF, variableName=name, bInstanceEditable=True)
await call_tool(T + "AddFunctionGraph", blueprint=REF, graphName="Refresh")
await call_tool(T + "CompileBlueprint", blueprint=REF)
dsl = open(r"F:/HomeDev/Worktrees/Hex/Plugins/Other5Combat/Docs/Graphs/BP_WeaponFlashlight.lisp").read()
r = await call_tool("BlueprintToolsets.BlueprintDslToolset.Write", assetPath=BP, dsl=dsl)
out.append(str(r.get("warnings", [])))
"\n".join(out)
