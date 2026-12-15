<#
.SYNOPSIS
  Send a fixed series of HL7 order messages to a Philips IS Link listener and write a test report.
  PowerShell twin of islink_check.py: nothing to install, Windows PowerShell 5.1 or newer.

.DESCRIPTION
  Use it against an IS Link TEST or ACCEPTANCE instance only (never production).
  It sends one synthetic order (patient ZZ^ISLINKTEST, a fresh accession) and changes it step by step.
  After every message it shows the ACK and asks what you saw in IS Link (Queues & Notifications) and in Vue.
  The last step cancels the test order (ORC-1 CA). Messages are MLLP framed and encoded Latin-1, like the app.
  See islink-test-guide.md for what to look at.

.EXAMPLE
  .\islink_check.ps1 -ListenerHost <listener-host-ip> -Port 10010 -DryRun
.EXAMPLE
  .\islink_check.ps1 -ListenerHost <listener-host-ip> -Port 10010 -Site "<site>" -Observer "<name>"
#>
[CmdletBinding()]
param(
    [string]$ListenerHost,
    [int]$Port = 10010,
    [switch]$NoMllp,
    [string]$SendingApp = 'DICOMM',
    [string]$SendingFacility = 'ARNPRO',
    [string]$ReceivingApp = 'ISLINK',
    [string]$ReceivingFacility = 'VUE',
    [string]$BaseFile,
    [string]$Accession,
    [string]$Only,
    [switch]$List,
    [switch]$DryRun,
    [switch]$NoPrompt,
    [switch]$YesTestSystem,
    [double]$Timeout = 10,
    [string]$IsLinkVersion = '',
    [string]$VueVersion = '',
    [string]$Site = '',
    [string]$Observer = '',
    [switch]$ShowHost,
    [string]$Out
)

$ErrorActionPreference = 'Stop'
$PatientName = 'ZZ^ISLINKTEST'
$PatientId = 'ZZISLTEST'
$CR = "`r"

# The message every step starts from. {...} are filled in by the script (same as DEFAULT_BASE in the .py).
$DefaultBase = (
    'MSH|^~\&|{sending_app}|{sending_facility}|{receiving_app}|{receiving_facility}|{timestamp}||ORM^O01|{control_id}|P|2.3',
    'PID|1||{patient_id}||ZZ^ISLINKTEST||19800101|M',
    'ORC|NW|{accession}|{accession}',
    'OBR|1|{accession}|{accession}|ISLT01^IS Link test CT head||||||||||||||||||||CT'
) -join $CR

$Choices = [ordered]@{
    a = 'applied: IS Link / Vue did what the step expects'
    i = 'ignored: ACKed, but nothing changed'
    e = 'error: IS Link put it in an error queue or rejected it'
    n = 'cannot tell / not looked at'
}

# "Cafe" with accents, built from code points so this file stays pure ASCII: Caf(e-acute) (E-acute)(E-grave) (u-diaeresis) (n-tilde)
$AccentText = 'Caf' + [char]0xE9 + ' ' + [char]0xC9 + [char]0xC8 + ' ' + [char]0xFC + ' ' + [char]0xF1

function New-Step {
    param($Id, $Title, $Check, $OrderControl, $Reason = '', $Status = '', $Expect = '', $Question = 'What did you see?', $ExpectedAnswer = $null)
    [pscustomobject]@{
        Id = $Id; Title = $Title; Check = $Check; OrderControl = $OrderControl; Reason = $Reason; Status = $Status
        Expect = $Expect; Question = $Question; ExpectedAnswer = $ExpectedAnswer
    }
}

