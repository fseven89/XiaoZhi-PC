# firewall_scope_ports.ps1 — P0.13: порты контура должны быть доступны только в домашней сети.
# Аудит 15.12.2026 (M1): 8090 (OTA), 8091 (voice fallback), 8123 (HA), 8787 (инбокс) слушали 0.0.0.0.
# Логика: правило-разрешение только для профиля Private (+ RemoteAddress=LocalSubnet).
# В публичной сети (кафе, отель) Windows по умолчанию блокирует входящие — порты недоступны.
#
# Запуск (от администратора):
#   .\tools\firewall_scope_ports.ps1            # показать текущее состояние (ничего не меняет)
#   .\tools\firewall_scope_ports.ps1 -Apply     # создать правила
#   .\tools\firewall_scope_ports.ps1 -Revert    # удалить правила

param(
    [switch]$Apply,
    [switch]$Revert,
    [int[]]$Ports = @(8090, 8091, 8123, 8787),
    [string]$Remote = "LocalSubnet"
)

$ErrorActionPreference = "Stop"
$tag = "XiaoZhi-PC"

function Assert-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $ok = (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $ok) { Write-Host "[!] Нужны права администратора (запусти PowerShell от имени администратора)." ; exit 1 }
}

function Get-RuleName([int]$p) { "$tag port $p (LAN only)" }

Write-Host "=== Профиль активной сети ==="
Get-NetConnectionProfile | Select-Object Name, InterfaceAlias, NetworkCategory | Format-Table -AutoSize

if ($Revert) {
    Assert-Admin
    foreach ($p in $Ports) {
        $name = Get-RuleName $p
        $r = Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
        if ($r) { $r | Remove-NetFirewallRule; Write-Host "[удалено] $name" } else { Write-Host "[нет]     $name" }
    }
    exit 0
}

if ($Apply) {
    Assert-Admin
    foreach ($p in $Ports) {
        $name = Get-RuleName $p
        Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
        New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow `
            -Protocol TCP -LocalPort $p -RemoteAddress $Remote -Profile Private | Out-Null
        Write-Host "[создано] $name : TCP $p ← $Remote, профиль Private"
    }
    Write-Host ""
    Write-Host "Проверка:"
    foreach ($p in $Ports) { Get-NetFirewallRule -DisplayName (Get-RuleName $p) | Select-Object DisplayName, Enabled, Profile, Action | Format-Table -AutoSize | Out-String | Write-Host }
    exit 0
}

Write-Host "=== Текущие правила для портов контура ==="
foreach ($p in $Ports) {
    $name = Get-RuleName $p
    $r = Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue
    if ($r) {
        $f = $r | Get-NetFirewallPortFilter
        Write-Host ("[есть]  {0} : TCP {1} ← {2}, профиль {3}, {4}" -f $name, $f.LocalPort, ($r | Get-NetFirewallAddressFilter).RemoteAddress, $r.Profile, $r.Action)
    } else {
        Write-Host "[нет]   $name — порт защищён только профилем сети Windows по умолчанию"
    }
}
Write-Host ""
Write-Host "Действия: -Apply (создать правила) / -Revert (удалить)."
