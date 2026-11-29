# Remappable combat controls (Other5 Docs/InputRemapping.md): gives these Input Actions player-mappable key settings,
# so their mappings in IMC_Default_KBM / IMC_Default_Gamepad (which inherit settings from the action) show in
# Settings > Controls under the display names below, and a rebind there drives gameplay (the ability input component
# and the inventory bind the action, not the key). Saved with the other bindings by the engine's
# UEnhancedInputUserSettings. Mappings that already override their settings (Jump, Fire, Reload...) are left alone.
# Rerunnable:
#   UnrealEditor-Cmd.exe Other5.uproject -run=pythonscript -script="<this file>"
import unreal

EAL = unreal.EditorAssetLibrary
FOLDER = "/Other5Combat/Input/Actions/"
CONTEXTS = ["/Other5Combat/Input/Mappings/IMC_Default_KBM", "/Other5Combat/Input/Mappings/IMC_Default_Gamepad"]

# Action, mapping name (unique across a creation's contexts), display name.
ACTIONS = [
    ("IA_Melee", "Melee", "Melee Attack"),
    ("IA_ADS", "ADS", "Aim Down Sights"),
    ("IA_Grenade", "Grenade", "Throw Grenade"),
    ("IA_Interact", "Interact", "Interact"),
    ("IA_HealthPack", "HealthPack", "Use Health Pack"),
    ("IA_QuickSlot1", "QuickSlot1", "Quick Slot 1"),
    ("IA_QuickSlot2", "QuickSlot2", "Quick Slot 2"),
    ("IA_QuickSlot3", "QuickSlot3", "Quick Slot 3"),
    ("IA_QuickSlot_CycleForward", "QuickSlotNext", "Next Quick Slot"),
    ("IA_QuickSlot_CycleBackward", "QuickSlotPrevious", "Previous Quick Slot"),
]

actions = []
for asset, name, display in ACTIONS:
    action = unreal.load_asset(FOLDER + asset)
    settings = unreal.new_object(unreal.PlayerMappableKeySettings, outer=action)
    settings.set_editor_property("name", name)
    settings.set_editor_property("display_name", display)
    action.set_editor_property("player_mappable_key_settings", settings)
    EAL.save_loaded_asset(action, only_if_is_dirty=False)
    actions.append(action)

# Their mappings take the settings from the action (the default; set here in case one was changed).
INHERIT = unreal.PlayerMappableKeySettingBehaviors.INHERIT_SETTINGS_FROM_ACTION
for path in CONTEXTS:
    context = unreal.load_asset(path)
    data = context.get_editor_property("default_key_mappings")
    mappings = data.get_editor_property("mappings")
    changed = False
    for mapping in mappings:
        if mapping.get_editor_property("action") in actions and mapping.get_editor_property("setting_behavior") != INHERIT:
            mapping.set_editor_property("setting_behavior", INHERIT)
            changed = True
    if changed:
        data.set_editor_property("mappings", mappings)
        context.set_editor_property("default_key_mappings", data)
        EAL.save_loaded_asset(context, only_if_is_dirty=False)
        unreal.log("SetupMappableInput: saved %s" % path)
unreal.log("SetupMappableInput: done")
