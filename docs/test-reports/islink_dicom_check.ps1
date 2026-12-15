<#
.SYNOPSIS
  IS Link test WITH IMAGING: sends order messages to a Philips IS Link listener and tells you, on screen and at the
  right moment, when YOU have to send images to the PACS and when to read the DICOM tags. Writes a test report.
  Standalone PowerShell (5.1 or newer), nothing to install. Use a TEST or ACCEPTANCE system only.

.DESCRIPTION
  Answers the two DICOM questions that need images in the PACS: where OBR-31 (the reason) lands in the DICOM
  tags, and what OBR-25 (SC, P, F) does to (4008,0212) Interpretation Status ID. The messages are the same as in
  islink_check.ps1 (same steps, same Latin-1/MLLP sending); the script only adds the "NOW YOU" instructions.

  Run it with the same -BaseFile as before (your site's ORM with {placeholders}). The base file should contain a
  ZDS segment, so the script can show you the Study Instance UID the images must carry.

.EXAMPLE
  .\islink_dicom_check.ps1 -ListenerHost <listener-host-ip> -BaseFile .\my-base.txt -SendingApp <app> -SendingFacility <facility> -ReceivingApp <app> -ReceivingFacility <facility> -DryRun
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
    [switch]$List,
    [switch]$DryRun,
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

$TagList = @(
    '(0040,1002) Reason for the Requested Procedure',
    '(0032,1030) Reason for Study',
    '(0040,2010) Order Callback Phone Number',
    '(4008,0212) Interpretation Status ID',
    "Vue private 'Study Reason' (Dicomtag Analytics > More filters)"
)

function New-Step {
    param($Id, $Title, $Check, $OrderControl, $Reason = '', $Status = '', $Expect = '', $Question = 'What did you see?',
          $ExpectedAnswer = $null, $Now = @(), $NotePrompt = 'Note (Enter to skip)')
    [pscustomobject]@{
        Id = $Id; Title = $Title; Check = $Check; OrderControl = $OrderControl; Reason = $Reason; Status = $Status
        Expect = $Expect; Question = $Question; ExpectedAnswer = $ExpectedAnswer; Now = $Now; NotePrompt = $NotePrompt
    }
}

$ReadTags = 'YOU: read the five DICOM tags (list above) for accession {accession} in Dicomtag Analytics. Refresh a few times, the update may take a moment. Then answer below.'

$Steps = @(
    (New-Step 'new-order' 'Create the test order' 'Baseline' 'NW' -Reason 'Initial reason' `
        -Expect 'A new order with this accession number appears in IS Link (Orders tab).' `
        -Question 'Does the order show up in IS Link?' -ExpectedAnswer 'a' `
        -Now @(
            '1. YOU: check that the order is visible in IS Link (Orders tab, accession {accession}).',
            '2. YOU SEND THE IMAGES TO THE PACS NOW (patient ID {patientid}, accession {accession}, Study Instance UID {studyuid}, modality CR).',
            '3. When the study is in Vue, read the five DICOM tags (list above) for the baseline. The note prompt below asks for them.',
            '   (The script waits for you. Answer the question first, then do 2 and 3 before you press Enter at the note prompt.)') `
        -NotePrompt 'Baseline: the five tag values after the images arrived (type them, or Enter to skip)'),
    (New-Step 'reason-coded' 'Reason as code^text' '3. Where OBR-31 lands' 'SC' -Reason 'ISLCODE^Coded reason' `
        -Expect 'Recorded only: which DICOM tags hold ISLCODE and which hold "Coded reason".' `
        -Question 'Which tags hold ISLCODE and which hold "Coded reason"? Type tag=value pairs, or nowhere.' -Now @($ReadTags)),
    (New-Step 'reason-plain' 'Reason as plain text (no ^)' '3. Where OBR-31 lands' 'SC' -Reason 'Plain reason text' `
        -Expect 'Recorded only. Compare with the coded form.' `
        -Question 'Which tags hold "Plain reason text"? Type tag=value pairs, or nowhere.' -Now @($ReadTags)),
    (New-Step 'reason-text-only' 'Reason as ^text (empty id)' '3. Where OBR-31 lands' 'SC' -Reason '^Text only reason' `
        -Expect 'Recorded only. The earlier test showed the ID cleared and the text kept in IS Link.' `
        -Question 'Which tags hold "Text only reason", and what happened to the earlier code? Type what you see.' -Now @($ReadTags)),
    (New-Step 'status-sc' 'OBR-25 = SC (not an HL7 result status)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'SC' `
        -Expect 'Recorded only: what Vue shows, and whether (4008,0212) Interpretation Status ID is set.' `
        -Question 'What did Vue show, and what are the five tags now (especially (4008,0212))? Free text.' -Now @($ReadTags)),
    (New-Step 'status-p' 'OBR-25 = P (preliminary)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'P' `
        -Expect 'Recorded only. Compare with SC above.' `
        -Question 'What did Vue show, and what are the five tags now (especially (4008,0212))? Free text.' -Now @($ReadTags)),
    (New-Step 'status-f' 'OBR-25 = F (final)' '4. OBR-25' 'SC' -Reason 'Plain reason text' -Status 'F' `
        -Expect 'Recorded only. Compare with SC and P above.' `
        -Question 'What did Vue show, and what are the five tags now (especially (4008,0212))? Free text.' -Now @($ReadTags)),
    (New-Step 'cancel' 'Cancel the test order (cleanup)' 'Cleanup' 'CA' -Reason 'Plain reason text' `
        -Expect 'The order is cancelled (ORC-1 CA).' `
        -Question 'Is the test order cancelled or gone?' -ExpectedAnswer 'a' `
        -Now @('YOU, AFTER THIS SCRIPT ENDS: delete the test study (accession {accession}) from the acceptance PACS, or ask the person who can. The images stay there otherwise.'))
)

$Items = @(
    @{ N = '3'; Title = 'Where OBR-31 lands in DICOM'; Ids = @('reason-coded', 'reason-plain', 'reason-text-only') },
    @{ N = '4'; Title = 'What Vue does with OBR-25 `SC` compared with `P` and `F`'; Ids = @('status-sc', 'status-p', 'status-f') }
)

# ---------------------------------------------------------------- helpers

function Get-Segments([string]$Message) {
    $text = $Message.Replace("`r`n", "`r").Replace("`n", "`r")
    return @($text.Split([char]13) | Where-Object { $_ -ne '' })
}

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

function Get-SegmentField([string]$Message, [string]$Prefix, [int]$Index) {
    foreach ($segment in (Get-Segments $Message)) {
        if ($segment.StartsWith($Prefix)) {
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
    $text = Set-Field $text 'OBR' 31 (Get-SegmentField $text 'OBR' 31)   # pad OBR to 31 fields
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

function Expand-Now([string]$Text, $Ctx) {
    return $Text.Replace('{accession}', $Ctx.Accession).Replace('{patientid}', $PatientId).Replace('{studyuid}', $Ctx.StudyUid)
}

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
    if (@($chosen | Where-Object { -not $_.Answer -or $_.Answer -eq '(not answered)' }).Count -gt 0) {
        return @('Open', 'no observation recorded')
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
        '# Interoperability test report: IS Link order updates and DICOM tags (with imaging)', '',
        '| | |', '|---|---|',
        "| **Date** | $today |",
        '| **Client** | Dicommunication (this repository), `docs/test-reports/islink_dicom_check.ps1` |',
        "| **Server** | Philips IS Link$isl; Vue PACS$vue; $siteText |",
        "| **Listener** | ``${hostText}:$($Ctx.Port)``, MLLP $mllpText; MSH-3/4 ``$($Ctx.SendingApp)``/``$($Ctx.SendingFacility)``, MSH-5/6 ``$($Ctx.ReceivingApp)``/``$($Ctx.ReceivingFacility)``; ACK came from MSH-3 ``$answered`` |",
        "| **Test data** | Synthetic order only: patient ``$PatientName`` (ID ``$PatientId``), accession ``$($Ctx.Accession)``, Study Instance UID ``$($Ctx.StudyUid)``. Images sent to the PACS by the observer after step 1. The last step cancels the order. |",
        "| **Observer** | $obs |", '',
        '## Tags read after every step', ''
    ))
    foreach ($tag in $TagList) { $lines.Add("- $tag") }
    $lines.AddRange([string[]]@(
        '', '## Summary', '',
        '**Recorded** means the answer is free text from the observer; **Open** means nothing was recorded.', '',
        '| # | Item | Result | Detail |', '|---|---|---|---|'
    ))
    foreach ($item in $Items) {
        $v = Get-Verdict $Results $item.Ids
        $lines.Add("| $($item.N) | $($item.Title) | **$($v[0])** | $($v[1]) |")
    }
    $lines.AddRange([string[]]@('', '## Findings', '', '_Fill in after reading the steps below._', '', '## Steps', ''))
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
            if ($r.Note) { $lines.Add("- **Note / tag values:** $($r.Note)") }
        }
        $lines.AddRange([string[]]@('', '```', (Show-Message $r.Message), '```', ''))
    }
    $lines.AddRange([string[]]@(
        '## Method', '',
        ('Each message was sent with `islink_dicom_check.ps1` (MLLP framing, Latin-1, same as the app''s `send_hl7`). ' +
         'After the first message the observer sent test images with the same patient ID, accession number and Study ' +
         'Instance UID to the PACS, then read the DICOM tags after every step and typed what was seen. Every update ' +
         'message carries the complete ORC and OBR segment.'), ''
    ))
    return ($lines -join "`n")
}

