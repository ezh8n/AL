; Build with scripts/package-windows.ps1. The payload is entirely local.
Unicode true
ManifestDPIAware true
RequestExecutionLevel user
SetCompressor /SOLID zlib
SetOverwrite on
Name "ez Studio ${VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\ez Studio"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "ez Studio"
VIAddVersionKey "FileDescription" "ez Studio offline installer"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "ez contributors and bundled components"
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "nsDialogs.nsh"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\ezStudio"
!define EXT "Software\Classes\.ez"
!define TYPE "Software\Classes\ezStudio.Source"
!define MARK ".ez-studio-install"
Var isolated
Var location
Var shortcut
Var associate
Var previous
Var dialog
Var desktopFlag
Var assocFlag

Page custom Options OptionsLeave
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\ez-studio.exe"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Function .onInit
    SetShellVarContext current
    ${IfNot} ${RunningX64}
        MessageBox MB_ICONSTOP "64-bit Windows is required." /SD IDOK
        Abort
    ${EndIf}
    StrCpy $isolated 0
    StrCpy $desktopFlag 0
    StrCpy $assocFlag 0
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "/ISOLATED" $1
    ${IfNot} ${Errors}
        StrCpy $isolated 1
        IfSilent +2 0
        Abort
        StrCmp $INSTDIR "$LOCALAPPDATA\Programs\ez Studio" 0 +2
        Abort
        Return
    ${EndIf}
    ReadRegStr $previous HKCU "${ARP}" "DisplayVersion"
    ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
    ${If} $0 != ""
    ${AndIf} ${FileExists} "$0\${MARK}"
        StrCpy $INSTDIR $0
        ReadRegDWORD $desktopFlag HKCU "${ARP}" "Desktop"
        ReadRegDWORD $assocFlag HKCU "${ARP}" "Association"
    ${EndIf}
FunctionEnd

Function Options
    !insertmacro MUI_HEADER_TEXT "Install ez Studio ${VERSION}" "Includes the offline C++20 toolchain for this user."
    nsDialogs::Create 1018
    Pop $dialog
    StrCmp $dialog "error" 0 +2
    Abort
    ${If} $previous != ""
        ${NSD_CreateLabel} 0 0 100% 18u "Installed version $previous. Close ez Studio before updating."
    ${Else}
        ${NSD_CreateLabel} 0 0 100% 18u "Choose an empty installation folder. A Start menu shortcut will be created."
    ${EndIf}
    Pop $0
    ${NSD_CreateDirRequest} 0 22u 78% 14u "$INSTDIR"
    Pop $location
    ${NSD_CreateBrowseButton} 80% 21u 20% 16u "Browse..."
    Pop $0
    ${NSD_OnClick} $0 ChooseFolder
    ${If} $previous != ""
        EnableWindow $location 0
        EnableWindow $0 0
    ${EndIf}
    ${NSD_CreateCheckBox} 0 52u 100% 15u "Create a desktop shortcut"
    Pop $shortcut
    ${NSD_SetState} $shortcut $desktopFlag
    ${NSD_CreateCheckBox} 0 71u 100% 15u "Register ez Studio for .ez files (keep any existing default)"
    Pop $associate
    ${NSD_SetState} $associate $assocFlag
    ${NSD_CreateLabel} 0 105u 100% 30u "Save projects outside this folder. Updating or uninstalling keeps your projects and user settings."
    Pop $0
    nsDialogs::Show
FunctionEnd

Function ChooseFolder
    Pop $0
    ${NSD_GetText} $location $1
    nsDialogs::SelectFolderDialog "Install ez Studio in" $1
    Pop $0
    StrCmp $0 error +2
    ${NSD_SetText} $location $0
FunctionEnd

Function OptionsLeave
    ${NSD_GetText} $location $INSTDIR
    ${NSD_GetState} $shortcut $desktopFlag
    ${NSD_GetState} $associate $assocFlag
    Call ValidateFolder
FunctionEnd

Function ValidateFolder
    StrLen $0 $INSTDIR
    ${If} $0 < 4
    ${OrIf} $0 > 145
        MessageBox MB_ICONSTOP "Choose an absolute path of 4 to 145 characters." /SD IDOK
        Abort
    ${EndIf}
    ClearErrors
    FindFirst $2 $3 "$INSTDIR\*.*"
    IfErrors valid
nextEntry:
    StrCmp $3 "" emptyFolder
    StrCmp $3 "." skipEntry
    StrCmp $3 ".." skipEntry
    FindClose $2
    Goto existingFolder
skipEntry:
    FindNext $2 $3
    Goto nextEntry
emptyFolder:
    FindClose $2
    Goto valid
existingFolder:
    IfFileExists "$INSTDIR\${MARK}" 0 invalid
    FileOpen $0 "$INSTDIR\${MARK}" r
    FileRead $0 $1
    FileClose $0
    StrCmp $1 "ez-studio-x64-$isolated" valid
