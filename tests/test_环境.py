import unittest

class 测试(unittest.TestCase):
    def test_计划(self):
        import json, os, subprocess
        from pathlib import Path
        ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
        b = subprocess.check_output([str(ps),"-NoProfile","-NonInteractive","-File","scripts/检查运行环境.ps1","-仅检查"])
        assert {"核心缺项","可选缺项","需人工处理"} <= json.loads(b.decode("utf-8-sig")).keys()
