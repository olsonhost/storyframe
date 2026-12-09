param (
    [string]$SeriesId = "ogts",
    [string]$YoutubeId = "hBDZG_giicw",
    [string]$WorkDir = "work/temp"
)

$UploadedDir = "work/$SeriesId"

# Ensure work directory exists
if (-not (Test-Path $WorkDir)) {
    New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null
}

# Download the YouTube video
Write-Host "Downloading YouTube video $YoutubeId for series $SeriesId..."
yt-dlp --cookies-from-browser firefox --js-runtimes node --remote-components ejs:github -f 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best' --merge-output-format mp4 "https://www.youtube.com/watch?v=$YoutubeId" -P "$WorkDir"

# Execute the generic import script
Write-Host "Importing podcast..."
python scripts/import_podcasts.py --work-dir "$WorkDir" --series-id "$SeriesId" --uploaded-dir "$UploadedDir" --env dev


