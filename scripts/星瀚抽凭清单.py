"""读取 Excel 抽凭清单，在输出目录另存关联附件结果，保留原簿。"""
import csv
import json
import re
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from openpyxl import load_workbook

必需列 = ("核算组织", "账簿类型", "期间", "记账日期", "凭证类型", "凭证号")
凭证状态集 = ("暂存", "已提交", "已审核", "已作废")
清单工作表名 = "抽凭清单"
任务清单文件名 = "星瀚任务清单.jsonl"


def _入口文本(入口):
    u = urlsplit(入口)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("业务入口须是已确认的星瀚业务根地址")
    默认端口 = {"https": 443, "http": 80}.get(u.scheme)
    端口 = f":{u.port}" if u.port is not None and u.port != 默认端口 else ""
    主机 = f"[{u.hostname}]" if ":" in u.hostname else u.hostname
    return f"{u.scheme}://{主机}{端口}"


def _身份键(组织, 账簿, 期间, 类型, 凭证号, 起日, 止日):
    return json.dumps([组织, 账簿, 期间, 类型, 凭证号, 起日, 止日],
                      ensure_ascii=False, separators=(",", ":"))


def _期间标准化(文本, 行号):
    匹配 = re.fullmatch(r"([1-9][0-9]{3})年(?:第)?(0*[1-9][0-9]?)期", 文本)
    if not 匹配:
        raise ValueError(f"抽凭清单第 {行号} 行的期间应写成对应的会计年份和期数，如 2026年5期")
    return f"{匹配[1]}年{int(匹配[2])}期"


def _日期标准化(单元格, 行号):
    值 = 单元格.value
    if isinstance(值, datetime) or isinstance(值, date):
        return 值.strftime("%Y-%m-%d")
    if isinstance(值,str):
        v=值.strip().replace("/","-").replace(".","-").replace("年","-").replace("月","-").removesuffix("日")
        try:
            return datetime.strptime(v,"%Y-%m-%d").date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"抽凭清单第 {行号} 行的记账日期须为 Excel 日期或年-月-日文本")


def _文本值(单元格, 列名, 行号):
    值 = 单元格.value
    if 值 is None or (isinstance(值, str) and not 值.strip()):
        raise ValueError(f"抽凭清单第 {行号} 行缺少{列名}")
    if not isinstance(值, str):
        raise ValueError(f"抽凭清单第 {行号} 行的{列名}须为文本")
    return 值.strip()


def _凭证号标准化(单元格, 行号):
    """文本原样保留前导零；纯数字且显示格式为全零格式时按格式补足，不凭空补位。"""
    值 = 单元格.value
    if 值 is None or (isinstance(值, str) and not 值.strip()):
        raise ValueError(f"抽凭清单第 {行号} 行缺少凭证号")
    if isinstance(值, str):
        return 值.strip()
    if isinstance(值, (int, float)) and not isinstance(值, bool) and float(值).is_integer():
        格式 = 单元格.number_format
        if isinstance(格式, str):
            零 = re.fullmatch(r"0+", 格式)
            if 零:
                return f"{int(值):0{len(零[0])}d}"
        return str(int(值))
    raise ValueError(f"抽凭清单第 {行号} 行的凭证号须为文本或整数")


def 解析组织(简称,名单):
    if 简称 in 名单:
        return 简称
    命中={x for x in 名单 if 简称 and 简称 in x}
    if len(命中)!=1:
        raise ValueError(f"组织「{简称}」未唯一匹配，请补充全称")
    return 命中.pop()


def 拆分字号(文本):
    m=re.fullmatch(r"(.+?)(?:字)?(?:第|[-－—])?(\d+)号?",re.sub(r"\s+","",文本))
    if not m or not m[1].strip("-第") or m[1].isdigit():
        raise ValueError("凭证字号无法明确拆分")
    return m[1],m[2]


def 定位表头(簿,工作表=None):
    别名={"公司名称":"核算组织","单位名称":"核算组织","组织":"核算组织","账簿":"账簿类型","会计期间":"期间",
          "日期":"记账日期","凭证日期":"记账日期","凭证字":"凭证类型","凭证号码":"凭证号","凭证字/号":"凭证字号"}
    候选=[]
    for 表 in 簿.worksheets:
        if (工作表 and 表.title!=工作表) or 表.title=="填写示例":
            continue
        上行={}
        for i,行 in enumerate(表.iter_rows(max_row=min(表.max_row,40)),1):
            表头={}
            for j,c in enumerate(行,1):
                k=re.sub(r"\s+","",str(c.value or ""))
                k=别名.get(k,k)
                if k in (*必需列,"凭证字号","状态"):
                    if k in 表头:
                        raise ValueError(f"{表.title}第{i}行出现重复字段{k}")
                    表头[k]=j
            if "凭证字号" in 表头 or "凭证号" in 表头:
                for k,col in 上行.items():
                    if k not in 表头 and col not in 表头.values() and 行[col-1].value is None:
                        表头[k]=col
                候选.append((表,表头,i))
                break
            上行=表头
    if len(候选)!=1:
        raise ValueError("找不到唯一清单，请明确工作表")
    return 候选[0]


