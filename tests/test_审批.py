import unittest
from 审批打印 import 待补节点
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 待补节点(["1","2"],{"1"}) == ["2"]
        assert 待补节点(["1"],{"1"}) == []
        assert 待补节点(["1"],None) is None
