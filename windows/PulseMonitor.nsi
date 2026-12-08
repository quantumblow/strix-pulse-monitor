; Strix Pulse Monitor — per-user NSIS installer (setup wizard).
; Build the exe first (build.bat), then: makensis PulseMonitor.nsi
; Produces: Strix-Pulse-Monitor-Setup.exe
;
; Start-on-login is owned by the app (HKCU Run value, tray menu toggle), the
; same way macOS uses a LaunchAgent.  The installer deliberately does NOT
; create a Startup-folder shortcut: having both entries made Windows start two
; copies at login and the second one showed "already running".

Unicode true
!define APP    "Strix Pulse Monitor"
!ifndef VER
!define VER    "1.1.1"
!endif
!define EXE    "Strix Pulse Monitor.exe"
!define COMPANY "Strix Advanced Tools"

Name "${APP}"
OutFile "Strix-Pulse-Monitor-Setup.exe"
InstallDir "$LOCALAPPDATA\${APP}"
RequestExecutionLevel user      ; per-user install, no admin prompt
SetCompressor /SOLID lzma
BrandingText "${COMPANY}"

Page directory
Page components
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "Strix Pulse Monitor (required)" SecCore
  SectionIn RO
  SetOutPath "$INSTDIR"
  File "dist\${EXE}"
  File /nonfatal "pulse.ico"

  CreateDirectory "$SMPROGRAMS\${APP}"
  CreateShortCut "$SMPROGRAMS\${APP}\${APP}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\pulse.ico"
  CreateShortCut "$SMPROGRAMS\${APP}\Uninstall.lnk" "$INSTDIR\Uninstall.exe"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ; Add/Remove Programs entry (per-user)
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" "DisplayName" "${APP}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" "Publisher" "${COMPANY}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" "DisplayIcon" "$INSTDIR\pulse.ico"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}" "UninstallString" "$INSTDIR\Uninstall.exe"

  ; Remove the duplicate Startup-folder shortcut created by 1.0.x-1.1.0
  ; installers, so upgrading heals an existing double-login setup.
  Delete "$SMSTARTUP\${APP}.lnk"
SectionEnd

Section "Desktop shortcut" SecDesktop
  CreateShortCut "$DESKTOP\${APP}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\pulse.ico"
SectionEnd

Section "Uninstall"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\pulse.ico"
  Delete "$INSTDIR\Uninstall.exe"
  Delete "$SMPROGRAMS\${APP}\${APP}.lnk"
  Delete "$SMPROGRAMS\${APP}\Uninstall.lnk"
  RMDir  "$SMPROGRAMS\${APP}"
  Delete "$DESKTOP\${APP}.lnk"
  Delete "$SMSTARTUP\${APP}.lnk"
  RMDir  "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"
  ; The app writes this value at runtime; the uninstaller must clear it or the
  ; next login tries to start a deleted executable.
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${APP}"
SectionEnd
