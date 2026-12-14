<#
  tools/disable_gaming_services.ps1
  Доводит GamingServices / GamingServicesNet до start=disabled через реестр
  (Set-Service у них даёт "Отказано в доступе").
  Запуск от администратора: powershell -NoProfile -File tools\disable_gaming_services.ps1
  Отчёт: logs\trim_gaming.out.txt
#>
$svcs = @('GamingServices','GamingServicesNet')
$out  = 'C:\XiaoZhi-PC\logs\trim_gaming.out.txt'
$L = New-Object System.Collections.Generic.List[string]
function Add-L($m){ $L.Add([string]$m) | Out-Null; Write-Host $m }

foreach($s in $svcs){
  $key = "HKLM:\SYSTEM\CurrentControlSet\Services\$s"
  $cur = (Get-ItemProperty -Path $key -Name Start -ErrorAction SilentlyContinue).Start
  Add-L ("{0}: Start было = {1}" -f $s,$cur)
  $done = $false
  try { Set-ItemProperty -Path $key -Name Start -Value 4 -ErrorAction Stop; $done = $true }
  catch {
    Add-L ("{0}: прямой запрет — беру ownership ключа" -f $s)
    try {
      $acl = Get-Acl -Path $key
      $adm = New-Object System.Security.Principal.NTAccount('BUILTIN\Administrators')
      $acl.SetOwner($adm)
      Set-Acl -Path $key -AclObject $acl
      $acl2 = Get-Acl -Path $key
      $rule = New-Object System.Security.AccessControl.RegistryAccessRule('BUILTIN\Administrators','FullControl','Allow')
      $acl2.AddAccessRule($rule)
      Set-Acl -Path $key -AclObject $acl2
      Set-ItemProperty -Path $key -Name Start -Value 4 -ErrorAction Stop
      $done = $true
    } catch { Add-L ("{0}: НЕ УДАЛОСЬ: {1}" -f $s,$_.Exception.Message) }
  }
  if($done){ Add-L ("{0}: Start -> 4 (Disabled)" -f $s) }
  Stop-Service -Name $s -Force -ErrorAction SilentlyContinue
}

foreach($s in $svcs){
  $k  = (Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\$s" -Name Start -ErrorAction SilentlyContinue).Start
  $st = (Get-Service -Name $s -ErrorAction SilentlyContinue).Status
  Add-L ("ИТОГ {0}: Start={1} Status={2}" -f $s,$k,$st)
}
($L -join "`n") | Set-Content -Path $out -Encoding UTF8
