
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut([string]'C:\Users\korea\OneDrive\바탕 화면\보카마스터.lnk')
$shortcut.TargetPath = [string]'C:\Users\korea\OneDrive\바탕 화면\VocaMaster.exe'
$shortcut.WorkingDirectory = [string]'c:\Users\korea\.gemini\antigravity\scratch\voca-test-app'
$shortcut.IconLocation = [string]'c:\Users\korea\.gemini\antigravity\scratch\voca-test-app\app.ico'
$shortcut.Description = 'VocaMaster 보카마스터 단어장 실행'
$shortcut.Save()
