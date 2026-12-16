using System;
using System.Diagnostics;
using System.IO;

namespace VocaMasterLauncher
{
    class Program
    {
        static void Main(string[] args)
        {
            Console.OutputEncoding = System.Text.Encoding.UTF8;
            Console.Title = "VocaMaster - 단어장 앱 실행기";

            string appDir = @"c:\Users\korea\.gemini\antigravity\scratch\voca-test-app";
            string pythonExe = Path.Combine(appDir, @".venv\Scripts\python.exe");
            string launchScript = Path.Combine(appDir, "launch.py");

            if (!File.Exists(pythonExe))
            {
                Console.WriteLine("[오류] Python 가상환경을 찾을 수 없습니다: " + pythonExe);
                Console.WriteLine("엔터 키를 누르면 종료합니다.");
                Console.ReadLine();
                return;
            }

            Console.WriteLine("====================================================");
            Console.WriteLine("  🚀 VocaMaster (보카마스터) 서버를 시작합니다...");
            Console.WriteLine("  - 접속 주소: http://localhost:8501");
            Console.WriteLine("  - 네트워크 접속: 같은 Wi-Fi 태블릿/모바일 접속 가능");
            Console.WriteLine("  - 서버를 종료하려면 이 창을 닫으세요.");
            Console.WriteLine("====================================================\n");

            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = pythonExe;
            psi.Arguments = "\"" + launchScript + "\"";
            psi.WorkingDirectory = appDir;
            psi.UseShellExecute = false;

            try
            {
                Process p = Process.Start(psi);
                p.WaitForExit();
            }
            catch (Exception ex)
            {
                Console.WriteLine("[오류 발생] " + ex.Message);
                Console.ReadLine();
            }
        }
    }
}
