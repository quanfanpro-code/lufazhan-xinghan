"""本机生成阅读副本，所有输入仅按原格式处理。"""
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import os,re,subprocess,sys,shutil
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader
from 配置版式 import java,库,已配置


def 字体():
    if "雅黑" not in pdfmetrics.getRegisteredFontNames():
        f=Path(os.getenv("WINDIR","C:/Windows"))/"Fonts/msyh.ttc"
        pdfmetrics.registerFont(TTFont("雅黑",str(f),subfontIndex=0))
    return "雅黑"


def 折行(t,宽=508,字号=10):
    from reportlab.lib.utils import simpleSplit
    t=re.sub(r"[\0-\x08\x0b-\x1f]"," ",str(t))
    for part in simpleSplit(t,字体(),字号,宽) or [""]:
        buf=""
        w=0
        for ch in part:
            cw=pdfmetrics.stringWidth(ch,字体(),字号)
            if w+cw>宽:
                yield buf
                buf,w="",0
            buf+=ch
            w+=cw
        yield buf


def 文字页(标题,行):
    b=BytesIO()
    c=Canvas(b,pagesize=(595,842),invariant=True)
    y=0
    for x in 行:
        for txt in 折行(x):
            if y<48:
                if y:
                    c.showPage()
                c.setFont(字体(),16)
                c.drawString(40,787,标题)
                c.setFont(字体(),10)
                y=750
            c.drawString(40,y,txt)
            y-=17
    c.save()
    return b.getvalue()


def 页数(b):
    if not b.startswith(b"%PDF-") or b"%%EOF" not in b[-2048:]:
        raise ValueError("PDF 头尾缺失")
    doc=PdfReader(BytesIO(b))
    if doc.is_encrypted and not doc.decrypt(""):
        raise ValueError("PDF 加密")
    if not len(doc.pages):
        raise ValueError("没有页面")
    for page in doc.pages:
        if min(page.mediabox.width,page.mediabox.height)<=0:
            raise ValueError("PDF 页面尺寸异常")
        stream=page.get_contents()
        if stream is not None:
            stream.get_data()
    return len(doc.pages)


def 票据(b):
    from lxml import etree as et
    root=et.fromstring(b,et.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
    if root.getroottree().docinfo.doctype:
        raise ValueError("不解析带外部声明的 XML")
    fields=[]
    标识=False
    for e in root.iter():
        if not isinstance(e.tag,str):
            continue
        key=et.QName(e).localname
        v=(e.text or "").strip()
        if key.casefold() in {"invoicenumber","invoiceno","einvoicenumber","fphm","发票号码","数电票号码"} and v:
            标识=True
        if v:
            fields.append(key+"   "+v)
        fields.extend(key+"."+k+"   "+v for k,v in e.attrib.items())
    if not 标识:
        raise ValueError("未识别 XML 发票结构")
    return 文字页("发票阅读版",["由 XML 原件字段整理生成，原始电子文件另存。","",*fields])


def 外部(后缀,b,工作):
    if not 工作:
        raise ValueError("缺少转换缓存位置")
    path=Path(工作).resolve()/uuid4().hex[:12]
    path.mkdir(parents=True)
    src=path/("source"+后缀)
    dst=path/"source.pdf"
    if shutil.disk_usage(path).free<len(b)*3+1024**2:
        raise ValueError("本地转换空间不足")
    with src.open("xb") as f:
        f.write(b)
    def 执行(cmd):
        return subprocess.run(list(map(str,cmd)),capture_output=True,stdin=subprocess.DEVNULL,
           cwd=path,timeout=100,creationflags=0x08000000,check=True)
    if 后缀==".ofd":
        from 关联附件 import 账
        from zipfile import ZipFile
        from pathlib import PureWindowsPath
        with ZipFile(BytesIO(b)) as z:
            if any(PureWindowsPath(n).anchor or ".." in PureWindowsPath(n).parts or ":" in n for n in z.namelist()) or sum(x.file_size for x in z.infolist())>512*1024**2:
                raise ValueError("版式文件路径或大小异常")
        ext,n=账.验证影像原件(b,允许办公文档=True)
        if ext!=".ofd" or not 已配置():
            raise ValueError("需补齐 OFDRW 版式组件")
        执行([java(),"-Djava.awt.headless=true","-Dfile.encoding=UTF-8","-cp",库/"*",
            Path(__file__).with_name("转换版式.java"),src,dst])
        if 页数(dst.read_bytes())!=n:
            raise ValueError("OFD 页数不符")
    else:
        from zipfile import ZipFile
        if 后缀.endswith("x"):
            with ZipFile(BytesIO(b)) as z:
                if any(re.search(rb'TargetMode\s*=\s*["\']External',z.read(x)) and
                       re.search(rb'(?i)(externalLink|oleObject|attachedTemplate|image)[^<>]*TargetMode',z.read(x)) for x in z.namelist() if x.endswith(".rels")):
                    raise ValueError("文档有外部资源，保留原件")
        try:
            proc=执行([sys.executable,"-B",Path(__file__).with_name("转换办公文件.py"),src,dst])
            if proc.stdout.strip().isdigit() and int(proc.stdout.strip())!=页数(dst.read_bytes()):
                raise ValueError("办公文档导出页数不符")
        except subprocess.CalledProcessError:
            exe=Path(os.environ["ProgramFiles"])/"LibreOffice/program/soffice.exe"
            if not exe.exists() or dst.exists():
                raise ValueError("未能从独立 Office 进程导出")
            执行([exe,"--headless","-env:UserInstallation="+(path/"profile").as_uri(),"--convert-to","pdf","--outdir",path,src])
    return dst.read_bytes()


def 转阅读版(原名,内容,工作=None):
    try:
        ext=Path(原名).suffix.lower()
        if 内容.startswith(b"%PDF-"):
            b=内容
        elif ext in {".png",".jpg",".jpeg",".bmp",".tiff",".tif",".gif",".webp"}:
            from PIL import Image,ImageSequence,ImageOps
            with Image.open(BytesIO(内容)) as im:
                frames=[]
                for frame in ImageSequence.Iterator(im):
                    x=ImageOps.exif_transpose(frame).convert("RGBA")
                    rgb=Image.new("RGB",x.size,"white")
                    rgb.paste(x,mask=x.getchannel("A"))
                    frames.append(rgb)
                out=BytesIO()
                frames[0].save(out,"PDF",save_all=True,append_images=frames[1:],resolution=150,quality=95)
                b=out.getvalue()
        elif ext==".xml":
            b=票据(内容)
        elif ext in {".ofd",".doc",".docx",".xls",".xlsx",".ppt",".pptx"}:
            b=外部(ext,内容,工作)
        else:
            return None,"未支持或无法核实文件格式"
        页数(b)
        return b,""
    except Exception as e:
        return None,str(e)[:100] if type(e) is ValueError else "转换未完成（"+type(e).__name__+"）"
