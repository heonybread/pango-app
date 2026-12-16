import os
import shutil
import subprocess

app_dir = r"c:\Users\korea\.gemini\antigravity\scratch\voca-test-app"
csc_path = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
ico_path = os.path.join(app_dir, "app.ico")
cs_path = os.path.join(app_dir, "launcher.cs")
exe_app_path = os.path.join(app_dir, "VocaMaster.exe")

powershell_cmd = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; [Environment]::GetFolderPath('Desktop')"
res_path = subprocess.run(["powershell", "-Command", powershell_cmd], capture_output=True, text=True, encoding="utf-8")
desktop_dir = res_path.stdout.strip()
if not desktop_dir or not os.path.exists(desktop_dir):
    desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")

exe_desktop_path = os.path.join(desktop_dir, "VocaMaster.exe")
lnk_desktop_path = os.path.join(desktop_dir, "보카마스터.lnk")

print(f"App directory: {app_dir}")
print(f"Desktop directory: {desktop_dir}")
print(f"ICO path exists: {os.path.exists(ico_path)}")

# 1. Compile EXE into app folder with /win32icon
res1 = subprocess.run([csc_path, "/nologo", f"/win32icon:{ico_path}", f"/out:{exe_app_path}", "/target:exe", cs_path], capture_output=True, text=True, encoding="utf-8")
print(f"CSC App Dir result: {res1.returncode}")

# 2. Compile EXE into Desktop folder with /win32icon
res2 = subprocess.run([csc_path, "/nologo", f"/win32icon:{ico_path}", f"/out:{exe_desktop_path}", "/target:exe", cs_path], capture_output=True, text=True, encoding="utf-8")
print(f"CSC Desktop result: {res2.returncode}")

# 3. Create shortcut (.lnk) pointing to icon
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
print(f"LNK Shortcut created: {res_ps.returncode}")
print("Done!")
