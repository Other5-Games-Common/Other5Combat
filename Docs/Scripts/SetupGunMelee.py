# Editor Python: Other5Combat's melee strike (the gun bash), rerunnable. Run in the editor:
#   py "<repo>/Plugins/Other5Combat/Docs/Scripts/SetupGunMelee.py"
# - Imports the whoosh and impact (Docs/Audio/GunMelee*.wav, our own CC0 sounds) and the HUD icon
#   (Docs/Art/T_Icon_Melee.png, drawn by MakeMeleeIcon.ps1).
# - Makes the strike montages (AM_MM_Pistol_Whip, AM_MM_Rifle_Crack, AM_MM_Rifle_ButtStroke) from the mannequin pistol
#   bash (/Other5Characters/Mannequin/Animations/Actions/MM_Pistol_Melee: no licensed art, so they work in any
#   Creation), upper body so the legs keep running. Until Dec 2026 they were Countess's sword attacks; those moved to the
#   Other5Countess plugin (Melee/, DA_CountessCombatAnims), which a character gets by setting it as Combat Anim Set on
#   its Other5 Inventory component (CubeEscape does; Other5Countess's SetupCountessMelee.py makes them).
#   Each gets the melee ability's strike notify (AN_Melee) on its impact frame and a whoosh just before it.
# - Gives each weapon its MeleeMontage, and BP_Other5Melee its default montage and hit feel.
# - Makes the HUD's melee cooldown tile, WBP_MeleeCooldown (a copy of WBP_DashCooldown with the melee tag and icon).
import os
import unreal

Lib = unreal.EditorAssetLibrary
Tools = unreal.AssetToolsHelpers.get_asset_tools()
Docs = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
Actions = "/Other5Combat/Characters/Heroes/Animations/Actions"
Bash = "/Other5Characters/Mannequin/Animations/Actions/MM_Pistol_Melee"

# montage: (source animation, strike time, whoosh time, rate scale, slot, blend out, clip end or 0 for all of it); times in seconds of the animation. The strike times
# are where the right hand moves fastest (traced with AnimPose: 0.10 s in the bash). Played backwards (negative rate
# scale), a whoosh goes just after the strike in the animation, so just before it in play.
Montages = {
	"AM_MM_Pistol_Whip": (Bash, 0.10, 0.0, 1.0, "UpperBody", 0.25, 0),
	"AM_MM_Rifle_ButtStroke": (Bash, 0.10, 0.0, 1.0, "UpperBody", 0.25, 0),
	"AM_MM_Rifle_Crack": (Bash, 0.10, 0.0, 1.0, "UpperBody", 0.25, 0),
}
Weapons = {
	"/Other5Combat/Weapons/Pistol/DA_Pistol": "AM_MM_Pistol_Whip",
	"/Other5Combat/Weapons/Rifle/DA_Rifle": "AM_MM_Rifle_Crack",
	"/Other5Combat/Weapons/Shotgun/DA_Shotgun": "AM_MM_Rifle_Crack",
}


def log(s):
	unreal.log("SetupGunMelee: " + s)


def Import(File, Folder, Name):
	Have = unreal.load_asset(Folder + "/" + Name)
	if Have is not None:
		return Have
	Task = unreal.AssetImportTask()
	Task.set_editor_property("filename", File)
	Task.set_editor_property("destination_path", Folder)
	Task.set_editor_property("destination_name", Name)
	Task.set_editor_property("automated", True)
	Task.set_editor_property("save", True)
	Tools.import_asset_tasks([Task])
	log("imported " + Name)
	return unreal.load_asset(Folder + "/" + Name)


def Sounds():
	Out = {}
	for Kind in ("Whoosh", "Impact"):
		W = Import(os.path.join(Docs, "Audio", "GunMelee%s.wav" % Kind), "/Other5Combat/Audio/Melee", "SW_GunMelee" + Kind)
		Out[Kind] = W
	return Out


def Icon():
	T = Import(os.path.join(Docs, "Art", "T_Icon_Melee.png"), "/Other5Combat/UI/Hud", "T_Icon_Melee")
	Dash = unreal.load_asset("/Other5Combat/UI/Hud/T_Icon_Dash")
	for P in ("compression_settings", "lod_group", "mip_gen_settings", "srgb", "never_stream"):
		T.set_editor_property(P, Dash.get_editor_property(P))
	Lib.save_loaded_asset(T, False)
	return T


