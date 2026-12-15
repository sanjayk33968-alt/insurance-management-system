$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Config = @{}
foreach ($line in Get-Content (Join-Path $Root ".env")) {
    if ($line -match '^\s*([^#=\s]+)\s*=\s*(.*)\s*$') { $Config[$matches[1]] = $matches[2] }
}
$DumpPath = (Get-Command mysqldump.exe -ErrorAction SilentlyContinue).Source
if (-not $DumpPath) {
    $Candidates = @(
        "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqldump.exe",
        "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe",
        "C:\Program Files\MySQL\MySQL Workbench 8.0\mysqldump.exe"
    )
    $DumpPath = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $DumpPath) { throw "Install MySQL 8 client tools or add mysqldump.exe to PATH." }
}
$env:MYSQL_PWD = $Config["MYSQL_PASSWORD"]
$sql = & $DumpPath --no-data --no-tablespaces --default-character-set=utf8mb4 --host $Config["MYSQL_HOST"] --port $Config["MYSQL_PORT"] --user $Config["MYSQL_USER"] $Config["MYSQL_DATABASE"]
if ($LASTEXITCODE -ne 0) { throw "mysqldump failed. Confirm MySQL is running and .env credentials are correct." }
[System.IO.File]::WriteAllLines((Join-Path $Root "database.sql"), $sql, [System.Text.UTF8Encoding]::new($false))
Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
Write-Host "Wrote database.sql (schema only; no customer or account data). Sample records can be created with: python manage.py seed_demo"
