(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Behind cover: reload and catch its breath. This is the player's chance to move in.
  (`/Other5Combat/Enemies/BP_Gunman.Reload` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
  (`KismetSystemLibrary.Delay` (* (`/Other5Combat/Enemies/BP_Gunman.RestSeconds` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`))) (`KismetMathLibrary.RandomFloatInRange` 0.7 1.3)))
  (`self.FinishTask` true))
