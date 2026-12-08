param([switch]$ConEjemplos, [switch]$Demo, [int]$Puerto = 8011)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
# -Demo usa una base aparte, creada desde cero en cada arranque: los ensayos no tocan design.sqlite3.
$baseAnterior = $env:PANORAMA_SQLITE
$env:PANORAMA_SQLITE = if ($Demo) { 'demo.sqlite3' } else { 'design.sqlite3' }
try {
    $pythonPanorama = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $pythonPanorama)) {
        py -3 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno. Instala Python 3.12 o superior.' }
    }
    # Django 6.1 exige Python 3.12 o superior.
    & $pythonPanorama -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'
    if ($LASTEXITCODE -ne 0) {
        $version = & $pythonPanorama --version
        throw "El entorno .venv usa $version y Panorama necesita Python 3.12 o superior. Instala una versión compatible, borra la carpeta .venv y vuelve a ejecutar este script."
    }
    & $pythonPanorama -m pip install -r requirements-local.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
    if ($Demo) {
        $baseDemo = Join-Path $PSScriptRoot 'backend/demo.sqlite3'
        if (Test-Path -LiteralPath $baseDemo) { Remove-Item -LiteralPath $baseDemo }
    }
    & $pythonPanorama backend/manage.py migrate --settings=config.settings_local --noinput
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la base local.' }
    if ($Demo) {
        & $pythonPanorama backend/manage.py preparar_demo --settings=config.settings_local
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la demostración.' }
    } elseif ($ConEjemplos) {
        & $pythonPanorama backend/manage.py seed_design --settings=config.settings_local
        if ($LASTEXITCODE -ne 0) { throw 'No se pudieron cargar los ejemplos.' }
    }
    Write-Host "Panorama: http://127.0.0.1:$Puerto"
    if ($Demo) {
        Write-Host 'Modo demostración: base demo.sqlite3, recreada en cada arranque. Ctrl+C detiene el servidor.'
    } else {
        Write-Host 'Ctrl+C detiene el servidor. No se crean cuentas por defecto.'
    }
    & $pythonPanorama backend/manage.py runserver "127.0.0.1:$Puerto" --settings=config.settings_local --noreload
} finally {
    $env:PANORAMA_SQLITE = $baseAnterior
}
