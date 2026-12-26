local eventtap = hs.eventtap
local event_types = eventtap.event.types
local keycodes = hs.keycodes.map

local nav_ctrl_keys = {
  [keycodes['home']] = true,
  [keycodes['pagedown']] = true,
  [keycodes['pageup']] = true,
  [keycodes['end']] = true,
}

-- Keep the tap global so Lua does not garbage-collect it.
OptToCtrlNavTap = eventtap.new({ event_types.keyDown, event_types.keyUp }, function(event)
  if not nav_ctrl_keys[event:getKeyCode()] then
    return false
  end

  local flags = event:getFlags()
  if not flags.alt or flags.ctrl or flags.cmd then
    return false
  end

  flags.alt = nil
  flags.ctrl = true
  event:setFlags(flags)
  return false
end)

OptToCtrlNavTap:start()
