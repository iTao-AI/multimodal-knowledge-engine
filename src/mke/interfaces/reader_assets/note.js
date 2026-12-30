"use strict";

// Incoming prose and the draft live only in this document, never in history.state.
let incoming=null;
let nextNote=0;
const draft=[];
const sizeOf=text=>new TextEncoder().encode(text).length;

function clearNote(){
  incoming=null;
  $("overview").hidden=$("returnNote").hidden=true;
  $("words").replaceChildren();
  $("occurrences").replaceChildren();
  $("verbatim").textContent="";
}
function overview(position=0,push=false) {
  if(!incoming) return;
  ++generation;
  message("");
  $("intro").hidden=$("desk").hidden=$("returnNote").hidden=true;
  $("overview").hidden=false;
  save({mode:"overview",noteId:incoming.id,position},push);
  const selected=$("occurrences").children[position-1];
  const target=selected || $("noteSummary");
  target.focus({preventScroll:true});
  if(selected) selected.scrollIntoView({block:"center"});
  else window.scrollTo(0,0);
}
function inspect(row,other=null) {
  const position=row.position;
  save({...current,position});
  incoming.position=position;
  $("returnNote").textContent="↩ 返回留条 · 第 "+position+" 处"
    +(row.presentation==="mismatch"?" · 来条与原文或出处不一致":"");
  show({mode:"open",left:row.citation.reference,right:other?.reference,
    snapshot:row.snapshot,tab:other?"right":"left"},true).then(()=>{
      if(!$("desk").hidden) $("desk").scrollIntoView({block:"start"});
  });
}
function excerpt(button,text,phrase) {
  const line=el("span");
  const at=Math.max(0,text.indexOf(phrase));
  const prefix=Array.from(text.slice(0,at));
  const tail=Array.from(text.slice(at));
  const snippet=prefix.slice(-18).concat(tail.slice(0,60)).join("");
  if(prefix.length>18) line.append("…");
  mark(line,snippet,phrase);
  if(tail.length>60) line.append("…");
  button.append(line);
}
function occurrence(row) {
  const card=el("section");
  card.tabIndex=-1;
  const header=el("div");
  header.className="position";
  header.append(el("b","第 "+row.position+" 处"),el("small","第 "+row.line+" 行"));
  card.append(header);
  function warning(text) {
    const alert=el("p",text);
    alert.className="alert";
    card.append(alert);
  }
  if(row.status==="unavailable") {
    warning("无法核对这处引用，未显示库中原文。请核实引用码、资料库和授权，其他各处可继续查看。");
    return card;
  }
  if(row.duplicate_of) header.append(el("small","与第 "+row.duplicate_of+" 处重复"));
  if(row.presentation==="mismatch")
    warning("所贴引文或出处与库中记录不一致。下方单独显示引用码对应的原文，请对照来条。");
  if(row.presentation==="unverified")
    header.append(el("small","仅解析引用码 · 邻近文字未核对"));
  const c=row.citation;
  const columns=el("div");
  columns.className="choices";
  const origin=el("button");
  origin.className="origin";
  const historic=row.state==="historical_only"?"历史版":"当前版";
  origin.append(el("small","引文 · "+historic+" · "+locator(c.evidence)),el("b",c.name));
  const selected=c.note.split("\n").slice(0,-2).join("\n");
  origin.append(el("span",selected));
  const context=row.selection_context;
  if(context.omitted_before || context.omitted_after) {
    origin.classList.add("excerpt");
    origin.append(inContext(c,context));
  }
  origin.onclick=()=>inspect(row);
  columns.append(origin);
  for(const [index,item] of row.candidates.entries()){
    const choice=el("button");
    choice.className="candidate";
    choice.append(el("small","对读 "+(index+1)+" · "+(item.query_hit?"含原词":"不含原词")
      +" · "+locator(item.evidence)),el("b",item.name));
    excerpt(choice,item.excerpt,item.overlap);
    choice.onclick=()=>inspect(row,item);
    columns.append(choice);
  }
  if(!row.available) columns.append(el("p","本次范围内没有其他文字命中。仍需核对原页和适用条件。"));
  const all=el("button",row.available?"打开原页 · 查看全部 "+row.available+" 个候选 ›":"打开引文页 ›");
  all.onclick=()=>inspect(row);
  header.append(all);
  card.append(columns);
  return card;
}
function renderOverview(text,result){
  const {total,resolved,needs_attention:attention,scope}=result;
  const counts=resolved+" / "+total+" 处可回看";
  $("noteSummary").textContent=!total?"未识别到引用码，请补入带出处的原文":
    counts+(attention?" · "+attention+" 处需核对":" · 请逐处判断适用范围");
  $("noteSummary").classList.toggle("problem",Boolean(attention || !total));
  $("noteScope").textContent=(result.boundary==="all_active"?"本库当前版":"限定来源当前版")
    +" · "+scope.sources+" 份资料 / "+scope.scanned+" 条文字（上限 2,000 条、8 MiB）。"
    +"每处预览前两个候选，点开可对读原页。只核对引文，不判断来条是否正确。改写、图形和范围外材料可能漏掉。";
  $("verbatim").textContent=text;
  $("verbatim").closest("details").open=false;
  const lines=text.split("\n");
  for(const row of result.items){
    const i=row.line-1;
    const marker="〔第 "+row.position+" 处〕";
    // Use the server's order even for an orphaned locator or adjacent codes.
    const abbreviated=lines[i].replace(/mke[0-9]+\.(?:(?!mke[0-9]+\.)[A-Za-z0-9_-])*/,marker);
    lines[i]=abbreviated===lines[i]?lines[i]+" "+marker:abbreviated;
  }
  $("words").textContent=lines.join("\n");
  $("occurrences").replaceChildren(...result.items.map(occurrence));
}
async function openNote(text,position=0){
  const turn=++generation;
  message("正在逐处比对已获准的文字…");
  $("desk").hidden=$("overview").hidden=true;
  try{
    if(sizeOf(text)>65536) throw Error("note_too_large");
    const result=await read({action:"note",note:text});
    if(turn!==generation) return;
    if(result.single) {
      // Only verbatim single copies can bypass the overview.
      clearNote();
      return show({mode:"open",left:result.items[0].citation.reference},true);
    }
    $("note").value="";
    $("note").placeholder="已打开整张留条，可粘贴另一张";
    clearNote();
    incoming={id:++nextNote,text,position};
    $("returnNote").textContent="↩ 返回留条";
    renderOverview(text,result);
    overview(position,true);
  } catch(error){
    if(turn!==generation) return;
    $("returnNote").hidden=!incoming;
    fail(error);
  }
}
$("returnNote").onclick=()=>overview(incoming.position);
$("refreshNote").onclick=()=>openNote(incoming.text,incoming.position);
$("closeNote").onclick=()=>{
  ++generation;
  clearNote();
  message("");
  $("intro").hidden=false;
  $("note").placeholder="自己的话和多条引文一起贴入";
  save(null);
  $("note").focus();
};

function addToDraft(citation){
  if(draft.some(c=>c.reference===citation.reference))
    return message("这段已在草稿中。点「写给下一班」查看。");
  if(draft.length>=16) return message("一次最多带 16 处，请先整理草稿。",true);
  draft.push(citation);
  reviewDraft();
  const brief=Array.from(citation.text);
  const receipt=brief.length>52?"已加入所选 "+brief.length+" 字":"已加入「"+citation.text+"」";
  message(receipt+"。若只带了标题，可点「选正文」另选一句，在「写给下一班」里移除误选。");
}
function preview(){
  const words=$("judgment").value;
  const text=[words,...draft.map(c=>c.note)].filter(Boolean).join("\n\n");
  $("preview").value=text;
  const error=Array.from(words).length>2000?"判断超过 2,000 字，请缩短后再复制。":
    !draft.length?"请从原页加入至少一处依据。":
    sizeOf(text)>65536?"已超出 64 KiB，请减少文字或引用。":
    /mke[0-9]+\./.test(words)?"判断中含引用码，请从原页单独加入依据。":"";
  $("draftStatus").textContent=error;
  $("sendNote").disabled=Boolean(error);
  $("clearDraft").textContent="清空草稿";
}
function reviewDraft(){
  $("draft").textContent="写给下一班 · "+draft.length;
  $("chosen").replaceChildren(...draft.map((c,index)=>{
    const row=el("div"),remove=el("button","移除");
    remove.setAttribute("aria-label","移除第 "+(index+1)+" 处");
    remove.onclick=()=>{draft.splice(index,1);reviewDraft();};
    const passage=el("div");
    passage.append(el("small",(index+1)+" · "+c.name+" · "+locator(c.evidence)),
      el("span",c.note.split("\n").slice(0,-2).join("\n")));
    row.append(passage,remove);
    return row;
  }));
  preview();
}
$("draft").onclick=()=>{$("rawNote").open=false;reviewDraft();$("composer").showModal();$("judgment").focus();};
$("resume").onclick=()=>$("composer").close();
$("judgment").oninput=preview;
$("clearDraft").onclick=()=>{
  if($("clearDraft").textContent==="清空草稿"){
    $("clearDraft").textContent="确认清空"; return;
  }
  draft.length=0;
  $("judgment").value="";
  reviewDraft();
};
$("sendNote").onclick=async()=>{
  const text=$("preview").value;
  try{
    await navigator.clipboard.writeText(text);
    if(text===$("preview").value) $("draftStatus").textContent="已复制整张留条。下次可直接粘贴重读。";
  } catch{
    $("rawNote").open=true;
    $("preview").focus();
    $("preview").select();
    $("draftStatus").textContent="浏览器未允许复制。请手动复制选中的完整留条。";
  }
};

function restore(){
  const state=history.state;
  if(state?.mode==="overview" && state.noteId===incoming?.id) return overview(state.position);
  if(state && state.mode!=="overview") return show(state);
  ++generation;
  current=null;
  $("desk").hidden=$("overview").hidden=true;
  $("returnNote").hidden=!incoming;
  $("intro").hidden=false;
  message(state?"来条只在本页暂存，请重新粘贴。":"");
}
window.onpopstate=restore;
restore();

// Offer structural spans as shortcuts. The server still verifies every chosen range.
// Convert JS string indices to Unicode code points as we advance, even across blank lines.
function* passages(text){
  let offset=0;
  const ends=/(?:[。！？!?]+|\.(?=\s|$))[”’」』）》】"']*|\n[ \t\r]*\n+|$/gu;
  let cursor=0;
  for(const match of text.matchAll(ends)){
    const end=match.index+match[0].length;
    const raw=text.slice(cursor,end);
    const words=raw.trim();
    if(words){
      const start=offset+Array.from(raw.slice(0,raw.indexOf(words))).length;
      yield {start,end:start+Array.from(words).length,words};
    }
    offset+=Array.from(raw).length;
    cursor=end;
  }
}
function pickSentence(page,pre){
  const c=page.citation, items=passages(page.text);
  const box=$("sentences"), more=$("moreText"), picker=$("picker");
  $("pickSource").textContent=c.name+" · "+locator(c.evidence);
  box.replaceChildren();
  let next=items.next();
  function append(){
    let first;
    for(let i=0;i<12 && !next.done;i++){
      const {start,end,words}=next.value;
      const long=end-start>512;
      const choice=el("button",long?"超过 512 字，请回原页划选 · "+Array.from(words).slice(0,60).join("")+"…":words);
      choice.disabled=long;
      if(!long) choice.onclick=()=>{
        picker.close();
        copy(pre,c,[start,end],true);
      };
      box.append(choice);
      first??=choice;
      next=items.next();
    }
    more.hidden=next.done;
    return first;
  }
  append();
  more.onclick=()=>append()?.scrollIntoView({block:"center"});
  $("cancelPick").onclick=()=>picker.close();
  picker.showModal();
  picker.scrollTop=0;
}
