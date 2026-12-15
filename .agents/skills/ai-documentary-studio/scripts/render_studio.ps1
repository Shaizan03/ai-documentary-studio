param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectDir,

    [ValidateSet("draft", "looks", "delivery")]
    [string]$Quality = "looks",

    [ValidateSet("720p", "1080p")]
    [string]$Resolution = "720p",

    [switch]$SceneByScene,
    [switch]$NoBrowserGpu,
    [string]$FramesCacheDir = "off",
    [switch]$SkipCheck,
    [string]$SnapshotAt = "",
    [string]$OutputName = ""
)

$ErrorActionPreference = "Stop"

$ResolvedProject = (Resolve-Path $ProjectDir).Path
if ((Split-Path $ResolvedProject -Leaf) -ieq "documentary-demo") {
    throw "Refusing to render or modify preserved 'documentary-demo' project."
}

if ($Resolution -ne "720p") {
    throw "1080p is postponed under the approved hardware profile."
}

$Validator = Join-Path $PSScriptRoot "validate_project.py"

& python $Validator $ResolvedProject --stage render

if ($LASTEXITCODE -ne 0) {
    throw "Project validation failed."
}

$Manifest = Get-Content -LiteralPath (
    Join-Path $ResolvedProject "project.json"
) -Raw -Encoding UTF8 | ConvertFrom-Json

$LastScene = $Manifest.scenes[-1]
$ExpectedDuration = [double]$LastScene.start + [double]$LastScene.duration

if ($ExpectedDuration -gt 35) {
    throw "Documentary exceeds 35 seconds."
}

$RequiresAudio = @(
    $Manifest.scenes | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_.narration)
    }
).Count -gt 0

if (-not $OutputName) {
    $OutputName = "documentary_${Resolution}_${Quality}.mp4"
}

if ($OutputName -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,119}\.mp4$') {
    throw "Unsafe output filename."
}

$RendersDir = Join-Path $ResolvedProject "renders"

