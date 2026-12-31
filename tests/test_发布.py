import unittest

class 测试(unittest.TestCase):
    def test_计划(self):
        from pathlib import Path
        for name in ["SKILL.md","README.md","CHANGELOG.md","LICENSE","assets/星瀚抽凭清单模板.xlsx","scripts/检查运行环境.ps1"]:
            assert Path(name).is_file(), name
        assert "name: tianzhi-xinghan-audit" in Path("SKILL.md").read_text(encoding="utf-8-sig")
