import unittest
from 单据资料 import 资料状态, 发票原件
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 资料状态(None,0,True) == "待核实"
        assert 资料状态(1,0,True) == "未下载完整"
        assert 资料状态(0,0,False) == "明确不存在"
    def test_多格式(self):
        class B:
            def 等待辅助(self,*a,**kw):return dict(模式='rim',票号=['111'],数量=1,大小=4)
            def 辅助动作(self,*a,**kw):return dict(内容='PHgvPg==')
            def 存原件(self,*a):return a
        self.assertEqual(发票原件(B(),None)[0][-1],".xml")
