"""把已核对的凭证原件、发票票面和合并阅读件按凭证身份归档。"""
import argparse
from pathlib import Path
import re
from shutil import copyfile
from tempfile import TemporaryDirectory


def 文件名字段(文字):
    文字 = 文字.strip()
    if not 文字:
        raise ValueError("归档所需的公司、凭证字号或账簿名称为空")
    替换 = str.maketrans('<>:"/\\|?*', '＜＞：＂／＼｜？＊')
    return re.sub(r"[\x00-\x1f]", "＿", 文字.translate(替换))


def 两位正数(值, 字段):
    if not re.fullmatch(r"[0-9]+", 值) or int(值) == 0:
        raise ValueError(f"{字段}须为正整数，收到「{值}」")
    return f"{int(值):02d}"


def 归档(目录, 公司, 年份, 期间, 凭证字号, 项目, 来源, 账簿=None, 发票号=None):
    if not re.fullmatch(r"[0-9]{4}", 年份) or 年份 == "0000":
        raise ValueError("请提供凭证所属的四位会计年份")
    字段 = [文件名字段(公司), 年份 + "年", "第" + 两位正数(期间, "会计期间") + "期",
          文件名字段(凭证字号)]
    if 账簿 is not None:
        字段.append(文件名字段(账簿))
    前缀 = "_".join(字段)
    来源 = [Path(文件) for 文件 in 来源]
    if 项目 in ("合并", "发票票面"):
        from merge_attachments import merge_to_pdf

        if 项目 == "发票票面":
            if not 发票号 or not 发票号.strip():
                raise ValueError("保存发票票面须填写已核对的票号")
            后缀 = "_发票票面_" + 文件名字段(发票号)
        else:
            后缀 = "_合并阅读件"
        目标 = Path(目录) / (前缀 + 后缀 + ".pdf")
        merge_to_pdf(来源, 目标)
        return 目标

    序号 = 两位正数(项目, "附件序号")
    if len(来源) != 1:
        raise ValueError("每个附件序号对应一份已核对的原件")
    原件 = 来源[0]
    if not re.fullmatch(r"\.[A-Za-z0-9]+", 原件.suffix):
        raise ValueError("请按已核实的文件格式为下载副本补上扩展名")
    if not 原件.is_file() or not 原件.stat().st_size:
        raise ValueError(f"缺少可归档的原件或文件为空：{原件}")
    目标 = Path(目录) / (前缀 + "_附件" + 序号 + 原件.suffix.lower())
    if 目标.exists():
        raise FileExistsError(f"已有同名附件，请核对归档清单：{目标}")
    目标.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=目标.parent) as 临时目录:
        暂存 = Path(临时目录) / "原件"
        copyfile(原件, 暂存)
        # 同卷暂存后一次发布。Windows 在另一个任务抢先写入同名文件时会拒绝替换。
        暂存.rename(目标)
    return 目标


def 归档位置(完整覆盖,阅读件有效,包校验通过):
    return "原件ZIP" if 完整覆盖 and 阅读件有效 and 包校验通过 else "单独保留"


def 新路径(p):
    i=1
    while p.exists():
        i+=1
        p=p.with_name(re.sub(r"__版本\d+$","",p.stem)+f"__版本{i}"+p.suffix)
    return p


