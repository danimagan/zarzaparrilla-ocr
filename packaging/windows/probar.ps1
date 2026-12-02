# Prueba el instalador y la versión portable de Windows como lo haría una persona, pero sin ventanas.
# La usa GitHub Actions (compilar.yml) en Windows Server 2022 y 2025, y se puede lanzar en el PC:
#
#     pwsh packaging/windows/probar.ps1 -Dist dist -Python .venv\Scripts\python.exe
#
# 1. Instala en silencio y comprueba el programa, el menú Inicio, «Aplicaciones instaladas» y «Abrir con».
# 2. Autoprueba del programa instalado.
# 3. «Abrir con» con dos archivos a la vez: queda una sola app abierta, que lee los dos.
# 4. Instalar encima con la app abierta: la cierra y la sustituye. Una versión más antigua no se instala.
# 5. Desinstala con la app abierta y comprueba que no queda nada, salvo los resultados.
# 6. Versión portable: autoprueba, y no escribe en el registro.
#
# Los resultados de «Abrir con» van a una carpeta temporal (ZZ_DOCUMENTS_DIR), no a Documentos.
param(
    [string]$Dist = 'dist',
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
$Nombre = 'Zarzaparrilla OCR'
$Exe = "$Nombre.exe"
$ProgId = 'ZarzaparrillaOCR.Documento'
$ClaveDesinstalar = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{F20D9916-34D4-484C-9093-929C73587719}_is1'
$Dir = Join-Path $env:LOCALAPPDATA "Programs\$Nombre"
$Datos = Join-Path $env:LOCALAPPDATA $Nombre
$Menu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\$Nombre.lnk"
$Tmp = Join-Path ([IO.Path]::GetTempPath()) ("zz-probar-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Force $Tmp | Out-Null
$env:ZZ_DOCUMENTS_DIR = Join-Path $Tmp 'Documentos'
$Resultados = Join-Path $env:ZZ_DOCUMENTS_DIR $Nombre

$Instalador = (Get-Item (Join-Path $Dist 'ZarzaparrillaOCR-*-windows-instalador.exe')).FullName
$Portable = (Get-Item (Join-Path $Dist 'ZarzaparrillaOCR-*-windows-portable.zip')).FullName
$Version = [regex]::Match((Split-Path $Instalador -Leaf), '\d+\.\d+\.\d+').Value

function Fallo($texto) { throw "FALLO: $texto" }
function Paso($texto) { "`n=== $texto" }
function Esperar($condicion, $segundos, $texto) {
    $fin = (Get-Date).AddSeconds($segundos)
    while (-not (& $condicion)) {
        if ((Get-Date) -gt $fin) { Fallo $texto }
        Start-Sleep -Milliseconds 300
    }
}
function Abiertas($ruta) {
    @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $ruta })
}
function Autoprueba($ruta, $nombre) {
    $informe = Join-Path $Tmp "$nombre.txt"
    $p = Start-Process $ruta -ArgumentList '--autoprueba', "`"$informe`"" -Wait -PassThru
    Get-Content $informe -Encoding utf8
    if ($p.ExitCode -ne 0) { Fallo "autoprueba ($nombre): código $($p.ExitCode)" }
}
function Instalar {
    $p = Start-Process $Instalador -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
    return $p.ExitCode
}
function Abrir {  # como desde el menú Inicio, pero sin navegador
    Start-Process (Join-Path $Dir $Exe) -ArgumentList '--no-browser' | Out-Null
    Esperar { Test-Path (Join-Path $Datos '.zz-instancia.json') } 30 'la app instalada no arranca'
}

if ((Test-Path $ClaveDesinstalar) -or (Test-Path $Dir)) { Fallo "ya hay un $Nombre instalado: desinstálalo antes de la prueba" }

Paso "Instalar $Version en silencio"
$codigo = Instalar
if ($codigo -ne 0) { Fallo "el instalador ha terminado con el código $codigo" }
if (-not (Test-Path (Join-Path $Dir $Exe))) { Fallo "no está el programa en $Dir" }
foreach ($f in 'LICENSE.txt', 'AVISOS_TERCEROS.txt', 'LEEME.txt', '_internal\tesseract\tesseract.exe') {
    if (-not (Test-Path (Join-Path $Dir $f))) { Fallo "falta $f" }
}
if (-not (Test-Path $Menu)) { Fallo 'no está en el menú Inicio' }
$instalada = (Get-ItemProperty $ClaveDesinstalar).DisplayVersion
if ($instalada -ne $Version) { Fallo "«Aplicaciones instaladas» muestra la versión $instalada" }
$orden = (Get-ItemProperty "HKCU:\Software\Classes\$ProgId\shell\open\command").'(default)'
if ($orden -ne "`"$Dir\$Exe`" `"%1`"") { Fallo "orden de «Abrir con» inesperada: $orden" }
foreach ($ext in '.pdf', '.png', '.jpg', '.tiff') {
    $valores = Get-ItemProperty "HKCU:\Software\Classes\$ext\OpenWithProgids" -ErrorAction SilentlyContinue
    if (-not $valores -or -not ($valores.PSObject.Properties.Name -contains $ProgId)) { Fallo "no sale en «Abrir con» de los $ext" }
}
'Instalación correcta: programa, menú Inicio, «Aplicaciones instaladas» y «Abrir con»'

Paso 'Autoprueba del programa instalado'
Autoprueba (Join-Path $Dir $Exe) 'instalada'

