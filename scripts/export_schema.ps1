$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Config = @{}
foreach ($line in Get-Content (Join-Path $Root ".env")) {
    if ($line -match '^\s*([^#=\s]+)\s*=\s*(.*)\s*$') { $Config[$matches[1]] = $matches[2] }
}
$Dump = Get-Command mysqldump.exe -ErrorAction SilentlyContinue
if (-not $Dump) {
    $DefaultDump = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe"
    if (Test-Path $DefaultDump) { $Dump = Get-Item $DefaultDump } else { throw "Install MySQL Server 8 client tools or add mysqldump.exe to PATH." }
}
$env:MYSQL_PWD = $Config["MYSQL_PASSWORD"]
$sql = & $Dump.Source --no-data --default-character-set=utf8mb4 --host $Config["MYSQL_HOST"] --port $Config["MYSQL_PORT"] --user $Config["MYSQL_USER"] $Config["MYSQL_DATABASE"]
if ($LASTEXITCODE -ne 0) { throw "mysqldump failed. Confirm MySQL is running and .env credentials are correct." }
[System.IO.File]::WriteAllLines((Join-Path $Root "database.sql"), $sql, [System.Text.UTF8Encoding]::new($false))
Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
Write-Host "Wrote database.sql (schema only). Sample records can be created with: python manage.py seed_demo"
