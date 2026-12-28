-- Проба без окна: 3dsmaxbatch.exe kun_probe.ms. Печатает свойства камеры и рендера, делает маленький черновик.
global kcRunDir = getFilenamePath (getSourceFileName())
global kcBuild, kcLog
fileIn (kcRunDir + "kun_corona.ms")
fn kcProps o pat = (for p in (getPropNames o) where matchPattern (p as string) pattern:pat do kcLog ((p as string) + " = " + ((getProperty o p) as string)))
fn kcTry = (try (
  kcBuild 6 600 400
  local cm = getNodeByName "KC_Cam", r = renderers.current, k = 0; r.autoAdjust_on = false
  for t in #(#(-0.107, 20.0), #(-10.713, 6.0)) do (k += 1; cm.verticalShift = t[1]; r.bg_texmapDirect.output.output_amount = t[2]
    render camera:cm outputwidth:600 outputheight:400 vfb:off outputfile:(kcRunDir + "probe_" + k as string + ".png") quiet:true; kcLog ("probe " + t as string)))
  catch (kcLog ("ERROR " + getCurrentException())))
kcTry()
