# Gunman: an enemy that shoots back

A humanoid enemy that carries a real gun. It patrols, spots you, steps out to shoot in bursts, takes cover, reloads,
and comes looking when it loses you. All of its thinking is in Blueprints, a StateTree and environment queries.

## Try it
Open `Enemies/L_GunmanLab`, drag in one of these and press Play:

| Blueprint | Gun | Plays like |
|---|---|---|
| `BP_GunmanRifleman` | Rifle, 2 grenades | Keeps its distance and works from cover |
| `BP_GunmanRusher` | Shotgun | Runs in close; less health |
| `BP_GunmanGuard` | Pistol | Stays near its post; slower to react |

Stay in one spot for `CampSeconds` (7) and a gunman who can see you, 7 to 26 m away, throws a grenade. It bounces, blinks red
and goes off 3 seconds after the throw, so you can run. Between them, gunmen throw one every `GrenadeEvery` (10) seconds at most.

At most `MaxShooters` (2) shoot at once, and gunmen can't hurt each other.

## Learn to build one
Six lessons in **Tools > Other5 Guides**, under Gameplay. Each ends with something to play.

| Lesson | You end up with |
|---|---|
| Add enemies that shoot back | Finished gunmen in your own map |
| Make the gunman yours | Your own body, gun and difficulty |
| Give an enemy eyes and ears | A guard that turns when it sees you, or hears a creaky floor |
| Teach an enemy to decide | It patrols, goes to look, and gives up |
| Make an enemy shoot fairly | A warning, a burst, then a reload |
| Teach an enemy to use cover | It hides behind whatever you built |

The first needs only your first creation. Lessons 3 to 6 build one guard, in order.

`Docs/Scripts/MakeGunmanGuides.py` makes the lessons. `Content/Python/gunman_lessons.py` does each step's **Do it for me** and
checks it: change a step there and in the lesson's text together.

To follow every lesson from an empty Creation, run this from the main repo. Its config is the main `GuideRun.json` plus the
lessons' buttons that only show once a window is open:

```powershell
.\Tests\Guides\Run-AllGuides.ps1 -Sequence Guide_FirstCreation,Guide_Gunmen,Guide_YourGunman,Guide_EnemySenses,Guide_EnemyDecides,Guide_EnemyShoots,Guide_EnemyCover
```

## Make your own
Make a child Blueprint of `BP_Gunman` and change its settings: `ReactSeconds`, `AimError`, `BurstSeconds`,
`RestSeconds`, `PatrolRadius`, `CampSeconds`, `CoverQuery`, `ShootQuery`, its health, and its inventory's Starting Weapons and Starting Grenades.

## Give it another look (optional)
Gunmen wear Manny or Quinn, which come with Other5Characters, so you need nothing else. To change that:
- **A character on the mannequin skeleton**: set it on the child Blueprint's Mesh.
- **Any other humanoid, such as a Paragon hero**: follow
  [Add a new character](https://other5.xyz/Creators/AddingACharacter) up to its IK Retargeter. Then, instead of your
  player character, add the entry to the **Skins** component of your gunman: its Retargeted Mesh and Retargeter.
  Its gun, animations and AI stay the same. Your Creation then needs that character's plugin too.

## How it fits together
- `BP_GunmanController`: sight, who the target is, aiming, and whose turn it is to shoot.
- `ST_Gunman`: what to do next. Its steps are the `STT_Gunman...` tasks.
- `EQS_FindCover`, `EQS_FindShootSpot`, `EQS_CloseIn`: where to stand.

The graphs' text is in `Docs/Graphs/Gunman`. `Docs/Scripts/BuildGunman.py` rebuilds everything from it, replacing changes
made by hand to these assets, so put your own changes in child Blueprints or copies.
