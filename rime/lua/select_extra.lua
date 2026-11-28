-- Ctrl+1 .. Ctrl+5 pick candidates 11-15 on the current page.
-- The selector only maps plain keys (1-0) to slots 1-10, and ignores Ctrl,
-- so this runs first in the processor list and selects directly.
local kAccepted, kNoop = 1, 2

return function(key, env)
  if key:release() or not key:ctrl() or key:shift() or key:alt()
      or key:super() then
    return kNoop
  end
  local n = key.keycode - 0x30      -- XK_1 is 0x31
  if n < 1 or n > 5 then
    return kNoop
  end
  local ctx = env.engine.context
  if not ctx:has_menu() then
    return kNoop
  end
  local page_size = env.engine.schema.page_size
  local slot = 9 + n                -- 0-based: Ctrl+1 is slot 10, the 11th
  if slot < page_size then
    local current = ctx.composition:back().selected_index
    ctx:select(current - current % page_size + slot)
  end
  -- Swallow the key even when the slot is empty, so the app doesn't get it.
  return kAccepted
end
