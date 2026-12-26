(event `self.ReceivePossess`
  (params (PossessedPawn))
  ; Remember the body this mind drives. Its settings (how fast it reacts, how well it aims) live on the body.
  (bind _gunman (cast `/Other5Combat/Enemies/BP_Gunman` PossessedPawn))
  (set `self.Gunman` _gunman)
  (set `self.LastHealth` (`Other5CombatLibrary.GetHealth` _gunman)))

(event `self.ReceiveTick`
  (params (DeltaSeconds))
  (`self.Sense` DeltaSeconds))

(event `self.ReceiveUnPossess`
  (params (UnpossessedPawn))
  ; Dead or replaced: let go of the trigger.
  (if (`KismetSystemLibrary.IsValid` (`self.Gunman`))
    (`/Other5Combat/Enemies/BP_Gunman.StopFiring` (`self.Gunman`))))

(fn `Sense`
  (params (DeltaSeconds :type Float))
  (if (`KismetSystemLibrary.IsValid` (`self.Gunman`))
    ; No living target: look for one among everyone it can see.
    (if (not (`self.IsFighter` (`self.Target`)))
      (bind _seen (`AIPerceptionComponent.GetCurrentlyPerceivedActors` (`self.Senses`) "/Script/AIModule.AISense_Sight"))
      (set `self.Target` (`self.NearestFighter` _seen))
      (set `self.SeenFor` 0.0))
    (if (`KismetSystemLibrary.IsValid` (`self.Target`))
      (`self.WatchTarget` DeltaSeconds)
     (else
      (set `self.HasTarget` false)
      (set `self.CanSeeTarget` false)))
    (`self.NoticeHurt`)))

(fn `IsFighter`
  (params (Actor :type "Actor Object Reference"))
  (returns (Fighter :type Boolean))
  ; Someone to shoot: alive, and not one of the enemies.
  (bind (_enemy _is_enemy) (cast `Other5Enemy` Actor :!pure true))
  (return (and (`KismetSystemLibrary.IsValid` Actor) (not _is_enemy) (> (`Other5CombatLibrary.GetHealth` Actor) 0.0))))

(fn `NearestFighter`
  (params (Actors :type "Array of Actor Object Reference"))
  (returns (Nearest :type "Actor Object Reference"))
  (locals (Best :type "Actor Object Reference") (BestDistance :type Float :default 1000000.0))
  (for _actor Actors
    (if (`self.IsFighter` _actor)
      (if (< (`Actor.GetDistanceTo` (`self.Gunman`) _actor) (`local.BestDistance`))
        (set `local.Best` _actor)
        (set `local.BestDistance` (`Actor.GetDistanceTo` (`self.Gunman`) _actor)))))
  (return (`local.Best`)))

(fn `WatchTarget`
  (params (DeltaSeconds :type Float))
  ; Keep track of where the target is while it can be seen, and for how long it has been in sight.
  (if (`self.LineOfSightTo` (`self.Target`))
    (set `self.CanSeeTarget` true)
    (set `self.LastKnown` (`Actor.K2_GetActorLocation` (`self.Target`)))
    (set `self.LastSeenAt` (`GameplayStatics.GetTimeSeconds`))
    (set `self.SeenFor` (+ (`self.SeenFor`) DeltaSeconds))
    ; Has it moved more than 4 m from where it was? Then it isn't camping, and the wait for a grenade starts again.
    (if (> (`KismetMathLibrary.Vector_Distance` (`self.LastKnown`) (`self.CampSpot`)) 400.0)
      (set `self.CampSpot` (`self.LastKnown`))
      (set `self.CampedSince` (`GameplayStatics.GetTimeSeconds`)))
   (else
    (set `self.CanSeeTarget` false)
    (set `self.SeenFor` 0.0)))
  (set `self.CanThrow` (`self.MayThrow`))
  ; Out of sight for too long: forget it, and go and look where it was last.
  (set `self.HasTarget` (< (- (`GameplayStatics.GetTimeSeconds`) (`self.LastSeenAt`)) (`/Other5Combat/Enemies/BP_Gunman.ForgetSeconds` (`self.Gunman`))))
  (if (not (`self.HasTarget`))
    (set `self.Target` null)
    (set `self.HasClue` true)))

(fn `NoticeHurt`
  (locals (Players :type "Array of Actor Object Reference"))
  ; Shot from out of sight: guess that it came from the nearest player, and go and look there.
  (if (and (not (`self.HasTarget`)) (< (`Other5CombatLibrary.GetHealth` (`self.Gunman`)) (`self.LastHealth`)))
    (for _player (`GameStateBase.PlayerArray` (`GameplayStatics.GetGameState`))
      (`KismetArrayLibrary.Array_Add` (`local.Players`) (`PlayerState.GetPawn` _player)))
    (bind _nearest (`self.NearestFighter` (`local.Players`)))
    (if (`KismetSystemLibrary.IsValid` _nearest)
      (set `self.LastKnown` (`Actor.K2_GetActorLocation` _nearest))
      (set `self.HasClue` true)))
  (set `self.LastHealth` (`Other5CombatLibrary.GetHealth` (`self.Gunman`))))

