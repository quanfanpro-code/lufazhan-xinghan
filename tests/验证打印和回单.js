const assert=require("node:assert/strict");
const read=n=>Function("return ("+require("node:fs").readFileSync(require("node:path").join(__dirname,"../scripts/星瀚"+n+".js"),"utf8")+")")();
const print=read("单据打印"),bank=read("归档原件");
global.location=new URL("http://example.invalid/ierp/?formId=eafc_voucher_details");
let src={a:[],z:{formId:"gl_voucher",pageId:"p"},info:{单号:"1",主键:"123"}};
const s={批号:"A",items:[src],call:async()=>[{a:"u",p:[{url:"/ierp/attachment/a.pdf"}]}]};
global.window={__集团星瀚取件:s,__星瀚归档原件:{树:[]}};
let downloads=0;
global.fetch=async()=>{downloads++;return new Response("%PDF-sample")};
(async()=>{
    let p={站点:"http://example.invalid/ierp/",索引:0,单号:"1",批号:"A"};
    assert.ok((await print("预览",p)).原因);
    assert.equal(downloads,0);
    s.call=async()=>[{a:"ShowNotificationMsg",p:[{content:"无“凭证”的“打印”权限，请联系管理员。"}]}];
    assert.match((await print("预览",p)).原因,/打印权限/);
    assert.equal(downloads,0);
    assert.ok((await print("预览",{...p,站点:"https://other.invalid/ierp/"})).错误);
    s.call=async(z,k,m)=>m==="itemClick"?[{a:"showForm",p:[{formId:"bos_printpreview",parentPageId:"p",pageId:"preview"}]}]:
      [{a:"u",p:[{pdfUrl:"/ierp/print/a.pdf",billPkId:"123",approvalRecordItems:[{children:[{taskId:"node"}]}]}]}];
    let r=await print("预览",p);
    assert.ok(r.大小);
    assert.deepEqual(r.已覆盖节点,["node"]);
    assert.ok((await bank("列回单",{})).错误);
    window.__星瀚归档原件.树=[{text:"银行回单(2)",children:[{id:"x",text:"X"},{id:"y",text:"Y"}]}];
    assert.equal((await bank("列回单",{})).条目.length,2);
    window.__星瀚归档原件.树=[{text:"银行回单(0)",children:[]}];
    assert.equal((await bank("列回单",{})).条目.length,0);
    const grid={datacount:2,pageindex:1,pagecount:2,dataindex:{id:0,invoiceno:1},rows:[["a","001"]]};
    const web={z:{formId:"bill"},info:{主键:"5",单号:"1",表单:"bill"},q:{billno:"1",invoiceentry:grid,description:"隐藏"},
        a:[{a:"setVisible",p:[{visible:false,keys:["description"]}]}]};
    s.items=[web];s.V={q:{billno:"001"}};
    s.call=async(z,k,m,args)=>{
        assert.equal(k,"invoiceentry");assert.equal(m,"setPageIndex");assert.deepEqual(args,[2]);
        return [{a:"u",p:[{k,data:{...grid,pageindex:2,rows:[["b","002"]]}}]}];
    };
    let copy=await print("网页副本",p);
    assert.deepEqual(copy.表格[0].行,[["001"],["002"]]);
    assert.deepEqual(copy.字段,[]);
    web.发票页={2:{...grid,pageindex:2}};
    copy=await print("网页副本",p);
    assert.ok(copy.缺项.length&&!copy.表格.length);
    web.q.billno="2";
    assert.ok((await print("网页副本",p)).错误);
    assert.equal(downloads,1);
    console.log("打印归属、网页副本和回单分组通过");
})().catch(e=>{console.error(e);process.exitCode=1})
