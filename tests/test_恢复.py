import unittest
from 断点恢复 import 恢复动作,核验归档
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 恢复动作(True,True)=="跳过"
        assert 恢复动作(True,False)=="仅整理"
        assert 恢复动作(False,False)=="补取"
