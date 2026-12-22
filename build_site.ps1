#requires -Version 7.0
# Build only the public static site; repository context and tools stay outside dist.
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'build_reader.ps1')
$bcSite = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'dist'))
$bcExpected = [IO.Path]::Combine([IO.Path]::GetFullPath($PSScriptRoot), 'dist')
if ($bcSite -ne $bcExpected) { throw 'Site output must be the project dist directory' }
if (Test-Path -LiteralPath $bcSite) {
    if ((Get-Item -LiteralPath $bcSite).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Site output must not be a symlink or junction' }
    Remove-Item -LiteralPath $bcSite -Recurse -Force
}
New-Item -ItemType Directory -Path $bcSite | Out-Null
$bcPublicFiles = @(
    'index.html',
    'Блэк-Крик_сценарий.html', 'Блэк-Крик_сценарий.md',
    'Блэк-Крик_экран.html', 'Блэк-Крик_герои.html', 'Блэк-Крик_герои.md',
    'ФОТО_ИСТОЧНИКИ.md', 'ИЛЛЮСТРАЦИИ_ПРОМПТЫ.md',
    'ИСТОРИЯ_ИЗМЕНЕНИЙ.md', 'Блэк-Крик_тестовые_прогоны.md'
)
foreach ($bcFile in $bcPublicFiles) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $bcFile) -Destination $bcSite
}
foreach ($bcDirectory in @('assets/illustrations', 'assets/photos', 'assets/maps', 'archive')) {
    $bcDestination = Join-Path $bcSite $bcDirectory
    New-Item -ItemType Directory -Path $bcDestination -Force | Out-Null
    Copy-Item -Path (Join-Path $PSScriptRoot "$bcDirectory/*") -Destination $bcDestination -Recurse
}
[IO.File]::WriteAllText((Join-Path $bcSite '.nojekyll'), '')
$bcTotal = Get-ChildItem -LiteralPath $bcSite -File -Recurse | Measure-Object Length -Sum
Write-Output "Static site: $($bcTotal.Count) files, $([math]::Round($bcTotal.Sum / 1MB, 1)) MiB in dist."
