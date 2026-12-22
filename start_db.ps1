# Start this project's own PostgreSQL (port 5440). Run it after restarting the laptop.
$bin = "C:\Program Files\PostgreSQL\18\bin"
$data = "$HOME\pgdata\nhs-ae"
& "$bin\pg_ctl.exe" status -D $data | Out-Null
if ($LASTEXITCODE -eq 0) { "Already running" }
else { & "$bin\pg_ctl.exe" start -D $data -l "$HOME\pgdata\nhs-ae.log" -w }
