# Harden Windows Mobile Hotspot against auto power-off / NIC sleep.
$ErrorActionPreference = 'SilentlyContinue'
. "$PSScriptRoot\_encoding.ps1"

$changed = @()

# 1) Disable "turn off hotspot when no devices connected"
$icsPath = 'HKLM:\SYSTEM\CurrentControlSet\Services\icssvc\Settings'
if (-not (Test-Path $icsPath)) {
    New-Item -Path $icsPath -Force | Out-Null
}
New-ItemProperty -Path $icsPath -Name 'PeerlessTimeoutEnabled' -PropertyType DWord -Value 0 -Force | Out-Null
$changed += 'PeerlessTimeoutEnabled=0'

# Extend shared-connection timeout (minutes-ish upper bound used by ICS; keep high)
New-ItemProperty -Path $icsPath -Name 'PublicConnectionTimeout' -PropertyType DWord -Value 60 -Force | Out-Null
$changed += 'PublicConnectionTimeout=60'

# 2) Keep Mobile Hotspot / ICS service running
$svc = Get-Service -Name 'icssvc' -ErrorAction SilentlyContinue
if ($null -ne $svc) {
    if ($svc.StartType -eq 'Disabled') {
        Set-Service -Name 'icssvc' -StartupType Manual
        $changed += 'icssvc=Manual'
    }
    if ($svc.Status -ne 'Running') {
        Start-Service -Name 'icssvc'
        $changed += 'icssvc=Started'
    }
}

# 3) Disable Wi-Fi adapter power management (common disconnect cause)
$wifi = Get-NetAdapter |
    Where-Object {
        $_.Status -ne 'Disabled' -and (
            $_.InterfaceDescription -match 'Wi-?Fi|Wireless|802\.11|WLAN' -or
            $_.Name -match 'WLAN|Wi-?Fi'
        )
    }
foreach ($nic in $wifi) {
    try {
        Disable-NetAdapterPowerManagement -Name $nic.Name -ErrorAction Stop
        $changed += ("PowerMgmtOff={0}" -f $nic.Name)
    }
    catch {
        # Some drivers reject the cmdlet; ignore.
    }
}

Write-Output ("OK|stabilize|{0}" -f ($changed -join ';'))