def Montage(Name, Source, Strike, Whoosh, Rate, Slot, BlendOut, ClipEnd, Sound):
	Path = Actions + "/" + Name
	M = unreal.load_asset(Path)   # (not does_asset_exist: a headless run's asset registry may not have scanned it yet)
	if M is not None:
		for Track in ("Strike", "Sound"):   # remade each run, so the notifies never double up
			if Track in [str(T) for T in unreal.AnimationLibrary.get_animation_notify_track_names(M)]:
				unreal.AnimationLibrary.remove_animation_notify_track(M, Track)
	else:
		F = unreal.AnimMontageFactory()
		F.set_editor_property("source_animation", unreal.load_asset(Source))
		M = Tools.create_asset(Name, Actions, unreal.AnimMontage, F)
	# UpperBody: the weapon anim BPs (ABP_TP_Pistol, ABP_TP_Rifle) blend that slot in above the hips only (in mesh space,
	# so a hip turn still turns the torso), and the legs keep walking or standing; DefaultSlot plays the whole body.
	# (Tracks[0] hands back a copy: change it, then put it back, or the slot stays DefaultSlot.)
	Tracks = list(M.get_editor_property("slot_anim_tracks"))
	Track = Tracks[0]
	Track.set_editor_property("slot_name", Slot)
	# Clip end: play only the animation up to there (a backwards montage then starts that far in).
	AnimTrack = Track.get_editor_property("anim_track")
	Segments = list(AnimTrack.get_editor_property("anim_segments"))
	Segment = Segments[0]
	Segment.set_editor_property("anim_reference", unreal.load_asset(Source))
	Full = Segment.get_editor_property("anim_reference").get_play_length()
	Segment.set_editor_property("anim_start_time", 0.0)
	Segment.set_editor_property("anim_end_time", ClipEnd if ClipEnd > 0 else Full)
	Segments[0] = Segment
	AnimTrack.set_editor_property("anim_segments", Segments)
	Track.set_editor_property("anim_track", AnimTrack)
	Tracks[0] = Track
	M.set_editor_property("slot_anim_tracks", Tracks)
	if str(M.get_editor_property("slot_anim_tracks")[0].get_editor_property("slot_name")) != Slot:
		raise RuntimeError(Name + ": slot didn't change")
	for Prop, Seconds in (("blend_in", 0.08), ("blend_out", BlendOut)):
		B = M.get_editor_property(Prop)
		B.set_editor_property("blend_time", Seconds)
		M.set_editor_property(Prop, B)
	M.set_editor_property("rate_scale", Rate)
	Strikes = unreal.load_class(None, "/Other5Combat/Characters/Heroes/Abilities/AN_Melee.AN_Melee_C")
	unreal.AnimationLibrary.add_animation_notify_track(M, "Strike")
	unreal.AnimationLibrary.add_animation_notify_event(M, "Strike", Strike, Strikes)
	unreal.AnimationLibrary.add_animation_notify_track(M, "Sound")
	N = unreal.AnimationLibrary.add_animation_notify_event(M, "Sound", Whoosh, unreal.AnimNotify_PlaySound)
	N.set_editor_property("sound", Sound)
	Lib.save_loaded_asset(M, False)
	log("%s: %.2f s, strike %.2f, rate %.1f" % (Name, M.get_play_length(), Strike, Rate))
	return M


def Tile(IconTexture):
	Path = "/Other5Combat/UI/Hud/WBP_MeleeCooldown"
	if unreal.load_asset(Path) is None:
		Lib.duplicate_asset("/Other5Combat/UI/Hud/WBP_DashCooldown", Path)
	BP = unreal.load_asset(Path)
	unreal.BlueprintEditorLibrary.compile_blueprint(BP)
	CDO = unreal.get_default_object(BP.generated_class())
	Tag = unreal.GameplayTag()
	Tag.import_text('(TagName="GameplayCue.Character.Melee.Cooldown")')
	CDO.set_editor_property("cooldown_tag", Tag)
	CDO.set_editor_property("icon_texture", IconTexture)
	Image = unreal.load_object(None, Path + ".WBP_MeleeCooldown:WidgetTree.Icon")   # (the designer preview)
	Brush = Image.get_editor_property("brush")
	Brush.set_editor_property("resource_object", IconTexture)
	Image.set_editor_property("brush", Brush)
	Lib.save_loaded_asset(BP, False)
	log("tile " + CDO.get_editor_property("cooldown_tag").export_text())


S = Sounds()
Made = {N: Montage(N, *Args, S["Whoosh"]) for N, Args in Montages.items()}
for Path, N in Weapons.items():
	D = unreal.load_asset(Path)
	D.set_editor_property("melee_montage", Made[N])
	Lib.save_loaded_asset(D, False)
Ability = unreal.load_asset("/Other5Combat/Characters/Abilities/BP_Other5Melee")
A = unreal.get_default_object(Ability.generated_class())
A.set_editor_property("montage", Made["AM_MM_Pistol_Whip"])
A.set_editor_property("hit_sound", S["Impact"])
A.set_editor_property("hit_camera_shake_scale", 3.5)
A.set_editor_property("hit_stop_seconds", 0.06)
A.set_editor_property("follow_through_seconds", 0.5)   # the crack has only 0.1 s left after the hit: slow that down
Lib.save_loaded_asset(Ability, False)
Tile(Icon())
log("done")
