; Instalador de Zarzaparrilla OCR (Inno Setup 6). Lo compila packaging/windows/compilar.py:
;   ISCC /DVersion=1.5.0 "/DOrigen=dist\Zarzaparrilla OCR" /DSalida=dist packaging\windows\instalador.iss
;
; - Por usuario, sin pedir permisos de administrador: en %LOCALAPPDATA%\Programs\Zarzaparrilla OCR.
; - En español, con el menos número de pasos posible: acceso en el escritorio (si se marca), instalar y abrir.
; - Instalar encima cierra la app abierta y la sustituye. Una versión más antigua pide confirmación.
; - «Abrir con» para PDF e imágenes, sin cambiar el programa que los abre por defecto.
; - Desinstalar quita el programa, sus accesos, «Abrir con» y sus archivos de trabajo
;   (%LOCALAPPDATA%\Zarzaparrilla OCR), pero nunca los resultados de Documentos.

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef Origen
  #define Origen "..\..\dist\Zarzaparrilla OCR"
#endif
#ifndef Salida
  #define Salida "..\..\dist"
#endif
#define Nombre "Zarzaparrilla OCR"
#define Exe "Zarzaparrilla OCR.exe"
#define ProgId "ZarzaparrillaOCR.Documento"
#define Repo "https://github.com/danimagan/zarzaparrilla-ocr"
; Donde Windows apunta la versión instalada (DisplayVersion). Sale de AppId: cambiarlos a la vez.
#define ClaveDesinstalar "Software\Microsoft\Windows\CurrentVersion\Uninstall\{F20D9916-34D4-484C-9093-929C73587719}_is1"

[Setup]
; No cambiar nunca AppId: identifica la app para actualizarla y desinstalarla.
AppId={{F20D9916-34D4-484C-9093-929C73587719}
AppName={#Nombre}
AppVersion={#Version}
AppVerName={#Nombre} {#Version}
AppPublisher={#Nombre}
AppPublisherURL={#Repo}
AppSupportURL={#Repo}/issues
AppUpdatesURL={#Repo}/releases
VersionInfoVersion={#Version}
VersionInfoProductName={#Nombre}
VersionInfoDescription=Instalador de {#Nombre}
DefaultDirName={autopf}\{#Nombre}
DefaultGroupName={#Nombre}
PrivilegesRequired=lowest
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#Salida}
OutputBaseFilename=ZarzaparrillaOCR-{#Version}-windows-instalador
SetupIconFile=..\icono\zarzaparrilla.ico
UninstallDisplayIcon={app}\{#Exe}
UninstallDisplayName={#Nombre}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Avisa al Explorador de que hay un programa nuevo en «Abrir con»
ChangesAssociations=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
es.VersionMasNueva=Ya tienes instalada la versión %1 de Zarzaparrilla OCR, que es más nueva que esta (%2).%n%n¿Quieres cambiarla por esta versión anterior?
es.AbrirApp=Abrir Zarzaparrilla OCR

[Tasks]
Name: "escritorio"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#Origen}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Al actualizar, fuera las librerías de la versión anterior (pueden haber cambiado de nombre)
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licencias"

[Icons]
Name: "{autoprograms}\{#Nombre}"; Filename: "{app}\{#Exe}"
Name: "{autodesktop}\{#Nombre}"; Filename: "{app}\{#Exe}"; Tasks: escritorio

[Registry]
; «Abrir con»: la app aparece en la lista para PDF e imágenes. No se cambia el programa por defecto.
; Si se eligen varios archivos a la vez, Windows abre la app una vez por archivo y la primera recoge todos.
Root: HKA; Subkey: "Software\Classes\{#ProgId}"; ValueType: string; ValueData: "Documento para {#Nombre}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\{#ProgId}\DefaultIcon"; ValueType: string; ValueData: """{app}\{#Exe}"",0"
Root: HKA; Subkey: "Software\Classes\{#ProgId}\shell\open\command"; ValueType: string; ValueData: """{app}\{#Exe}"" ""%1"""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "{#Nombre}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\shell\open\command"; ValueType: string; ValueData: """{app}\{#Exe}"" ""%1"""
; Los mismos formatos que lee la app (SUPPORTED_EXTS en ocr.py)
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.png\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.jpg\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.jpeg\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.jfif\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.webp\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.bmp\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.tif\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.tiff\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.gif\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".png"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".jpg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".jpeg"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".jfif"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".webp"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".bmp"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".tif"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".tiff"; ValueData: ""
Root: HKA; Subkey: "Software\Classes\Applications\{#Exe}\SupportedTypes"; ValueType: string; ValueName: ".gif"; ValueData: ""

[Run]
Filename: "{app}\{#Exe}"; Description: "{cm:AbrirApp}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Sus archivos de trabajo (subidas temporales, registro de errores). Los resultados de Documentos se quedan.
Type: filesandordirs; Name: "{localappdata}\{#Nombre}"

[Code]
// Cierra la app si está abierta (también una copia portable), para poder sustituir o borrar sus archivos.
// La propia app sabe cómo: «--cerrar» le pide que se cierre como el botón «Cerrar» y espera a que termine.
procedure CerrarApp();
var
  Codigo: Integer;
begin
  if FileExists(ExpandConstant('{app}\{#Exe}')) then
    Exec(ExpandConstant('{app}\{#Exe}'), '--cerrar', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
end;

function LeerVersionAnterior(): String;
begin
  if not RegQueryStringValue(HKCU, '{#ClaveDesinstalar}', 'DisplayVersion', Result) then
    Result := '';
end;

// Quita y devuelve el primer número de una versión «X.Y.Z».
function PrimerNumero(var Version: String): Integer;
var
  P: Integer;
begin
  P := Pos('.', Version);
  if P = 0 then
  begin
    Result := StrToIntDef(Version, 0);
    Version := '';
  end
  else
  begin
    Result := StrToIntDef(Copy(Version, 1, P - 1), 0);
    Version := Copy(Version, P + 1, Length(Version));
  end;
end;

// 1 si A es más nueva que B, -1 si es más antigua y 0 si son la misma.
function CompararVersiones(A, B: String): Integer;
var
  I, X, Y: Integer;
begin
  Result := 0;
  for I := 1 to 3 do
  begin
    X := PrimerNumero(A);
    Y := PrimerNumero(B);
    if X <> Y then
    begin
      if X > Y then Result := 1 else Result := -1;
      Exit;
    end;
  end;
end;

// Instalar una versión más antigua encima de una más nueva, solo si se confirma
// (en silencio, con /SUPPRESSMSGBOXES, la respuesta es que no).
function InitializeSetup(): Boolean;
var
  Anterior: String;
begin
  Result := True;
  Anterior := LeerVersionAnterior();
  if (Anterior <> '') and (CompararVersiones(Anterior, '{#Version}') > 0) then
    Result := SuppressibleMsgBox(FmtMessage(CustomMessage('VersionMasNueva'), [Anterior, '{#Version}']),
                                 mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  CerrarApp();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    CerrarApp();
end;
