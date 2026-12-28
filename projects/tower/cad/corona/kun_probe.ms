-- Проба без окна: 3dsmaxbatch.exe kun_probe.ms. Печатает свойства камеры и рендера, делает маленький черновик.
global kcRunDir = getFilenamePath (getSourceFileName())
global kcBuild, kcLog
fileIn (kcRunDir + "kun_corona.ms")
fn kcProps o pat = (for p in (getPropNames o) where matchPattern (p as string) pattern:pat do kcLog ((p as string) + " = " + ((getProperty o p) as string)))
fn kcTry = (try (
  kcBuild 6 600 400
  local cm = getNodeByName "KC_Cam", r = renderers.current
  kcProps cm "*shift*"; kcProps cm "*target*"; kcProps cm "*focal*"; kcProps cm "*sensor*"; kcProps cm "*fov*"; kcProps cm "*expos*"; kcProps cm "*iso*"
  kcProps r "bg_*"; kcProps r "*xposure*"; kcProps r "colorMap*"; kcProps r "autoAdjust*"
  for v in #(-0.107, -10.713, -107.13) do (kcSet cm #shiftV v; render camera:cm outputwidth:600 outputheight:400 vfb:off outputfile:(kcRunDir + "probe_" + ((abs v) as integer) as string + ".png") quiet:true; kcLog ("probe " + v as string)))
  catch (kcLog ("ERROR " + getCurrentException())))
kcTry()
