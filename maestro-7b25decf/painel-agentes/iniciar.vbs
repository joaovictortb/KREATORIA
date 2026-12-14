' Abre o vigia do painel dos agentes sem janela. Um atalho para este arquivo fica em Inicializar do Windows.
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "D:\Projetos\painel-agentes"
sh.Run """C:\Users\João\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe"" -I -B ""D:\Projetos\painel-agentes\vigia.py""", 0, False
