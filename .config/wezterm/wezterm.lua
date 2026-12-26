local wezterm = require 'wezterm'
local config = wezterm.config_builder()
local keys = wezterm.gui.default_keys()
config.automatically_reload_config = false
config.enable_kitty_graphics = true
config.hide_tab_bar_if_only_one_tab = true

local function add_keybindings(target, inputs)
  for _, binding in ipairs(inputs) do
    table.insert(target, {
      key = binding.key,
      mods = binding.mods,
      action = binding.action,
    })
  end
end

-- theme
config.color_scheme = 'Ryuuko'

-- font
config.font = wezterm.font_with_fallback({ { family = 'Maple Mono NF', weight = 'Regular' } })
config.font_rules = {
  { intensity = 'Half', italic = false, font = wezterm.font({ family = 'Maple Mono NF Medium', weight = 'Light' }) },
  { intensity = 'Half', italic = true, font = wezterm.font({ family = 'Maple Mono NF Medium', weight = 'Light', style = 'Italic' }) },
  { intensity = 'Normal', italic = true, font = wezterm.font({ family = 'Maple Mono NF', style = 'Italic' }) },
  { intensity = 'Bold', italic = false, font = wezterm.font({ family = 'Maple Mono NF', weight = 'Bold' }) },
  { intensity = 'Bold', italic = true, font = wezterm.font({ family = 'Maple Mono NF', weight = 'Bold', style = 'Italic' }) },
}

local is_macos = wezterm.target_triple:find('darwin') ~= nil
local is_linux = wezterm.target_triple:find('linux') ~= nil
config.font_size = is_macos and 24.0 or 18.0
config.line_height = is_macos and 1.05 or 1.0

-- window
config.window_content_alignment = { horizontal = 'Center', vertical = 'Center', }
config.window_padding = { left = '0px', right = '0px', top = '0px', bottom = '0px', }

-- chrome support
for index = #keys, 1, -1 do
  local binding = keys[index]
  if binding.mods == 'SUPER' and binding.key >= '1' and binding.key <= '9' and #binding.key == 1 then
    table.remove(keys, index)
  end
end
local super_window_keys = {}
for index = 1, 9 do
  table.insert(super_window_keys, {
    key = tostring(index),
    mods = 'SUPER',
    action = wezterm.action.SendString(string.format('\x1b[%d;9u', 48 + index)),
  })
end
add_keybindings(keys, super_window_keys)


-- linux support
if is_linux then
  add_keybindings(keys, {
    { key = 'Enter', mods = 'CTRL', action = wezterm.action.SendString '\x1b[13;5u' },
    { key = 'Enter', mods = 'ALT', action = wezterm.action.SendString '\x1b[13;3u' },
  })
end

-- macos support
if is_macos then
  add_keybindings(keys, {
    { key = 'h', mods = 'SUPER', action = wezterm.action.SendString '\x1b[104;9u' },
    { key = 'j', mods = 'SUPER', action = wezterm.action.SendString '\x1b[106;9u' },
    { key = 'k', mods = 'SUPER', action = wezterm.action.SendString '\x1b[107;9u' },
    { key = 'l', mods = 'SUPER', action = wezterm.action.SendString '\x1b[108;9u' },
    { key = 'Enter', mods = 'SUPER', action = wezterm.action.SendString '\x1b[13;9u' },
  })
end

-- globe support
if is_linux then
  add_keybindings(keys, {
    { key = 'c', mods = 'CTRL|SHIFT', action = wezterm.action.CopyTo 'Clipboard' },
    { key = 'v', mods = 'CTRL|SHIFT', action = wezterm.action.PasteFrom 'Clipboard' },
    { key = 'c', mods = 'SUPER|SHIFT', action = wezterm.action.DisableDefaultAssignment },
    { key = 'v', mods = 'SUPER|SHIFT', action = wezterm.action.DisableDefaultAssignment },
  })
end
if is_macos then
  add_keybindings(keys, {
    { key = 'c', mods = 'SUPER|SHIFT', action = wezterm.action.CopyTo 'Clipboard' },
    { key = 'v', mods = 'SUPER|SHIFT', action = wezterm.action.PasteFrom 'Clipboard' },
    { key = 'c', mods = 'CTRL|SHIFT', action = wezterm.action.DisableDefaultAssignment },
    { key = 'v', mods = 'CTRL|SHIFT', action = wezterm.action.DisableDefaultAssignment },
  })
end

-- wezterm support
add_keybindings(keys, {
  { key = 'PageDown', mods = 'CTRL', action = wezterm.action.SendKey { key = 'PageDown', mods = 'CTRL' } },
  { key = 'PageUp', mods = 'CTRL', action = wezterm.action.SendKey { key = 'PageUp', mods = 'CTRL' } },
  { key = 'PageDown', mods = 'CTRL|SHIFT', action = wezterm.action.SendString '\x1b[6;6~' },
  { key = 'PageUp', mods = 'CTRL|SHIFT', action = wezterm.action.SendString '\x1b[5;6~' },
})

config.keys = keys
return config
