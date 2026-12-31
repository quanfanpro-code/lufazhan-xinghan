import unittest
from 取件状态 import 统计


class 对照(unittest.TestCase):
    def test_遗漏源单发票(self):
        r=统计(dict(源单组=[dict(附件=[],发票号码=["0001"])],凭证=dict(附件=[]),缺口=[],
              分项=[dict(类别=k,状态="明确不存在") for k in ("凭证","单据","发票","回单","附件","审批")]))
        self.assertEqual(r["分类"]["发票"],"未下载完整")
