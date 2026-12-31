import unittest
from 星瀚查账 import 会话,选择路径
from unittest.mock import Mock
class 会话测试(unittest.TestCase):
    def test_路径(self):
        self.assertEqual([选择路径(*p) for p in [(1,1,1),(0,1,1),(0,0,1),(0,0,0)]],["接口","组件","后台","停止"])
    def test_只读借用(self):
        s=会话("http://example.invalid/ierp/","test")
        s.现有=True
        s.浏览器=Mock(side_effect=AssertionError)
        s.关闭()
