#requires -Version 7.0
# Rebuild the browser edition from the canonical Markdown. No network required.
$ErrorActionPreference = 'Stop'
$bcSource = Join-Path $PSScriptRoot 'Блэк-Крик_сценарий.md'
$bcTemplate = Join-Path $PSScriptRoot 'assets/reader-template.html'
$bcPlayerTemplate = Join-Path $PSScriptRoot 'assets/player-template.html'
$bcReader = Join-Path $PSScriptRoot 'Блэк-Крик_сценарий.html'
$bcPlayer = Join-Path $PSScriptRoot 'Блэк-Крик_экран.html'
$bcHeroesSource = Join-Path $PSScriptRoot 'Блэк-Крик_герои.md'
$bcHeroesPage = Join-Path $PSScriptRoot 'Блэк-Крик_герои.html'
$bcHeroesTemplate = Join-Path $PSScriptRoot 'assets/heroes-template.html'
$bcCanonicalText = Get-Content -LiteralPath $bcSource -Raw -Encoding utf8
$bcHeroSections = [regex]::Matches($bcCanonicalText, '(?s)<!-- HEROES_START -->\s*(.*?)\s*<!-- HEROES_END -->')
if ($bcHeroSections.Count -ne 1) { throw 'Expected exactly one player-safe hero section in the scenario' }
$bcHeroText = "<a id=`"player-characters`"></a>`n`n# Блэк-Крик — герои игроков`n`n" + $bcHeroSections[0].Groups[1].Value + "`n"
$bcHeroBody = (ConvertFrom-Markdown -InputObject $bcHeroText).Html
$bcHeroBody = [regex]::Replace($bcHeroBody, '<p><a id="(pc-[a-z]+)"></a></p>', '<p class="sheet-start"><a id="$1"></a></p>')
$bcHeroMarkup = Get-Content -LiteralPath $bcHeroesTemplate -Raw -Encoding utf8
if (-not $bcHeroMarkup.Contains('@@CONTENT@@')) { throw 'Hero template has no content marker' }
$bcHeroMarkup = $bcHeroMarkup.Replace('@@CONTENT@@', $bcHeroBody)
$bcHeroIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
foreach ($bcMatch in [regex]::Matches($bcHeroMarkup, '<[^>]+\bid="([^"]+)"')) {
    if (-not $bcHeroIds.Add($bcMatch.Groups[1].Value)) { throw "Duplicate hero anchor: $($bcMatch.Groups[1].Value)" }
}
foreach ($bcMatch in [regex]::Matches($bcHeroMarkup, 'href="#([^"]+)"')) {
    if (-not $bcHeroIds.Contains($bcMatch.Groups[1].Value)) { throw "Broken hero link: $($bcMatch.Groups[1].Value)" }
}
$bcPhotoManifest = Join-Path $PSScriptRoot 'assets/photos/manifest.json'
$bcPhotos = @(Get-Content -LiteralPath $bcPhotoManifest -Raw -Encoding utf8 | ConvertFrom-Json)
$bcPhotoPaths = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
foreach ($bcPhoto in $bcPhotos) {
    if ($bcPhoto.file -notmatch '^assets/photos/[a-z0-9-]+\.jpe?g$' -or -not $bcPhotoPaths.Add($bcPhoto.file)) { throw "Invalid or duplicate photo path: $($bcPhoto.file)" }
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $bcPhoto.file) -PathType Leaf)) { throw "Missing photo: $($bcPhoto.file)" }
    foreach ($bcField in @('title', 'author', 'license', 'changes')) {
        if (-not $bcPhoto.$bcField) { throw "Missing photo credit field: $bcField" }
    }
    foreach ($bcField in @('source', 'authorUrl', 'licenseUrl')) {
        if ($bcPhoto.$bcField -notmatch '^https://') { throw "Invalid photo credit URL: $bcField" }
    }
}
$bcBody = (ConvertFrom-Markdown -Path $bcSource).Html
$bcBody = [regex]::Replace($bcBody, '<blockquote>(\r?\n)<p><strong>ПРОВЕРКА', '<blockquote class="check-block" aria-label="Игровая проверка">$1<p><strong>ПРОВЕРКА')
$bcMarkup = Get-Content -LiteralPath $bcTemplate -Raw -Encoding utf8
if (-not $bcMarkup.Contains('@@CONTENT@@')) { throw 'Reader template has no content marker' }
$bcMarkup = $bcMarkup.Replace('@@CONTENT@@', $bcBody)
$bcIds = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
foreach ($bcMatch in [regex]::Matches($bcMarkup, '<[^>]+\bid="([^"]+)"')) {
    $bcId = $bcMatch.Groups[1].Value
    if (-not $bcIds.Add($bcId)) { throw "Duplicate HTML anchor: $bcId" }
}
$bcInternalLinks = 0
foreach ($bcMatch in [regex]::Matches($bcMarkup, 'href="([^"]+)"')) {
    $bcLink = [System.Uri]::UnescapeDataString($bcMatch.Groups[1].Value)
    if ($bcLink.StartsWith('#')) {
        $bcInternalLinks++
        if (-not $bcIds.Contains($bcLink.Substring(1))) { throw "Broken internal link: $bcLink" }
    } elseif ($bcLink -notmatch '^[a-zA-Z][a-zA-Z0-9+.-]*:') {
        $bcTarget = ($bcLink -split '[?#]', 2)[0]
        $bcGenerated = $bcTarget -in @('Блэк-Крик_сценарий.html', 'Блэк-Крик_экран.html', 'Блэк-Крик_герои.html', 'Блэк-Крик_герои.md')
        if ($bcTarget -and -not $bcGenerated -and -not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $bcTarget))) {
            throw "Missing linked file: $bcTarget"
        }
    }
}
$bcImageCount = 0
foreach ($bcMatch in [regex]::Matches($bcMarkup, '<img[^>]+src="([^"]+)"')) {
    $bcImageSource = [System.Uri]::UnescapeDataString($bcMatch.Groups[1].Value)
    if ($bcImageSource.StartsWith('assets/photos/') -and -not $bcPhotoPaths.Contains($bcImageSource)) { throw "Photo has no credits: $bcImageSource" }
    $bcImagePath = Join-Path $PSScriptRoot $bcImageSource
    if (-not (Test-Path -LiteralPath $bcImagePath -PathType Leaf)) { throw "Missing image: $bcImagePath" }
    $bcImageCount++
}
[System.IO.File]::WriteAllText($bcReader, $bcMarkup, [System.Text.UTF8Encoding]::new($false))
$bcPlayerMarkup = Get-Content -LiteralPath $bcPlayerTemplate -Raw -Encoding utf8
if (-not $bcPlayerMarkup.Contains('@@PHOTO_CREDITS@@')) { throw 'Player template has no photo credit marker' }
$bcPhotoJson = ConvertTo-Json -InputObject $bcPhotos -Depth 6 -Compress
$bcPhotoJson = $bcPhotoJson.Replace('<', '\u003c').Replace('>', '\u003e').Replace('&', '\u0026')
$bcPlayerMarkup = $bcPlayerMarkup.Replace('@@PHOTO_CREDITS@@', $bcPhotoJson)
[System.IO.File]::WriteAllText($bcPlayer, $bcPlayerMarkup, [System.Text.UTF8Encoding]::new($false))
[System.IO.File]::WriteAllText($bcHeroesSource, $bcHeroText, [System.Text.UTF8Encoding]::new($false))
[System.IO.File]::WriteAllText($bcHeroesPage, $bcHeroMarkup, [System.Text.UTF8Encoding]::new($false))
Write-Output 'Built reader and player image screen from the current Markdown.'
Write-Output 'Built spoiler-free hero handouts from the marked canonical section.'
Write-Output "Validated $($bcIds.Count) HTML anchors, $bcInternalLinks internal links and $bcImageCount images."
$bcCheckCount = [regex]::Matches($bcBody, 'class="check-block"').Count
Write-Output "Formatted check blocks: $bcCheckCount."
