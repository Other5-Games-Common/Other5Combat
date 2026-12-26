(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Run to where the target was last, look around, and give up.
  (`AIController.K2_ClearFocus` (`self.Brain`))
  (`/Other5Combat/Enemies/BP_Gunman.SetRunning` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)) true)
  (`|AIMoveTo` :`Pawn` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)) :`Destination` (`/Other5Combat/Enemies/BP_GunmanController.LastKnown` (`self.Brain`)) :`AcceptanceRadius` 100.0
    (:`then`)
    (:`OnSuccess` _)
    (:`OnFail` _))
  (`KismetSystemLibrary.Delay` 1.0)
  (`self.TurnBy` 110.0)
  (`KismetSystemLibrary.Delay` 1.2)
  (`self.TurnBy` -200.0)
  (`KismetSystemLibrary.Delay` 1.5)
  (set `/Other5Combat/Enemies/BP_GunmanController.HasClue` (`self.Brain`) false)
  (`self.FinishTask` true))

(event `self.ReceiveExitState`
  (params (Transition))
  (if (`KismetSystemLibrary.IsValid` (`self.Brain`))
    (`Controller.StopMovement` (`self.Brain`))))

(fn `TurnBy`
  (params (Degrees :type Float))
  (`Controller.SetControlRotation` (`self.Brain`) (`KismetMathLibrary.MakeRotator` :`Yaw` (+ (.yaw (`Controller.GetControlRotation` (`self.Brain`))) Degrees))))
