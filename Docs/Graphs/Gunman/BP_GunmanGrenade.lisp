(event `self.ReceiveTick`
  (params (DeltaSeconds))
  ; Blink three times a second, so players see it and run.
  (`SceneComponent.SetVisibility` :`self` (`self.Blink`) :`bNewVisibility` (< (`KismetMathLibrary.Fraction` (* (`GameplayStatics.GetTimeSeconds`) 3.0)) 0.5)))

(event `self.OnExploded`
  ; The explosion has its own light.
  (`self.SetActorTickEnabled` false)
  (`SceneComponent.SetVisibility` :`self` (`self.Blink`) :`bNewVisibility` false))
