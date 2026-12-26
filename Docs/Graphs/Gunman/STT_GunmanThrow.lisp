(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; You stayed in one place too long: stop, aim along the arc for a moment, and throw.
  (`Controller.StopMovement` (`self.Brain`))
  (`AIController.K2_ClearFocus` (`self.Brain`))
  (set `/Other5Combat/Enemies/BP_GunmanController.LastThrowAt` (`self.Brain`) (`GameplayStatics.GetTimeSeconds`))
  (set `self.Aiming` true)
  (`KismetSystemLibrary.Delay` 0.7)
  ; One last look along the arc, right before it leaves the hand.
  (`/Other5Combat/Enemies/BP_GunmanController.AimThrow` (`self.Brain`) 1.0)
  (`/Other5Combat/Enemies/BP_Gunman.ThrowGrenade` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
  (set `self.Aiming` false)
  ; Let the throwing animation finish.
  (`KismetSystemLibrary.Delay` 0.8)
  (`self.FinishTask` true))

(event `self.ReceiveLatentTick`
  (params (DeltaTime))
  (if (`self.Aiming`)
    (`/Other5Combat/Enemies/BP_GunmanController.AimThrow` (`self.Brain`) DeltaTime)))

(event `self.ReceiveExitState`
  (params (Transition))
  (set `self.Aiming` false))
