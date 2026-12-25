# Converts a Word file to PDF with the installed Microsoft Word, to look at the result or deliver a PDF.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File render.ps1 <file.docx> <out.pdf> [-UpdateFields]
# -UpdateFields also refreshes the table of contents and saves the result into the .docx.
param(
  [Parameter(Mandatory)][string]$File,
  [Parameter(Mandatory)][string]$Pdf,
  [switch]$UpdateFields
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $File).ProviderPath
$target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Pdf)
New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
$word = $null; $doc = $null
try {
  $word = New-Object -ComObject Word.Application
  $word.Visible = $false
  $word.DisplayAlerts = 0
  $word.AutomationSecurity = 3   # never run macros from the document
  $doc = $word.Documents.Open($source, $false, (-not $UpdateFields), $false)
  if ($UpdateFields) {
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    [void]$doc.Fields.Update()
    $doc.Save()
  }
  $doc.ExportAsFixedFormat($target, 17)
  Write-Output "Rendered $target ($($doc.ComputeStatistics(2)) pages)"
} catch {
  Write-Output "Error: $($_.Exception.Message)"
  exit 1
} finally {
  if ($doc) { $doc.Close(0) }
  if ($word) { $word.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
  # Release the remaining references, or Word can stay open in the background.
  $toc = $doc = $word = $null
  [GC]::Collect(); [GC]::WaitForPendingFinalizers()
}
