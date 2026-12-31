import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import 转换办公文件 as m

class 隔离(unittest.TestCase):
    def test_配置恢复(self):
        app=Mock(Hwnd=1)
        app.Options.UpdateLinksAtOpen=True
        app.Documents.Open.side_effect=ValueError
        with patch.object(m.com,"DispatchEx",return_value=app),patch.object(m.win32process,"GetWindowThreadProcessId",return_value=(0,-1)):
            with self.assertRaises(ValueError):m.导出(Path("示例.docx"),Path("输出.pdf"))
        self.assertTrue(app.Options.UpdateLinksAtOpen)
        app.Quit.assert_called_once()
