(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; It has just spotted you: stop and turn to you for a moment before the fight starts, so you can react too.
  (`Controller.StopMovement` (`self.Brain`))
  (`AIController.K2_SetFocus` (`self.Brain`) (`/Other5Combat/Enemies/BP_GunmanController.Target` (`self.Brain`)))
  (`KismetSystemLibrary.Delay` (`/Other5Combat/Enemies/BP_Gunman.ReactSeconds` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`))))
  (`self.FinishTask` true))
