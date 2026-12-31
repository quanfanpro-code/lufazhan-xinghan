import unittest
from 批量取件 import 执行顺序,重试
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 执行顺序(["甲","乙","丙"]) == [("取","甲"),("整","甲"),("取","乙"),("取","丙"),("整","乙"),("整","丙")]
        assert 执行顺序(["甲"]) == [("取","甲"),("整","甲")]
    def test_三次(self):
        calls=[]
        def f():
            calls.append(1)
            if len(calls)<4:raise TimeoutError("超时")
            return len(calls)
        self.assertEqual(重试(f,0),4)
