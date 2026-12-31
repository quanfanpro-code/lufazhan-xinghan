"""在工作簿副本的目标页追加结果，保留既有公式、样式和扩展命名空间。"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from urllib.parse import quote
from posixpath import normpath,join,dirname,basename
from hashlib import sha256
from lxml import etree as et
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter as 字母
from 归档凭证附件 import 新路径
from 取件状态 import 类别组
import re

列=["凭证身份",*类别组,"关联单数","附件数","下载状态","合并状态","异常说明","打开合并 PDF","打开文件夹"]
栏宽=[43,16,16,16,16,16,16,12,10,16,14,52,18,16]
R="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
S="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
P="{http://schemas.openxmlformats.org/package/2006/relationships}"
关系=R[1:-1]+"/hyperlink"


def 生成副本(路径,行组,根,表名,首行):
    自动=not 路径
    源=Path(路径) if 路径 else Path(__file__).resolve().parents[1]/"assets/星瀚抽凭清单模板.xlsx"
    目标=新路径(根/(("抽凭清单" if 自动 else 源.stem)+"_下载情况"+源.suffix))
    摘要=sha256(源.read_bytes()).digest()
    原=load_workbook(源,read_only=True)
    try:
        当前=原[表名]
        最末=当前.max_column
        末行=max(当前.max_row,max(行组))
        表名组=原.sheetnames
    finally:
        原.close()
    if 最末+len(列)>16384:
        raise ValueError("工作表无剩余列")
    def parse(b):
        return et.fromstring(b,et.XMLParser(resolve_entities=False,no_network=True))
    def xml(x):
        return et.tostring(x,encoding="UTF-8",xml_declaration=True)
    with ZipFile(源) as z:
        表=next(x for x in parse(z.read("xl/workbook.xml")).iter(S+"sheet") if x.get("name")==表名)
        路=next(x.get("Target") for x in parse(z.read("xl/_rels/workbook.xml.rels")) if x.get("Id")==表.get(R+"id"))
        part=normpath(join("xl",路)).lstrip("/")
        rel=join(dirname(part),"_rels",basename(part)+".rels")
        sheet=parse(z.read(part))
        rs=parse(z.read(rel)) if rel in z.namelist() else et.Element(P+"Relationships",nsmap={None:P[1:-1]})
        data=sheet.find(S+"sheetData")
        cols=sheet.find(S+"cols")
        if cols is None:
            cols=et.Element(S+"cols")
            data.addprevious(cols)
        for i,w in enumerate(栏宽,最末+1):
            et.SubElement(cols,S+"col",min=str(i),max=str(i),width=str(w),customWidth="1")
        dim=sheet.find(S+"dimension")
        if dim is not None:
            dim.set("ref","A1:"+字母(最末+len(列))+str(末行))
        links=sheet.find(S+"hyperlinks")
        ids={x.get("Id") for x in rs}
        byrow={int(x.get("r")):x for x in data.findall(S+"row")}
        def 写(row,c,v,link=None):
            nonlocal links
            ref=字母(c)+row.get("r")
            cell=row.find(S+"c[@r='"+ref+"']")
            if cell is None:
                cell=et.SubElement(row,S+"c",r=ref)
            cell.set("t","inlineStr")
            text=et.SubElement(et.SubElement(cell,S+"is"),S+"t")
            text.text=re.sub(r"[\x00-\x08\x0b-\x1f]"," ",str(v))[:32767]
            if not link:
                return
            path=(根/link).resolve()
            if not path.is_relative_to(根.resolve()) or not path.exists():
                text.text="目标缺失"
                return
            if links is None:
                links=et.Element(S+"hyperlinks")
                after={"printOptions","pageMargins","pageSetup","headerFooter","rowBreaks","colBreaks","customProperties","cellWatches","ignoredErrors","smartTags","drawing","legacyDrawing","legacyDrawingHF","picture","oleObjects","controls","webPublishItems","tableParts","extLst"}
                sheet.insert(next((i for i,x in enumerate(sheet) if et.QName(x).localname in after),len(sheet)),links)
            rid="xh"+ref
            while rid in ids:
                rid+="x"
            ids.add(rid)
            et.SubElement(rs,P+"Relationship",Id=rid,Type=关系,Target=quote(path.relative_to(根.resolve()).as_posix(),safe="/"),TargetMode="External")
            et.SubElement(links,S+"hyperlink",ref=ref,attrib={R+"id":rid})
        for i,k in enumerate(列,最末+1):
            写(byrow[首行],i,k)
        for n,r in sorted(行组.items()):
            if n not in byrow:
                byrow[n]=et.SubElement(data,S+"row",r=str(n))
            row=byrow[n]
            row.attrib.pop("spans",None)
            t=r["范围"]
            身份=[t["组织"],t["账簿"],t["期间"],r.get("明细",{}).get("日期") or (t.get("起日","") if t.get("起日")==t.get("止日") else ""),t["凭证类型"],t["凭证号"]]
            if 自动:
                for c,v in enumerate(身份,1):
                    写(row,c,v)
            d={**r,**r.get("分类",{}),"凭证身份":" / ".join(身份),"异常说明":" | ".join(r["异常"]+r.get("未合并",[]))}
            for i,k in enumerate(列,最末+1):
                if k in 列[-2:]:
                    path=r.get("阅读件" if k==列[-2] else "目录")
                    写(row,i,k if path else "未生成",path)
                else:
                    写(row,i,d.get(k,"未核实"))
        替换={part:xml(sheet)}
        if len(rs):
            替换[rel]=xml(rs)
        with ZipFile(目标,"x",compression=ZIP_DEFLATED) as out:
            for x in z.infolist():
                out.writestr(x,替换.pop(x.filename,None) or z.read(x))
            for name,b in 替换.items():
                out.writestr(name,b)
    if sha256(源.read_bytes()).digest()!=摘要:
        raise ValueError("原始工作簿在运行期间发生变化")
    wb=load_workbook(目标)
    try:
        if wb.sheetnames!=表名组:
            raise ValueError("结果工作表不一致")
        from urllib.parse import unquote
        for n,r in 行组.items():
            for k in ("下载状态","合并状态"):
                if wb[表名].cell(n,最末+列.index(k)+1).value!=r.get(k,"未核实"):
                    raise ValueError(f"第{n}行{k}回读不一致")
            for i,k in enumerate(("阅读件","目录"),最末+len(列)-1):
                c=wb[表名].cell(n,i)
                path=r.get(k)
                if not path or c.value=="目标缺失":
                    if c.hyperlink:
                        raise ValueError(f"第{n}行出现多余链接")
                    continue
                dest=Path(unquote(c.hyperlink.target)) if c.hyperlink else None
                if dest is None or dest.is_absolute() or (根/dest).resolve()!=(根/path).resolve() or not (根/dest).resolve().is_relative_to(根.resolve()) or not (根/dest).exists():
                    raise ValueError(f"第{n}行{k}链接核验失败")
    finally:
        wb.close()
    return 目标
