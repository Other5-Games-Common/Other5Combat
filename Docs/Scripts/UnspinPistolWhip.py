# Editor Python (also headless: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this>), rerunnable.
# Takes the hip turn out of Countess's Primary Attack B retarget (MM_Countess_Primary_Attack_B_Normal, the pistol-whip):
# her hips turn almost a full circle during the chop, and the weapon anim BPs blend the UpperBody slot in mesh space, so
# the whole torso spun round with them. Each frame's pelvis gets turned back about the vertical axis to face where the
# mannequin's pelvis faces in its reference pose; the chop itself (spine, arms) is left as it is.
# The animation is licensed Paragon art: run this on the real file (Other5Library.ps1 -Apply), then copy it back into the
# Other5 library (Other5Characters/Content/Countess/MannyAnimations); git only has the stand-in.
import math
import unreal

Path = "/Other5Characters/Countess/MannyAnimations/MM_Countess_Primary_Attack_B_Normal"
Bone = "pelvis"
Out = []


def log(s):
	Out.append(s)
	unreal.log("UnspinPistolWhip: " + s)


def Heading(Q, Axis):
	V = Q.rotate_vector(Axis)
	return math.degrees(math.atan2(V.y, V.x))


Anim = unreal.load_asset(Path)
if unreal.EditorAssetLibrary.get_metadata_tag(Anim, "Other5StandIn"):
	raise RuntimeError(Path + " is the stand-in: apply the Other5 library first")
Skel = Anim.get_editor_property("skeleton")
Ref = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, Bone, 0, False)   # replaced below by the reference pose
try:
	Ref = unreal.AnimPoseExtensions.get_ref_bone_pose(unreal.AnimPoseExtensions.get_reference_pose(Skel), Bone, unreal.AnimPoseSpaces.LOCAL)
except Exception as E:
	log("no reference pose (%s); using MM_Pistol_Melee's first frame" % E)
	Ref = unreal.AnimationLibrary.get_bone_pose_for_frame(unreal.load_asset("/Other5Characters/Mannequin/Animations/Actions/MM_Pistol_Melee"), Bone, 0, False)
RefQ = Ref.rotation
# The pelvis axis that lies flattest in the reference pose gives the heading.
Axis = min((unreal.Vector(1, 0, 0), unreal.Vector(0, 1, 0), unreal.Vector(0, 0, 1)), key=lambda A: abs(RefQ.rotate_vector(A).z))
RefHeading = Heading(RefQ, Axis)

Frames = unreal.AnimationLibrary.get_num_frames(Anim)
Pos, Rot, Scl, Turns = [], [], [], []
for F in range(Frames):
	T = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, Bone, F, False)
	Turn = Heading(T.rotation, Axis) - RefHeading
	Turn = (Turn + 180.0) % 360.0 - 180.0
	Back = unreal.Quat()
	Back.set_from_euler(unreal.Vector(0, 0, -Turn))
	Q = Back * T.rotation
	Pos.append(T.translation)
	Rot.append(Q)
	Scl.append(T.scale3d)
	Turns.append("%.0f" % Turn)
log("pelvis turn by frame before: " + ",".join(Turns))

Controller = Anim.get_editor_property("controller")
Controller.open_bracket(unreal.Text("Unspin pelvis"), False)
Controller.set_bone_track_keys(Bone, Pos, Rot, Scl, False)
Controller.close_bracket(False)
After = []
for F in range(Frames):
	T = unreal.AnimationLibrary.get_bone_pose_for_frame(Anim, Bone, F, False)
	After.append("%.0f" % ((Heading(T.rotation, Axis) - RefHeading + 180.0) % 360.0 - 180.0))
log("after: " + ",".join(After))
unreal.EditorAssetLibrary.save_loaded_asset(Anim, False)
with open(unreal.Paths.project_saved_dir() + "UnspinPistolWhip.txt", "w") as File:
	File.write("\n".join(Out) + "\n")