def 读取抽凭清单(路径,默认=None,工作表=None):
    """按凭证完整身份去重，保留每张凭证在原清单里的行号。"""
    路径 = Path(路径)
    if 路径.suffix.lower() in (".json", ".jsonl"):
        raise ValueError(f"{路径.name} 是 JSON 任务清单，不属于 Excel 抽凭清单；"
                         f"旧 JSON 清单请直接交给固定入口处理，不受本模块影响")
    if 路径.suffix.lower() not in (".xlsx", ".xlsm"):
        raise ValueError(f"抽凭清单须是 .xlsx 工作簿，收到的是 {路径.name}")
    if not 路径.is_file():
        raise ValueError(f"找不到抽凭清单：{路径}")
    簿 = load_workbook(路径, keep_vba=路径.suffix.lower() == ".xlsm")
    try:
        表,表头,首行=定位表头(簿,工作表)
        默认=默认 or {}
        任务列表 = []
        回填映射 = {}
        状态集={}
        账簿集 = set()
        for 行号, 行 in enumerate(表.iter_rows(min_row=首行+1),首行+1):
            def 格(k):
                return 行[表头[k]-1] if k in 表头 else None
            def 取(k,备选=""):
                c=格(k)
                if c is None or c.value is None:
                    return 备选
                return _文本值(c, k, 行号)
            if all(行[i-1].value is None for i in 表头.values()):
                continue
            组织=取("核算组织",默认.get("组织"))
            if 默认.get("组织名单"):
                组织=解析组织(组织,默认["组织名单"])
            账簿=取("账簿类型",默认.get("账簿"))
            if not 组织 or not 账簿:
                raise ValueError(f"第{行号}行需要唯一的组织及账簿")
            记账日=_日期标准化(格("记账日期"),行号) if 格("记账日期") and 格("记账日期").value not in (None,"") else 默认.get("记账日期")
            期间=_期间标准化(取("期间",默认.get("期间") or (记账日[:4]+"年"+记账日[5:7]+"期" if 记账日 else "")),行号)
            from 取件入口 import 日期范围
            起日,止日=日期范围(期间,记账日)
            类型=取("凭证类型",默认.get("凭证类型"))
            if 取("凭证字号"):
                字,凭证号=拆分字号(取("凭证字号"))
                if 类型 and 类型!=字 or 格("凭证号") and 格("凭证号").value is not None and _凭证号标准化(格("凭证号"),行号)!=凭证号:
                    raise ValueError(f"第{行号}行字号矛盾")
                类型=字
            else:
                if not 类型 or not 格("凭证号"):
                    raise ValueError(f"第{行号}行凭证类型或凭证号缺失")
                凭证号=_凭证号标准化(格("凭证号"),行号)
            状态值 = None
            if "状态" in 表头:
                原始状态 = 行[表头["状态"] - 1].value
                if isinstance(原始状态, str) and 原始状态.strip() in 凭证状态集:
                    状态值 = 原始状态.strip()
            键 = _身份键(组织, 账簿, 期间, 类型, 凭证号, 起日, 止日)
            if 键 in 状态集 and 状态值!=状态集[键]:
                raise ValueError(f"第{行号}行同一凭证状态冲突，请核对")
            状态集[键]=状态值
            if 键 not in 回填映射:
                回填映射[键] = {"行号": [], "工作表":表.title,"表头行":首行,"组织": 组织, "账簿": 账簿, "期间": 期间,
                              "凭证类型": 类型, "凭证号": 凭证号, "起日": 起日, "止日": 止日}
                账簿集.add(账簿)
                任务 = {k:v for k,v in 回填映射[键].items() if k not in ("行号","工作表","表头行")}
                任务.update(功能="凭证", 附件="关联附件", 下载原件=True)
                if 状态值:
                    任务["状态"] = 状态值
                任务列表.append(任务)
            回填映射[键]["行号"].append(行号)
        if len(账簿集) > 1:
            for 任务 in 任务列表:
                任务["文件名含账簿"] = True
        return 任务列表, 回填映射
    finally:
        簿.close()


def _文件可信(项, 输出目录):
    """归档部件须位于指定输出目录内，实际文件存在且字节摘要与登记一致。"""
    if not isinstance(项, dict):
        return False
    文件, 摘要 = 项.get("文件"), 项.get("摘要")
    if not isinstance(文件, str) or not isinstance(摘要, str) or not 文件:
        return False
    try:
        路径 = Path(文件)
        if not 路径.is_absolute() or not 路径.resolve().is_relative_to(Path(输出目录).resolve()):
            return False
        return 路径.is_file() and sha256(路径.read_bytes()).hexdigest() == 摘要
    except OSError:
        return False


def _凭证下载情况(类别记录, 输出目录):
    记录 = 类别记录.get("关联附件", {})
    if 记录.get("状态") == "网页明确无附件":
        return "该凭证无附件"
    项们 = 记录.get("原件清单", [])
    成功 = sum(_文件可信(项, 输出目录) for 项 in 项们)
    if not 成功:
        return "未下载"
    if 成功 == len(项们) and 记录.get("状态") == "已归档且完整":
        return "已下载"
    return "未下载完整"


def 需要清单(给了工作簿,凭证数):
    return bool(给了工作簿 or 凭证数>1)


def 回填抽凭清单(路径,回填映射,输出目录,*,入口=None,结果=None):
    from 清单副本 import 生成副本
    from 凭证进度 import 原件库
    from 关联附件 import 账
    行组={}
    表名,首行="抽凭清单",1
    if 路径:
        for t in 回填映射.values():
            表名,首行=t["工作表"],t["表头行"]
            键=tuple(账.凭证身份(入口,t))
            r=结果[键] if 结果 else 原件库(输出目录,t,入口).上次
            for n in t["行号"]:
                行组[n]=r or dict(范围=t,下载状态="未执行",合并状态="未执行",异常=["未执行"])
    else:
        行组=dict(enumerate(结果.values(),2))
    return 生成副本(路径,行组,Path(输出目录),表名,首行)