$Steps = @(
    (New-Step 'new-order' 'Create the test order' 'Baseline' 'NW' -Reason 'Initial reason' `
        -Expect 'A new order with this accession number appears under Queues & Notifications and then in Vue.' `
        -Question 'Does the order show up?' -ExpectedAnswer 'a'),
    (New-Step 'repeat-new' 'Send the same order as NW again' 'Baseline' 'NW' -Reason 'Initial reason' `
        -Expect 'ACKed, but not applied twice: still one order (the README says repeating NW is usually ACKed and skipped).' `
        -Question 'Is there still only one order, unchanged?' -ExpectedAnswer 'i'),
    (New-Step 'sc-update' 'Update with ORC-1 SC (new reason)' '1. SC updates an order' 'SC' -Reason 'Updated by SC' `
        -Expect "The reason changes to 'Updated by SC'." `
        -Question "Did the order's reason change to 'Updated by SC'?" -ExpectedAnswer 'a'),
    (New-Step 'xo-change' 'Change request with ORC-1 XO' '1. XO is ignored' 'XO' -Reason 'Changed by XO' `
        -Expect "ACKed but not applied: the reason stays 'Updated by SC' (XO is not in the IS Link order-control table)." `
        -Question "Did the reason change to 'Changed by XO'? Answer i if it stayed 'Updated by SC'." -ExpectedAnswer 'i'),
    (New-Step 'sc-empty' 'SC update with the reason left empty' '2. Empty fields are deleted' 'SC' -Reason '' `
        -Expect 'IS Link replaces the whole segment, so the empty OBR-31 removes the reason that was there.' `
        -Question "Was the reason removed? Answer a if it is gone, i if 'Updated by SC' is still there." -ExpectedAnswer 'a'),
    (New-Step 'reason-coded' 'Reason as code^text' '3. Where OBR-31 lands' 'SC' -Reason 'ISLCODE^Coded reason' `
        -Expect 'Recorded only: find the text in the DICOM data (see the guide) and note which tag holds it.' `
        -Question "Where did 'Coded reason' end up? Type the DICOM tag(s), for example (0040,1002), or 'nowhere'."),
    (New-Step 'reason-plain' 'Reason as plain text (no ^)' '3. Where OBR-31 lands' 'SC' -Reason 'Plain reason text' `
        -Expect 'Recorded only. Compare with the coded form: an id without text, or text without id, may be dropped.' `
        -Question "Where did 'Plain reason text' end up? Type the DICOM tag(s), or 'nowhere'."),
    (New-Step 'reason-text-only' 'Reason as ^text (empty id)' '3. Where OBR-31 lands' 'SC' -Reason '^Text only reason' `
        -Expect 'Recorded only. The README says an empty id is often ignored.' `
        -Question "Where did 'Text only reason' end up? Type the DICOM tag(s), or 'nowhere'."),
    (New-Step 'status-sc' 'OBR-25 = SC (not an HL7 result status)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'SC' `
        -Expect 'Recorded only: what Vue shows, and whether (4008,0212) Interpretation Status ID is set.' `
        -Question 'What did Vue show, and what is (4008,0212)? Free text.'),
    (New-Step 'status-p' 'OBR-25 = P (preliminary)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'P' `
        -Expect 'Recorded only. Compare with SC above.' `
        -Question 'What did Vue show, and what is (4008,0212)? Free text.'),
    (New-Step 'status-f' 'OBR-25 = F (final)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'F' `
        -Expect 'Recorded only. Compare with SC and P above.' `
        -Question 'What did Vue show, and what is (4008,0212)? Free text.'),
    (New-Step 'encoding' 'Accented characters in the reason' '5. Site notes: encoding' 'SC' -Reason $AccentText `
        -Expect "Latin-1 (Cp1252) characters survive: '$AccentText'." `
        -Question 'How does the reason read in Vue, exactly? Type what you see.'),
    (New-Step 'cancel' 'Cancel the test order (cleanup)' 'Cleanup' 'CA' -Reason 'Plain reason text' `
        -Expect 'The order is cancelled (ORC-1 CA is in the IS Link table).' `
        -Question 'Is the test order cancelled or gone?' -ExpectedAnswer 'a')
)

$Items = @(
    @{ N = '1'; Title = 'ORC-1 `SC` updates an existing order, and `XO` is ignored'; Ids = @('sc-update', 'xo-change') },
    @{ N = '2'; Title = 'Empty fields are deleted on an update'; Ids = @('sc-empty') },
    @{ N = '3'; Title = 'Where OBR-31 lands in DICOM'; Ids = @('reason-coded', 'reason-plain', 'reason-text-only') },
    @{ N = '4'; Title = 'What Vue does with OBR-25 `SC` compared with `P` and `F`'; Ids = @('status-sc', 'status-p', 'status-f') },
    @{ N = '5'; Title = 'Site notes: listener port reached (see the ACK source above) and Latin-1 accents'; Ids = @('encoding') }
)

# ---------------------------------------------------------------- helpers

function Get-Segments([string]$Message) {
    $text = $Message.Replace("`r`n", "`r").Replace("`n", "`r")
    return @($text.Split([char]13) | Where-Object { $_ -ne '' })
}

# Same as _set_field in app/hl7.py: set field [index] of every segment starting with $Prefix.
function Set-Field([string]$Message, [string]$Prefix, [int]$Index, [string]$Value) {
    $segments = Get-Segments $Message
    for ($s = 0; $s -lt $segments.Count; $s++) {
        if (-not $segments[$s].StartsWith($Prefix)) { continue }
        $fields = New-Object System.Collections.Generic.List[string]
        $fields.AddRange([string[]]$segments[$s].Split('|'))
        while ($fields.Count -le $Index) { $fields.Add('') }
        $fields[$Index] = $Value
        $segments[$s] = $fields -join '|'
    }
    return ($segments -join $CR)
}

function Get-ObrField([string]$Message, [int]$Index) {
    foreach ($segment in (Get-Segments $Message)) {
        if ($segment.StartsWith('OBR')) {
            $fields = $segment.Split('|')
            if ($fields.Count -gt $Index) { return $fields[$Index] }
            return ''
        }
    }
    return ''
}

function New-ControlId([string]$Stamp) {
    return 'D' + $Stamp + ([guid]::NewGuid().ToString('N').Substring(0, 3))
}

function Build-Message($Ctx, $Step) {
    $stamp = [datetime]::UtcNow.ToString('yyyyMMddHHmmss')
    $text = $Ctx.Base
    $map = [ordered]@{
        '{sending_app}' = $Ctx.SendingApp; '{sending_facility}' = $Ctx.SendingFacility
        '{receiving_app}' = $Ctx.ReceivingApp; '{receiving_facility}' = $Ctx.ReceivingFacility
        '{timestamp}' = $stamp; '{control_id}' = (New-ControlId $stamp)
        '{accession}' = $Ctx.Accession; '{patient_id}' = $PatientId
    }
    foreach ($key in $map.Keys) { $text = $text.Replace($key, $map[$key]) }
    $text = (Get-Segments $text) -join $CR
    $text = Set-Field $text 'ORC' 1 $Step.OrderControl
    $text = Set-Field $text 'OBR' 31 (Get-ObrField $text 31)   # pad OBR to 31 fields
    $text = Set-Field $text 'OBR' 31 $Step.Reason
    $text = Set-Field $text 'OBR' 25 $Step.Status
    return $text
}

function Get-MshField([string]$Message, [int]$Number) {
    if ($Number -lt 2) { return '' }
    $segments = Get-Segments $Message
    if ($segments.Count -eq 0 -or -not $segments[0].StartsWith('MSH')) { return '' }
    $fields = $segments[0].Split($segments[0][3])
    if ($fields.Count -gt ($Number - 1)) { return $fields[$Number - 1].Trim() }
    return ''
}

function Get-AckCode([string]$Ack) {
    foreach ($segment in (Get-Segments $Ack)) {
        if ($segment.StartsWith('MSA')) {
            $fields = $segment.Split('|')
            if ($fields.Count -gt 1 -and $fields[1].Trim()) { return $fields[1].Trim() }
        }
    }
    return $null
}

function Show-Message([string]$Message) { return ($Message -replace "`r", "`n") }

# Send one message (MLLP framed, Latin-1) and return the ACK text, like send_hl7 in app/hl7.py.
function Send-Hl7([string]$HostName, [int]$PortNumber, [string]$Message, [double]$TimeoutSec, [bool]$Mllp) {
    $latin1 = [System.Text.Encoding]::GetEncoding(28591)
    $payload = $latin1.GetBytes($Message.Replace("`r`n", "`r").Replace("`n", "`r"))
    if ($Mllp) {
        $framed = New-Object byte[] ($payload.Length + 3)
        $framed[0] = 0x0B
        [Array]::Copy($payload, 0, $framed, 1, $payload.Length)
        $framed[$framed.Length - 2] = 0x1C
        $framed[$framed.Length - 1] = 0x0D
    } else {
        $framed = $payload
    }
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $pending = $client.BeginConnect($HostName, $PortNumber, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne([int]($TimeoutSec * 1000))) {
            throw "Timeout: no connection to ${HostName}:${PortNumber} within $TimeoutSec s"
        }
        $client.EndConnect($pending)
        $stream = $client.GetStream()
        $stream.ReadTimeout = [int]($TimeoutSec * 1000)
        $stream.Write($framed, 0, $framed.Length)
        $stream.Flush()
        $buffer = New-Object byte[] 4096
        $received = New-Object System.IO.MemoryStream
        while ($true) {
            try { $count = $stream.Read($buffer, 0, $buffer.Length) } catch [System.IO.IOException] { break }
            if ($count -le 0) { break }
            $received.Write($buffer, 0, $count)
            if ($Mllp) {
                $bytes = $received.ToArray()
                $done = $false
                for ($k = 0; $k -lt $bytes.Length - 1; $k++) {
                    if ($bytes[$k] -eq 0x1C -and $bytes[$k + 1] -eq 0x0D) { $done = $true; break }
                }
                if ($done) { break }
            }
        }
        $raw = $received.ToArray()
        if ($Mllp) {
            $start = 0
            if ($raw.Length -gt 0 -and $raw[0] -eq 0x0B) { $start = 1 }
            $end = $raw.Length
            for ($k = $start; $k -lt $raw.Length - 1; $k++) {
                if ($raw[$k] -eq 0x1C -and $raw[$k + 1] -eq 0x0D) { $end = $k; break }
            }
            return $latin1.GetString($raw, $start, $end - $start)
        }
        return $latin1.GetString($raw)
    }
    finally { $client.Close() }
}

