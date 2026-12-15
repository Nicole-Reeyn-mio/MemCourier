[CmdletBinding()]
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path

function Invoke-BuildPython {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python build step failed ($LASTEXITCODE)" }
}

Push-Location -LiteralPath $root
try {
    $version = Invoke-BuildPython -c "import sys, platform, tomllib; assert sys.platform=='win32' and platform.machine()=='AMD64' and sys.maxsize>2**32; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])"
    $work = Join-Path $root 'build\win64'
    $dist = Join-Path $root 'dist'
    foreach ($dir in @((Join-Path $root 'build'), $work, $dist)) {
        if (Test-Path -LiteralPath $dir) {
            $item = Get-Item -Force -LiteralPath $dir
            if (!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Unexpected build directory: $dir"
            }
        }
    }
    if (Test-Path -LiteralPath $work) {
        if ((Resolve-Path -LiteralPath $work).Path -ne (Join-Path $root 'build\win64')) { throw 'Unsafe build path' }
        Remove-Item -LiteralPath $work -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $work, $dist | Out-Null
    Invoke-BuildPython scripts/make_icon.py
    $options = @(
        '--clean', '--noconfirm', '--onedir', '--windowed', '--noupx',
        '--name', 'MemCourier',  '--paths', "$root/src", '--icon', "$root/scripts/MemCourier.ico",
        '--specpath', $work, '--workpath', "$work\temp", '--distpath', "$work\out",
        '--add-data', "$root\src\memcourier\pet\assets:memcourier/pet/assets",
        '--add-data', "$root\src\memcourier\templates:memcourier/templates",
        '--hidden-import', 'PySide6.QtMultimedia', '--hidden-import', 'PySide6.QtTest'
    )
    foreach ($module in @('QtWebEngineCore','QtWebEngineWidgets','QtWebEngineQuick',
        'QtQml','QtQuick','QtQuickWidgets','QtPdf','QtPdfWidgets','QtCharts','QtDesigner',
        'QtDataVisualization','Qt3DCore','QtBluetooth','QtSql','QtSpatialAudio','QtGraphs')) {
        $options += @('--exclude-module', "PySide6.$module")
    }
    # A venv based on Conda may not expose the parent interpreter's Library/bin.
    $base = Invoke-BuildPython -c "import sys; print(sys.base_prefix)"
    if (Test-Path -LiteralPath "$base\conda-meta") {
        foreach ($dll in @('libbz2.dll','libmpdec-4.dll','libssl-3-x64.dll','ffi.dll')) {
            $file = Join-Path $base "Library\bin\$dll"
            if (Test-Path -LiteralPath $file) { $options += @('--add-binary', ($file + ':.')) }
        }
    }
    Invoke-BuildPython -m PyInstaller @options scripts/win_entry.py
    $app = "$work\out\MemCourier"
    $qt = "$app\_internal\PySide6"
    # WAV effects use Windows audio. Drop FFmpeg only if the native backend is bundled.
    if (Test-Path -LiteralPath "$qt\plugins\multimedia\windowsmediaplugin.dll") {
        Get-ChildItem -LiteralPath $qt -Recurse -File |
            Where-Object { $_.Name -match '^(ffmpegmediaplugin|(?:avcodec|avformat|avutil|swresample|swscale|avfilter|avdevice)-\d+)\.dll$' } |
            Remove-Item -Force
    }
    # The companion paints QWidget pixmaps and has no OpenGL surface.
    if (Test-Path -LiteralPath "$qt\opengl32sw.dll") { Remove-Item -LiteralPath "$qt\opengl32sw.dll" }
    Copy-Item -LiteralPath 'LICENSE','THIRD_PARTY_LICENSES.md','scripts\QUICKSTART.txt' -Destination $app
    $zip = Join-Path $dist "MemCourier-v$version-win64.zip"
    $pending = "$work\package.zip"
    Invoke-BuildPython scripts/package_win.py $app $pending
    Invoke-BuildPython scripts/verify_zip.py $pending
    Move-Item -LiteralPath $pending -Destination $zip -Force
    Get-FileHash -Algorithm SHA256 -LiteralPath $zip
}
finally { Pop-Location }
