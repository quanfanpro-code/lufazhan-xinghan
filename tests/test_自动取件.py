"""只使用隔离目录或内存样本，禁止访问真实站点。"""
import json,os,unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
from uuid import uuid4
from zipfile import ZipFile
from openpyxl import Workbook,load_workbook
import 星瀚查账 as 账
from 取件入口 import 站点根地址,按字号取件,确认站点
from 批量取件 import 运行批次
from 星瀚抽凭清单 import 读取抽凭清单
from 断点恢复 import 读取批次
from 凭证进度 import 原件库
from 单据资料 import 发票原件
from 附件转换 import 文字页
from 网页副本 import 核验副本文字
from 交付打包 import 核对交付包


class 规则(unittest.TestCase):
    def test_首页和直接指定(self):
        self.assertEqual(站点根地址("https://example.invalid/ierp/?formId=home_page#x"),"https://example.invalid/ierp/")
        for url in ["https://a@b/ierp/","https://example.invalid/ierp/other"]:
            with self.assertRaises(ValueError):站点根地址(url)
        a,b=按字号取件(dict(组织="甲",账簿="主",期间="2024年2期"),["记00011号","记字第00013号"])
        self.assertEqual(账.校验任务(a)["止日"],"2024-02-29")
        self.assertEqual(b["凭证号"],"00013")
        with self.assertRaises(ValueError):按字号取件(dict(期间="2024年13期"),["记00011号"])

    def test_重复内容不能顶替漏行(self):
        单=dict(单号="00001")
        数据=dict(字段=[],表格=[dict(标题="明细",列=["项目","金额"],行=[["甲","1.00"]]*2)])
        b=文字页("网页副本",["00001","明细共2行","序号项目金额","1甲1.00","另一表","2甲1.00"])
        with self.assertRaises(ValueError):核验副本文字(单,数据,b)

    def test_截断先查全段再取唯一日期(self):
        t=dict(功能="凭证",起日="2026-03-01",止日="2026-03-04",附件="关联附件")
        def seg(s,x,*args,只定位=False):
            if x==t:raise 账.列表截断("超限")
            if 只定位:return dict(日期=None if x["起日"]==t["起日"] else "2026-03-03")
            self.assertEqual(x["起日"],x["止日"])
            return dict(关联信息=dict(日期=x["起日"]))
        with patch.object(账,"执行单段",side_effect=seg) as f:
            self.assertEqual(账.执行一项(Mock(现有=False),t)["定位日期"],"2026-03-03")
            self.assertEqual(f.call_count,4)
        with patch.object(账,"执行单段",side_effect=[账.列表截断(),dict(日期="2026-03-01"),dict(日期="2026-03-04")]):
            with self.assertRaisesRegex(ValueError,"多个日期"):账.执行一项(Mock(现有=False),t)
        with patch.object(账,"执行单段",side_effect=账.列表截断()):
            with self.assertRaisesRegex(ValueError,"单日"):账.执行一项(Mock(现有=False),t)


@unittest.skipUnless(os.getenv("XH_TEST_DIR"),"需要隔离目录")
class 隔离(unittest.TestCase):
    def setUp(self):
        self.d=Path(os.environ["XH_TEST_DIR"])/uuid4().hex
        self.d.mkdir()
        self.a=SimpleNamespace(入口="https://example.invalid/ierp/",抽凭清单=None,输出目录=self.d,仅整理=False,
            配置=None,借用会话=None,仅核验=False,补查行=None)
    def test_站点不覆盖(self):
        f=self.d/"site.txt"
        确认站点(f,self.a.入口+"?a=1",True)
        with self.assertRaises(ValueError):确认站点(f,"https://other.invalid/ierp/",True)
        self.assertEqual(f.read_text(encoding="utf8").strip(),self.a.入口)

    def test_按票恢复含多文件(self):
        t=按字号取件(dict(组织="甲",账簿="主",记账日期="2026-02-01"),["记001号"])[0]
        def new():
            k=原件库(self.d,t,self.a.入口)
            k.开始(dict(主键="1",日期=t["起日"]))
            return k
        k=new()
        calls=[]
        def download(c,act,**kw):
            if act=="读取发票清单":
                return dict(模式="rim",票号=["1","2"],文件清单={"1":["A.pdf"],"2":["B.pdf","C.pdf"]})
            if act=="关闭票面":return {}
            num=kw["票号"]
            calls.append((num,kw["文件序号"]))
            if len(calls)==3:raise 账.批次中断("暂停")
            return dict(大小=len(data),数量=int(num))
        data=文字页("发票",["文件"])
        def run(k):
            s=SimpleNamespace(存原件=k.存,复用整票=k.复用整票,登记整票=k.登记整票,等待辅助=download)
            with patch.object(账,"读取票面分片",return_value=[data]):return 发票原件(s,None)
        with self.assertRaises(账.批次中断):run(k)
        new()
        self.assertEqual(len(run(new())),3)
        self.assertEqual(calls,[("1",0),("2",0),("2",1),("2",0),("2",1)])
        k=new()
        self.assertFalse(k.复用整票("1",["改名.pdf"]))
        self.assertEqual(len(k.复用整票("2",["B.pdf","C.pdf"])),2)

    def test_按原行补查与打包(self):
        b=Workbook();w=b.active
        w.append(["公司名称","账簿","会计期间","凭证字号"])
        for org in ["甲","甲","乙"]:w.append([org,"主","2026年2期","记00001"])
        p=self.d/"原抽样.xlsx";b.save(p)
        a=self.a;a.抽凭清单=p
        ts,m=读取抽凭清单(p)
        self.assertEqual(ts[0]["止日"],"2026-02-28")
        calls=[]
        def take(s,k):
            calls.append(k.任务["组织"])
            k.开始(dict(主键="a",日期="2026-02-01"))
            k.存("附件","示例","样本.pdf",文字页("附件",["测试"]),".pdf")
            return dict(下载状态="已下载完整",分类={"附件":"已取得"},异常=[])
        with patch.object(账,"会话"),patch("批量取件.一张",side_effect=take):
            运行批次(a,ts,m)
            a.抽凭清单=None
            a.补查行=[4]
            运行批次(a,*读取批次(a))
        self.assertEqual(calls,["甲","乙","乙"])
        a.补查行=None
        a.续跑=True
        读取批次(a)
        self.assertEqual(a.补查行,[4])
        a.续跑=False
        self.assertEqual(a.抽凭清单,p.resolve())
        a.抽凭清单=None;a.补查行=None;a.仅打包=True
        (self.d/"站点.local.txt").write_text("不要带出",encoding="utf8")
        with patch.object(账,"会话",side_effect=AssertionError("不可联网")):
            self.assertEqual(运行批次(a,*读取批次(a)),0)
        zpath=self.d/"抽凭资料交付.zip"
        self.assertEqual(核对交付包(zpath),6)
        with ZipFile(zpath)as z:
            self.assertFalse(any("进度" in x or "站点" in x or "原抽样.xlsx"==x for x in z.namelist()))
            name,=[x for x in z.namelist() if x.endswith(".xlsx")]
            ws=load_workbook(BytesIO(z.read(name))).active
            self.assertEqual(ws.max_row,4)
            from urllib.parse import unquote
            for i in range(2,5):
                self.assertIn(unquote(ws.cell(i,ws.max_column-1).hyperlink.target),z.namelist())
        with patch("断点恢复.文件有效",return_value=False):
            with self.assertRaisesRegex(ValueError,"原清单"):读取批次(a)
