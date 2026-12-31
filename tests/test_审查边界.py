import unittest
from 取件状态 import 统计
from unittest.mock import patch
from pathlib import Path
from 星瀚抽凭清单 import 读取抽凭清单
from openpyxl import Workbook
from 关联附件 import 账


class 边界(unittest.TestCase):
    def test_识别已有底稿(self):
        b=Workbook()
        w=b.active
        w.append(["日期","凭证字号"])
        w.append(["2026/3/1","记-00005"])
        with patch("星瀚抽凭清单.load_workbook",return_value=b),patch.object(Path,"is_file",return_value=True):
            t,_=读取抽凭清单("底稿.xlsx",{"组织":"示例","账簿":"主"})
            self.assertEqual(t[0]["起日"],"2026-03-01")

    def test_审批完整性(self):
        import 审批打印
        class 接口:
            def 辅助动作(self,k,a,**kw):
                if a=="预览":return dict(大小=5,已覆盖节点=["n"])
                return dict(节点=[dict(编号="n",节点="同意",时间="2026-01-01",结果="通过",人员="甲",意见="")])
            def 存原件(self,*a):self.类别.append(a[0])
        s=接口()
        s.类别=[]
        info={"分项":[]}
        with patch("审批打印.收包",return_value=b"dummy"),patch.object(账,"校验归档PDF"):
            审批打印.打印和审批(s,"t",dict(类型="单",单号="001",索引=0,凭证=False),info)
        self.assertEqual(s.类别,["单据"])
        self.assertEqual(info["分项"][-1]["状态"],"已取得")

    def test_已知单据没有下载(self):
        分项=[dict(类别=k,状态="已取得") for k in ("凭证","附件","回单","发票","审批")]
        r=统计(dict(分项=分项,缺口=["报销单 A 未核实源单"],源单组=[],凭证={"附件":[]}))
        self.assertEqual(r["下载状态"],"未下载完整")

    def test_初始化不误触发(self):
        ps=Path("scripts/检查运行环境.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("重新检查",ps)
        self.assertNotIn("7-Zip",ps)