(fn `AimAtTarget`
  (params (DeltaSeconds :type Float))
  ; Bullets go where the controller looks. It starts off to one side and settles on the target the longer it has seen it.
  (if (`KismetSystemLibrary.IsValid` (`self.Target`))
    (bind (_eyes _eyes_rotation) (`Actor.GetActorEyesViewPoint` (`self.Gunman`)))
    (bind _look (`KismetMathLibrary.FindLookAtRotation` _eyes (`Actor.K2_GetActorLocation` (`self.Target`))))
    (bind _settled (`KismetMathLibrary.FClamp` (/ (`self.SeenFor`) (`/Other5Combat/Enemies/BP_Gunman.AimSettleSeconds` (`self.Gunman`))) 0.0 1.0))
    (bind _off (* (`self.AimSide`) (`/Other5Combat/Enemies/BP_Gunman.AimError` (`self.Gunman`)) (- 1.0 _settled)))
    (bind _aim (`KismetMathLibrary.MakeRotator` :`Pitch` (.pitch _look) :`Yaw` (+ (.yaw _look) _off)))
    ; Turn smoothly, but set up and down outright: without a focus, an AI Controller levels its aim again every frame.
    (bind _turned (`KismetMathLibrary.RInterpTo` (`self.GetControlRotation`) _aim DeltaSeconds 12.0))
    (`self.SetControlRotation` (`KismetMathLibrary.MakeRotator` :`Pitch` (.pitch _look) :`Yaw` (.yaw _turned)))))

(fn `MayShoot`
  (returns (Yes :type Boolean))
  (locals (Shooting :type Integer))
  ; Only a few gunmen shoot at once, so a group stays fair. The others wait for their turn.
  (bind _all (`GameplayStatics.GetAllActorsOfClass` "/Other5Combat/Enemies/BP_GunmanController.BP_GunmanController_C"))
  (for _other _all
    (if (and (!= _other self) (`/Other5Combat/Enemies/BP_GunmanController.IsShooting` _other))
      (set `local.Shooting` (+ (`local.Shooting`) 1))))
  (return (< (`local.Shooting`) (`/Other5Combat/Enemies/BP_Gunman.MaxShooters` (`self.Gunman`)))))

(fn `MayThrow`
  (returns (Yes :type Boolean))
  (locals (Recent :type Boolean))
  ; A grenade is for someone who has stayed in one place too long: in sight, 7 to 26 m away, and I have one left.
  (bind _away (`Actor.GetDistanceTo` (`self.Gunman`) (`self.Target`)))
  (bind _camped (- (`GameplayStatics.GetTimeSeconds`) (`self.CampedSince`)))
  (if (and (`self.CanSeeTarget`) (> _camped (`/Other5Combat/Enemies/BP_Gunman.CampSeconds` (`self.Gunman`))) (> _away 700.0) (< _away 2600.0)
      (> (`Other5InventoryComponent.GetGrenades` (`/Other5Combat/Enemies/BP_Gunman.Inventory` (`self.Gunman`))) 0))
    ; One at a time: not if any gunman, me included, threw one a moment ago.
    (bind _all (`GameplayStatics.GetAllActorsOfClass` "/Other5Combat/Enemies/BP_GunmanController.BP_GunmanController_C"))
    (for _other _all
      (bind _thrown_at (`/Other5Combat/Enemies/BP_GunmanController.LastThrowAt` _other))
      (if (and (> _thrown_at 0.0) (< (- (`GameplayStatics.GetTimeSeconds`) _thrown_at) (`/Other5Combat/Enemies/BP_Gunman.GrenadeEvery` (`self.Gunman`))))
        (set `local.Recent` true)))
    (return (not (`local.Recent`)))
   (else
    (return false))))

(fn `AimThrow`
  (params (DeltaSeconds :type Float))
  ; Look along the arc that lands a grenade at the target's feet. Grenades leave from just in front of the chest.
  (if (`KismetSystemLibrary.IsValid` (`self.Target`))
    (bind _hand (+ (`Actor.K2_GetActorLocation` (`self.Gunman`)) (`KismetMathLibrary.MakeVector` 0.0 0.0 50.0)))
    (bind _feet (- (`self.LastKnown`) (`KismetMathLibrary.MakeVector` 0.0 0.0 80.0)))
    (bind (_arc _reaches) (`GameplayStatics.BlueprintSuggestProjectileVelocity` _hand _feet (`/Other5Combat/Enemies/BP_Gunman.ThrowSpeed` (`self.Gunman`)) 0.0 "DoNotTrace" 0.0 false false))
    (if _reaches
      (bind _aim (`KismetMathLibrary.MakeRotFromX` _arc))
      (bind _turned (`KismetMathLibrary.RInterpTo` (`self.GetControlRotation`) _aim DeltaSeconds 12.0))
      (`self.SetControlRotation` (`KismetMathLibrary.MakeRotator` :`Pitch` (.pitch _aim) :`Yaw` (.yaw _turned))))))