function Get-Verdict($Results, [string[]]$Ids) {
    $chosen = @($Results | Where-Object { $Ids -contains $_.Step.Id })
    if ($chosen.Count -eq 0 -or @($chosen | Where-Object { -not $_.Sent }).Count -gt 0) { return @('Open', 'not sent') }
    if (@($chosen | Where-Object { -not $_.Answer -or $_.Answer -eq 'n' -or $_.Answer -eq '(not answered)' }).Count -gt 0) {
        return @('Open', 'no observation recorded')
    }
    $with = @($chosen | Where-Object { $_.Step.ExpectedAnswer })
    if ($with.Count -gt 0) {
        $different = @($with | Where-Object { $_.Answer -ne $_.Step.ExpectedAnswer })
        if ($different.Count -gt 0) {
            return @('Different', ('differs from what was expected at: ' + (($different | ForEach-Object { $_.Step.Id }) -join ', ')))
        }
        return @('Confirmed', 'as expected')
    }
    return @('Recorded', 'see the answers below')
}

function Build-Report($Ctx, $Results, [bool]$MaskHost) {
    $hostText = if ($MaskHost) { '<host>' } else { $Ctx.HostName }
    $today = [datetime]::UtcNow.ToString('yyyy-MM-dd')
    $firstAck = $Results | Where-Object { $_.AckFrom } | Select-Object -First 1
    $answered = if ($firstAck) { $firstAck.AckFrom } else { '(no ACK)' }
    $isl = if ($IsLinkVersion) { ', ' + $IsLinkVersion } else { ' (version: fill in)' }
    $vue = if ($VueVersion) { ' ' + $VueVersion } else { ' (version: fill in)' }
    $siteText = if ($Site) { $Site } else { 'site: fill in' }
    $obs = if ($Observer) { $Observer } else { 'fill in' }
    $mllpText = if ($Ctx.Mllp) { 'on' } else { 'off' }
    $lines = New-Object System.Collections.Generic.List[string]
    $lines.AddRange([string[]]@(
        '# Interoperability test report: Dicommunication HL7 Send against Philips IS Link', '',
        '| | |', '|---|---|',
        "| **Date** | $today |",
        '| **Client** | Dicommunication (this repository), `docs/test-reports/islink_check.ps1` |',
        "| **Server** | Philips IS Link$isl; Vue PACS$vue; $siteText |",
        "| **Listener** | ``${hostText}:$($Ctx.Port)``, MLLP $mllpText; MSH-3/4 ``$($Ctx.SendingApp)``/``$($Ctx.SendingFacility)``, MSH-5/6 ``$($Ctx.ReceivingApp)``/``$($Ctx.ReceivingFacility)``; ACK came from MSH-3 ``$answered`` |",
        "| **Test data** | Synthetic order only: patient ``$PatientName`` (ID ``$PatientId``), accession ``$($Ctx.Accession)``. The last step cancels it. |",
        "| **Observer** | $obs |", '',
        '## Summary', '',
        ("Before this test the HL7 send options for IS Link had been checked on paper against the HL7 tables and " +
         "Philips' *Vue PACS 12.2.8 HL7 Interface Specifications* (HA1669), never against a real listener. " +
         "The table is the five open items of the README's *To verify* list. **Confirmed** means every observation " +
         "matched what the specification says; **Different** means at least one did not (see the step); " +
         "**Recorded** means the answer is free text; **Open** means nothing was recorded."), '',
        '| # | Item | Result | Detail |', '|---|---|---|---|'
    ))
    foreach ($item in $Items) {
        $v = Get-Verdict $Results $item.Ids
        $lines.Add("| $($item.N) | $($item.Title) | **$($v[0])** | $($v[1]) |")
    }
    $lines.AddRange([string[]]@(
        '', '## Findings', '',
        '_Fill in after reading the steps below: what is now proven, what behaves differently from the page, Help and README, and which of those texts must change._', '',
        '## What has to change in the app', '',
        '- [ ] Tick or correct each item in the README *To verify* list and move proven items out of it.',
        '- [ ] Correct the HL7 send page and its Help wherever IS Link behaved differently.',
        "- [ ] Remove 'Not yet verified on a live IS Link' from the README once every item is Confirmed or explained.",
        '', '## Steps', ''
    ))
    $number = 0
    foreach ($r in $Results) {
        $number++
        $s = $r.Step
        $statusText = if ($s.Status) { $s.Status } else { '(empty)' }
        $reasonText = if ($s.Reason) { $s.Reason } else { '(empty)' }
        $lines.AddRange([string[]]@(
            "### $number. $($s.Title)", '',
            "- **Answers:** $($s.Check)",
            "- **Sent:** ORC-1 ``$($s.OrderControl)``, OBR-25 ``$statusText``, OBR-31 ``$reasonText``",
            "- **Expected:** $($s.Expect)"
        ))
        if (-not $r.Sent) {
            $why = if ($r.Error) { ': ' + $r.Error } else { '' }
            $lines.Add("- **Result:** not sent$why")
        } else {
            $code = if ($r.AckCode) { $r.AckCode } else { 'none' }
            $from = if ($r.AckFrom) { $r.AckFrom } else { '?' }
            $lines.Add("- **ACK:** ``$code`` from ``$from``")
            if ($s.ExpectedAnswer) {
                if ($r.Answer) { $lines.Add("- **Observed:** ``$($r.Answer)`` ($($Choices[$r.Answer]))") }
                else { $lines.Add('- **Observed:** not recorded') }
            } else {
                $lines.Add('- **Observed:** ' + $(if ($r.Answer) { $r.Answer } else { 'not recorded' }))
            }
            if ($r.Note) { $lines.Add("- **Note:** $($r.Note)") }
        }
        $lines.AddRange([string[]]@('', '```', (Show-Message $r.Message), '```', ''))
    }
    $lines.AddRange([string[]]@(
        '## Method', '',
        ('Each message was sent with `islink_check.ps1` (MLLP framing, Latin-1, same as the app''s `send_hl7`). ' +
         'After each ACK the observer looked in IS Link under **Queues & Notifications** and in Vue, and (for the ' +
         'DICOM tags) at the worklist or study data, then typed what was seen. Every update message carries the ' +
         'complete ORC and OBR segment, because IS Link replaces the whole segment on an update.'), ''
    ))
    return ($lines -join "`n")
}

