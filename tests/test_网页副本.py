"""网页重排与原版打印的边界。"""
import unittest
from unittest.mock import Mock, patch
from contextlib import ExitStack
from 网页副本 import 显示, 生成网页
from 审批打印 import 打印和审批
from 附件转换 import 文字页


class 网页测试(unittest.TestCase):
    def setUp(self):
        self.单 = dict(类型="记账凭证", 凭证=True, 表单="gl_voucher", 主键="1", 单号="00001", 索引=0)
        self.数据 = dict(self.单, 字段=[["借方合计","10.10"],["贷方合计","10.10"],["凭证说明","<b>甲&乙</b>"]],
                       表格=[dict(标题="会计分录", 列=["科目","本币借方","本币贷方"],
                                行=[["甲","10.10","0"],["乙","0","10.10"]])], 缺项=[])

    def test_转义与精度(self):
        html = 生成网页(self.单,self.数据)
        self.assertIn("&lt;b&gt;甲&amp;乙&lt;/b&gt;",html)
        self.assertIn("共 2 行",html)
        self.assertEqual(显示("原币金额","-1010.005000"),"-1,010.005")
        self.assertEqual(显示("发票号码","001010"),"001010")

    def test_串单或漏行(self):
        for k in ("单号","表单","主键"):
            with self.assertRaises(ValueError):
                生成网页(self.单,{**self.数据,k:"不同"})
        self.数据["表格"][0]["行"].pop()
        with self.assertRaisesRegex(ValueError,"合计不符"):
            生成网页(self.单,self.数据)

    def test_副本和审批保留且原版待核实(self):
        端 = Mock(历史打印=[])
        节点=dict(编号="n",节点="复核",人员="甲",时间="2026-03-01",意见="",结果="通过")
        端.辅助动作.side_effect=[dict(原因="无打印权限"),self.数据,dict(节点=[节点])]
        信息={"分项":[]}
        with ExitStack() as 环境, patch("网页副本.打印网页",return_value=文字页("网页副本",["演示"])):
            打印和审批(端,"A",self.单,信息,环境)
        self.assertEqual([c.args[0] for c in 端.存原件.call_args_list],["凭证","审批"])
        self.assertIn("网页副本",端.存原件.call_args_list[0].args[-1])
        self.assertNotIn("单据",端.存原件.call_args_list[0].args[-1])
        self.assertEqual(信息["分项"][0]["状态"],"待核实")
        self.assertIn("已附网页副本",信息["分项"][0]["原因"])

    def test_副本失败仍读审批(self):
        端 = Mock(历史打印=[])
        端.辅助动作.side_effect=[dict(原因="无打印权限"),dict(主键="2"),dict(节点=[])]
        信息={"分项":[]}
        with ExitStack() as 环境:
            打印和审批(端,"A",self.单,信息,环境)
        端.存原件.assert_not_called()
        self.assertIn("网页副本未生成",信息["分项"][0]["原因"])
        self.assertEqual(信息["分项"][1]["类别"],"审批")
