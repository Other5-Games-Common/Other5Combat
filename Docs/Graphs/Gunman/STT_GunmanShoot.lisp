(event `self.ReceiveLatentEnterState`
  (params (Transition))
  (`Controller.StopMovement` (`self.Brain`))
  (if (and (`/Other5Combat/Enemies/BP_GunmanController.CanSeeTarget` (`self.Brain`)) (`/Other5Combat/Enemies/BP_GunmanController.MayShoot` (`self.Brain`)))
    ; Its turn: raise the gun, then fire one burst.
    (set `/Other5Combat/Enemies/BP_GunmanController.IsShooting` (`self.Brain`) true)
    (`AIController.K2_ClearFocus` (`self.Brain`))
    (set `/Other5Combat/Enemies/BP_GunmanController.AimSide` (`self.Brain`) (`KismetMathLibrary.RandomFloatInRange` -1.0 1.0))
    (set `self.Aiming` true)
    (`KismetSystemLibrary.Delay` (`/Other5Combat/Enemies/BP_Gunman.AimSeconds` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`))))
    (`/Other5Combat/Enemies/BP_Gunman.StartFiring` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
    (`KismetSystemLibrary.Delay` (`/Other5Combat/Enemies/BP_Gunman.BurstSeconds` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`))))
    (`/Other5Combat/Enemies/BP_Gunman.StopFiring` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
    (`self.FinishTask` true)
   (else
    ; Can't see the target, or enough others are shooting: wait a moment and move on.
    (`KismetSystemLibrary.Delay` 0.4)
    (`self.FinishTask` false))))

(event `self.ReceiveLatentTick`
  (params (DeltaTime))
  (if (`self.Aiming`)
    (`/Other5Combat/Enemies/BP_GunmanController.AimAtTarget` (`self.Brain`) DeltaTime)))

(event `self.ReceiveExitState`
  (params (Transition))
  ; Whatever ended this (the burst is over, the target is gone), let go of the trigger and give up the turn.
  (set `self.Aiming` false)
  (if (`KismetSystemLibrary.IsValid` (`self.Brain`))
    (set `/Other5Combat/Enemies/BP_GunmanController.IsShooting` (`self.Brain`) false)
    (if (`KismetSystemLibrary.IsValid` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
      (`/Other5Combat/Enemies/BP_Gunman.StopFiring` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`))))))