function Write-Banner([string[]]$Text) {
    Write-Host ''
    Write-Host '    ============================================================' -ForegroundColor Yellow
    foreach ($line in $Text) { Write-Host ('    ' + $line) -ForegroundColor Yellow }
    Write-Host '    ============================================================' -ForegroundColor Yellow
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

$base = $DefaultBase
if ($BaseFile) { $base = [System.IO.File]::ReadAllText($BaseFile, [System.Text.Encoding]::UTF8) }
else { Write-Host 'Warning: no -BaseFile given. The default message has no ZDS segment, so the study UID for the images is unknown.' -ForegroundColor Yellow }
# A numeric accession: the Study Instance UID in the ZDS segment is built from it.
if (-not $Accession) { $Accession = '799' + [datetime]::UtcNow.ToString('ddHHmmss') }
if ($Accession -notmatch '^[0-9]{3,16}$') { Write-Host 'The accession number must be 3-16 digits here (it ends up in a DICOM UID).'; exit 2 }

$ctx = [pscustomobject]@{
    HostName = $ListenerHost; Port = $Port; Mllp = (-not $NoMllp)
    SendingApp = $SendingApp; SendingFacility = $SendingFacility
    ReceivingApp = $ReceivingApp; ReceivingFacility = $ReceivingFacility
    Accession = $Accession; Base = $base; StudyUid = ''
}
$probe = Build-Message $ctx $Steps[0]
$uid = (Get-SegmentField $probe 'ZDS' 1).Split('^')[0]
$ctx.StudyUid = if ($uid) { $uid } else { '(none: your base file has no ZDS segment; any UID is fine if Vue matches on accession)' }

Write-Host ''
Write-Host 'IS Link test with imaging' -ForegroundColor Cyan
Write-Host "  Patient ID ........ $PatientId (issuer as in your base file)"
Write-Host "  Patient name ...... $PatientName"
Write-Host "  Accession ......... $Accession"
Write-Host "  Study Instance UID  $($ctx.StudyUid)"
Write-Host '  Modality .......... CR (or what your order says in OBR-24)'
Write-Host ''
Write-Host 'Have ready BEFORE you start: test images that carry exactly the patient ID, accession and Study Instance UID above,'
Write-Host 'and a Dicomtag Analytics query that returns these tags for the accession:'
foreach ($tag in $TagList) { Write-Host "    $tag" }
Write-Host 'The script tells you in yellow when YOU have to send the images and when to read the tags.'

if (-not $DryRun -and -not $YesTestSystem) {
    Write-Host ''
    Write-Host "This sends synthetic test orders to ${ListenerHost}:${Port}."
    if ((Read-Host 'Type TEST if this is a test or acceptance system, not production').Trim() -cne 'TEST') {
        Write-Host 'Not confirmed, nothing sent.'
        exit 2
    }
}

$results = New-Object System.Collections.Generic.List[object]
$number = 0
foreach ($step in $Steps) {
    $number++
    $r = [pscustomobject]@{
        Step = $step; Message = (Build-Message $ctx $step); Ack = ''; AckCode = $null; AckFrom = ''
        Error = ''; Answer = ''; Note = ''; Sent = $false
    }
    $results.Add($r)
    $statusPart = if ($step.Status) { ', OBR-25 ' + $step.Status } else { '' }
    Write-Host ''
    Write-Host "[$number/$($Steps.Count)] $($step.Title)  (ORC-1 $($step.OrderControl)$statusPart, OBR-31 '$($step.Reason)')" -ForegroundColor Cyan
    Write-Host "    Expect: $($step.Expect)"
    if ($DryRun) {
        Write-Host (Show-Message $r.Message)
        if ($step.Now.Count -gt 0) { Write-Banner ($step.Now | ForEach-Object { Expand-Now $_ $ctx }) }
        continue
    }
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
        Write-Host "    NOT SENT: $($r.Error)" -ForegroundColor Red
        if ((Read-Host '    Stop here? [y/N]').Trim().ToLower() -in @('y', 'yes')) { break }
        continue
    }
    $code = if ($r.AckCode) { $r.AckCode } else { 'none' }
    $from = if ($r.AckFrom) { $r.AckFrom } else { '?' }
    $none = if ($r.Ack) { '' } else { ' (no ACK text came back)' }
    Write-Host "    ACK: $code from '$from'$none"
    if ($r.AckCode -ne 'AA') {
        Write-Host '    The message was not acknowledged with AA. Look at the ACK first; the images may have no order to match.' -ForegroundColor Red
    }
    if ($step.Now.Count -gt 0) { Write-Banner ($step.Now | ForEach-Object { Expand-Now $_ $ctx }) }
    if ($step.ExpectedAnswer) {
        Write-Host ('    ' + (($Choices.Keys | ForEach-Object { "$_ = $($Choices[$_])" }) -join '  '))
        $answer = (Read-Host "    $($step.Question) [$($Choices.Keys -join '/')]").Trim().ToLower()
        $r.Answer = if ($Choices.Contains($answer)) { $answer } else { 'n' }
    } else {
        $answer = (Read-Host "    $($step.Question)").Trim()
        $r.Answer = if ($answer) { $answer } else { '(not answered)' }
    }
    $r.Note = (Read-Host "    $($step.NotePrompt)").Trim()
}

if (-not $Out) { $Out = Join-Path $PSScriptRoot ([datetime]::UtcNow.ToString('yyyy-MM-dd') + '-islink-dicom-draft.md') }
$report = Build-Report $ctx $results (-not $ShowHost)
[System.IO.File]::WriteAllText($Out, $report, (New-Object System.Text.UTF8Encoding($true)))
Write-Host ''
Write-Host "Report written to $Out"
if ($DryRun) { exit 0 }
$bad = @($results | Where-Object { -not $_.Sent -or $_.AckCode -ne 'AA' })
if ($bad.Count -eq 0) { exit 0 } else { exit 1 }