# ---------------------------------------------------------------- main

if ($List) {
    foreach ($step in $Steps) { '{0,-18} {1}' -f $step.Id, $step.Title }
    return
}
if (-not $ListenerHost) {
    Write-Host 'Give the listener Host IP with -ListenerHost (IS Link Configuration > Listeners).'
    exit 2
}

$selected = $Steps
if ($Only) {
    $wanted = @($Only.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $unknown = @($wanted | Where-Object { $Steps.Id -notcontains $_ })
    if ($unknown.Count -gt 0) { Write-Host "Unknown step id: $($unknown -join ', ') (use -List)"; exit 2 }
    $selected = @($Steps | Where-Object { $wanted -contains $_.Id })
}

$base = $DefaultBase
if ($BaseFile) { $base = [System.IO.File]::ReadAllText($BaseFile, [System.Text.Encoding]::UTF8) }
if (-not $Accession) { $Accession = 'ISLT' + [datetime]::UtcNow.ToString('yyMMddHHmmss') }
if ($Accession -notmatch '^[A-Za-z0-9]{3,16}$') { Write-Host 'The accession number must be 3-16 letters or digits.'; exit 2 }

$ctx = [pscustomobject]@{
    HostName = $ListenerHost; Port = $Port; Mllp = (-not $NoMllp)
    SendingApp = $SendingApp; SendingFacility = $SendingFacility
    ReceivingApp = $ReceivingApp; ReceivingFacility = $ReceivingFacility
    Accession = $Accession; Base = $base
}

if (-not $DryRun -and -not $YesTestSystem) {
    Write-Host "This sends synthetic test orders to ${ListenerHost}:${Port}."
    if ((Read-Host 'Type TEST if this is a test or acceptance system, not production').Trim() -cne 'TEST') {
        Write-Host 'Not confirmed, nothing sent.'
        exit 2
    }
}

$interactive = -not ($NoPrompt -or $DryRun)
$results = New-Object System.Collections.Generic.List[object]
$number = 0
foreach ($step in $selected) {
    $number++
    $r = [pscustomobject]@{
        Step = $step; Message = (Build-Message $ctx $step); Ack = ''; AckCode = $null; AckFrom = ''
        Error = ''; Answer = ''; Note = ''; Sent = $false
    }
    $results.Add($r)
    $statusPart = if ($step.Status) { ', OBR-25 ' + $step.Status } else { '' }
    Write-Host ''
    Write-Host "[$number/$($selected.Count)] $($step.Title)  (ORC-1 $($step.OrderControl)$statusPart, OBR-31 '$($step.Reason)')"
    Write-Host "    Expect: $($step.Expect)"
    if ($DryRun) { Write-Host (Show-Message $r.Message); continue }
    try {
        $r.Ack = Send-Hl7 $ctx.HostName $ctx.Port $r.Message $Timeout $ctx.Mllp
        $r.Sent = $true
    } catch {
        $r.Error = $_.Exception.Message
        $r.Sent = $false
    }
    if ($r.Ack) {
        $r.AckCode = Get-AckCode $r.Ack
        $r.AckFrom = Get-MshField $r.Ack 3
    }
    if ($r.Error) {
        Write-Host "    NOT SENT: $($r.Error)"
    } else {
        $code = if ($r.AckCode) { $r.AckCode } else { 'none' }
        $from = if ($r.AckFrom) { $r.AckFrom } else { '?' }
        $none = if ($r.Ack) { '' } else { ' (no ACK text came back)' }
        Write-Host "    ACK: $code from '$from'$none"
    }
    if ($interactive -and $r.Sent) {
        if ($step.ExpectedAnswer) {
            Write-Host ('    ' + (($Choices.Keys | ForEach-Object { "$_ = $($Choices[$_])" }) -join '  '))
            $answer = (Read-Host "    $($step.Question) [$($Choices.Keys -join '/')]").Trim().ToLower()
            $r.Answer = if ($Choices.Contains($answer)) { $answer } else { 'n' }
        } else {
            $answer = (Read-Host "    $($step.Question)").Trim()
            $r.Answer = if ($answer) { $answer } else { '(not answered)' }
        }
        $r.Note = (Read-Host '    Note (Enter to skip)').Trim()
    }
    if ($r.Error -and $interactive) {
        if ((Read-Host '    Stop here? [y/N]').Trim().ToLower() -in @('y', 'yes')) { break }
    }
}

if (-not $Out) { $Out = Join-Path $PSScriptRoot ([datetime]::UtcNow.ToString('yyyy-MM-dd') + '-islink-draft.md') }
$report = Build-Report $ctx $results (-not $ShowHost)
[System.IO.File]::WriteAllText($Out, $report, (New-Object System.Text.UTF8Encoding($true)))
Write-Host ''
Write-Host "Report written to $Out"
if ($DryRun) { exit 0 }
$bad = @($results | Where-Object { -not $_.Sent -or $_.AckCode -ne 'AA' })
if ($bad.Count -eq 0) { exit 0 } else { exit 1 }
