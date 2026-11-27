:: This script starts VLC and open live stream with traffic lights 
:: Then it crops the video and periodically saves current frame to the file

:: Author: Tomasz Ceszke 2017
:: Set the camera stream first, e.g.:  set STREAM_URL=<HLS playlist URL of the camera>

"C:\Program Files\VideoLAN\VLC\vlc.exe" %STREAM_URL% --network-caching=2000 --no-audio --video-filter=croppadd:scene --croppadd-croptop=90 --croppadd-cropbottom=860 --croppadd-cropleft=1050 --croppadd-cropright=770 --scene-format=png --scene-path="..\..\data\live" --scene-prefix=scene --scene-ratio=25 --scene-replace 