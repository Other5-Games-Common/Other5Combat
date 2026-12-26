(fn `StartFiring`
  ; Hold the trigger. The fire ability shoots as long as it is held, the same as for a player.
  (`Other5AbilityInputComponent.PressInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Fire")))

(fn `StopFiring`
  (`Other5AbilityInputComponent.ReleaseInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Fire")))

(fn `Reload`
  (`Other5AbilityInputComponent.PressInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Reload"))
  (`Other5AbilityInputComponent.ReleaseInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Reload")))

(fn `ThrowGrenade`
  ; The throw ability uses up one of the inventory's grenades and throws it where the gunman is looking.
  (`Other5AbilityInputComponent.PressInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Grenade"))
  (`Other5AbilityInputComponent.ReleaseInputTag` (`self.AbilityInput`) (struct :`TagName` "InputTag.Weapon.Grenade")))

(fn `SetRunning`
  (params (Running :type Boolean))
  (set `CharacterMovementComponent.MaxWalkSpeed` (`self.CharacterMovement`)
    (select `bool` Running :`false` (`self.WalkSpeed`) :`true` (`self.RunSpeed`))))
