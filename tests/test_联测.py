"""只在指定验证目录新建样本，不需要真实登录。"""
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from types import SimpleNamespace
import unittest,os
from zipfile import ZipFile
from io import BytesIO
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font
from 附件转换 import 文字页
from 星瀚抽凭清单 import 读取抽凭清单,必需列
from 批量取件 import 运行批次,账,调度
from 断点恢复 import 从进度读取
from 凭证进度 import 原件库


class 流程(unittest.TestCase):
    @unittest.skipUnless(os.getenv("XH_TEST_DIR"),"请指定隔离测试目录")
    def test_中断行与未开始行分开回填(self):
        root=Path(os.environ["XH_TEST_DIR"])/uuid4().hex[:8]
        root.mkdir()
        p=root/"取件暂停.xlsx"
        b=Workbook()
        s=b.active
        s.append(必需列)
        for no in ["00001","00002","00001"]:
            s.append(["示例","主账簿","2026年1期","2026-01-01","记",no])
        b.save(p)
        ts,rows=读取抽凭清单(p)
        a=SimpleNamespace(入口="http://example.invalid/ierp/",抽凭清单=p,输出目录=root,仅整理=False,配置=None,借用会话=None)
        def 取(浏览,库):
            库.开始(dict(主键="T",日期="2026-01-01"))
            for 来源 in ("付款","费用"):
                库.存("附件",来源,"文件.txt",b"test",".txt")
            raise 账.批次中断("验收暂停")
        with patch.object(账,"会话"),patch("批量取件.一张",side_effect=取):
            self.assertEqual(运行批次(a,ts,rows),1)
        ws=load_workbook(next(root.glob("*下载情况.xlsx"))).active
        self.assertEqual([ws[f"P{i}"].value for i in (2,3,4)],["未下载完整","未执行","未下载完整"])
        self.assertIn("1 份",ws["R2"].value)
        self.assertIn("验收暂停",ws["R2"].value)
        self.assertIsNone(ws["S2"].hyperlink)
        self.assertEqual(len(原件库(root,ts[0],a.入口).文件),1)

    def test_顺序(self):
        a=[]
        def 取(t):
            a.append("取"+t["组织"])
            return t["组织"]!="0"
        调度([dict(组织=k,账簿="主") for k in "0312"],取,lambda t:a.append("整"+t["组织"]))
        self.assertEqual(a,["取0","取3","整3","取1","取2","整1","整2"])

    @unittest.skipUnless(os.getenv("XH_TEST_DIR"),"请指定隔离测试目录")
    def test_交付和恢复(self):
        root=Path(os.environ["XH_TEST_DIR"])/uuid4().hex[:8]
        root.mkdir(parents=True)
        p=root/"已抽样.xlsx"
        b=Workbook()
        s=b.active
        s.title="已选凭证"
        s.merge_cells("A1:D1")
        s["A1"]="抽样"
        s["A1"].font=Font(bold=True)
        s.append([*必需列,"原公式"])
        for 公司 in ["甲公司","甲公司","乙公司"]:
            s.append([公司,"主账簿","2026年1期","2026-01-01","记","00001","=1+1"])
        s["G3"].hyperlink="old.pdf"
        b.save(p)
        old=p.read_bytes()
        ts,rows=读取抽凭清单(p)
        a=SimpleNamespace(入口="http://example.invalid/ierp/",抽凭清单=p,输出目录=root,仅整理=False,配置=None,借用会话=None)
        def 取(浏览,库):
            库.开始(dict(主键="T",日期="2026-01-01"))
            data=文字页("单据",["示例"])
            for name in ["附件 A","附件 B"]:
                库.存("附件",name,"文件.pdf",data,".pdf")
            return dict(下载状态="已下载完整",分类=dict(附件="已取得"),异常=[])
        with patch.object(账,"会话"),patch("批量取件.一张",side_effect=取):
            self.assertEqual(运行批次(a,ts,rows),0)
        self.assertEqual(p.read_bytes(),old)
        out=next(root.glob("*下载情况.xlsx"))
        ws=load_workbook(out).active
        self.assertTrue(ws["A1"].font.bold)
        self.assertEqual(ws["G3"].hyperlink.target,"old.pdf")
        self.assertEqual(ws["G4"].value,"=1+1")
        self.assertEqual(ws["T3"].hyperlink.target,ws["T4"].hyperlink.target)
        self.assertNotEqual(ws["T3"].hyperlink.target,ws["T5"].hyperlink.target)
        from urllib.parse import unquote
        for row in range(3,6):
            self.assertTrue((root/unquote(ws["T"+str(row)].hyperlink.target)).is_file())
            self.assertTrue((root/unquote(ws["U"+str(row)].hyperlink.target)).is_dir())
        self.assertEqual(len(list(root.glob("*/*/*.zip"))),2)
        a.仅整理=True
        a.抽凭清单=None
        with patch.object(账,"会话",side_effect=AssertionError("离线不得联网")):
            self.assertEqual(运行批次(a,从进度读取(root,a.入口),None),0)
        self.assertEqual(len(list(root.glob("*/*/*.zip"))),2)
        self.assertEqual(len(next(iter(原件库(root,ts[0],a.入口).文件.values()))["来源组"]),2)
