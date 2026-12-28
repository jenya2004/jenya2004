-- Запуск: 3dsmax.exe -U MAXScript kun_go.ms. Открывается отдельное окно 3ds Max, чужие сцены не трогает.
global kcRunDir = getFilenamePath (getSourceFileName())
global kcBuild, kcLog
fileIn (kcRunDir + "kun_corona.ms")
fn kcGo = (
  if objects.count > 0 then messageBox "KUN: open an empty scene first. Nothing was changed." else (
    local d = kcRunDir, q = doesFileExist (d + "draft.txt")
    try (
      kcBuild (if q then 12 else 90) (if q then 900 else 1920) (if q then 600 else 1280)
      saveMaxFile (d + "kun_groove.max") quiet:true
      kcLog "render start"
      render camera:(getNodeByName "KC_Cam") outputwidth:renderWidth outputheight:renderHeight vfb:on outputfile:(d + (if q then "draft.png" else "kun_groove_corona.png"))
      kcLog "render done"
    ) catch (kcLog ("ERROR " + getCurrentException()))))
kcGo()
