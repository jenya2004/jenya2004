-- Башня Kun, борозда вблизи: сетка kun3.obj, материалы Corona, вечернее солнце, задник plate.jpg. Только в пустой сцене.
global kcDir = getFilenamePath (getSourceFileName())
global kcMat = (pathConfig.removePathLeaf (pathConfig.removePathLeaf (kcDir + "x"))) + "\\mat\\"
fn kcSet o p v = (if isProperty o p then (try (setProperty o p v) catch (print ("KC failed " + (p as string)))) else print ("KC no " + (p as string)))
fn kcLog t = (local f = openFile (kcDir + "kun_corona.log") mode:"at"; format "% %\n" localTime t to:f; close f)
fn kcLin r g b = (local s = #(); for v in #(r, g, b) do append s (255.0 * (if v <= 0.0031308 then 12.92 * v else 1.055 * (pow v (1.0 / 2.4)) - 0.055)); color s[1] s[2] s[3])
fn kcM n col rough metal:0 thin:false refr:0.0 = (
  local m = CoronaPhysicalMtl name:("KC_" + n); kcSet m #baseColor col; kcSet m #baseRoughness rough; kcSet m #metalnessMode metal
  if refr > 0 do (kcSet m #refractionAmount refr; kcSet m #useThinMode thin); m)
fn kcRough m file size = (local p = kcMat + file; if doesFileExist p do (local t = CoronaBitmap filename:p; t.gamma = 1.0; kcSet t #triplanarMapping true; kcSet t #triplanarScale (size * units.decodeValue "1.0m"); kcSet m #baseRoughnessTexmap t; kcSet m #baseRoughnessMapAmount 60.0))
fn kcCol old = (local c = color 150 140 128; if isProperty old #base_color then c = old.base_color else if isProperty old #diffuse do c = old.diffuse; c)
fn kcMetal n col rough = (local m = kcM n col rough metal:1; kcRough m "Metal009\\Metal009_4K-JPG_Roughness.jpg" 2.5; m)
fn kcLampM n = (local m = CoronaLightMtl name:"KC_lamp"; kcSet m #color (color 255 214 165); kcSet m #intensity 14.0; m)
fn kcMake n old = (
  if n == "glass" then (kcM n (color 232 240 236) 0.0 thin:true refr:0.94)
  else if n == "spandrel" then (kcM n (kcLin 0.30 0.35 0.33) 0.04)
  else if n == "bronze" then (kcMetal n (kcLin 0.50 0.30 0.13) 0.38)
  else if n == "pearl" then (kcMetal n (kcLin 0.80 0.82 0.83) 0.36)
  else if n == "belt" then (kcM n (kcLin 0.082 0.086 0.094) 0.42)
  else if n == "gasket" then (kcM n (color 26 26 27) 0.8)
  else if n == "frit" then (kcM n (kcLin 0.30 0.315 0.32) 0.5)
  else if n == "white" then (kcM n (kcLin 0.78 0.77 0.74) 0.6)
  else if n == "steelpaint" then (kcM n (kcLin 0.70 0.71 0.71) 0.4)
  else if n == "lamp" then (kcLampM n)
  else (kcM n (kcCol old) 0.65))
global kcNames = #()
global kcMats = #()
fn kcSwap m = (if classOf m == Multimaterial then (for i = 1 to m.numsubs do (local q = m[i]; if q != undefined do m[i] = kcSwap q); m) else (
  local n = (if matchPattern m.name pattern:"kun3_*" then substring m.name 6 -1 else m.name), k = findItem kcNames n; if k == 0 do (append kcNames n; append kcMats (kcMake n m); k = kcNames.count); kcMats[k]))
fn kcDesc m = (
  if classOf m == Multimaterial then (local t = (m.numsubs as string) + ": "; for i = 1 to (amin 7 m.numsubs) do t += (m[i] as string) + ", "; t) else (m as string))
global kcShift = -0.107
global kcPlateGain = 20.0
fn kcBuild passes w h = (
  local M1 = units.decodeValue "1.0m"; importFile (kcDir + "kun3.obj") #noPrompt; local g = for o in geometry collect o
  kcLog ("objects " + g.count as string); 
  -- импорт OBJ кладёт модель на бок (x, -z, y): ставим вертикально
  local lo = 1e9, hi = -1e9; for o in g do (local bb = nodeGetBoundingBox o (matrix3 1); lo = amin lo bb[1].z; hi = amax hi bb[2].z)
  if (hi - lo) < 80 * M1 do for o in g do o.transform = o.transform * (rotateXMatrix -90)
  local mn = [1e9,1e9,1e9], mx = -mn; for o in g do (local a = nodeGetBoundingBox o (matrix3 1); for i = 1 to 3 do (mn[i] = amin mn[i] a[1][i]; mx[i] = amax mx[i] a[2][i])); kcLog ("box " + (mn as string) + (mx as string))
  -- сетка в метрах: размер по высоте должен быть около 95 м, иначе приводим
  local s = 1.0; if (mx.z - mn.z) < 200 * M1 and (mx.z - mn.z) > 60 * M1 then s = 1.0 else if (mx.z - mn.z) > 60 and (mx.z - mn.z) < 200 then s = M1; if s != 1.0 do for o in g do (scale o [s,s,s]; o.pos *= s); kcLog ("scale " + s as string)
  for o in g do (if o.material != undefined do o.material = kcSwap o.material; o.wirecolor = color 190 185 175); kcLog ("materials " + kcNames.count as string); for o in g do kcLog (o.name + ": " + (kcDesc o.material))
  local az = -169.7, el = 10.9, dv = [(cos az) * (cos el), (sin az) * (cos el), sin el], c = [12.891, -60.645, 212.0]
  local tg = targetObject name:"KC_SunT" pos:([0, 0, 210] * M1), sun = CoronaSun name:"KC_Sun" pos:(([0, 0, 210] + dv * 900) * M1); kcSet sun #targeted true; try (sun.target = tg) catch (); sun.dir = dv; kcSet sun #intensity 1.0; kcSet sun #sizeMultiplier 1.5
  local sky = CoronaSky(); kcSet sky #cloudsEnable true; kcSet sky #cloudsAmount 0.35; environmentMap = sky; useEnvironmentMap = true
  renderers.current = Corona(); local r = renderers.current
  if doesFileExist (kcDir + "plate.jpg") do (local pl = CoronaBitmap filename:(kcDir + "plate.jpg"); try (pl.enviroMapping = 3) catch (kcLog "no screen map"); local om = output(); om.map1 = pl; om.output.output_amount = kcPlateGain; kcSet r #bg_overrideDirect true; kcSet r #bg_texmapUseDirect true; kcSet r #bg_texmapDirect om)
  -- камера без завала вертикалей: направление горизонтально, сдвиг кадра вниз
  local d = normalize [-8.541 - 12.891, -19.184 + 60.645, 0], cm = CoronaCam name:"KC_Cam" pos:(c * M1)
  local z = -d, y = [0, 0, 1], x = normalize (cross y z); kcSet cm #targeted false; cm.transform = matrix3 x y z (c * M1); kcLog ("camera looks " + (cm.dir as string) + (cm.pos as string)); kcSet cm #sensorWidth 36.0; kcSet cm #focalLength 45.0; kcSet cm #verticalShift kcShift; kcSet cm #clippingOn false
  renderWidth = w; renderHeight = h; viewport.setLayout #layout_1; viewport.setCamera cm; completeRedraw()
  kcSet r #progressive_passLimit passes; kcSet r #autoAdjust_on true; kcSet r #autoAdjust_expStrength 1.0; kcSet r #denoise_filterType 2
  rendTimeType = 1; kcLog "ready")
