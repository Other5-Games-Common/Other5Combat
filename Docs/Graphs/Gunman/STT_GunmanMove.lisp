(event `self.ReceiveLatentEnterState`
  (params (Transition))
  ; Ask the Environment Query for a spot (cover, or a place to shoot from). The answer comes to SpotFound.
  (set `self.Active` true)
  (bind _gunman (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)))
  (`/Other5Combat/Enemies/BP_Gunman.SetRunning` _gunman true)
  (`AIController.K2_SetFocus` (`self.Brain`) (`/Other5Combat/Enemies/BP_GunmanController.Target` (`self.Brain`)))
  (bind _query (`EnvQueryManager.RunEQSQuery` (`self.Query`) _gunman "SingleResult"))
  (add `EnvQueryInstanceBlueprintWrapper.OnQueryFinishedEvent` _query (delegate `SpotFound`)))

(event `SpotFound`
  (params (QueryInstance :type "EnvQueryInstanceBlueprintWrapper Object Reference") (QueryStatus :type "EEnvQueryStatus Enum"))
  (if (`self.Active`)
    ; Go there, still facing the target. No spot found: carry on from here.
    (bind (_spots _found) (`EnvQueryInstanceBlueprintWrapper.GetQueryResultsAsLocations` QueryInstance))
    (if _found
      (`|AIMoveTo` :`Pawn` (`/Other5Combat/Enemies/BP_GunmanController.Gunman` (`self.Brain`)) :`Destination` (`KismetArrayLibrary.Array_Get` _spots 0) :`AcceptanceRadius` 40.0
        (:`then`)
        (:`OnSuccess` (`self.FinishTask` true))
        (:`OnFail` (`self.FinishTask` false)))
     (else
      (`self.FinishTask` false)))))

(event `self.ReceiveExitState`
  (params (Transition))
  (set `self.Active` false)
  (if (`KismetSystemLibrary.IsValid` (`self.Brain`))
    (`Controller.StopMovement` (`self.Brain`))))
