$ErrorActionPreference = "Stop"

# Projenin ana dizini
$projectRoot = $PSScriptRoot

# Windows masaustu konumu
$desktop = [Environment]::GetFolderPath("Desktop")

# Uygulama dosyalari
$launcher = Join-Path $projectRoot "Start-MISS.ps1"
$icon = Join-Path $projectRoot "src\frontend\public\MISS.ico"

# Kisayol icin gerekli dosyalari kontrol eder.
if (-not (Test-Path $launcher)) {
    throw "Start-MISS.ps1 was not found."
}

if (-not (Test-Path $icon)) {
    throw "MISS.ico was not found."
}

# Kisayolun adini ve konumunu belirler.
$shortcutName = "M$([char]0x0130)SS.lnk"
$shortcutPath = Join-Path $desktop $shortcutName

# Windows kisayolunu olusturur.
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)

$shortcut.TargetPath = Join-Path $PSHOME "powershell.exe"

$shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$launcher`""

$shortcut.WorkingDirectory = $projectRoot

$shortcut.IconLocation = "$icon,0"

$shortcut.Description = "Miatli Ilac Stok Sistemi"

$shortcut.Save()

Write-Host "MISS desktop shortcut created successfully." -ForegroundColor Green