invalid:
    MessageBox MB_ICONSTOP "Choose an empty folder or the previous ez Studio installation." /SD IDOK
    Abort
valid:
    ClearErrors
FunctionEnd

!macro ClearAssociation
    ReadRegStr $0 HKCU "${TYPE}\shell\open\command" ""
    ${If} $0 == '"$INSTDIR\ez-studio.exe" "%1"'
        ReadRegStr $0 HKCU "${EXT}" ""
        ${If} $0 == "ezStudio.Source"
            DeleteRegValue HKCU "${EXT}" ""
        ${EndIf}
        DeleteRegValue HKCU "${EXT}\OpenWithProgids" "ezStudio.Source"
        DeleteRegKey /ifempty HKCU "${EXT}\OpenWithProgids"
        DeleteRegKey /ifempty HKCU "${EXT}"
        DeleteRegKey HKCU "${TYPE}"
    ${EndIf}
!macroend

Section "ez Studio"
    Call ValidateFolder
    SetOutPath "$INSTDIR"
    FileOpen $0 "$INSTDIR\${MARK}" w
    IfErrors 0 +2
    Abort "Cannot write to this folder."
    FileWrite $0 "ez-studio-x64-$isolated"
    FileClose $0
    File /r "${STAGE}\*.*"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    ${If} $isolated == 0
        CreateShortcut "$SMPROGRAMS\ez Studio.lnk" "$INSTDIR\ez-studio.exe"
        ${If} $desktopFlag == 1
            CreateShortcut "$DESKTOP\ez Studio.lnk" "$INSTDIR\ez-studio.exe"
        ${Else}
            ReadRegDWORD $0 HKCU "${ARP}" "Desktop"
            StrCmp $0 1 0 +2
            Delete "$DESKTOP\ez Studio.lnk"
        ${EndIf}
        ${If} $assocFlag == 1
            WriteRegStr HKCU "${TYPE}" "" "ez source"
            WriteRegStr HKCU "${TYPE}\DefaultIcon" "" '"$INSTDIR\ez-studio.exe",0'
            WriteRegStr HKCU "${TYPE}\shell\open\command" "" '"$INSTDIR\ez-studio.exe" "%1"'
            WriteRegStr HKCU "${EXT}\OpenWithProgids" "ezStudio.Source" ""
            ReadRegStr $0 HKCR ".ez" ""
            StrCmp $0 "" 0 +2
            WriteRegStr HKCU "${EXT}" "" "ezStudio.Source"
        ${Else}
            !insertmacro ClearAssociation
        ${EndIf}
        WriteRegStr HKCU "${ARP}" "DisplayName" "ez Studio"
        WriteRegStr HKCU "${ARP}" "DisplayVersion" "${VERSION}"
        WriteRegStr HKCU "${ARP}" "InstallLocation" "$INSTDIR"
        WriteRegStr HKCU "${ARP}" "DisplayIcon" "$INSTDIR\ez-studio.exe"
        WriteRegStr HKCU "${ARP}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
        WriteRegStr HKCU "${ARP}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
        WriteRegDWORD HKCU "${ARP}" "NoModify" 1
        WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
        WriteRegDWORD HKCU "${ARP}" "Desktop" $desktopFlag
        WriteRegDWORD HKCU "${ARP}" "Association" $assocFlag
        System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
    ${EndIf}
SectionEnd

Function un.onInit
    SetShellVarContext current
    IfFileExists "$INSTDIR\${MARK}" +2 0
    Abort
    FileOpen $0 "$INSTDIR\${MARK}" r
    FileRead $0 $1
    FileClose $0
    StrCmp $1 "ez-studio-x64-1" isolated
    StrCmp $1 "ez-studio-x64-0" 0 bad
    ${GetParameters} $0
    ClearErrors
    ${GetOptions} $0 "/ISOLATED" $2
    IfErrors 0 bad
    StrCpy $isolated 0
    Return
isolated:
    StrCpy $isolated 1
    Return
bad:
    Abort
FunctionEnd

Section "Uninstall"
    ${If} $isolated == 0
        ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
        ${If} $0 == "$INSTDIR"
            Delete "$SMPROGRAMS\ez Studio.lnk"
            ReadRegDWORD $0 HKCU "${ARP}" "Desktop"
            StrCmp $0 1 0 +2
            Delete "$DESKTOP\ez Studio.lnk"
            !insertmacro ClearAssociation
            DeleteRegKey HKCU "${ARP}"
            System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
        ${EndIf}
    ${EndIf}
    ; Generated from the packaged file list. Never recursively delete user files.
    !include "${REMOVE_LIST}"
    Delete "$INSTDIR\${MARK}"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
SectionEnd
