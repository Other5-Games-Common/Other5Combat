(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Walk to a random spot near home, stand there for a moment, and finish. The tree then starts the next one.
  (bind _gunman (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
  (`AIController.K2_ClearFocus` (`self.Brain`))
  (`/Other5Combat/Enemies/BP_Gunman.SetRunning` _gunman false)
  (bind _spot (`NavigationSystemV1.K2_GetRandomReachablePointInRadius` (`Other5Enemy.GetHome` _gunman) (`/Other5Combat/Enemies/BP_Gunman.PatrolRadius` _gunman)))
  (`|AIMoveTo` :`Pawn` _gunman :`Destination` _spot :`AcceptanceRadius` 50.0
    (:`then`)
    (:`OnSuccess` _)
    (:`OnFail` _))
  (`KismetSystemLibrary.Delay` (`KismetMathLibrary.RandomFloatInRange` 1.0 3.0))
  (`self.FinishTask` true))

(event `self.ReceiveExitState`
  (params (Transition))
  (if (`KismetSystemLibrary.IsValid` (`self.Brain`))
    (`Controller.StopMovement` (`self.Brain`))))
