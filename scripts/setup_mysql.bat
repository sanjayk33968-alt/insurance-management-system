@echo off
setlocal
powershell.exe -NoExit -ExecutionPolicy Bypass -File "%~dp0setup_mysql.ps1"