Paso '«Abrir con» con dos archivos a la vez'
$muestras = Join-Path $Tmp 'muestras'
New-Item -ItemType Directory -Force $muestras | Out-Null
& $Python -c @'
import sys
from pathlib import Path
import pymupdf
d = Path(sys.argv[1])
def pagina(doc, titulo):
    p = doc.new_page(width=595, height=320)
    p.insert_text((50, 70), titulo, fontsize=24, fontname="hebo")
    p.insert_textbox(pymupdf.Rect(50, 100, 545, 300), "En un lugar de la Mancha, de cuyo nombre no quiero acordarme.", fontsize=18, fontname="helv")
    return p
with pymupdf.open() as doc:
    pagina(doc, "Receta").get_pixmap(dpi=200).save(str(d / "Receta de la abuela.png"))
with pymupdf.open() as doc:
    pagina(doc, "Factura")
    doc.save(str(d / "Factura nº 12.pdf"))
'@ $muestras
if ($LASTEXITCODE -ne 0) { Fallo 'no se han podido crear los archivos de muestra' }
# La misma orden que usa el Explorador (con --no-browser para no abrir el navegador)
foreach ($f in Get-ChildItem $muestras) {
    Start-Process (Join-Path $Dir $Exe) -ArgumentList '--no-browser', "`"$($f.FullName)`"" | Out-Null
}
Esperar { (Test-Path (Join-Path $Resultados 'Receta de la abuela.md')) -and (Test-Path (Join-Path $Resultados 'Factura nº 12.md')) } 90 'desde «Abrir con» no se han guardado los dos resultados'
Start-Sleep -Seconds 2
$abiertas = Abiertas (Join-Path $Dir $Exe)
if ($abiertas.Count -ne 1) { Fallo "debería quedar una sola app abierta y hay $($abiertas.Count)" }
if (-not (Select-String -Path (Join-Path $Resultados 'Receta de la abuela.md') -Pattern 'Mancha' -Quiet)) { Fallo 'el texto de la imagen no es el esperado' }
'Correcto: dos aperturas, una sola app y los dos resultados en Documentos'

Paso 'Instalar encima con la app abierta'
$codigo = Instalar
if ($codigo -ne 0) { Fallo "el instalador ha terminado con el código $codigo" }
if ((Abiertas (Join-Path $Dir $Exe)).Count -ne 0) { Fallo 'el instalador no ha cerrado la app abierta' }
Autoprueba (Join-Path $Dir $Exe) 'reinstalada'
'Correcto: ha cerrado la app y la ha sustituido'

Paso 'Una versión más antigua no se instala sin confirmación'
Set-ItemProperty $ClaveDesinstalar -Name DisplayVersion -Value '99.0.0'
$codigo = Instalar
if ($codigo -eq 0) { Fallo 'ha instalado una versión más antigua sin confirmación' }
if ((Get-ItemProperty $ClaveDesinstalar).DisplayVersion -ne '99.0.0') { Fallo 'ha tocado la versión instalada' }
Set-ItemProperty $ClaveDesinstalar -Name DisplayVersion -Value $Version
"Correcto: rechazada (código $codigo)"

Paso 'Desinstalar con la app abierta'
Abrir
$p = Start-Process (Join-Path $Dir 'unins000.exe') -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
Esperar { -not (Test-Path $Dir) -and -not (Test-Path $ClaveDesinstalar) } 90 "la desinstalación ha dejado el programa o su entrada ($Dir)"
if ((Abiertas (Join-Path $Dir $Exe)).Count -ne 0) { Fallo 'la app sigue abierta' }
if (Test-Path $Menu) { Fallo 'queda el acceso del menú Inicio' }
if (Test-Path $Datos) { Fallo "quedan sus archivos de trabajo en $Datos" }
foreach ($clave in "HKCU:\Software\Classes\$ProgId", "HKCU:\Software\Classes\Applications\$Exe") {
    if (Test-Path $clave) { Fallo "queda $clave en el registro" }
}
foreach ($ext in '.pdf', '.png', '.jpg', '.jpeg', '.jfif', '.webp', '.bmp', '.tif', '.tiff', '.gif') {
    $valores = Get-ItemProperty "HKCU:\Software\Classes\$ext\OpenWithProgids" -ErrorAction SilentlyContinue
    if ($valores -and ($valores.PSObject.Properties.Name -contains $ProgId)) { Fallo "queda en «Abrir con» de los $ext" }
}
if (-not (Test-Path (Join-Path $Resultados 'Factura nº 12.md'))) { Fallo 'la desinstalación ha borrado los resultados' }
'Correcto: no queda nada, salvo los resultados'

Paso 'Versión portable'
$carpeta = Join-Path $Tmp 'portable'
Expand-Archive $Portable -DestinationPath $carpeta
$exePortable = Join-Path $carpeta "$Nombre\$Exe"
if (-not (Test-Path (Join-Path $carpeta "$Nombre\LEEME.txt"))) { Fallo 'falta el LEEME.txt' }
Autoprueba $exePortable 'portable'
if ((Test-Path "HKCU:\Software\Classes\$ProgId") -or (Test-Path $ClaveDesinstalar)) { Fallo 'la portable ha escrito en el registro' }
'Correcto: la portable funciona sin instalar nada'

Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force $Datos -ErrorAction SilentlyContinue  # lo que deja la autoprueba de la portable
"`nTodo correcto: instalador y portable de $Nombre $Version"
