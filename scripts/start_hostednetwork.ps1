param(
    [Parameter(Mandatory = $true)][string]$PublicAdapter,
    [Parameter(Mandatory = $true)][string]$Ssid,
    [Parameter(Mandatory = $true)][string]$Password
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\_encoding.ps1"

$show = & netsh wlan show drivers | Out-String
# EN: "Hosted network supported : Yes" / ZH often ends with Yes/No still, or localized
if ($show -notmatch 'Hosted network supported\s*:\s*Yes' -and $show -notmatch '承载网络支持\s*:\s*是') {
    throw 'Hosted Network is not supported by the Wi-Fi driver. Use Mobile Hotspot mode or update the driver.'
}

& netsh wlan set hostednetwork mode=allow ssid="$Ssid" key="$Password" keyUsage=persistent | Out-Null
$start = & netsh wlan start hostednetwork 2>&1 | Out-String
if ($LASTEXITCODE -ne 0) {
    throw ("Failed to start hostednetwork: {0}" -f $start.Trim())
}

Start-Sleep -Seconds 2

$privateCandidates = Get-NetAdapter |
    Where-Object {
        $_.Status -eq 'Up' -and (
            $_.InterfaceDescription -match 'Microsoft Hosted Network|Wi-Fi Direct Virtual|Microsoft Wi-Fi Direct' -or
            $_.Name -like 'Local Area Connection*'
        )
    } |
    Select-Object -ExpandProperty Name

if (-not $privateCandidates) {
    $privateCandidates = Get-NetAdapter |
        Where-Object {
            $_.Status -eq 'Up' -and
            $_.Name -ne $PublicAdapter -and
            $_.InterfaceDescription -match 'Wireless|Wi-Fi|802\.11'
        } |
        Select-Object -ExpandProperty Name
}

if (-not $privateCandidates) {
    throw 'hostednetwork started, but SoftAP adapter was not found for ICS.'
}

$PrivateAdapter = $privateCandidates | Select-Object -First 1

regsvr32 /s hnetcfg.dll | Out-Null
$net = New-Object -ComObject HNetCfg.HNetShare

foreach ($conn in @($net.EnumEveryConnection)) {
    try {
        $net.INetSharingConfigurationForINetConnection($conn).DisableSharing()
    }
    catch { }
}

$publicConn = $null
$privateConn = $null
foreach ($conn in @($net.EnumEveryConnection)) {
    $props = $net.NetConnectionProps($conn)
    if ($props.Name -eq $PublicAdapter) { $publicConn = $conn }
    if ($props.Name -eq $PrivateAdapter) { $privateConn = $conn }
}

if ($null -eq $publicConn) { throw "ICS public adapter not found: $PublicAdapter" }
if ($null -eq $privateConn) { throw "ICS private adapter not found: $PrivateAdapter" }

# 0 = public (shared uplink), 1 = private (hotspot side)
$net.INetSharingConfigurationForINetConnection($publicConn).EnableSharing(0)
$net.INetSharingConfigurationForINetConnection($privateConn).EnableSharing(1)

Write-Output ("OK|mode=hostednetwork|public={0}|private={1}|ssid={2}" -f $PublicAdapter, $PrivateAdapter, $Ssid)
