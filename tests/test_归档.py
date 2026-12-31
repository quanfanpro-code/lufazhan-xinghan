import unittest
from 归档凭证附件 import 归档位置,归档凭证
class 测试(unittest.TestCase):
    def test_计划(self):
        assert 归档位置(True,True,True)=="原件ZIP"
        assert 归档位置(False,True,True)=="单独保留"
        assert 归档位置(True,True,False)=="单独保留"
