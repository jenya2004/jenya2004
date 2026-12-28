global kunBatch = true
fileIn ((getFilenamePath (getSourceFileName())) + "kun_build.ms")
(
 local d = getFilenamePath (getSourceFileName())
 fn names o = (local s = ""; for p in (getPropNames o) do (s += (p as string) + " "; if s.count > 420 do (format "P %\n" s; s = "")); format "P %\n" s)
 names (CoronaPhysicalMtl()); names renderers.current
 format "sun %\n" (getNodeByName "KUN_Sun").transform
 local t = timeStamp()
 render camera:(getNodeByName "KUN_Cam1") outputwidth:640 outputheight:960 vfb:off quiet:true outputfile:(d + "test1.png")
 format "render s %\n" ((timeStamp() - t) / 1000.0)
)
