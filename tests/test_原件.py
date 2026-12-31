import unittest
from 凭证进度 import 原件键,原件库
class 测试(unittest.TestCase):
    def test_计划(self):
        a,b = ("站点","甲","主","3","记","05"),("站点","乙","主","3","记","05")
        assert 原件键(a,b"x") != 原件键(b,b"x")
        assert 原件键(a,b"x") != 原件键(a,b"y")
