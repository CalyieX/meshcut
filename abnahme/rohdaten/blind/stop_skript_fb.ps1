while ($true) {
  $p = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'fill_blind_fb\.json' }
  if ($p) { foreach ($x in $p) { taskkill /PID $x.ProcessId /T /F | Out-Null }; Add-Content C:\Users\borro\meshcut-ki-niveau-runs\blind\ablauf_notizen.log "F-B im Skript abgebrochen $(Get-Date -Format s) (Ergebnis kommt aus fill_blind_fb_parallel.json)"; break }
  Start-Sleep -Seconds 20
}
