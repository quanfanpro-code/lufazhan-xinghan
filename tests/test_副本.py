import unittest
from 星瀚抽凭清单 import 需要清单,回填抽凭清单
class 测试(unittest.TestCase):
    def test_计划(self):
        assert not 需要清单(False,1)
        assert 需要清单(False,2) and 需要清单(True,1)
