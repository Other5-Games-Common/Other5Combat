# Crouch off the Controls list: the fighters don't crouch (nothing binds IA_Crouch, the anim layers have no crouch
# states), so its mappings in IMC_Default_KBM (Left Ctrl) and IMC_Default_Gamepad (B, plus an empty secondary) only
# listed a control that did nothing. Removes every IA_Crouch mapping from both contexts; IA_Crouch itself stays for
# a real crouch later. Rerunnable:
#   UnrealEditor-Cmd.exe Other5.uproject -run=pythonscript -script="<this file>"
import unreal

EAL = unreal.EditorAssetLibrary
CROUCH = unreal.load_asset("/Other5Combat/Input/Actions/IA_Crouch")
CONTEXTS = ["/Other5Combat/Input/Mappings/IMC_Default_KBM", "/Other5Combat/Input/Mappings/IMC_Default_Gamepad"]

for path in CONTEXTS:
    context = unreal.load_asset(path)
    data = context.get_editor_property("default_key_mappings")
    mappings = data.get_editor_property("mappings")
    kept = [m for m in mappings if m.get_editor_property("action") != CROUCH]
    if len(kept) != len(mappings):
        data.set_editor_property("mappings", kept)
        context.set_editor_property("default_key_mappings", data)
        EAL.save_loaded_asset(context, only_if_is_dirty=False)
        unreal.log("HideCrouch: removed %d from %s" % (len(mappings) - len(kept), path))
unreal.log("HideCrouch: done")
