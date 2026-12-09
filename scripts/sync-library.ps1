<#
.SYNOPSIS
    Downloads the current feed.json from the primary database source.

.DESCRIPTION
    This script downloads the latest library content from the AtomicFlix API 
    and replaces the local data/feed.json file. It then triggers the Roku 
    feed generation script. It creates a backup of the existing file before replacement.

.PARAMETER Url
    The URL to download the library from. Defaults to https://atomicflix.com/api/v1/library

.PARAMETER OutputFile
    The destination file path. Defaults to data/feed.json

.PARAMETER NoBackup
    If specified, the script will not create a backup of the existing file.

.EXAMPLE
    .\scripts\sync-library.ps1
    Syncs from the default URL to data/feed.json with a backup.

.EXAMPLE
    .\scripts\sync-library.ps1 -OutputFile data/library-test.json
    Downloads to a test file instead of replacing the main feed.
#>

param(
    [string]$Url = "https://atomicflix.com/api/v1/library",
    [string]$OutputFile = "data/feed.json",
    [switch]$NoBackup
)

$ErrorActionPreference = "Stop"

# Resolve paths
$rootPath = Get-Location
$targetPath = [System.IO.Path]::GetFullPath((Join-Path $rootPath $OutputFile))
$backupPath = "$targetPath.bak"

Write-Host "--- AtomicFlix Library Sync ---" -ForegroundColor Cyan
Write-Host "Source: $Url"
Write-Host "Target: $targetPath"

# 1. Create a temporary file for the download
# Using [System.IO.Path]::GetTempFileName() might fail if not enough permissions or too many temp files
# but usually it's fine in this environment.
$tempFile = [System.IO.Path]::GetTempFileName()

try {
    Write-Host "Downloading latest library data..." -NoNewline
    # Use -UseBasicParsing to avoid IE dependency if needed, but modern PS is fine.
    # Added a User-Agent just in case of server-side filtering
    Invoke-WebRequest -Uri $Url -OutFile $tempFile -UserAgent "AtomicFlixSyncScript/1.0" -UseBasicParsing
    Write-Host " Done." -ForegroundColor Green

    # 2. Validate that it's valid JSON
    Write-Host "Validating JSON content..." -NoNewline
    $rawContent = Get-Content $tempFile -Raw
    if ([string]::IsNullOrWhiteSpace($rawContent)) {
        throw "Downloaded content is empty."
    }
    
    # Try to parse it to ensure it's valid
    $null = $rawContent | ConvertFrom-Json
    Write-Host " Valid." -ForegroundColor Green

    # 3. Create backup if requested and file exists
    if (Test-Path $targetPath) {
        if (-not $NoBackup) {
            Write-Host "Creating backup at $backupPath..." -NoNewline
            Copy-Item $targetPath $backupPath -Force
            Write-Host " Done." -ForegroundColor Green
        }
    } else {
        # Ensure target directory exists
        $targetDir = Split-Path $targetPath
        if (-not (Test-Path $targetDir)) {
            Write-Host "Creating directory $targetDir..."
            New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
        }
    }

    # 4. Move temporary file to target
    Write-Host "Updating $OutputFile..." -NoNewline
    if (Test-Path $targetPath) {
        Remove-Item $targetPath -Force
    }
    Move-Item $tempFile $targetPath -Force
    Write-Host " Success!" -ForegroundColor Green
    
    # 5. Generate Roku Feeds
    Write-Host "Generating Roku feeds (App + Search)..." -NoNewline
    python scripts/generate_roku_feed.py $targetPath "data/roku_feed.json" "data/search_feed.json"
    Write-Host " Done." -ForegroundColor Green

    # 6. Generate Sitemap
    Write-Host "Generating sitemap.xml..." -NoNewline
    $library = $rawContent | ConvertFrom-Json
    $baseUrl = "https://atomicflix.com"
    $sitemapContent = @"
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>$baseUrl/index.php</loc>
        <changefreq>daily</changefreq>
        <priority>1.0</priority>
    </url>
    <url>
        <loc>$baseUrl/new-content.php</loc>
        <changefreq>daily</changefreq>
        <priority>0.9</priority>
    </url>
    <url>
        <loc>$baseUrl/creators.php</loc>
        <changefreq>weekly</changefreq>
        <priority>0.8</priority>
    </url>
"@
    
    # Add Series
    if ($library.series) {
        foreach ($series in $library.series) {
            $sitemapContent += @"

    <url>
        <loc>$baseUrl/series.php?id=$($series.id)</loc>
        <changefreq>weekly</changefreq>
        <priority>0.8</priority>
    </url>
"@
            # Add Chapters
            if ($series.chapters) {
                foreach ($chapter in $series.chapters) {
                     $sitemapContent += @"

    <url>
        <loc>$baseUrl/series.php?id=$($series.id)&amp;chapter=$($chapter.number)</loc>
        <changefreq>monthly</changefreq>
        <priority>0.6</priority>
    </url>
"@
                }
            }
        }
    }
    
    # Add Blitz
    if ($library.blitz) {
        foreach ($blitz in $library.blitz) {
            $sitemapContent += @"

    <url>
        <loc>$baseUrl/watch.php?blitz=$($blitz.id)</loc>
        <changefreq>monthly</changefreq>
        <priority>0.7</priority>
    </url>
"@
        }
    }
    
    $sitemapContent += "`n</urlset>"
    $sitemapContent | Out-File -FilePath "sitemap.xml" -Encoding utf8
    Write-Host " Done." -ForegroundColor Green

    Write-Host "`nLibrary sync complete." -ForegroundColor Cyan
    Write-Host "`nREMINDER: Be sure to publish the updated sitemap.xml to the web server!" -ForegroundColor Yellow

} catch {
    Write-Host "`nError: $($_.Exception.Message)" -ForegroundColor Red
    if (Test-Path $tempFile) {
        Remove-Item $tempFile -Force
    }
    exit 1
}
