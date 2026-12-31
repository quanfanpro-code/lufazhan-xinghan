import unittest
from unittest.mock import patch
from types import SimpleNamespace
import 展开压缩 as m


class 组件(unittest.TestCase):
    def test_损坏文件不能当组件(self):
        with patch.object(m.Path,"is_file",return_value=True),patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=1,stdout=b"")):
            self.assertIsNone(m.组件())
