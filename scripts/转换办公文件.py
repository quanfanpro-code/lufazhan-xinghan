"""独立进程运行，禁止接入已有办公窗口。"""
import sys
from pathlib import Path
import win32com.client as com
import win32process,win32gui


def 导出(源,目标):
    ext=源.suffix.lower()
    类型=("Word" if ext in {".doc",".docx"} else "Excel" if ext in {".xls",".xlsx"} else "PowerPoint")
    原有=set(win32process.EnumProcesses())
    if 类型=="PowerPoint":
        正在用=[]
        win32gui.EnumWindows(lambda h,t:t.append(h) if win32gui.GetClassName(h)=="PPTFrameClass" else None,正在用)
        if 正在用:
            raise ValueError("PowerPoint 正在使用")
    app=com.DispatchEx(类型+".Application")
    h=getattr(app,"Hwnd",0)
    if (not isinstance(h,int) or not h) and 类型 in {"Word","PowerPoint"}:
        窗口类="OpusApp" if 类型=="Word" else "PPTFrameClass"
        句柄=[]
        win32gui.EnumWindows(lambda h,t:t.append(h) if win32gui.GetClassName(h)==窗口类 and win32process.GetWindowThreadProcessId(h)[1] not in 原有 else None,句柄)
        h=句柄[0] if len(句柄)==1 else 0
    if not h or win32process.GetWindowThreadProcessId(h)[1] in 原有:
        raise RuntimeError("不能确认独立办公进程")
    原设置=None
    try:
        app.AutomationSecurity=3
        if 类型=="Word":
            app.DisplayAlerts=0
            原设置=app.Options.UpdateLinksAtOpen
            app.Options.UpdateLinksAtOpen=False
            doc=app.Documents.Open(str(源),ReadOnly=True,AddToRecentFiles=False,Visible=False,ConfirmConversions=False,PasswordDocument="!")
            try:
                doc.ExportAsFixedFormat(str(目标),17)
                print(doc.ComputeStatistics(2))
            finally:
                doc.Close(False)
        elif 类型=="Excel":
            app.DisplayAlerts=False
            app.EnableEvents=False
            doc=app.Workbooks.Open(str(源),UpdateLinks=0,ReadOnly=True,AddToMru=False,Password="!",IgnoreReadOnlyRecommended=True)
            try:
                doc.ExportAsFixedFormat(0,str(目标))
            finally:
                doc.Close(False)
        else:
            app.DisplayAlerts=1
            doc=app.Presentations.Open(str(源),ReadOnly=True,WithWindow=False)
            try:
                doc.SaveAs(str(目标),32)
                print(doc.Slides.Count,flush=True)
            finally:
                doc.Close()
                del doc
    finally:
        try:
            if 原设置 is not None:
                app.Options.UpdateLinksAtOpen=原设置
        finally:
            if 类型!="PowerPoint" or win32gui.IsWindow(h):
                app.Quit()


if __name__=="__main__":
    导出(*map(Path,sys.argv[1:]))
