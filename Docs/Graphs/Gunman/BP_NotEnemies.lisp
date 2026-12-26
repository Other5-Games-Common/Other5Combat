(fn `CanApplyGameplayEffect`
  ; Enemies don't hurt each other: this damage only applies to someone who isn't an enemy.
  (bind (_enemy _is_enemy) (cast `Other5Enemy` (`ActorComponent.GetOwner` ASC) :!pure true))
  (return (not _is_enemy)))