def 归档凭证(任务,资料,输出目录,工作=None,说明=()):
    from 阅读件 import 生成阅读件
    from 关联附件 import 账
    from hashlib import sha256
    from zipfile import ZipFile,ZIP_DEFLATED
    根=Path(输出目录).resolve()
    目录=账.凭证归档目录(根,任务)
    目录.mkdir(parents=True,exist_ok=True)
    年,月=任务["期间"][:-1].split("年")
    前缀=f'{文件名字段(任务["组织"])}_{年}年_第{两位正数(月,"期间")}期_{账.凭证字号(任务)}'
    if 任务.get("文件名含账簿"):
        前缀+="_"+文件名字段(任务["账簿"])
    顺序={}
    for x in 资料:
        if x["类别"] in {"凭证","单据","审批"}:
            顺序.setdefault(x["来源"],len(顺序))
    def 序(x):
        k=x["类别"]
        return ({"凭证":0,"单据":0,"审批":0,"发票":2,"回单":3,"附件":4}[k],顺序.get(x["来源"],0) if k in ("凭证","单据","审批") else 0,k=="审批")
    rows=[]
    附件序=0
    for i,x in enumerate(sorted(资料,key=序),1):
        p=根/x["文件"]
        if not p.resolve().is_relative_to(根):
            raise ValueError("原件路径异常")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=x["摘要"]:
            raise ValueError("原件发生变化")
        类=x["类别"]
        简名=("发票票面_" if 类=="发票" else 类+"_")+文件名字段(x["来源"])[:44]
        if 类 in ("凭证","单据") and (x.get("附件组") or {}).get("网页副本"):
            简名+="_网页副本"
        附件序+=int(类=="附件")
        后缀=f"附件{附件序:02}" if 类=="附件" else f"{简名}_{i:02}"
        rows.append(dict(x,内容=b,归档名=前缀+"_"+后缀+p.suffix))
    pdf=新路径(目录/(前缀+"_合并阅读件.pdf"))
    try:
        结果=生成阅读件(rows,pdf,前缀,工作,说明)
    except Exception as e:
        结果=dict(页数=0,覆盖=[],未合并=["阅读件生成失败 "+type(e).__name__],合并状态="未合并")
    成果={}
    def 登记(p):
        rel=p.relative_to(根).as_posix()
        成果[rel]=sha256(p.read_bytes()).hexdigest()
        return rel
    结果.update(目录=目录.relative_to(根).as_posix(),成果=成果,阅读件=登记(pdf) if 结果["页数"] else "")
    包=新路径(目录/(前缀+"_原件.zip"))
    好=False
    if 结果["覆盖"]:
        try:
            with ZipFile(包,"x",compression=ZIP_DEFLATED) as z:
                for x in rows:
                    if x["摘要"] in 结果["覆盖"]:
                        z.writestr(x["归档名"],x["内容"])
            with ZipFile(包) as z:
                if sorted(sha256(z.read(f)).hexdigest() for f in z.infolist())!=sorted(结果["覆盖"]):
                    raise ValueError("压缩包校验未通过")
            结果["原件包"]=登记(包)
            好=True
        except Exception:
            结果["未合并"].append("原件包未核验通过，全部原件另存")
            结果["合并状态"]="不完整"
    结果["对应"]={}
    for x in rows:
        if 归档位置(x["摘要"] in 结果["覆盖"],结果["页数"],好)=="单独保留":
            p=新路径(目录/x["归档名"])
            with p.open("xb") as f:
                f.write(x["内容"])
            if 成果.get(登记(p))!=x["摘要"]:
                raise OSError("单独原件未通过校验")
            名=p.name
        else:
            名=x["归档名"]
        结果["对应"][x["摘要"]]=名
    return 结果


if __name__ == "__main__":
    解析 = argparse.ArgumentParser(description=__doc__)
    for 名称 in ("目录", "公司", "年份", "期间", "凭证字号"):
        解析.add_argument(名称)
    解析.add_argument("项目", help="原件填清单序号，生成阅读件填“合并”，保存票面填“发票票面”")
    解析.add_argument("来源", nargs="+", help="已核对的下载副本，合并时按清单顺序传入")
    解析.add_argument("--账簿", help="多账簿同号时填写经核对的账簿全称")
    解析.add_argument("--发票号", help="保存发票票面时填写已核对的完整票号")
    try:
        print(归档(**vars(解析.parse_args())))
    except (OSError, ValueError) as 错误:
        解析.exit(1, f"归档失败。{错误}\n")
