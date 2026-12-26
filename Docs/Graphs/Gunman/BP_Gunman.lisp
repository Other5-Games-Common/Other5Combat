(fn `StartFiring`
  ; Hold the trigger. The fire ability shoots as long as it is held, the same as for a player.
  (`Other5AbilityInputComponent.PressInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Fire")))

(fn `StopFiring`
  (`Other5AbilityInputComponent.ReleaseInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Fire")))

(fn `Reload`
  (`Other5AbilityInputComponent.PressInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Reload"))
  (`Other5AbilityInputComponent.ReleaseInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Reload")))

(fn `SetRunning`
  (params (Running :type Boolean))
  (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`)
    (select `bool` Running :`false` (`self.WalkSpeed`) :`true` (`self.RunSpeed`))))
