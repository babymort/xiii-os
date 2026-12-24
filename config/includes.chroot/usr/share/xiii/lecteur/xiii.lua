-- OS XIII — XIII Lecteur : timecode (celui de la caméra si le fichier en a un), scopes (forme d'onde, vecteurscope, histogramme),
-- zébras, aide à l'écran. Application développée par Matthieu Lamotte.
local opts = { tc = true }
local scope = nil
local debut_tc = nil

local function fps()
  local f = mp.get_property_number("container-fps") or mp.get_property_number("estimated-vf-fps") or 25
  if f <= 0 then f = 25 end
  return f
end

local function tc_en_images(s, f)
  local h, m, sec, img = s:match("(%d+)[:;](%d+)[:;](%d+)[:;.](%d+)")
  if not h then return nil end
  return ((tonumber(h) * 60 + tonumber(m)) * 60 + tonumber(sec)) * math.floor(f + 0.5) + tonumber(img)
end

local function images_en_tc(n, f)
  local r = math.floor(f + 0.5)
  local img = n % r; local s = math.floor(n / r)
  return string.format("%02d:%02d:%02d:%02d", math.floor(s / 3600) % 24, math.floor(s / 60) % 60, s % 60, img)
end

local function lire_tc_depart()
  debut_tc = nil
  local meta = mp.get_property_native("metadata") or {}
  for k, v in pairs(meta) do
    if k:lower() == "timecode" then debut_tc = v end
  end
  if not debut_tc then
    local tr = mp.get_property_native("track-list") or {}
    for _, t in ipairs(tr) do
      if t["metadata"] and t["metadata"]["timecode"] then debut_tc = t["metadata"]["timecode"] end
    end
  end
  if not debut_tc then   -- dernier recours : ffprobe (timecode dans le flux vidéo ou la piste tmcd)
    local p = mp.get_property("path")
    if p and not p:match("^%a+://") then
      local r = mp.command_native({ name = "subprocess", capture_stdout = true, playback_only = false,
        args = { "ffprobe", "-v", "error", "-show_entries", "format_tags=timecode:stream_tags=timecode", "-of", "default=nw=1:nk=1", p } })
      if r and r.stdout then debut_tc = r.stdout:match("(%d+[:;]%d+[:;]%d+[:;.]%d+)") end
    end
  end
end

local function afficher()
  if not opts.tc then mp.set_osd_ass(0, 0, ""); return end
  local f = fps(); local pos = mp.get_property_number("time-pos") or 0
  local n = math.floor(pos * f + 0.0001)
  local base = debut_tc and tc_en_images(debut_tc, f) or 0
  local txt = images_en_tc(base + n, f)
  local a, b = mp.get_property_number("ab-loop-a"), mp.get_property_number("ab-loop-b")
  local boucle = ""
  if a and b then boucle = string.format("   ⟲ A %s → B %s", images_en_tc(base + math.floor(a * f), f), images_en_tc(base + math.floor(b * f), f))
  elseif a then boucle = "   ⟲ A posé (l pour B)" end
  local source = debut_tc and "TC caméra" or "TC fichier"
  local w, h = mp.get_osd_size()
  mp.set_osd_ass(w, h, string.format("{\\an9\\pos(%d,22)\\fnIBM Plex Mono\\fs34\\bord2\\3c&H12161A&\\1c&H78B3F0&}%s{\\fs20\\1c&HE3E9EE&}   %s · %.3g i/s · image %d%s",
    w - 24, txt, source, f, n, boucle))
end

local function scope_filtre(k)
  if k == "waveform" then return "lavfi=[split[m][s];[s]scale=-2:360,format=yuv444p,waveform=g=green:fl=numbers:i=0.04,scale=480:200,format=yuv420p[w];[m][w]overlay=W-w-20:H-h-20]" end
  if k == "vectorscope" then return "lavfi=[split[m][s];[s]scale=-2:360,format=yuv444p,vectorscope=m=color3:g=color:i=0.06,scale=260:260,format=yuv420p[v];[m][v]overlay=W-w-20:H-h-20]" end
  if k == "histogramme" then return "lavfi=[split[m][s];[s]scale=-2:360,format=yuv444p,histogram=display_mode=overlay:level_height=160,scale=420:180,format=yuv420p[g];[m][g]overlay=W-w-20:H-h-20]" end
  if k == "zebra" then return "lavfi=[split[m][z];[z]lutyuv=y='if(gte(val\\,235)\\,255\\,0)':u=128:v=128,format=gray[zz];[m][zz]blend=all_mode=screen:all_opacity=0.5]" end
end

local function basculer(k, nom)
  mp.command("vf remove @xiiiscope")
  if scope == k then scope = nil; mp.osd_message(nom .. " masqué", 1); return end
  scope = k
  local ok = mp.commandv("vf", "add", "@xiiiscope:" .. scope_filtre(k))
  mp.osd_message(ok and (nom .. " (même touche pour masquer)") or (nom .. " indisponible pour ce fichier"), 2)
end

mp.add_key_binding(nil, "waveform", function() basculer("waveform", "Forme d'onde") end)
mp.add_key_binding(nil, "vectorscope", function() basculer("vectorscope", "Vecteurscope") end)
mp.add_key_binding(nil, "histogramme", function() basculer("histogramme", "Histogramme") end)
mp.add_key_binding(nil, "zebra", function() basculer("zebra", "Zébras (hautes lumières)") end)
mp.add_key_binding(nil, "timecode", function() opts.tc = not opts.tc; afficher() end)
mp.add_key_binding(nil, "aide", function()
  mp.osd_message("XIII Lecteur\n\nEspace : lecture / pause    . et , : image suivante / précédente\n← → : 1 s    Maj + ← → : 10 s    [ ] : vitesse\n" ..
    "l : boucle A puis B (3e appui : efface)    L : répéter le fichier\nw : forme d'onde    v : vecteurscope    h : histogramme    z : zébras\n" ..
    "t : timecode    c : carte dans le Studio XIII    s : sous-titres    a : piste son    p : capture de l'image\nu : LUT suivante    n : note au journal    N : marqueur « à revoir »    b : niveaux par piste\ni : infos techniques    f : plein écran    q : quitter", 8)
end)

mp.register_event("file-loaded", function() lire_tc_depart(); afficher() end)
mp.observe_property("time-pos", "number", afficher)
mp.observe_property("ab-loop-a", "native", afficher)
mp.observe_property("ab-loop-b", "native", afficher)
mp.observe_property("osd-dimensions", "native", afficher)

-- « u » : LUT de la bibliothèque LUT XIII l'une après l'autre, sur l'image seulement (le fichier n'est pas touché)
local luts, i_lut = nil, 0
mp.add_key_binding(nil, "lut", function()
  if not luts then
    luts = {}
    local base = (os.getenv("XDG_DATA_HOME") or (os.getenv("HOME") .. "/.local/share")) .. "/xiii/LUT"
    local r = mp.command_native({ name = "subprocess", capture_stdout = true, playback_only = false, args = { "find", base, "-type", "f", "(", "-iname", "*.cube", "-o", "-iname", "*.3dl", ")" } })
    for l in ((r and r.stdout) or ""):gmatch("[^\n]+") do luts[#luts + 1] = l end
    table.sort(luts)
  end
  if #luts == 0 then mp.osd_message("Aucune LUT : importez-en dans LUT XIII", 3); return end
  mp.command("vf remove @xiiilut"); i_lut = (i_lut + 1) % (#luts + 1)
  if i_lut == 0 then mp.osd_message("Sans LUT", 1.5); return end
  local ch = luts[i_lut]
  -- lien au nom simple : une virgule, un crochet ou une apostrophe dans le nom d'une LUT casserait la chaîne de filtres
  local lien = (os.getenv("XDG_RUNTIME_DIR") or "/tmp") .. "/xiii-lut-" .. mp.get_property("pid") .. "." .. ch:match("%.(%w+)$"):lower()
  mp.command_native({ name = "subprocess", playback_only = false, args = { "ln", "-sfn", ch, lien } })
  local ok = mp.commandv("vf", "pre", "@xiiilut:lavfi=[lut3d=file=" .. lien .. "]")
  mp.osd_message((ok and "LUT : " or "LUT illisible : ") .. ch:match("([^/]+)%.%w+$") .. string.format("  (%d sur %d)", i_lut, #luts), 2.5)
end)

-- « n » : note dans le journal de tournage au timecode courant ; « N » : marqueur « à revoir »
local function noter(genre, texte)
  local f = fps(); local pos = mp.get_property_number("time-pos") or 0
  local tc = images_en_tc((debut_tc and tc_en_images(debut_tc, f) or 0) + math.floor(pos * f + 0.0001), f)
  mp.command_native_async({ name = "subprocess", playback_only = false, args = { "xiii-journal", "--note", texte, "--type", genre, "--tc", tc, "--fichier", mp.get_property("path") or "" } }, function() end)
  mp.osd_message((genre == "revoir" and "À revoir : " or "Noté : ") .. tc, 2)
end
mp.add_key_binding(nil, "note", function()
  local p = mp.get_property_bool("pause"); mp.set_property_bool("pause", true)
  local ok, input = pcall(require, "mp.input")
  if not ok then noter("note", ""); mp.set_property_bool("pause", p); return end
  input.get({ prompt = "Note :", submit = function(t) input.terminate(); if t ~= "" then noter("note", t) end end, closed = function() mp.set_property_bool("pause", p) end })
end)
mp.add_key_binding(nil, "marqueur", function() noter("revoir", "") end)

-- « b » : niveau de chaque piste son sur la minute qui suit (toutes les pistes, pas seulement celle qu'on écoute)
mp.add_key_binding(nil, "niveaux", function()
  mp.osd_message("Mesure des pistes son…", 20)
  mp.command_native_async({ name = "subprocess", capture_stdout = true, playback_only = false, args = { "xiii-rushes", "--niveaux", mp.get_property("path") or "", tostring(mp.get_property_number("time-pos") or 0) } },
    function(_, r) mp.osd_message((r and r.stdout ~= "" and r.stdout) or "Mesure impossible", 12) end)
end)

-- « c » : carte « plan / rush » dans l'Organiser du Studio XIII (projet actif), avec le timecode courant et le fichier
mp.add_key_binding(nil, "carte_studio", function()
  local f = fps(); local pos = mp.get_property_number("time-pos") or 0
  local base = debut_tc and tc_en_images(debut_tc, f) or 0
  local tc = images_en_tc(base + math.floor(pos * f + 0.0001), f)
  local chemin = mp.get_property("path") or ""
  local nom = mp.get_property("filename/no-ext") or "plan"
  mp.command_native_async({ name = "subprocess", playback_only = false, args = { "xiii-studio", "--carte", nom .. " — " .. tc, "--timecode", tc, "--fichier", chemin } }, function() end)
  mp.osd_message("Carte ajoutée au Studio XIII : " .. tc, 2.5)
end)
