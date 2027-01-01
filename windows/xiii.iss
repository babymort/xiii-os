; XIII pour Windows : un installateur, des cases à cocher (Inno Setup 6).   iscc windows\xiii.iss
; Application développée par Matthieu Lamotte.
#define FV FileOpen("..\VERSION")
#define Version Trim(FileRead(FV))
#define Py "{app}\moteur\bin\pythonw.exe"
#define GustaveUrl "https://raw.githubusercontent.com/babymort/suite-xiii/beta/gustave/installer/Installer-GUSTAVE-beta.exe"

[Setup]
AppId={{6F4B7C1E-13D0-4B1C-9E0C-C1BA5E0013F1}
AppName=XIII
AppVersion={#Version}
AppPublisher=Matthieu Lamotte
AppComments=Application développée par Matthieu Lamotte
DefaultDirName={autopf}\XIII
DefaultGroupName=XIII
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=sortie
OutputBaseFilename=Installer-XIII
SetupIconFile=icones\xiii.ico
UninstallDisplayIcon={app}\icones\xiii.ico
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Messages]
fr.WelcomeLabel2=Les applis d'OS XIII pour Windows.%n%nCochez celles que vous voulez à l'étape des composants. Relancez cet installateur plus tard pour en ajouter ou en retirer.

[Types]
Name: "choix"; Description: "Je choisis"; Flags: iscustom
Name: "tournage"; Description: "Tournage : Backup, Mélangeur, Tally, Prompteur"
Name: "tout"; Description: "Toutes les applis"

[Components]
Name: "backup"; Description: "Backup : copier et vérifier les cartes"; Types: tournage tout choix
Name: "melangeur"; Description: "Mélangeur : un faux ATEM, vMix ou OBS pour préparer la régie"; Types: tournage tout
Name: "tally"; Description: "Tally : le téléphone des cadreurs passe au rouge"; Types: tournage tout
Name: "prompteur"; Description: "Prompteur"; Types: tournage tout
Name: "renommer"; Description: "Renommer : des centaines de fichiers d'un coup"; Types: tout
Name: "calculatrice"; Description: "Calculatrice : calculs, conversions, production"; Types: tout
Name: "mobile"; Description: "Applications mobiles : GUSTAVE et la Suite XIII sur le téléphone"; Types: tout
Name: "gustave"; Description: "GUSTAVE, l'IA locale (son installateur s'ouvre à la fin)"; Types: tout

[Tasks]
Name: "bureau"; Description: "Mettre les icônes sur le Bureau"

[InstallDelete]
; une mise à jour repart de dossiers propres, et une appli décochée perd son raccourci
Type: filesandordirs; Name: "{app}\xiii"
Type: filesandordirs; Name: "{app}\moteur"
Type: filesandordirs; Name: "{group}"

[Files]
Source: "dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: backup melangeur tally prompteur renommer calculatrice mobile

[Icons]
Name: "{group}\Backup"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" backup"; WorkingDir: "{app}"; IconFilename: "{app}\icones\backup.ico"; AppUserModelID: "fr.xiii.backup"; Components: backup
Name: "{group}\Mélangeur"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" melangeur"; WorkingDir: "{app}"; IconFilename: "{app}\icones\melangeur.ico"; AppUserModelID: "fr.xiii.melangeur"; Components: melangeur
Name: "{group}\Tally"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" tally"; WorkingDir: "{app}"; IconFilename: "{app}\icones\tally.ico"; AppUserModelID: "fr.xiii.tally"; Components: tally
Name: "{group}\Prompteur"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" prompteur"; WorkingDir: "{app}"; IconFilename: "{app}\icones\prompteur.ico"; AppUserModelID: "fr.xiii.prompteur"; Components: prompteur
Name: "{group}\Renommer"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" renommer"; WorkingDir: "{app}"; IconFilename: "{app}\icones\renommer.ico"; AppUserModelID: "fr.xiii.renommer"; Components: renommer
Name: "{group}\Calculatrice XIII"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" calculatrice"; WorkingDir: "{app}"; IconFilename: "{app}\icones\calculatrice.ico"; AppUserModelID: "fr.xiii.calculatrice"; Components: calculatrice
Name: "{group}\Applications mobiles XIII"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" mobile"; WorkingDir: "{app}"; IconFilename: "{app}\icones\mobile.ico"; AppUserModelID: "fr.xiii.mobile"; Components: mobile
Name: "{autodesktop}\Backup"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" backup"; WorkingDir: "{app}"; IconFilename: "{app}\icones\backup.ico"; AppUserModelID: "fr.xiii.backup"; Components: backup; Tasks: bureau
Name: "{autodesktop}\Mélangeur"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" melangeur"; WorkingDir: "{app}"; IconFilename: "{app}\icones\melangeur.ico"; AppUserModelID: "fr.xiii.melangeur"; Components: melangeur; Tasks: bureau
Name: "{autodesktop}\Tally"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" tally"; WorkingDir: "{app}"; IconFilename: "{app}\icones\tally.ico"; AppUserModelID: "fr.xiii.tally"; Components: tally; Tasks: bureau
Name: "{autodesktop}\Prompteur"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" prompteur"; WorkingDir: "{app}"; IconFilename: "{app}\icones\prompteur.ico"; AppUserModelID: "fr.xiii.prompteur"; Components: prompteur; Tasks: bureau
Name: "{autodesktop}\Renommer"; Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" renommer"; WorkingDir: "{app}"; IconFilename: "{app}\icones\renommer.ico"; AppUserModelID: "fr.xiii.renommer"; Components: renommer; Tasks: bureau

[Run]
Filename: "{tmp}\Installer-GUSTAVE.exe"; Description: "Installer GUSTAVE"; Flags: nowait postinstall skipifsilent skipifdoesntexist; Components: gustave
Filename: "{#Py}"; Parameters: "-X utf8 ""{app}\lancer.py"" mobile"; WorkingDir: "{app}"; Description: "Montrer les QR codes pour le téléphone"; Flags: nowait postinstall skipifsilent unchecked; Components: mobile

[UninstallDelete]
Type: filesandordirs; Name: "{app}\xiii"
Type: filesandordirs; Name: "{app}\moteur"
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
{ Seulement les programmes lancés depuis ce dossier : ceux d'un autre logiciel portant le même nom ne sont pas touchés. }
function Applis(Dossier, Suite: String): Integer;
begin
  if not Exec('powershell.exe', '-NoProfile -Command "$l = @(Get-Process pythonw, python, gdbus -ErrorAction SilentlyContinue | Where-Object { $_.Path -like ''' + Dossier + '\*'' }); ' + Suite + '"', '', SW_HIDE, ewWaitUntilTerminated, Result) then Result := 0;
end;

function Fermer(Dossier: String; Muet: Boolean): Boolean;
begin
  Result := True;
  if (Applis(Dossier, 'exit @($l | Where-Object Name -ne gdbus).Count') > 0) and not Muet then
    Result := MsgBox('Des applis XIII sont ouvertes : elles vont se fermer.'#13#10#13#10'Si Backup copie une carte, répondez Non et laissez-le finir.', mbConfirmation, MB_YESNO) = IDYES;
  if Result then Applis(Dossier, '$l | Stop-Process -Force; Start-Sleep 1');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if not Fermer(ExpandConstant('{app}'), WizardSilent) then Result := 'Une appli XIII est encore ouverte. Fermez-la, puis recommencez.';
end;

function InitializeUninstall(): Boolean;
begin
  Result := Fermer(ExpandConstant('{app}'), UninstallSilent);
end;

{ GUSTAVE a son propre installateur, tenu à jour à part : il est pris au moment où on en a besoin. Sans Internet, le reste s'installe quand même. }
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsComponentSelected('gustave') and not WizardSilent then
    try
      DownloadTemporaryFile('{#GustaveUrl}', 'Installer-GUSTAVE.exe', '', nil);
    except
      MsgBox('GUSTAVE n''a pas pu être téléchargé : vérifiez Internet, puis relancez cet installateur avec GUSTAVE coché.', mbInformation, MB_OK);
    end;
end;
