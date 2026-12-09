# PowerShell script to retry audiobook generation until success
# This handles transient network failures by looping the command and relying on the script's resume capability.

$Command = 'python scripts/generate_audiobook.py --voice s6U9BTPmhNGeAfGdcn5K --model eleven_v3 --all --output text\lorelei\book\ep1.mp3 text\lorelei\book\ep1.md'

Write-Host "--------------------------------------------------------" -ForegroundColor Cyan
Write-Host "Starting Audiobook Generation Loop" -ForegroundColor Cyan
Write-Host "Target: text\lorelei\book\ep1.mp3" -ForegroundColor Cyan
Write-Host "--------------------------------------------------------" -ForegroundColor Cyan
Write-Host "The script will automatically resume if the connection is lost."
Write-Host "Press Ctrl+C to stop the loop manually.`n"

do {
    Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Running generation command..." -ForegroundColor Yellow
    
    # Run the command
    Invoke-Expression $Command
    $ExitCode = $LASTEXITCODE
    
    if ($ExitCode -ne 0) {
        Write-Host "`n[$(Get-Date -Format 'HH:mm:ss')] Command interrupted or failed (Exit Code: $ExitCode)." -ForegroundColor Red
        Write-Host "Waiting 30 seconds before retrying to let the network stabilize..." -ForegroundColor Gray
        Start-Sleep -Seconds 30
    }
} while ($ExitCode -ne 0)

Write-Host "`n--------------------------------------------------------" -ForegroundColor Green
Write-Host "SUCCESS: The audiobook has been generated!" -ForegroundColor Green
Write-Host "Temporary chunks have been cleaned up." -ForegroundColor Green
Write-Host "--------------------------------------------------------" -ForegroundColor Green
