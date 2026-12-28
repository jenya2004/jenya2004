-- Башня «Kun»: строит модель на глазах, ставит материалы Corona, солнце и камеру. Только в пустой сцене.
global kunBatch; if kunBatch == undefined do kunBatch = false
(
local dir = getFilenamePath (getSourceFileName())
fn setp o p v = (if isProperty o p then (try (setProperty o p v) catch (format "KUN set % failed\n" p)) else format "KUN no % in %\n" p (classOf o))
fn mat n col rough metal:0 thin:false refr:0.0 = (
  local m = CoronaPhysicalMtl name:n; setp m #baseColor col; setp m #baseRoughness rough; setp m #metalnessMode metal
  if refr > 0 do (setp m #refractionAmount refr; for p in #(#useThinMode, #thinShell, #thinMode, #useThinShell) where isProperty m p do setProperty m p thin)
  m)
fn build = (
  local M = units.decodeValue "1.0m", mm = multimaterial numsubs:15 name:"KUN"
  mm[1] = mat "KUN glass" (color 238 244 243) 0.0 thin:true refr:0.92
  mm[2] = mat "KUN pearl aluminium" (color 214 216 216) 0.32 metal:1
  mm[3] = mat "KUN bronze" (color 201 137 62) 0.27 metal:1
  mm[4] = mat "KUN louvre" (color 92 98 104) 0.45 metal:1
  mm[5] = mat "KUN floor" (color 176 166 150) 0.55
  mm[6] = mat "KUN steel" (color 92 100 108) 0.45 metal:1
  mm[7] = mat "KUN core stone" (color 190 178 158) 0.6
  mm[8] = mat "KUN leaves" (color 66 92 40) 0.65
  mm[9] = mat "KUN paving" (color 150 144 134) 0.7
  mm[10] = mat "KUN oak" (color 160 108 62) 0.45
  mm[11] = mat "KUN city" (color 186 176 160) 0.8
  mm[12] = mat "KUN dark" (color 44 50 56) 0.2
  mm[13] = mat "KUN bark" (color 84 66 50) 0.85
  mm[14] = mat "KUN light" (color 255 214 160) 0.5
  mm[15] = mat "KUN ceiling" (color 226 222 214) 0.8
  if not kunBatch do (viewport.setLayout #layout_1; viewport.setType #view_persp_user; try (viewport.setRenderLevel #smoothhighlights) catch ())
  local f = openFile (dir + "kun_max.txt"), n = 0
  while not eof f do (
    local h = filterString (readLine f) " "
    if h.count == 4 and h[1] == "O" do (
      local vs = #(), fs = #(), ms = #(), nv = h[3] as integer, nf = h[4] as integer
      vs.count = nv; fs.count = nf; ms.count = nf
      for i = 1 to nv do (local t = filterString (readLine f) " "; vs[i] = [t[1] as float, t[2] as float, t[3] as float] * M)
      for i = 1 to nf do (local t = filterString (readLine f) " "; fs[i] = [t[1] as integer, t[2] as integer, t[3] as integer]; ms[i] = t[4] as integer)
      local o = mesh vertices:vs faces:fs materialIDs:ms name:("KUN_" + h[2]); o.material = mm; o.wirecolor = color 200 205 208; n += 1
      if h[2] == "City" or h[2] == "Ground" do o.wirecolor = color 150 145 135
      if not kunBatch and (matchPattern h[2] pattern:"Skin*" or n < 4) do (
        local a = n * 0.55; viewport.setTM (inverse (matrix3 [-(sin a), cos a, 0] [-(cos a) * 0.12, -(sin a) * 0.12, 0.99] [(cos a) * 0.99, (sin a) * 0.99, 0.12] ([(cos a) * 760, (sin a) * 760, 250] * M)))
        completeRedraw(); windows.processPostedMessages(); sleep 0.05 )))
  close f
  -- солнце Ташкента: май, около 17:20, свет с запада-юго-запада
  local az = 262.0, el = 27.0, dv = [(sin az) * (cos el), (cos az) * (cos el), sin el]
  local tg = targetObject name:"KUN_SunTarget" pos:([0, 0, 150] * M)
  local s = CoronaSun name:"KUN_Sun" pos:(([0, 0, 150] + dv * 1800) * M); setp s #targeted true; try (s.target = tg) catch (); s.dir = dv
  environmentMap = CoronaSky(); useEnvironmentMap = true
  local cam = targetCamera name:"KUN_Cam1" pos:([-560, -760, 60] * M) target:(targetObject name:"KUN_Cam1T" pos:([0, 0, 222] * M)) fov:29
  local ca2 = targetCamera name:"KUN_Cam2" pos:([-150, -150, 1.7] * M) target:(targetObject name:"KUN_Cam2T" pos:([0, 0, 95] * M)) fov:62
  renderers.current = Corona(); setp renderers.current #progressive_passLimit (if kunBatch then 25 else 80)
  renderWidth = 1000; renderHeight = 1500
  if not kunBatch do (viewport.setCamera cam; completeRedraw())
  format "KUN objects %\n" n)
if objects.count > 0 then messageBox "KUN: open an empty scene first. Nothing was changed." else (undo off (build()); saveMaxFile (dir + (if kunBatch then "kun_test.max" else "kun_tower.max")) quiet:true)
)
