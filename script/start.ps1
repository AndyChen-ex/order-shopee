# Windows launcher for the Shopee order report.

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $projectRoot

Add-Type -AssemblyName System.Windows.Forms

function Select-ExcelFile {
    param([Parameter(Mandatory = $true)][string]$Title)

    $dialog = New-Object System.Windows.Forms.OpenFileDialog
    $dialog.Title = $Title
    $dialog.InitialDirectory = $projectRoot
    $dialog.Filter = 'Excel files (*.xlsx;*.xls)|*.xlsx;*.xls|All files (*.*)|*.*'
    $dialog.Multiselect = $false

    if ($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
        throw 'File selection was cancelled.'
    }

    return $dialog.FileName
}

function Find-Python {
    $candidates = @(
        (Join-Path $projectRoot '.venv\Scripts\python.exe'),
        (Join-Path $projectRoot 'venv\Scripts\python.exe')
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }

    $command = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $command) {
        return $command.Source
    }

    throw 'Python was not found. Install Python or create a .venv or venv folder in this project.'
}

try {
    $orderFile = Select-ExcelFile -Title 'Select the order Excel file (Order.all...)'
    $balanceFile = Select-ExcelFile -Title 'Select the balance transaction Excel file'
    $python = Find-Python

    & $python (Join-Path $projectRoot '__main__.py') $orderFile $balanceFile
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}
catch {
    Write-Host "`nStartup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    Write-Host "`nPress any key to close..."
    [void][Console]::ReadKey($true)
}