if (Test-Path -LiteralPath $RendersDir) {
    $RenderItem = Get-Item -LiteralPath $RendersDir -Force
    if (-not $RenderItem.PSIsContainer -or
        ($RenderItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unsafe renders directory."
    }
}

$PublishedOutput = Join-Path $RendersDir $OutputName

if (Test-Path -LiteralPath $PublishedOutput) {
    $OutputItem = Get-Item -LiteralPath $PublishedOutput -Force
    if ($OutputItem.PSIsContainer -or
        ($OutputItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unsafe output destination."
    }
}

if ($RequiresAudio) {
    $MasterAudio = Join-Path $ResolvedProject "assets\audio\master_mix.mp3"
    if (-not (Test-Path -LiteralPath $MasterAudio -PathType Leaf)) {
        throw "Master audio missing. Run mix_audio.py first."
    }
}

New-Item -ItemType Directory -Force -Path $RendersDir | Out-Null

$StageDir = Join-Path $RendersDir (
    ".render-stage-" + [guid]::NewGuid().ToString("N")
)

New-Item -ItemType Directory -Path $StageDir | Out-Null

$FinalOutput = Join-Path $StageDir $OutputName

Push-Location $ResolvedProject
try {
    Write-Host "=== AI Documentary Studio: Sequential Safe Render ===" -ForegroundColor Cyan
    Write-Host "Project    : $ResolvedProject"
    Write-Host "Profile    : 24 FPS | Workers=1 | LowMemoryMode=True | Quality=$Quality | Resolution=$Resolution"

    if (-not $SkipCheck) {
        Write-Host "`n[1/4] Running HyperFrames verification gate (check)..." -ForegroundColor Yellow
        & npx --yes hyperframes@0.10.40 check
        if ($LASTEXITCODE -ne 0) {
            throw "hyperframes check failed (exit $LASTEXITCODE). Fix errors above before rendering."
        }
    }

    if ($SnapshotAt) {
        Write-Host "`n[2/4] Capturing verification snapshots at: $SnapshotAt ..." -ForegroundColor Yellow
        & npx --yes hyperframes@0.10.40 snapshot --at $SnapshotAt
        if ($LASTEXITCODE -ne 0) {
            throw "hyperframes snapshot failed (exit $LASTEXITCODE)."
        }
    }

    $CommonArgs = @(
        "--yes", "hyperframes@0.10.40", "render",
        "--workers", "1",
        "--low-memory-mode",
        "--fps", "24",
        "--quality", $Quality,
        "--protocol-timeout", "600000",
        "--no-wait"
    )
    if ($NoBrowserGpu) {
        $CommonArgs += "--no-browser-gpu"
    }
    if ([string]::IsNullOrWhiteSpace($FramesCacheDir)) {
        $FramesCacheDir = "off"
    }
    if ($FramesCacheDir) {
        $CommonArgs += @("--frames-cache-dir", $FramesCacheDir)
    }

    if (-not $SceneByScene) {
        Write-Host "`n[3/4] Rendering full composition sequentially..." -ForegroundColor Yellow
        $RenderArgs = $CommonArgs + @("-o", $FinalOutput)
        & npx @RenderArgs
        if ($LASTEXITCODE -ne 0) {
            throw "hyperframes render failed (exit $LASTEXITCODE)."
        }
    }
    else {
        Write-Host "`n[3/4] Rendering scenes separately (low-RAM mode)..." -ForegroundColor Yellow
        $ConcatList = Join-Path $StageDir "_concat_list.txt"
        $ConcatEntries = @()
        $SilentVideo = Join-Path $StageDir "_concat_video.mp4"

        foreach ($Scene in $Manifest.scenes) {
            $SceneId = $Scene.id
            $CompFile = $Scene.composition
            $SceneMp4 = Join-Path $StageDir "${SceneId}_${Resolution}.mp4"
            Write-Host "  -> Rendering $SceneId ($CompFile)..."
            $SceneArgs = $CommonArgs + @("-c", $CompFile, "-o", $SceneMp4)
            & npx @SceneArgs
            if ($LASTEXITCODE -ne 0) {
                throw "Scene render failed for $SceneId (exit $LASTEXITCODE)."
            }
            $SceneFilename = Split-Path $SceneMp4 -Leaf
            $ConcatEntries += "file '$SceneFilename'"
        }

        Set-Content -Path $ConcatList -Value $ConcatEntries -Encoding ASCII
        & ffmpeg -y -f concat -safe 0 -i $ConcatList -c copy $SilentVideo
        if ($LASTEXITCODE -ne 0) {
            throw "FFmpeg concat failed (exit $LASTEXITCODE)."
        }

        $MasterAudio = Join-Path $ResolvedProject "assets\audio\master_mix.mp3"
        if (Test-Path $MasterAudio) {
            & ffmpeg -y -i $SilentVideo -i $MasterAudio -c:v copy -c:a aac -b:a 192k -shortest $FinalOutput
            if ($LASTEXITCODE -ne 0) {
                throw "FFmpeg audio mux failed (exit $LASTEXITCODE)."
            }
        }
        else {
            Move-Item -Force $SilentVideo $FinalOutput
        }

        Remove-Item -ErrorAction SilentlyContinue $ConcatList, $SilentVideo
    }

    Write-Host "`n[4/4] Verifying final MP4 with ffprobe..." -ForegroundColor Yellow
    $ProbeJson = & ffprobe -v error -show_streams -show_format -of json $FinalOutput

    if ($LASTEXITCODE -ne 0) {
        throw "FFprobe verification failed."
    }

    $Probe = ($ProbeJson -join "`n") | ConvertFrom-Json
    $Video = @($Probe.streams | Where-Object {
        $_.codec_type -eq "video"
    })[0]

    if (-not $Video) {
        throw "Video stream missing."
    }

    if ($Video.codec_name -ne "h264") {
        throw "Unexpected video codec."
    }

    if ($Video.width -ne $Manifest.video.width -or
        $Video.height -ne $Manifest.video.height) {
        throw "Output dimensions do not match manifest."
    }

    if ($Video.r_frame_rate -ne "24/1") {
        throw "Unexpected output frame rate."
    }

    $ActualDuration = [double]::Parse(
        [string]$Probe.format.duration,
        [Globalization.CultureInfo]::InvariantCulture
    )

    if ([double]::IsNaN($ActualDuration) -or
        [double]::IsInfinity($ActualDuration) -or
        $ActualDuration -le 0 -or
        [Math]::Abs($ActualDuration - $ExpectedDuration) -gt 0.15) {
        throw "Output duration mismatch."
    }

    if ($RequiresAudio) {
        $Audio = @($Probe.streams | Where-Object {
            $_.codec_type -eq "audio"
        })[0]

        if (-not $Audio -or $Audio.codec_name -ne "aac") {
            throw "Required AAC audio stream missing."
        }
    }

    & ffmpeg -v error -xerror -i $FinalOutput -f null -

    if ($LASTEXITCODE -ne 0) {
        throw "Final MP4 decoding failed."
    }

    if ([IO.File]::Exists($PublishedOutput)) {
        [IO.File]::Replace($FinalOutput, $PublishedOutput, $null)
    }
    else {
        [IO.File]::Move($FinalOutput, $PublishedOutput)
    }

    Write-Host "Verified: $($Video.width)x$($Video.height), 24 FPS, H264, ${ActualDuration}s"
    Write-Host "Render complete: $PublishedOutput" -ForegroundColor Green
}
finally {
    Pop-Location

    if (Test-Path -LiteralPath $StageDir) {
        Remove-Item -LiteralPath $StageDir -Recurse -Force
    }
}
