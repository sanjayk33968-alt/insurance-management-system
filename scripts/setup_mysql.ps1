$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ConfigPath = Join-Path $Root ".env"
if (-not (Test-Path $ConfigPath)) { throw "Create .env first by copying .env.example." }
$Config = @{}
foreach ($line in Get-Content $ConfigPath) {
    if ($line -match '^\s*([^#=\s]+)\s*=\s*(.*)\s*$') { $Config[$matches[1]] = $matches[2] }
}
$MySql = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
if (-not (Test-Path $MySql)) { $cmd = Get-Command mysql.exe -ErrorAction SilentlyContinue; if ($cmd) { $MySql = $cmd.Source } else { throw "mysql.exe not found. Install MySQL Server 8 client tools." } }
$AdminUser = Read-Host "MySQL administrator username (usually root)"
if (-not $AdminUser) { $AdminUser = "root" }
$SecurePassword = Read-Host "MySQL administrator password" -AsSecureString
$Ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecurePassword)
try { $env:MYSQL_PWD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Ptr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Ptr) }
$Db = $Config["MYSQL_DATABASE"]
$AppUser = $Config["MYSQL_USER"]
$AppPassword = $Config["MYSQL_PASSWORD"]
$Sql = @"
CREATE DATABASE IF NOT EXISTS $Db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS '$AppUser'@'localhost' IDENTIFIED BY '$AppPassword';
ALTER USER '$AppUser'@'localhost' IDENTIFIED BY '$AppPassword';
GRANT ALL PRIVILEGES ON $Db.* TO '$AppUser'@'localhost';
FLUSH PRIVILEGES;
"@
try {
    $Sql | & $MySql --protocol=TCP --host=127.0.0.1 --port=$($Config["MYSQL_PORT"]) --user=$AdminUser
    if ($LASTEXITCODE -ne 0) { throw "MySQL setup failed. Check the administrator account and try again." }
    Write-Host "Database and application user are ready."
} finally { Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue }
