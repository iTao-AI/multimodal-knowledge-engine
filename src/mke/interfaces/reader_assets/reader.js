"use strict";
const $ = id => document.getElementById(id);
function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function message(text, error=false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
  $("fallback").hidden = true;
}
async function read(payload) {
  const response = await fetch("read", {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify(payload), cache:"no-store"
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.problem);
  return result;
}
function fail(error) {
  if(error.message==="note_too_large")
    return message("留条超过 64 KiB 或 16 处引用，整张未处理。请按完整引用分段粘贴。",true);
  message(error.message === "scope_too_large"
    ? "超出扫描上限。请用 --source-id 缩小范围再打开。"
    : "无法核对。请检查本机连接、资料库和授权，粘贴未修改的整条笔记或引用后重试。若资料已更新，请重新查找。", true);
}
function locator(d) {
  const l = d.locator;
  return (l.kind === "page" ? "第 " + l.start + " 页" : l.start + "–" + l.end + " ms")
    + " · " + d.content_fingerprint.slice(7,15) + " · r" + d.publication_revision;
}
function mark(target, text, phrase) {
  const pos = text.indexOf(phrase);
  if (pos < 0) return target.append(text);
  target.append(text.slice(0,pos), el("mark",phrase), text.slice(pos+phrase.length));
}
function selection(pre, c) {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed) return c.requires_selection ? null : [c.start,c.end];
  const range = sel.getRangeAt(0);
  if (!pre.contains(range.commonAncestorContainer)) return null;
  const before = document.createRange();
  before.selectNodeContents(pre);
  before.setEnd(range.startContainer,range.startOffset);
  const start = Array.from(before.toString()).length;
  return [start,start+Array.from(range.toString()).length];
}
let copyRequest=0;
async function copy(pre,c,explicit=null,add=false) {
  const request=++copyRequest, turn=generation;
  const span = explicit || selection(pre,c);
  if(!span && c.requires_selection)
    return message("原句超过 512 字。请在检索文本中划选保留适用条件的原话后再复制。",true);
  if (!span || span[1]-span[0]>512)
    return message("请在本页检索文本内划选 1–512 个字，或取消划选复制标出的原句。",true);
  message("正在核对复制内容…");
  try {
    const note = await read({action:"cite",reference:c.reference,start:span[0],end:span[1]});
    if(request!==copyRequest || turn!==generation) return;
    if(add) return addToDraft(note);
    try {
      await navigator.clipboard.writeText(note.note);
      if(request!==copyRequest || turn!==generation) return;
      const partial=note.note.startsWith("【句中节选】");
      if(partial) message("已复制句中节选和出处。省略号标明未选部分，请核对原句后使用。");
      else if(note.text.length>36) message("已复制原文与出处。下次粘贴笔记即可重读。");
      else message("已复制「"+note.text+"」与出处。下次粘贴笔记即可重读。");
    } catch {
      if(request!==copyRequest || turn!==generation) return;
      message("浏览器未允许复制。请手动复制下方已选笔记。");
      $("fallback").hidden=false;
      $("fallback").value=note.note;
      $("fallback").select();
    }
  } catch(error) { if(request===copyRequest && turn===generation) fail(error); }
}
// The context is for reading only. The citation and its copy range stay exact.
function inContext(c,context) {
  const surrounding=el("span");
  surrounding.className="surrounding";
  const chars=Array.from(context.text);
  surrounding.append(el("strong",context.clipped?"附近原文 · 已截取　":"原句　"),
    context.clipped_before?"…":"",
    chars.slice(0,c.start-context.start).join(""),el("mark",c.text),
    chars.slice(c.end-context.start).join(""),context.clipped_after?"…":"");
  return surrounding;
}
function sheet(id,page,highlight) {
  const target=$(id), c=page.citation, d=c.evidence;
  target.replaceChildren($("sheet").content.cloneNode(true));
  const get = selector => target.querySelector(selector);
  const historic=page.state==="historical_only";
  const context=page.selection_context;
  const partial=context.omitted_before || context.omitted_after;
  get("small").textContent=(id==="left"?"引文页":"对读页")+" · "
    +(historic?"仅历史版": "当前版")+" · "+(page.image?"本文件与入库时一致 · 适用性待核":"仅存储文字");
  get("h2").textContent=c.name+" · "+locator(d);
  if(c.requires_selection) {
    get(".quote").textContent="原句超过 512 字，未自动选引。请在检索文本中划选含条件的原话。";
    get(".quote").classList.add("warning");
  } else if(partial) {
    const box=get(".quote");
    box.classList.add("partial");
    const label=el("b","句中节选");
    const exact=(context.omitted_before?"…":"")+"「"+c.text+"」"+(context.omitted_after?"…":"");
    box.append(label,el("span",exact));
    const surrounding=el("p");
    surrounding.append(inContext(c,context));
    box.append(surrounding);
    get(".copy").textContent="复制节选与出处";
    if(!context.clipped && context.end-context.start<=512){
      const whole=el("button","另复制完整原句");
      whole.onclick=()=>copy(get("pre"),c,[context.start,context.end]);
      box.append(whole);
    }
  } else {
    mark(get(".quote"),c.text,highlight || c.query);
  }
  if (page.image) {
    const img=el("img");
    img.alt=c.name+" 整页 · "+locator(d);
    img.src="data:image/png;base64,"+page.image;
    get(".frame").append(img);
  } else {
    const warning=el("p",d.locator.kind==="page"
      ? "未显示原页。文件缺失、字节失配、不可读或超出显示预算。下方仅为已核对的存储文本，不能据此判断勾选。"
      : "仅显示存储的转写文字。未检查声音或画面。");
    warning.className="missing";
    get(".paper").replaceChildren(warning);
  }
  const pre=get("pre");
  const chars=Array.from(page.text);
  const phrase=highlight||c.query;
  const index=c.text.indexOf(phrase);
  const start=c.requires_selection && index>=0 ? c.start+Array.from(c.text.slice(0,index)).length : c.start;
  const end=c.requires_selection && index>=0 ? start+Array.from(phrase).length : c.end;
  const selected=el("mark",chars.slice(start,end).join(""));
  pre.append(chars.slice(0,start).join(""),selected,chars.slice(end).join(""));
  requestAnimationFrame(()=>{pre.scrollTop=selected.offsetTop-pre.offsetTop-60;});
  get(".pick").onclick=()=>pickSentence(page,pre);
  get(".add").onmousedown=event=>event.preventDefault();
  get(".add").onclick=()=>copy(pre,c,null,true);
  get(".copy").onmousedown=event=>event.preventDefault();
  get(".copy").onclick=()=>copy(pre,c);
  const labels={source_id:"来源",content_fingerprint:"原件摘要",publication_id:"出版版",
    publication_revision:"版次",run_id:"处理记录",evidence_id:"证据",evidence_text_sha256:"文字摘要"};
  for (const [key,label] of Object.entries(labels)) get("dl").append(el("dt",label),el("dd",d[key]));
}
let generation=0;
let current=null;
function tab(id,persist=true) {
  $("workspace").dataset.tab=id;
  $("tabLeft").setAttribute("aria-pressed",String(id==="left"));
  $("tabRight").setAttribute("aria-pressed",String(id==="right"));
  if(persist && current && current.tab!==id && !$("desk").hidden) {
    current.tab=id;
    history.replaceState(current,"");
  }
}
$("tabLeft").onclick=()=>tab("left");
$("tabRight").onclick=()=>tab("right");
function zoom(level) {
  $("panes").dataset.zoom=level;
  $("fit").textContent=["适宽","135%","180%","240%"][level];
  $("out").disabled=level===0;
  $("in").disabled=level===3;
}
$("out").onclick=()=>zoom(Number($("panes").dataset.zoom)-1);
$("in").onclick=()=>zoom(Number($("panes").dataset.zoom)+1);
$("fit").onclick=()=>zoom(0);
function resetDiff() {
  document.querySelectorAll(".frame canvas").forEach(c=>c.remove());
  $("diff").setAttribute("aria-pressed","false");
}
function overlay(img) {
  const canvas=el("canvas");
  canvas.width=img.naturalWidth;
  canvas.height=img.naturalHeight;
  const ctx=canvas.getContext("2d");
  ctx.drawImage(img,0,0);
  const bytes=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  ctx.clearRect(0,0,canvas.width,canvas.height);
  return {img,canvas,ctx,bytes};
}
$("diff").onclick=async()=>{
  if ($("diff").getAttribute("aria-pressed")==="true") {
    resetDiff(); message(""); return;
  }
  const images=Array.from(document.querySelectorAll(".frame img"));
  if (images.length!==2) return;
  try {await Promise.all(images.map(img=>img.decode()));}
  catch {return message("请直接对读两张原页。",true);}
  if (!images.every(i=>i.isConnected)) return;
  const [one,two]=images,w=one.naturalWidth,h=one.naturalHeight;
  if (two.naturalWidth!==w || two.naturalHeight!==h)
    return message("页面比例不同，无法对齐。请直接核对两张原页。",true);
  const a=overlay(one),b=overlay(two);
  const tiles=new Set(),size=36;
  let ink=0,aligned=0;
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){
    const i=(y*w+x)*4;
    const darkA=a.bytes[i]+a.bytes[i+1]+a.bytes[i+2]<555;
    const darkB=b.bytes[i]+b.bytes[i+1]+b.bytes[i+2]<555;
    if(darkA||darkB) ink++;
    if(darkA&&darkB) aligned++;
    if (Math.abs(a.bytes[i]-b.bytes[i])+Math.abs(a.bytes[i+1]-b.bytes[i+1])
        +Math.abs(a.bytes[i+2]-b.bytes[i+2])>72) {
      tiles.add(Math.floor(y/size)*1000+Math.floor(x/size));
    }
  }
  if (!tiles.size) return message("当前渲染分辨率未见明显像素差异。仍需核对原件与适用范围。");
  if (!ink || aligned/ink<.45 || tiles.size*size*size>w*h*.22)
    return message("差异分散，可能未对齐。请直接核对原页。",true);
  for(const layer of [a,b]){
    layer.ctx.fillStyle="rgba(255,124,20,.21)";
    layer.ctx.strokeStyle="#ce451c";
    layer.ctx.lineWidth=3;
    for(const tile of tiles){
      const x=(tile%1000)*size,y=Math.floor(tile/1000)*size;
      layer.ctx.fillRect(x,y,size,size);
      layer.ctx.strokeRect(x,y,size,size);
    }
    layer.img.after(layer.canvas);
  }
  $("diff").setAttribute("aria-pressed","true");
  message("橙框只表示渲染画面的像素变化。请核对位置、勾选和文字，不据此判定适用性。");
};
function save(state,push=false){
  current=state;
  history[push?"pushState":"replaceState"](state,"");
}
function controls(state,left,right) {
  const pair=Boolean(right);
  $("workspace").classList.toggle("paired",pair);
  $("workspace").hidden=!left;
  $("diff").hidden=!(pair && left.image && right.image);
  $("pin").hidden=!left;
  $("pin").textContent=state.pinned?"取消固定":"选另一页对读";
  $("related").hidden=state.mode==="open" || Boolean(left?.citation.requires_selection);
  $("back").hidden=!state.returnTo;
  $("left").replaceChildren();
  $("right").replaceChildren();
  if (left) sheet("left",left,state.shared);
  if (right) sheet("right",right,state.shared);
  tab(state.tab||"left",false);
  zoom(0); resetDiff();
}
function list(state,result,rows) {
  const literal=state.mode==="literal";
  const scope=result.scope;
  $("heading").textContent=literal?"字面命中 · "+state.query:"可对读的页面";
  $("scope").textContent=(result.boundary==="all_active"?"本库当前版":"限定来源当前版")
    +" · "+scope.sources+" 份资料 / "+scope.scanned+" 条文字 · 上限 "+scope.max_records+" 条或 8 MiB"
    +" · 本次 "+scope.snapshot.slice(7,15);
  $("results").replaceChildren();
  if(!rows.length) $("results").append(el("p",literal?
    "存储文本中没有这个原词。可缩短用词或换一个短语。":"没有找到其他共用片段或原词。请改用另一段文字核对。"));
  rows.forEach(item=>{
    const button=el("button");
    button.append(el("b",item.name),el("small",locator(item.evidence)));
    const snippet=el("span"), phrase=literal?state.query:item.overlap;
    const text=literal?item.text:(item.quotation?.text||item.excerpt);
    const i=text.indexOf(phrase);
    const begin=Math.max(0,i-24), end=i+phrase.length+42;
    if(begin>0) snippet.append("…");
    mark(snippet,text.slice(begin,end),phrase);
    if(end<text.length) snippet.append("…");
    button.append(snippet);
    if(!literal) button.append(el("small",item.query_hit?"含原词":"共用片段 · 不含原词"));
    if(state.pinned && item.evidence.evidence_id===state.leftId){
      button.disabled=true;
      button.append(el("small","已固定在引文页"));
    }
    const selected=item.reference===(literal && !state.pinned?state.left:state.right);
    button.setAttribute("aria-current",String(selected));
    button.onclick=()=>{
      const pair=!literal || state.pinned;
      const next={...state,tab:pair?"right":"left",needsChoice:false};
      if (pair && state.left===item.reference) return message("这页已经在左侧。请选另一页或输入其他原词。");
      if (pair) next.right=item.reference;
      else next.left=item.reference;
      show(next,false,true);
    };
    $("results").append(button);
  });
  const pos=state.offset||0;
  $("count").textContent=(rows.length?(pos+1)+"–"+(pos+rows.length):"0")+" / "+result.available;
  $("prev").disabled=pos===0;
  $("next").disabled=result.next_offset===null;
  function move(offset){
    const next={...state,offset,snapshot:scope.snapshot,right:null,needsChoice:false};
    if(literal&&!state.pinned) next.left=null;
    show(next);
  }
  $("prev").onclick=()=>move(Math.max(0,pos-6));
  $("next").onclick=()=>move(result.next_offset);
}
async function show(input,push=false,focus=false) {
  const turn=++generation;
  const state={...input};
  const literal=state.mode==="literal";
  $("overview").hidden=true;
  $("returnNote").hidden=!incoming;
  message("正在核对当前资料…");
  $("intro").hidden=true;
  $("desk").hidden=true;
  try {
    const result=await read({action:state.mode,reference:literal?null:state.left,
      query:literal?state.query:"",offset:state.offset||0,snapshot:state.snapshot||null});
    const rows=literal?result.hits:result.candidates;
    if(literal) {
      if(!state.pinned && !state.left) state.left=rows[0]?.reference;
    } else {
      state.left=result.original.reference;
      state.query=result.original.query;
    }
    if(!literal || state.pinned) {
      const choices=rows.filter(r=>r.evidence.evidence_id!==state.leftId);
      if(state.right && !choices.some(i=>i.reference===state.right)) {
        state.needsChoice=true;
        state.right=null;
      } else if(!state.right && !state.needsChoice) state.right=choices[0]?.reference;
    }
    state.shared=rows.find(i=>i.reference===state.right)?.overlap;
    const load=(reference,require_active)=>reference?read({
      action:"page",reference,edition:result.edition,require_active
    }):null;
    const [left,right]=await Promise.all([load(state.left,false),load(state.right,true)]);
    if(turn!==generation) return;
    state.leftId=left?.citation.evidence.evidence_id;
    $("query").value=state.query;
    if(!literal) {
      $("note").value="";
      $("note").placeholder="已打开 · "+left.citation.name+"，可粘贴另一条笔记";
    }
    $("desk").hidden=false;
    list(state,result,rows);
    controls(state,left,right);
    if(!state.offset) delete state.snapshot;
    save(state,push);
    message(state.pinned?"引文页已固定。可查找其他原词，选择对读页。":"");
    if(left?.state==="historical_only") message("已保留所选历史版。下方候选只来自本次可读的当前版。");
    if(state.needsChoice) message("上次所选对读页已不在本组。请从当前范围重新选择。",true);
    if(focus && left){
      $("pin").focus({preventScroll:true});
      if(innerWidth<921) $("workspace").scrollIntoView();
    }
  } catch(error) { if(turn===generation) fail(error); }
}
$("search").onsubmit=e=>{
  e.preventDefault();
  const state={mode:"literal",query:$("query").value};
  if(current?.pinned) Object.assign(state,{left:current.left,leftId:current.leftId,pinned:true,returnTo:current.returnTo});
  show(state,true);
};
$("paste").onsubmit=e=>{
  e.preventDefault();
  openNote($("note").value);
};
$("note").onkeydown=e=>{if(e.key==="Enter" && !e.shiftKey){e.preventDefault();$("paste").requestSubmit();}};
$("pin").onclick=()=>{
  if(current.pinned) return show(current.returnTo);
  show({mode:"literal",query:current.query,left:current.left,leftId:current.leftId,pinned:true,returnTo:current},true);
};
$("related").onclick=()=>show({mode:"open",left:current.left,returnTo:current.returnTo||current},true);
$("back").onclick=()=>show(current.returnTo);
