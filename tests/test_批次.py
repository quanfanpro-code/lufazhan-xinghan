import unittest
from 批量取件 import 执行顺序,重试
class 测试(unittest.TestCase):
    def test_读取发票仅在新增票号时延长等待(self):
        from unittest.mock import patch, Mock
        import 星瀚查账 as 账
        s = object.__new__(账.会话)
        s._隐藏态超时提示 = lambda: ""
        进度 = dict(已读张数=45, 应有张数=66)
        for 后续 in (dict(完成=True), 进度):
            s.辅助动作 = Mock(side_effect=[进度, 后续])
            with patch.object(账, "monotonic", side_effect=[0, 60, 70, 80, 150]), patch.object(账, "sleep"):
                if 后续 is 进度:
                    with self.assertRaisesRegex(ValueError, "未确认完成"):
                        s.等待辅助("发票票面", "读取发票清单")
                else:
                    self.assertTrue(s.等待辅助("发票票面", "读取发票清单")["完成"])
                self.assertEqual(s.辅助动作.call_count, 2)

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
