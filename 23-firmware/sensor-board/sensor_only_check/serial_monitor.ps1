$host.UI.RawUI.WindowTitle = "ESP32 Serial Monitor - COM5 (sensor board)"
$cli = "$env:USERPROFILE\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
$log = Join-Path $PSScriptRoot "serial_log_live.txt"
& $cli monitor -p COM5 -c baudrate=115200 --timestamp | Tee-Object -FilePath $log
