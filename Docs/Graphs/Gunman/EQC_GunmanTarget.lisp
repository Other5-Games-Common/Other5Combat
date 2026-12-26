(fn `ProvideSingleActor`
  ; The query asks "where is the target?": the one the gunman's controller is after.
  (bind (_brain _ok) (cast `/Other5Combat/Enemies/BP_GunmanController` (`Pawn.GetController` (cast `Pawn` QuerierActor :!pure true)) :!pure true))
  (return (`/Other5Combat/Enemies/BP_GunmanController.Target` _brain)))
