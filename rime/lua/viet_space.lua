-- Space commits the current syllable and is then typed normally, as in
-- Bamboo. Rime's editors always swallow space, so this runs before them.
-- Returning kRejected (0) hands the key back to the application.
local kRejected, kNoop = 0, 2

return function(key, env)
  local ctx = env.engine.context
  if key.keycode == 0x20 and not key:release() and key.modifier == 0
      and ctx:is_composing() then
    ctx:commit()
    return kRejected
  end
  return kNoop
end
