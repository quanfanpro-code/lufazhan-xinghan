import unittest
from unittest.mock import patch
from pathlib import Path
from openpyxl import Workbook,load_workbook
import 星瀚抽凭清单 as c
class 底稿(unittest.TestCase):
    def test_非标准(self):
        b=Workbook(); w=b.active;w.append(["用户清单"])
        w.append(["公司名称","日期","凭证字号"])
        for s in ["记字第00007号","记-00007"]:w.append(["示例","2026-12-02",s])
        w.row_dimensions[4].hidden=True
        with patch.object(c,"load_workbook",return_value=b),patch.object(Path,"is_file",return_value=True):
            t,m=c.读取抽凭清单(Path("A.xlsx"),默认={"账簿":"主账簿"})
        self.assertEqual(len(t),1)
        self.assertEqual(next(iter(m.values()))["行号"],[3,4])
        self.assertEqual(t[0]["凭证号"],"00007")
    def test_歧义(self):
        with self.assertRaises(ValueError): c.解析组织("公司",["甲公司","乙公司"])
        self.assertEqual(c.解析组织("甲",["甲公司","乙公司"]),"甲公司")
    def test_模板(self):
        w=load_workbook(Path(__file__).resolve().parents[1]/"assets/星瀚抽凭清单模板.xlsx")
        self.assertEqual(w.sheetnames,["抽凭清单","填写示例"])
        self.assertEqual(w.active["F2"].number_format,"@")
