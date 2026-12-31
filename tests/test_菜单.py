import unittest

class 测试(unittest.TestCase):
    def test_计划(self):
        from 星瀚查账 import 功能
        assert set(功能)==set("凭证 跨期序时账 科目余额表 总分类账 明细分类账 核算维度余额表 辅助核算维度余额表 辅助总账 辅助明细账 现金流量查询 现金流量表 账龄分析表".split())
    def test_约束(self):
        from 星瀚查账 import 校验任务
        for t in [dict(功能="辅助总账",期间="2026年1期"),dict(功能="明细账",开始期间="2026年2期",结束期间="2026年1期"),dict(功能="凭证",起日="2026-02-30",止日="2026-02-30",期间="2026年2期")]:
            with self.assertRaises(ValueError):校验任务(dict(t,组织="测试"))
