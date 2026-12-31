import unittest
from unittest.mock import patch
from pathlib import Path
from 展开压缩 import 展开附件
from test_关联附件 import 打包


class 延迟(unittest.TestCase):
    def test_首次运行不配置(self):
        t=Path("scripts/检查运行环境.ps1").read_text(encoding="utf-8-sig")
        self.assertNotIn("配置解压",t)
        self.assertNotIn("7z.exe",t)

    def test_不触发(self):
        with patch("配置解压.配置",side_effect=AssertionError) as install,patch("展开压缩.组件") as check:
            for n,b in [("系统.zip",打包({"a.pdf":b"x"})),("a.docx",b"x"),("误名.rar",b"html")]:
                展开附件(n,b,Path("."))
            install.assert_not_called()
            check.assert_not_called()

    def test_嵌套及安装受限(self):
        with patch("展开压缩.组件",return_value=None),patch("配置解压.配置",side_effect=OSError("离线")) as f:
            for n,头 in [("x.RAR",b"Rar!\x1a\x07\x01\x00"),("a.7z",b"7z\xbc\xaf\x27\x1c")]:
                结果,错误=展开附件("外.zip",打包({n:头+b"0"*16,"其余.pdf":b"abc"}),Path("."))
                self.assertEqual(len(结果),1)
                self.assertIn("配置",错误[0])
            self.assertEqual(f.call_count,2)
