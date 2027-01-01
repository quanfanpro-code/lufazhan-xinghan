"""用隔离数据确认默认续跑和定向补查的范围。"""
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
from uuid import uuid4
from 批量取件 import 运行批次, 账
from 附件转换 import 文字页
from 断点恢复 import 固定缺口, 恢复
from 审批打印 import 打印和审批
from 网页副本 import 核验副本文字


class 增量测试(unittest.TestCase):
    def setUp(self):
        self.单 = dict(类型="记账凭证",单号="00001",表单="gl_voucher",主键="1",索引=0,凭证=True)
        self.来源="记账凭证_00001"
        self.说明="系统明确提示当前账号无打印权限，已附网页副本（主要字段）"
        self.项=dict(类别="凭证",来源=self.来源,附件组=dict(网页副本=["gl_voucher","1","00001"]))
        self.结果=dict(下载状态="待核实",异常=[self.说明],分类=dict(附件="明确不存在",发票="明确不存在"),
             明细=dict(凭证=self.单,源单组=[],分项=[dict(来源=self.来源,类别="凭证",状态="待核实",原因=self.说明)]))

    def test_固定缺口与真实故障分开(self):
        k=Mock(上次=self.结果,文件={"a":{"来源组":[self.项]}},任务={},损坏=set(),警告=[],来源={"主键":"1"})
        k.上次["范围"]={}
        with patch("断点恢复.核验归档",return_value=True):
            self.assertEqual(恢复(k,False),"跳过")
            self.assertEqual(恢复(k,False,补查=True),"补取")
            with patch("断点恢复.核验归档",return_value=False):
                self.assertEqual(恢复(k,False),"仅整理")
            self.项["附件组"]["网页副本"][1]="2"
            self.assertEqual(恢复(k,False),"补取")
            self.项["附件组"]["网页副本"][1]="1"
            k.上次["明细"]["分项"].append(dict(类别="发票",状态="未下载完整",原因="超时"))
            self.assertFalse(固定缺口(k))
            self.assertEqual(恢复(k,False),"补取")

    def test_已有副本不再尝试无权打印(self):
        s=Mock(历史打印=[self.项],历史网页={self.来源:self.说明})
        s.辅助动作.return_value={"节点":[]}
        info={"分项":[]}
        打印和审批(s,"x",self.单,info)
        s.复用.assert_called_once_with(self.项)
        self.assertEqual([x.args[1] for x in s.辅助动作.call_args_list],["审批"])
        self.assertEqual(info["分项"][0]["状态"],"待核实")

    def test_检查漏字(self):
        b=文字页("网页副本",["00001","明细 共1行","序号 项目","1 已显示"])
        data=dict(字段=[],表格=[dict(标题="明细",列=["项目"],行=[["已显示"]])])
        核验副本文字(self.单,data,b)
        data["表格"][0]["行"].append(["漏掉的内容"])
        with self.assertRaisesRegex(ValueError,"未完整显示"):
            核验副本文字(self.单,data,b)

    @unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需隔离目录")
    def test_整批续跑零请求和单张补查(self):
        root=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        root.mkdir()
        a=SimpleNamespace(入口="http://example.invalid/ierp/",抽凭清单=None,输出目录=root,仅整理=False,配置=None,借用会话=None)
        t=dict(组织="甲",账簿="主",期间="2026年3期",凭证类型="记",凭证号="00001",附件="关联附件",下载原件=True,起日="2026-03-05",止日="2026-03-05")
        ts=[t,dict(t,凭证号="00002")]
        calls=[]
        def take(s,k):
            n=k.任务["凭证号"]
            calls.append(n)
            k.开始(dict(主键="1",日期="2026-03-05"))
            k.存("凭证","记账凭证_"+n,"副本.pdf",文字页("网页副本",[n]),".pdf",dict(网页副本=["gl_voucher","1",n]))
            import copy
            r=copy.deepcopy(self.结果)
            r["明细"]["凭证"]["单号"]=n
            r["明细"]["分项"][0]["来源"]="记账凭证_"+n
            return r
        with patch.object(账,"会话"),patch("批量取件.一张",side_effect=take):
            运行批次(a,ts,None)
        self.assertEqual(calls,["00001","00002"])
        calls.clear()
        with patch.object(账,"会话",side_effect=AssertionError("不应访问网页")):
            运行批次(a,ts,None)
            a.仅核验=True
            before=set(root.rglob("*"))
            self.assertEqual(运行批次(a,ts,None),0)
            self.assertEqual(before,set(root.rglob("*")))
            a.仅核验=False
        a.补查凭证=["00002"]
        with patch.object(账,"会话"),patch("批量取件.一张",side_effect=take):
            运行批次(a,ts,None)
            self.assertEqual(calls,["00002"])
            with self.assertRaisesRegex(ValueError,"重号"):
                运行批次(a,ts+[dict(ts[-1],组织="乙")],None)
        self.assertEqual(len(list(root.glob("*/*00001号/*.pdf"))),1)
        self.assertEqual(len(list(root.glob("*/*00002号/*.pdf"))),2)
