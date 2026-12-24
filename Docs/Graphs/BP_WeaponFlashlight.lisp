; BP_WeaponFlashlight: a light on the weapon in hand that its player switches on and off (L by default, remappable in
; Settings > Controls as "Weapon Flashlight"). In Unreal MCP's Blueprint graph DSL (BlueprintDslToolset.Write); the
; asset's shell, input assets and Spot light come from Docs/Scripts/SetupWeaponFlashlight.py.
;
; How to use it: spawn it on the server with the player's pawn as its Owner, and attach it to the pawn (CubeEscape's
; Hex shop does this for players who bought the flashlight). It replicates, so everyone sees the light; it goes away
; with its pawn. Change the beam on its Spot component (colour, intensity, cone, range) and Offset (from the weapon).
;
; Variables: bOn (RepNotify, whether the light is on), Offset (Vector, editable), ToggleContext (the
; input), Weapon (the weapon actor Spot rides on, this machine), bInputReady. ServerToggle is Run on Server, Reliable.

(event `self.ReceiveBeginPlay`
  ; Every machine: start watching the pawn (its input, the weapon in its hands).
  (`KismetSystemLibrary.K2_SetTimer` self "Watch" 0.1 true))

(event `Watch`
  ; Every 0.1 s: go when the pawn has gone (server), take the player's input once (their own machine), and keep the light
  ; on the weapon in hand.
  (if (not (`KismetSystemLibrary.IsValid` (`Actor.GetOwner` self)))
    (if (`Actor.HasAuthority` self)
      (`Actor.K2_DestroyActor` self))
    (return))
  (cast `Pawn` (`Actor.GetOwner` self)
    (:`then`
      (bind pawn _aspawn)
      (if (and (not (`self.bInputReady`)) (`Pawn.IsLocallyControlled` pawn))
        (cast `PlayerController` (`Pawn.GetController` pawn)
          (:`then`
            (`Actor.EnableInput` self _asplayer_controller)
            (`Other5Input.AddMappingContext` _asplayer_controller (`self.ToggleContext`) 1)
            (set `self.bInputReady` true))
          (:`CastFailed`)))
      (cast `Other5InventoryComponent` (`Actor.GetComponentByClass` pawn "/Script/Other5.Other5InventoryComponent")
        (:`then`
          (bind held (`Other5InventoryComponent.GetActiveWeaponActor` _asother_5inventory_component))
          (if (!= held (`self.Weapon`))
            (set `self.Weapon` held)
            (if (`KismetSystemLibrary.IsValid` held)
              (`SceneComponent.K2_AttachToComponent` (`self.Spot`) (`Actor.K2_GetRootComponent` held) "None" "SnapToTarget" "SnapToTarget" "KeepWorld" false)
              (`SceneComponent.K2_SetRelativeLocation` (`self.Spot`) (`self.Offset`) false false)
              (else
                (`SceneComponent.K2_AttachToComponent` (`self.Spot`) (`Actor.K2_GetRootComponent` self) "None" "SnapToTarget" "SnapToTarget" "KeepWorld" false))))
          (`self.Refresh`))
        (:`CastFailed`)))
    (:`CastFailed`)))

(event `self.ReceiveTick`
  ; Every frame while lit: point the beam where its player aims (the weapon's own root points off to the side).
  (if (`SceneComponent.IsVisible` (`self.Spot`))
    (cast `Pawn` (`Actor.GetOwner` self)
      (:`then`
        (`SceneComponent.K2_SetWorldRotation` (`self.Spot`) (`Pawn.GetBaseAimRotation` _aspawn) false false))
      (:`CastFailed`))))

(event `EnhancedInput|/Other5Combat/Input/Actions/IA_WeaponFlashlight`
  ; The player's key: ask the server to switch it.
  (:`Started` (`self.ServerToggle`)))

(event `ServerToggle`
  ; Run on Server (Reliable): switch the light; bOn replicates to everyone.
  (set `self.bOn` (not (`self.bOn`)))
  (`self.Refresh`))

(fn `OnRep_bOn`
  (`self.Refresh`))

(fn `Refresh`
  ; Shown while on and on a weapon.
  (`SceneComponent.SetVisibility` (`self.Spot`) (and (`self.bOn`) (`KismetSystemLibrary.IsValid` (`self.Weapon`))) false))
