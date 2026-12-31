"""验证抽凭清单去重和右侧附件独立统计。"""
from pathlib import Path
import sys, unittest
from unittest.mock import patch
from openpyxl import Workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import 星瀚抽凭清单 as 抽凭


class 抽凭测试(unittest.TestCase):
    def test_同号按账簿区分(self):
        b=Workbook()
        w=b.active
        w.append(抽凭.必需列)
        for 账簿 in ("主账簿","主账簿","副账簿"):
            w.append(["示例公司",账簿,"2025年03期","2025-03-15","记",5])
            w.cell(w.max_row,6).number_format="00000"
        with patch.object(抽凭,"load_workbook",return_value=b):
            tasks,rows=self.读取(b)
        self.assertEqual([(t["附件"],t["凭证号"]) for t in tasks],[("关联附件","00005")]*2)
        self.assertEqual([r["行号"] for r in rows.values()],[[2,3],[4]])
        self.assertTrue(all(t["文件名含账簿"] for t in tasks))

    @staticmethod
    def 读取(b):
        with patch.object(Path,"is_file",return_value=True):
            return 抽凭.读取抽凭清单(Path("示例.xlsx"))

    def test_发票不能替代关联附件(self):
        self.assertEqual(抽凭._凭证下载情况({"发票":{"状态":"网页明确无附件"}},Path(".")),"未下载")
        self.assertEqual(抽凭._凭证下载情况({"关联附件":{"状态":"网页明确无附件"}},Path(".")),"该凭证无附件")
        self.assertEqual(抽凭._凭证下载情况({"关联附件":{"状态":"失败"}},Path(".")),"未下载")
