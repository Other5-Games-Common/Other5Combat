# Melee as a remappable control (Other5 Docs/InputRemapping.md): gives IA_Melee player-mappable key settings, so its
# mapping in IMC_Default_KBM (V) shows in Settings > Controls as "Melee Attack" and a rebind there drives the melee
# ability (UOther5AbilityInputComponent binds the action, not the key). The gamepad context has no melee mapping; the
# panel still offers a gamepad key for it in the action's next free slot. Saved with the other bindings by the engine's
# UEnhancedInputUserSettings. Rerunnable:
#   UnrealEditor-Cmd.exe Other5.uproject -run=pythonscript -script="<this file>"
import unreal

EAL = unreal.EditorAssetLibrary
ACTION = "/Other5Combat/Input/Actions/IA_Melee"
CONTEXTS = ["/Other5Combat/Input/Mappings/IMC_Default_KBM", "/Other5Combat/Input/Mappings/IMC_Default_Gamepad"]

action = unreal.load_asset(ACTION)
settings = unreal.new_object(unreal.PlayerMappableKeySettings, outer=action)
settings.set_editor_property("name", "Melee")
settings.set_editor_property("display_name", "Melee Attack")
action.set_editor_property("player_mappable_key_settings", settings)
EAL.save_loaded_asset(action, only_if_is_dirty=False)

# Every mapping of the action takes its settings from the action (the default; set here in case one was changed).
INHERIT = unreal.PlayerMappableKeySettingBehaviors.INHERIT_SETTINGS_FROM_ACTION
for path in CONTEXTS:
    context = unreal.load_asset(path)
    data = context.get_editor_property("default_key_mappings")
    mappings = data.get_editor_property("mappings")
    changed = False
    for mapping in mappings:
        if mapping.get_editor_property("action") != action:
            continue
        unreal.log("SetupMeleeInput: %s %s behaviour %s" % (context.get_name(), mapping.key.get_editor_property("key_name"),
                                                           mapping.get_editor_property("setting_behavior")))
        if mapping.get_editor_property("setting_behavior") != INHERIT:
            mapping.set_editor_property("setting_behavior", INHERIT)
            changed = True
    if changed:
        data.set_editor_property("mappings", mappings)
        context.set_editor_property("default_key_mappings", data)
        EAL.save_loaded_asset(context, only_if_is_dirty=False)
        unreal.log("SetupMeleeInput: saved %s" % path)
unreal.log("SetupMeleeInput: done")
