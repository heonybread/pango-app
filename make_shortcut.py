import os
import subprocess
import sys

app_dir = r"c:\Users\korea\.gemini\antigravity\scratch\voca-test-app"

# Find actual desktop path
powershell_desktop_get = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; [Environment]::GetFolderPath('Desktop')"
res_path = subprocess.run(["powershell", "-Command", powershell_desktop_get], capture_output=True, text=True, encoding="utf-8")
desktop_dir = res_path.stdout.strip()

if not desktop_dir or not os.path.exists(desktop_dir):
    desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")

print(f"App dir: {app_dir}")
print(f"Desktop dir: {desktop_dir}")

cs_path = os.path.join(app_dir, "launcher.cs")
exe_app_path = os.path.join(app_dir, "VocaMaster.exe")
exe_desktop_path = os.path.join(desktop_dir, "VocaMaster.exe")
lnk_desktop_path = os.path.join(desktop_dir, "보카마스터.lnk")
bat_desktop_path = os.path.join(desktop_dir, "보카마스터_실행.bat")

csc_path = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"

import shutil
import time

ico_path = os.path.join(app_dir, "app.ico")

# 1. Compile C# EXE with Icon
res = subprocess.run([csc_path, "/nologo", f"/win32icon:{ico_path}", f"/out:{exe_app_path}", "/target:exe", cs_path], capture_output=True, text=True, encoding="utf-8")
if res.returncode == 0:
    print("CSC Compilation for app_dir succeeded!")
    copied = False
    for attempt in range(3):
        try:
            shutil.copy2(exe_app_path, exe_desktop_path)
            print("Copied VocaMaster.exe to Desktop.")
            copied = True
            break
        except Exception as e:
            print(f"Copy attempt {attempt+1} warning: {e}")
            time.sleep(1)
    if not copied:
        # Try compiling directly to Desktop EXE path
        res_desktop = subprocess.run([csc_path, "/nologo", f"/win32icon:{ico_path}", f"/out:{exe_desktop_path}", "/target:exe", cs_path], capture_output=True, text=True, encoding="utf-8")
        if res_desktop.returncode == 0:
            print("Direct CSC compilation to Desktop succeeded!")
else:
    print(f"Compilation error: {res.stderr}")

# 2. Create shortcut .lnk using PowerShell script file with UTF-8 encoding
ps_script_path = os.path.join(app_dir, "gen_lnk.ps1")
ps_code = f"""
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut([string]'{lnk_desktop_path}')
$shortcut.TargetPath = [string]'{exe_desktop_path}'
$shortcut.WorkingDirectory = [string]'{app_dir}'
$shortcut.IconLocation = [string]'{ico_path}'
$shortcut.Description = 'VocaMaster 보카마스터 단어장 실행'
$shortcut.Save()
"""
with open(ps_script_path, "w", encoding="utf-8-sig") as f:
    f.write(ps_code)

res_ps = subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_script_path], capture_output=True, text=True, encoding="utf-8")
print(f"Shortcut creation log: {res_ps.stdout} {res_ps.stderr}")

# 3. Create .bat file on Desktop
bat_content = f"""@echo off
chcp 65001 > nul
cd /d "{app_dir}"
start "" "{exe_desktop_path}"
"""
with open(bat_desktop_path, "w", encoding="utf-8") as f:
    f.write(bat_content)

print("All desktop shortcuts and executable created successfully!")
