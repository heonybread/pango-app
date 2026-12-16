$appDir = "c:\Users\korea\.gemini\antigravity\scratch\voca-test-app"
$desktop = [Environment]::GetFolderPath('Desktop')
$csPath = Join-Path $appDir "launcher.cs"
$icoPath = Join-Path $appDir "app.ico"
$exeAppPath = Join-Path $appDir "VocaMaster.exe"
$exeDesktopPath = Join-Path $desktop "VocaMaster.exe"
$lnkDesktopPath = Join-Path $desktop "보카마스터.lnk"
$batDesktopPath = Join-Path $desktop "보카마스터_실행.bat"

Write-Host "App Directory: $appDir"
Write-Host "Desktop Path: $desktop"

# 1. C# EXE 컴파일 (아이콘 적용)
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /win32icon:$icoPath /out:$exeAppPath /target:exe $csPath
if (Test-Path $exeAppPath) {
    Copy-Item -Path $exeAppPath -Destination $exeDesktopPath -Force
    Write-Host "VocaMaster.exe 컴파일 및 바탕화면 복사 완료!"
} else {
    Write-Host "EXE 컴파일 실패"
}

# 2. 바탕화면 단축아이콘 (.lnk) 생성
try {
    $WScriptShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WScriptShell.CreateShortcut($lnkDesktopPath)
    $Shortcut.TargetPath = $exeDesktopPath
    $Shortcut.WorkingDirectory = $appDir
    $Shortcut.IconLocation = $icoPath
    $Shortcut.Description = "VocaMaster 보카마스터 단어장 실행"
    $Shortcut.Save()
    Write-Host "바탕화면 단축아이콘(보카마스터.lnk) 생성 완료!"
} catch {
    Write-Host "단축아이콘 생성 오류: $_"
}

# 3. 바탕화면 실행 배치파일 (.bat) 생성
$batContent = "@echo off`r`nchcp 65001 > nul`r`ncd /d `"$appDir`"`r`nstart `"`" `"$exeDesktopPath`"`r`n"
[System.IO.File]::WriteAllText($batDesktopPath, $batContent, [System.Text.Encoding]::UTF8)
Write-Host "바탕화면 배치파일(보카마스터_실행.bat) 생성 완료!"
