global kunBatch = true
fileIn ((getFilenamePath (getSourceFileName())) + "kun_build.ms")
(
 local d = getFilenamePath (getSourceFileName()), c1 = getNodeByName "KUN_Cam1", c2 = getNodeByName "KUN_Cam2", s = getNodeByName "KUN_Sun"
 fn say t = logsystem.logEntry ("KUN " + t) broadcast:true
 fn shot c w h f d = (local t = timeStamp(); render camera:c outputwidth:w outputheight:h vfb:off quiet:true outputfile:(d + f); say (f + " s " + (((timeStamp() - t) / 1000.0) as string)))
 say ("sun " + (s.transform as string))
 try (renderers.current.autoAdjust_on = true) catch (say "no autoexp")
 shot c1 480 720 "t_sky1.png" d
 shot c2 480 640 "t_sky2.png" d
 local e = CoronaBitmap filename:((pathConfig.removePathLeaf (pathConfig.removePathLeaf (d + "x"))) + "\\mat\\kloofendal_48d_partly_cloudy_puresky_4k.exr")
 s.on = false; environmentMap = e; renderers.current.progressive_passLimit = 6
 for i = 0 to 3 do (try (e.enviroMapping = i; shot c1 240 360 ("t_hdr" + (i as string) + ".png") d) catch (say ("mapping " + (i as string) + " failed")))
 say "TEST END"
)
