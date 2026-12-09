# Other5Combat audio sources

| Asset | Used for | Source | Licence |
|---|---|---|---|
| `/Other5Combat/Audio/Melee/SW_GunMeleeWhoosh` (`GunMeleeWhoosh.wav`) | The gun bash's swing (a Play Sound notify on `AM_MM_Pistol_Whip` and `AM_MM_Rifle_ButtStroke`) | Copy of CubeEscape's `Docs/Audio/Creatures/MeleeWhoosh03.wav`, synthesised by its `SetupSounds.py` | Ours, CC0 |
| `/Other5Combat/Audio/Melee/SW_GunMeleeImpact` (`GunMeleeImpact.wav`) | The gun bash landing (`BP_Other5Melee` Hit Sound) | Copy of CubeEscape's `Docs/Audio/Creatures/MeleeImpact02.wav`, as above | Ours, CC0 |

Copies rather than references: Other5Combat doesn't depend on Other5Creatures. `Docs/Scripts/SetupGunMelee.py` imports them.
