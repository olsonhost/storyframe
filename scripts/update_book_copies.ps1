# scripts/update_book_copies.ps1
CD E:\Projects\Blackrush\storyframe

$LoreleiDir = "projects/lorelei"
$Directories = @(
    "manuscripts",
    "audio",
    "alignments",
    "bible",
    "assets",
    "images",
    "reviews",
    "output"
)

Write-Host "Ensuring project directories exist..." -ForegroundColor Cyan
foreach ($dir in $Directories) {
    $path = Join-Path $LoreleiDir $dir
    if (-not (Test-Path $path)) {
        New-Item -Path $path -ItemType Directory | Out-Null
        Write-Host "Created: $path"
    }
}

# Set 1: Manuscripts
# Source: E:\Projects\blackrush\atomicflix.com\text\lorelei\book
# Target: projects/lorelei/manuscripts
$Source1 = "E:\Projects\blackrush\atomicflix.com\text\lorelei\book"
$Target1 = Join-Path $LoreleiDir "manuscripts"
$Mapping1 = [ordered]@{
    "ep1.md" = "01-moving-day.md"
    "ep2.md" = "02-savant.md"
    "ep3.md" = "03-psyche.md"
    "ep4.md" = "04-womp-womp.md"
    "ep5.md" = "05-the-proxy.md"
    "ep6.md" = "06-showdown.md"
}

Write-Host "`nCopying Manuscripts (Set 1)..." -ForegroundColor Cyan
foreach ($srcFile in $Mapping1.Keys) {
    $srcPath = Join-Path $Source1 $srcFile
    $destPath = Join-Path $Target1 $Mapping1[$srcFile]
    
    if (Test-Path $srcPath) {
        Copy-Item -Path $srcPath -Destination $destPath -Force
        Write-Host "Copied: $srcFile -> $($Mapping1[$srcFile])"
    } else {
        Write-Warning "Source file not found: $srcPath"
    }
}

# Set 2: Audio
# Source: E:\Projects\blackrush\atomicflix.com\text\lorelei
# Target: projects/lorelei/audio
$Source2 = "E:\Projects\blackrush\atomicflix.com\text\lorelei"
$Target2 = Join-Path $LoreleiDir "audio"
$Mapping2 = [ordered]@{
    "ep1.mp3" = "01-moving-day.mp3"
    "ep2.mp3" = "02-savant.mp3"
    "ep3.mp3" = "03-psyche.mp3"
    "ep4.mp3" = "04-womp-womp.mp3"
    "ep5.mp3" = "05-the-proxy.mp3"
    "ep6.mp3" = "06-showdown.mp3"
}

Write-Host "`nCopying Audio (Set 2)..." -ForegroundColor Cyan
foreach ($srcFile in $Mapping2.Keys) {
    $srcPath = Join-Path $Source2 $srcFile
    
    # Fallback to 'book' subdirectory if not found in root, as observed in environment
    if (-not (Test-Path $srcPath)) {
        $fallbackPath = Join-Path $Source2 "book"
        $srcPath = Join-Path $fallbackPath $srcFile
    }

    $destPath = Join-Path $Target2 $Mapping2[$srcFile]
    
    if (Test-Path $srcPath) {
        Copy-Item -Path $srcPath -Destination $destPath -Force
        Write-Host "Copied: $srcFile -> $($Mapping2[$srcFile])"
    } else {
        Write-Warning "Source file not found: $srcPath"
    }
}

# Ensure or create project.yaml
Write-Host "`nCreating project.yaml..." -ForegroundColor Cyan
$YamlContent = @"
manifest_version: 1

project:
  slug: lorelei
  name: Lorelei
  language: en
  description: Illustrated audiobook production

books:
  - sequence: 1
    slug: moving-day
    title: Moving Day
    manuscript: manuscripts/01-moving-day.md
    audio: audio/01-moving-day.mp3

  - sequence: 2
    slug: savant
    title: Savant
    manuscript: manuscripts/02-savant.md
    audio: audio/02-savant.mp3

  - sequence: 3
    slug: psyche
    title: Psyche
    manuscript: manuscripts/03-psyche.md
    audio: audio/03-psyche.mp3

  - sequence: 4
    slug: womp-womp
    title: Womp Womp
    manuscript: manuscripts/04-womp-womp.md
    audio: audio/04-womp-womp.mp3

  - sequence: 5
    slug: the-proxy
    title: The Proxy
    manuscript: manuscripts/05-the-proxy.md
    audio: audio/05-the-proxy.mp3

  - sequence: 6
    slug: showdown
    title: Showdown
    manuscript: manuscripts/06-showdown.md
    audio: audio/06-showdown.mp3
"@

$YamlPath = Join-Path $LoreleiDir "project.yaml"
Set-Content -Path $YamlPath -Value $YamlContent -Encoding utf8
Write-Host "Created: $YamlPath"

#$env:PYTHONPATH = "src"
#
#python -m storyframe import lorelei --verify
#
#if ($LASTEXITCODE -ne 0) {
#    Write-Warning "StoryFrame source files require review."
#}