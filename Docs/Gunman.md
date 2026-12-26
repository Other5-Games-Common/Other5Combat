# Gunman: an enemy that shoots back

A humanoid enemy that carries a real gun. It patrols, spots you, steps out to shoot in bursts, takes cover, reloads,
and comes looking when it loses you. All of its thinking is in Blueprints, a StateTree and environment queries.

## Try it
Open `Enemies/L_GunmanLab`, drag in one of these and press Play:

| Blueprint | Gun | Plays like |
|---|---|---|
| `BP_GunmanRifleman` | Rifle | Keeps its distance and works from cover |
| `BP_GunmanRusher` | Shotgun | Runs in close; less health |
| `BP_GunmanGuard` | Pistol | Stays near its post; slower to react |

At most `MaxShooters` (2) shoot at once, and gunmen can't hurt each other.

## Make your own
Make a child Blueprint of `BP_Gunman` and change its settings: `ReactSeconds`, `AimError`, `BurstSeconds`,
`RestSeconds`, `PatrolRadius`, `CoverQuery`, `ShootQuery`, its health, and the gun in its inventory's Starting Weapons.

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
