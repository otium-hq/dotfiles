-- Auto-select an English subtitle track when mpv has not selected one yet.
-- Needed for jfsh: it adds Jellyfin external subtitles with "sub-add ... auto",
-- which mpv does not auto-select after the file has already loaded.
local preferred = { "en", "eng" }

local function matches(lang)
  if not lang then
    return false
  end
  local l = lang:lower()
  for _, p in ipairs(preferred) do
    if l == p or l:match("^" .. p .. "[-_]") then
      return true
    end
  end
  return false
end

local function select_english_sub()
  -- Only step in when mpv is still on auto and no subtitle was chosen.
  -- Explicit "no" (user pressed v) or an existing id is left alone.
  local sid = mp.get_property_native("sid")
  if sid ~= false and sid ~= nil then
    return
  end
  local tracks = mp.get_property_native("track-list")
  if not tracks then
    return
  end
  local fallback = nil
  for _, t in ipairs(tracks) do
    if t.type == "sub" and matches(t.lang) then
      if not t.forced then
        mp.set_property_native("sid", t.id)
        return
      end
      fallback = fallback or t.id
    end
  end
  if fallback then
    mp.set_property_native("sid", fallback)
  end
end

mp.observe_property("track-list", "native", select_english_sub)
