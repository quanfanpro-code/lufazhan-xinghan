import unittest
from 取件状态 import 汇总下载
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 汇总下载(["已取得","待核实"]) == "待核实"
        assert 汇总下载(["已取得","未下载完整"]) == "未下载完整"
        assert 汇总下载(["已取得","明确不存在"]) == "已下载完整"
