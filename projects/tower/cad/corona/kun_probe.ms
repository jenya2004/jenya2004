-- Проба без окна: 3dsmaxbatch.exe kun_probe.ms. Печатает свойства камеры и рендера, делает маленький черновик.
global kcRunDir = getFilenamePath (getSourceFileName())
global kcBuild, kcLog
fileIn (kcRunDir + "kun_corona.ms")
fn kcProps o pat = (for p in (getPropNames o) where matchPattern (p as string) pattern:pat do kcLog ((p as string) + " = " + ((getProperty o p) as string)))
fn kcTry = (try (
  kcBuild 6 600 400
  local cm = getNodeByName "KC_Cam", r = renderers.current, k = 0; r.autoAdjust_on = false
  for t in #(#(200.0, 1.0), #(400.0, 2.0), #(400.0, 6.0), #(800.0, 6.0), #(800.0, 14.0), #(1600.0, 14.0)) do (k += 1; r.colorMap_shutterSpeed = t[1]; r.bg_texmapDirect.output.output_amount = t[2]
    render camera:cm outputwidth:450 outputheight:300 vfb:off outputfile:(kcRunDir + "probe_" + k as string + ".png") quiet:true; kcLog ("probe " + t as string)))
  catch (kcLog ("ERROR " + getCurrentException())))
kcTry()
