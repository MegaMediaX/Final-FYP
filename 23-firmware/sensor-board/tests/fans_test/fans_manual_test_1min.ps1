$log = "$env:USERPROFILE\Desktop\claude_output\fans_test\fans_manual_test_1min_2026-12-17_serial_log.txt"
$p = New-Object System.IO.Ports.SerialPort 'COM5',115200,'None',8,'One'
$p.DtrEnable = $false; $p.RtsEnable = $false
$p.NewLine = "`n"; $p.ReadTimeout = 200
$out = New-Object System.Collections.Generic.List[string]
function Read-For($sec, $tag) {
  $end = (Get-Date).AddSeconds($sec)
  while ((Get-Date) -lt $end) {
    try { $l = $p.ReadLine().TrimEnd("`r"); $out.Add(("{0} [{1}] {2}" -f (Get-Date -Format 'HH:mm:ss.fff'), $tag, $l)) } catch [TimeoutException] {}
  }
}
function Send-Cmd($c) { $p.Write("$c`n"); $out.Add(("{0} >>> SENT {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $c)) }
try {
  $p.Open()
  Read-For 10 'baseline'
  Send-Cmd 'F0'; Read-For 5 'after-F0'
  Send-Cmd 'F1'; Read-For 60 'after-F1'
  Send-Cmd 'F0'; Read-For 6 'after-F0-final'
} finally {
  if ($p.IsOpen) { try { $p.Write("F0`n"); Start-Sleep -Milliseconds 300 } catch {}; $p.Close() }
  $out | Set-Content -Encoding utf8 $log
  $out
}


