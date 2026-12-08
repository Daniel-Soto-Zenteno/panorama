param([switch]$ConEjemplos, [switch]$Demo, [switch]$EnRed, [int]$Puerto = 8011)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
# -Demo usa una base aparte, creada desde cero en cada arranque: los ensayos no tocan design.sqlite3.
$baseAnterior = $env:PANORAMA_SQLITE
$hostsAnterior = $env:PANORAMA_HOSTS
$env:PANORAMA_SQLITE = if ($Demo) { 'demo.sqlite3' } else { 'design.sqlite3' }
$env:PANORAMA_HOSTS = ''
$escucha = '127.0.0.1'
try {
    # -EnRed abre el servidor a la red local (wifi o zona wifi) para verlo desde celulares.
    # Las IP se detectan en cada arranque y solo valen mientras corre este script.
    if ($EnRed) {
        $redes = @(Get-NetIPAddress -AddressFamily IPv4 -AddressState Preferred -ErrorAction SilentlyContinue |
            Where-Object {
                $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and
                $_.InterfaceAlias -notmatch 'vEthernet|Loopback|Bluetooth|VirtualBox|VMware'
            })
        if ($redes.Count -eq 0) {
            throw 'No se encontró una red. Conecta el computador al wifi o a la zona wifi (o activa la zona con cobertura inalámbrica de Windows) y vuelve a ejecutar el script.'
        }
        $env:PANORAMA_HOSTS = ($redes | ForEach-Object { $_.IPAddress }) -join ','
        $escucha = '0.0.0.0'
        $aliasRedes = $redes | ForEach-Object { $_.InterfaceAlias }
        $publicas = @(Get-NetConnectionProfile -ErrorAction SilentlyContinue |
            Where-Object { $_.NetworkCategory -eq 'Public' -and $aliasRedes -contains $_.InterfaceAlias })
    }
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
    if ($EnRed) {
        Write-Host 'Desde un celular conectado a la misma red, abre:'
        foreach ($red in $redes) { Write-Host "  http://$($red.IPAddress):$Puerto   ($($red.InterfaceAlias))" }
        Write-Host 'Si Windows pregunta por el firewall, permite el acceso en redes privadas.'
        Write-Host '«Cerca de mí» no funciona desde el celular: el navegador exige https para la ubicación.'
        Write-Host 'Usa -EnRed solo en redes de confianza: cualquiera en la red puede abrir la página.'
        foreach ($red in $publicas) {
            Write-Warning "La red '$($red.Name)' está marcada como Pública y el firewall puede bloquear a los celulares. Cámbiala a Privada en Configuración > Red e Internet."
        }
    }
    if ($Demo) {
        Write-Host 'Modo demostración: base demo.sqlite3, recreada en cada arranque. Ctrl+C detiene el servidor.'
    } else {
        Write-Host 'Ctrl+C detiene el servidor. No se crean cuentas por defecto.'
    }
    & $pythonPanorama backend/manage.py runserver "$($escucha):$Puerto" --settings=config.settings_local --noreload
} finally {
    $env:PANORAMA_SQLITE = $baseAnterior
    $env:PANORAMA_HOSTS = $hostsAnterior
}
