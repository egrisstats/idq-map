"""
Questionnaires compared: how surveys already in the field ask the EGRISS
identification questions.

WHERE THE DATA COMES FROM
data/questionnaires.json in this repository: the 13 EGRISS questions, the
questionnaires compared, each identification question found in them with the
coder's rating of how close the wording is, the language-model similarity
estimate, and where each question is printed in the original questionnaire.
The crops of the original pages are in data/excerpts/ and are published as
excerpts/ beside the page.

This site is where the record is kept. The EGRISS portal
(github.com/mitrovif/egriss-portal) shows a summary and links here.

If the file is missing, the script falls back to the record inside the portal's
built page (IDQ_PORTAL_INDEX, then an `egriss-portal` checkout beside this
repository, then the published portal page).

WHAT IS SHOWN
Question wording, answer options, the routing note, the coder's rating and note,
the similarity estimate (labelled as an estimate), and the question as printed:
a crop of the questionnaire page, or the cells of the original spreadsheet or
document. No microdata is involved at any point; this is questionnaire metadata
only.

THE RULE FOR "WHO CAN BE IDENTIFIED"
route_of() is the portal's routeOf(), line for line. It is worked out from the
questions a questionnaire asks, not from who the survey sampled. If the portal
changes its rule, change it here too, or the two sites will count differently.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

import egriss_theme as EG

HERE = Path(__file__).resolve().parent
NAME = "idq_questionnaires_compared.html"
PORTAL_URL = "https://egrisstats.github.io/egriss-portal/"

# Topics the bank also records that are related to identification but are not
# among the 13 questions of the module. Plain names, as on the findings page.
RELATED = [("CoOr", "Always lived in this country"),
           ("CitYN", "Citizen of this country"),
           ("ResMov", "Reason for moving within the country"),
           ("ResMig", "Reason for coming to this country"),
           ("ArOr", "Always lived in this place"),
           ("AbleRet", "Able to return")]


def portal_page():
    p = os.environ.get("IDQ_PORTAL_INDEX")
    cands = [Path(p)] if p else []
    cands.append(HERE.parent.parent / "egriss-portal" / "index.html")
    for c in cands:
        if c.exists():
            print("  portal record from %s" % c)
            return c.read_text(encoding="utf-8")
    print("  portal record from %s" % PORTAL_URL)
    req = urllib.request.Request(PORTAL_URL, headers={"User-Agent": "idq-map build"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")


RECORD = HERE.parent / "data" / "questionnaires.json"


def load():
    """The record, in the shape the rest of the script reads."""
    if RECORD.exists():
        print("  record from %s" % RECORD.relative_to(HERE.parent))
        R = json.loads(RECORD.read_text(encoding="utf-8"))
        ctry = {}
        for s, iso in R["survey_country"].items():
            ctry.setdefault(iso, {"sv": []})["sv"].append(int(s))
        return {"model": R["model"], "surveys": R["surveys"], "bank": R["bank"],
                "sim": R["similarity"], "exc": R["excerpts"], "ctry": ctry}
    s = portal_page()
    Q, _ = json.JSONDecoder().raw_decode(s[s.index("Q = {") + 4:])
    return Q


def route_of(asked):
    """The portal's routeOf(): which populations the questions can pick out."""
    has = lambda c: c in asked
    any_ = lambda a: any(has(c) for c in a)
    flee = has("FrcFl") or has("FrcOth")
    idp = flee and any_(["FleeLoc", "IDPLoc", "IDPPost", "FleeCross"])
    ref = (flee and any_(["FleeLoc", "FleeCross"])
           and any_(["Apply", "Outcome", "12Mnths", "IntApply"]))
    doc = (not ref) and (any_(["Apply", "Outcome"]) or ((not flee) and has("Legal")))
    return ("both" if idp and ref else "idp" if idp else "ref" if ref
            else "doc" if doc else "flee" if flee else "none")


def data():
    Q = load()
    model = [{"code": m["code"], "title": m["title"], "core": bool(m.get("core")),
              "skip": m.get("skip", ""), "stem": m.get("stem", ""),
              "opts": m.get("opts", [])} for m in Q["model"]]
    codes = [m["code"] for m in model] + [c for c, _ in RELATED]
    sv_iso = {}
    for iso, c in Q["ctry"].items():
        for s in c.get("sv", []):
            sv_iso.setdefault(s, iso)
    X = Q.get("exc") or {"img": [], "row": {}, "cell": {}, "file": {}}
    rows = []
    for r in Q["bank"]:
        if r[2] not in codes:
            continue
        sim = (Q.get("sim") or {}).get(str(r[12]))
        k = str(r[12])
        # the question as printed: [index of a page crop] or [where, cells, file name]
        pr = ([X["row"][k]] if X["row"].get(k) is not None and X["file"].get(str(r[0]))
              else X["cell"][k] if X["cell"].get(k) and X["file"].get(str(r[0])) else None)
        rows.append({"s": r[0], "id": r[1], "item": r[2],
                     "al": r[3] if r[3] in ("same", "close", "partial", "different") else "other",
                     "dif": "" if r[4] in ("none", "n.a.") else r[4],
                     "orig": r[5], "lang": r[6], "en": r[7], "draft": bool(r[8]),
                     "opts": r[9], "note": r[10], "who": r[11], "ord": r[12],
                     "sim": sim, "pr": pr})
    surveys = []
    for i, (place, name) in enumerate(Q["surveys"]):
        asked = {x["item"] for x in rows if x["s"] == i}
        surveys.append({"place": place, "name": name, "iso": sv_iso.get(i, ""),
                        "kind": route_of(asked)})
    for i, s in enumerate(surveys):
        s["file"] = (X["file"].get(str(i)) or [""])[0]
    return {"model": model, "related": [{"code": c, "title": t} for c, t in RELATED],
            "surveys": surveys, "rows": rows, "img": X["img"]}


PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Questionnaires compared — EGRISS identification questions</title>
__EGRISSFONTS__
<style>
__EGRISSTOKENS__
*{box-sizing:border-box}
:root{--eg-container:1180px;--c-same:#1f4a8f;--c-close:#7fb0e0;--c-partial:#e0a93b;--c-different:#e2685f;--c-other:#b9c7dc}
body{margin:0;font-size:15px;line-height:1.55}
.w{max-width:1180px;margin:0 auto;padding:30px 24px 10px}
.figs{display:flex;gap:42px;flex-wrap:wrap;margin:0 0 26px;padding:22px 26px;background:var(--egriss-navy);border-radius:var(--radius-lg)}
.figs .eg-figure{color:var(--egriss-teal)}.figs .eg-figure-cap{color:rgba(255,255,255,.80);font-size:12.5px;max-width:22ch}
h2{font-size:20px;margin:38px 0 4px}h2+p.sub{color:var(--egriss-muted);margin:0 0 14px;max-width:78ch;font-size:14px}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--egriss-muted);margin:0 0 12px}
.key span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:4px;font:600 10px var(--font-mono);color:#fff;flex:0 0 auto}
.sw.same{background:var(--c-same)}.sw.close{background:var(--c-close);color:#10294f}.sw.partial{background:var(--c-partial);color:#3a2a00}
.sw.different{background:var(--c-different)}.sw.other{background:var(--c-other);color:#1d2940}
.card{background:#fff;border:1px solid var(--egriss-line);border-radius:var(--radius-md);padding:16px 18px;box-shadow:var(--shadow-xs)}
/* wording match */
.match{display:flex;height:26px;border-radius:6px;overflow:hidden;gap:2px;margin:4px 0 12px}
.match i{display:block;min-width:3px}
.mrow{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px 22px}
.mrow div b{font:600 22px var(--font-mono);color:var(--egriss-navy);display:block;line-height:1.1}
.mrow div span{font-size:13px;color:var(--egriss-muted)}
/* who can be identified */
.kinds{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.kinds button{all:unset;cursor:pointer;display:block;background:#fff;border:1px solid var(--egriss-line);border-radius:var(--radius-md);padding:12px 14px;box-sizing:border-box}
.kinds button:hover{border-color:var(--egriss-blue)}.kinds button[aria-pressed=true]{border-color:var(--egriss-blue);background:var(--egriss-tint);box-shadow:inset 0 0 0 1px var(--egriss-blue)}
.kinds b{font:600 24px var(--font-mono);color:var(--egriss-navy);display:block;line-height:1.1}
.kinds span{font-size:13px;font-weight:600;color:var(--egriss-ink);display:block;margin-top:3px}
.kinds small{font-size:12px;color:var(--egriss-muted);display:block;margin-top:3px;line-height:1.4}
/* coverage grid */
.gridwrap{overflow-x:auto;border:1px solid var(--egriss-line);border-radius:var(--radius-md);background:#fff}
table.grid{border-collapse:separate;border-spacing:0;font-size:13px;min-width:860px;width:100%}
table.grid th,table.grid td{padding:0;text-align:center}
table.grid thead th{position:sticky;top:0;background:#fff;z-index:2;border-bottom:1px solid var(--egriss-line);vertical-align:bottom}
table.grid thead th.grp{font:700 10.5px var(--font-head);letter-spacing:var(--ls-caps);text-transform:uppercase;color:var(--egriss-muted);padding:8px 4px 2px;border-bottom:0}
table.grid th.nm{text-align:left;position:sticky;left:0;background:#fff;z-index:1;min-width:250px;max-width:300px;border-right:1px solid var(--egriss-line)}
table.grid thead th.nm{z-index:3}
.colb{all:unset;cursor:pointer;display:block;width:100%;padding:6px 2px 7px;box-sizing:border-box;font:600 11px var(--font-mono);color:var(--egriss-navy)}
.colb small{display:block;font:400 10.5px/1.25 var(--font-body);color:var(--egriss-muted);height:40px;overflow:hidden;padding:0 2px}
.colb.core::before{content:"core";display:block;font:600 8.5px var(--font-head);letter-spacing:.08em;text-transform:uppercase;color:var(--egriss-blue)}
.colb:not(.core)::before{content:"\00a0";display:block;font-size:8.5px}
.colb:hover,.colb:focus-visible{background:var(--egriss-tint)}
.rowb{all:unset;cursor:pointer;display:block;width:100%;padding:6px 12px;box-sizing:border-box;text-align:left}
.rowb b{display:block;font-weight:600;color:var(--egriss-ink);font-size:13px}.rowb small{display:block;color:var(--egriss-muted);font-size:12px;line-height:1.3}
.rowb:hover,.rowb:focus-visible{background:var(--egriss-tint)}
table.grid tbody tr+tr th,table.grid tbody tr+tr td{border-top:1px solid #edf1f7}
table.grid td.gap,table.grid th.gap{width:10px;background:var(--egriss-paper);border-top:0!important;border-bottom:0!important}
.cell{all:unset;cursor:pointer;display:grid;place-items:center;width:26px;height:26px;margin:4px auto;border-radius:5px;font:600 10.5px var(--font-mono);color:#fff;box-sizing:border-box}
.cell.same{background:var(--c-same)}.cell.close{background:var(--c-close);color:#10294f}.cell.partial{background:var(--c-partial);color:#3a2a00}
.cell.different{background:var(--c-different)}.cell.other{background:var(--c-other);color:#1d2940}
.cell:hover,.cell:focus-visible{outline:2px solid var(--egriss-navy);outline-offset:1px}
.cell[aria-pressed=true]{outline:3px solid var(--egriss-navy);outline-offset:1px}
.none{display:block;width:6px;height:6px;border-radius:50%;background:#e3e9f2;margin:14px auto}
tr.dim{opacity:.28}
.tools{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin:0 0 10px;font-size:13px;color:var(--egriss-muted)}
.tools select,.tools input{font:inherit;font-size:13px;padding:6px 9px;border:1px solid var(--egriss-border-strong);border-radius:6px;background:#fff;color:var(--egriss-ink)}
/* by question */
.bq{display:grid;grid-template-columns:minmax(170px,280px) 1fr auto;gap:6px 12px;align-items:center;font-size:13px}
.bq .t{all:unset;cursor:pointer;color:var(--egriss-ink)}.bq .t:hover{text-decoration:underline}.bq .t i{font:600 11px var(--font-mono);font-style:normal;color:var(--egriss-muted);margin-right:6px}
.bq .b{display:flex;height:16px;gap:2px;background:#edf1f7;border-radius:4px;overflow:hidden}.bq .b i{display:block}
.bq .n{font:500 12px var(--font-mono);color:var(--egriss-muted);white-space:nowrap}
.bq .h{font:700 10.5px var(--font-head);letter-spacing:var(--ls-caps);text-transform:uppercase;color:var(--egriss-muted);grid-column:1/-1;margin-top:10px}
/* detail */
#detail{scroll-margin-top:16px;margin-top:16px}
#detail h3{margin:0 0 2px;font-size:17px}#detail .eyb{font:700 11px var(--font-head);letter-spacing:var(--ls-caps);text-transform:uppercase;color:var(--egriss-blue);margin:0 0 4px}
.ref{background:var(--egriss-tint);border-left:3px solid var(--egriss-blue);border-radius:0 6px 6px 0;padding:10px 14px;margin:10px 0 14px;font-size:14px}
.ref small{display:block;color:var(--egriss-muted);font-size:12.5px;margin-top:4px}.ref ol{margin:6px 0 0;padding-left:20px;font-size:13.5px}
.qq{border-top:1px solid var(--egriss-line);padding:12px 0}
.prt{margin:10px 0 4px}.prt img{max-width:100%;height:auto;display:block;border:1px solid var(--egriss-line);border-radius:6px;background:#fff}
.prt figcaption,.prn{font-size:12px;color:var(--egriss-muted);margin:5px 0 0}
.prt .tw{overflow-x:auto}.prt table{border-collapse:collapse;font-size:13px;background:#fff}
.prt td,.prt th{border:1px solid var(--egriss-line);padding:4px 8px;text-align:left;vertical-align:top;font-weight:400}.prt th{font-weight:600;background:var(--egriss-tint)}
.qq .hd{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;margin-bottom:5px;font-size:13px}
.qq .hd code{font:600 12px var(--font-mono);background:var(--egriss-tint);border:1px solid var(--egriss-line);border-radius:4px;padding:1px 6px}
.pill{font-size:12px;border-radius:999px;padding:1px 9px;border:1px solid var(--egriss-line);color:var(--egriss-ink);white-space:nowrap}
.qq p{margin:3px 0}.qq .orig{font-size:15px}.qq .en{color:var(--egriss-muted);font-size:14px}
.qq dl{display:grid;grid-template-columns:120px 1fr;gap:3px 12px;margin:8px 0 0;font-size:13px}.qq dt{color:var(--egriss-muted)}.qq dd{margin:0}
.sim{margin-top:8px;font-size:12.5px;color:var(--egriss-muted);background:var(--egriss-paper);border:1px dashed var(--egriss-border-strong);border-radius:6px;padding:7px 10px}
.sim b{color:var(--egriss-ink)}
.lk{all:unset;cursor:pointer;color:var(--egriss-blue);text-decoration:underline;font-size:13px}
.note{font-size:13px;color:var(--egriss-muted);max-width:80ch}
@media(max-width:700px){.bq{grid-template-columns:1fr auto}.bq .b{grid-column:1/-1;order:3}.qq dl{grid-template-columns:1fr}}
__EGRISSBASE__
</style></head><body>
__EGRISSMAST__
<div class="w">
<div class="figs" id="figs"></div>

<h2>How close the wording is</h2>
<p class="sub">Every identification question found in a questionnaire was matched to the EGRISS question it corresponds to and rated by a coder. The rating is about meaning as well as words: who is asked, what the answer options are, and the time and place the question refers to.</p>
<div class="card"><div class="match" id="match" role="img"></div><div class="mrow" id="mrow"></div></div>

<h2>Who each questionnaire can identify</h2>
<p class="sub">Worked out from the questions a questionnaire asks, not from who the survey sampled. Select a group to mark its questionnaires in the grid below.</p>
<div class="kinds" id="kinds"></div>

<h2>Which questionnaire asks which question</h2>
<p class="sub">One row per questionnaire, one column per EGRISS question, in the order the module asks them. A filled cell means the questionnaire has that question; the colour is the coder's rating of the closest one. Select a cell to read the wording, a column heading for the EGRISS question, or a name for the whole questionnaire. The <a href="findings.html">testing findings</a> count 19 questions: these 13, a second wording of the first, and five of the related topics.</p>
<div class="key" id="key"></div>
<div class="tools"><label>Order rows by <select id="ord"><option value="n">questions asked, most first</option><option value="a">country, A to Z</option><option value="k">who can be identified</option></select></label><label>Find <input id="find" type="search" placeholder="country or survey" autocomplete="off"></label><span id="shown"></span></div>
<div class="gridwrap"><table class="grid" id="grid"></table></div>
<div class="card" id="detail" hidden tabindex="-1"></div>

<h2>How often each question is asked</h2>
<p class="sub">For each question, the number of questionnaires that ask it, by the rating of their closest wording. The grey remainder did not ask it.</p>
<div class="card"><div class="bq" id="bq"></div></div>

<h2>Read with care</h2>
<ul class="note">
<li>The ratings are one coder's judgement, recorded with a note on what differs. They have not been reviewed by a second coder.</li>
<li>Where a question is not in English it was compared on an English translation; draft translations are marked.</li>
<li>The similarity percentage, where shown, is an estimate by a language model and has not been reviewed. The coder's rating is the one used in the grid.</li>
<li>&ldquo;Who can be identified&rdquo; follows from which questions are present. It does not say the questionnaire was designed for that purpose, or that it produces a correct count.</li>
<li>A questionnaire that does not ask a question may still cover the topic another way, for example through the sampling frame or a registration list.</li>
<li>Where the original questionnaire is in our files, each question is also shown as printed: a crop of the page, or the cells of the original spreadsheet or document. Open a questionnaire by its name to see them.</li>
<li>The country maps are in the <a href="https://egrisstats.github.io/egriss-portal/#idq">EGRISS portal</a>, which shows a summary of this record and links here.</li>
</ul>
</div>
__EGRISSFOOT__
<script>
const D = __DATA__;
const $=id=>document.getElementById(id), esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const AL=['same','close','partial','different','other'],
 ALN={same:'Same wording',close:'Close wording',partial:'Partial match',different:'Different wording',other:'Not rated'},
 ALD={same:'asks the same thing, of the same people, with the same options',close:'same concept, with minor differences',partial:'overlaps, but a substantial part differs or is missing',different:'another concept or approach to the same topic',other:'recorded, not rated'},
 ALL={same:'S',close:'C',partial:'P',different:'D',other:'·'}, RANK={same:0,close:1,partial:2,different:3,other:4};
const KIND={both:['IDPs and refugees','Asks who fled, separates inside the country from across a border, and asks about a protection application.'],
 idp:['IDPs only','Asks who fled and where. No question on a protection application.'],
 ref:['Refugees only','Asks who fled across a border and about a protection application.'],
 doc:['By document or status only','No question on having fled leads to a border question; people can be picked out only through documents or an application.'],
 flee:['Displacement asked, not split','Asks whether people had to flee, without separating inside the country from across a border.'],
 none:['No identification route','Only related topics are asked, such as citizenship or reason for moving.']};
const DIFN={options:'answer options',concept:'concept',terminology:'terminology',routing:'who is asked',documentation:'documentation'};
const COLS=D.model.map((m,i)=>({code:m.code,title:m.title,core:m.core,n:i+1,m})).concat(D.related.map(r=>({code:r.code,title:r.title,rel:1})));
const NS=D.surveys.length, by={};
D.rows.forEach(r=>{(by[r.s+'|'+r.item]=by[r.s+'|'+r.item]||[]).push(r)});
Object.values(by).forEach(a=>a.sort((x,y)=>x.ord-y.ord));
const best=(s,c)=>{const a=by[s+'|'+c];return a?a.slice().sort((x,y)=>RANK[x.al]-RANK[y.al])[0].al:null};
const nAsked=s=>D.model.filter(m=>by[s+'|'+m.code]).length;
const modRows=D.rows.filter(r=>D.model.some(m=>m.code===r.item));

/* key figures */
$('figs').innerHTML=[[NS,'questionnaires compared'],[new Set(D.surveys.map(s=>s.iso).filter(Boolean)).size,'countries'],[D.model.length,'EGRISS identification questions'],[D.rows.length,'questions matched to them or to a related topic']]
 .map(x=>`<div><span class="eg-figure">${x[0]}</span><span class="eg-figure-cap">${x[1]}</span></div>`).join('');

/* wording match */
{const c={};AL.forEach(a=>c[a]=modRows.filter(r=>r.al===a).length);const t=modRows.length,use=AL.filter(a=>c[a]);
 $('match').innerHTML=use.map(a=>`<i style="flex:${c[a]} 0 0;background:var(--c-${a})" title="${ALN[a]}: ${c[a]}"></i>`).join('');
 $('match').setAttribute('aria-label',use.map(a=>ALN[a]+' '+c[a]).join(', ')+', of '+t+' questions matched to one of the 13');
 $('mrow').innerHTML=use.map(a=>`<div><b>${c[a]}</b><span><i class="sw ${a}" style="display:inline-grid;vertical-align:-3px;margin-right:5px">${ALL[a]}</i>${ALN[a]}: ${ALD[a]}</span></div>`).join('');
 $('key').innerHTML=use.map(a=>`<span><i class="sw ${a}">${ALL[a]}</i>${ALN[a]}</span>`).join('')+'<span><i class="none" style="margin:0 6px"></i>not asked</span><span>A small number in a cell: more than one question on that topic.</span>'}

/* who can be identified */
let fKind=null;
function kinds(){const ks=Object.keys(KIND).filter(k=>D.surveys.some(s=>s.kind===k));
 $('kinds').innerHTML=ks.map(k=>`<button type="button" data-k="${k}" aria-pressed="${fKind===k}"><b>${D.surveys.filter(s=>s.kind===k).length}</b><span>${KIND[k][0]}</span><small>${KIND[k][1]}</small></button>`).join('')}
$('kinds').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;fKind=fKind===b.dataset.k?null:b.dataset.k;kinds();grid()});

/* coverage grid */
let sel=null;
function grid(){const o=$('ord').value,q=$('find').value.trim().toLowerCase();
 let idx=D.surveys.map((s,i)=>i).filter(i=>!q||(D.surveys[i].place+' '+D.surveys[i].name).toLowerCase().includes(q));
 const nm=i=>D.surveys[i].place+' '+D.surveys[i].name, KO=Object.keys(KIND);
 idx.sort((a,b)=>o==='a'?nm(a).localeCompare(nm(b)):o==='k'?(KO.indexOf(D.surveys[a].kind)-KO.indexOf(D.surveys[b].kind))||nAsked(b)-nAsked(a):nAsked(b)-nAsked(a)||nm(a).localeCompare(nm(b)));
 $('shown').textContent=idx.length===NS?'':idx.length+' of '+NS+' shown';
 const head=`<thead><tr><th class="nm grp"></th><th class="grp" colspan="${D.model.length}">The 13 EGRISS questions, in order</th><th class="gap"></th><th class="grp" colspan="${D.related.length}">Related topics</th></tr><tr><th class="nm" scope="col" style="padding:6px 12px;font-weight:600;font-size:12px;color:var(--egriss-muted)">Questionnaire</th>`+
  COLS.map((c,k)=>(k===D.model.length?'<th class="gap"></th>':'')+`<th scope="col"><button type="button" class="colb${c.core?' core':''}" data-col="${c.code}" title="${esc(c.title)}">${c.rel?'':c.n}<small>${esc(c.title)}</small></button></th>`).join('')+'</tr></thead>';
 const body=idx.map(i=>{const s=D.surveys[i];return `<tr class="${fKind&&s.kind!==fKind?'dim':''}"><th class="nm" scope="row"><button type="button" class="rowb" data-row="${i}"><b>${esc(s.place)}</b><small>${esc(s.name)} · ${nAsked(i)} of ${D.model.length} · ${KIND[s.kind][0]}</small></button></th>`+
  COLS.map((c,k)=>{const a=by[i+'|'+c.code],b=best(i,c.code);return (k===D.model.length?'<td class="gap"></td>':'')+`<td>${a?`<button type="button" class="cell ${b}" data-cell="${i}|${c.code}" aria-pressed="${sel===i+'|'+c.code}" aria-label="${esc(s.place)}, ${esc(c.title)}: ${ALN[b]}${a.length>1?', '+a.length+' questions':''}" title="${esc(c.title)}: ${ALN[b]}">${a.length>1?a.length:ALL[b]}</button>`:'<span class="none" aria-label="not asked"></span>'}</td>`}).join('')+'</tr>'}).join('');
 $('grid').innerHTML=head+'<tbody>'+(body||`<tr><td colspan="${COLS.length+2}" style="padding:18px;color:var(--egriss-muted)">No questionnaire matches that name.</td></tr>`)+'</tbody>'}
$('ord').addEventListener('change',grid);$('find').addEventListener('input',grid);

/* detail */
function refBox(c){const m=c.m;return m?`<div class="ref"><b>EGRISS question ${c.n} · ${esc(m.title)}${m.core?' · core':''}</b><div>${esc(m.stem)}</div>${m.opts.length?`<ol>${m.opts.map(o=>`<li>${esc(o)}</li>`).join('')}</ol>`:''}<small>${esc(m.skip)}</small></div>`
 :`<div class="ref"><b>${esc(c.title)}</b><small>A related topic, not one of the 13 questions of the module.</small></div>`}
function simHtml(r){const v=r.sim;if(!v)return '';const pct=Math.round((v[0]+v[1]+v[2]+v[3])/12*100),N=['concept','who is asked','answer options','time and place'];
 return `<div class="sim"><b>${pct}%</b> similar to the EGRISS question, estimated by a language model and not reviewed (${N.map((n,k)=>n+' '+v[k]+' of 3').join(', ')}).${v[4]?' '+esc(v[4])+(/[.!?]$/.test(v[4])?'':'…'):''}</div>`}
/* the question as printed: a crop of the original page, or the cells of the original file */
function printed(r,seen){const p=r.pr,f=D.surveys[r.s].file;if(!p)return '';
 if(p.length===1){const g=D.img[p[0]],pg=g[3]?'page '+g[3]:'';
  if(seen){if(seen.has(p[0]))return `<p class="prn">As printed: in the excerpt above${pg?' ('+pg+')':''}</p>`;seen.add(p[0])}
  return `<figure class="prt"><a href="${esc(g[0])}" target="_blank" rel="noopener" title="Open the excerpt at full size"><img loading="lazy" src="${esc(g[0])}" width="${g[1]}" height="${g[2]}" alt="The question as printed in the questionnaire${pg?', '+pg:''}"></a><figcaption>As printed · ${esc(g[4]||f)}${pg?' · '+pg:''}</figcaption></figure>`}
 return `<figure class="prt"><div class="tw"><table>${p[1].map((row,n)=>`<tr>${row.map(c=>n?`<td>${esc(c).replace(/\n/g,'<br>')}</td>`:`<th>${esc(c)}</th>`).join('')}</tr>`).join('')}</table></div><figcaption>As written in the file · ${esc(p[2]||f)}${p[0]?' · '+esc(p[0]):''}</figcaption></figure>`}
function qHtml(r,showSurvey,showItem,seen){const s=D.surveys[r.s],c=COLS.find(x=>x.code===r.item);
 return `<div class="qq"><div class="hd">${showSurvey?`<button type="button" class="lk" data-row="${r.s}">${esc(s.place)} · ${esc(s.name)}</button>`:''}${showItem?`<button type="button" class="lk" data-col="${r.item}">${c.rel?'':c.n+'. '}${esc(c.title)}</button>`:''}<code>${esc(r.id)}</code><span class="pill"><i class="sw ${r.al}" style="display:inline-grid;width:14px;height:14px;font-size:8.5px;vertical-align:-2px;margin-right:5px">${ALL[r.al]}</i>${ALN[r.al]}</span>${r.dif?`<span class="pill">differs in: ${esc(DIFN[r.dif]||r.dif)}</span>`:''}</div>
  <p class="orig" lang="${esc(r.lang)}">${esc(r.orig)}</p>${r.en&&r.lang!=='en'?`<p class="en">In English${r.draft?' (draft translation)':''}: ${esc(r.en)}</p>`:''}
  <dl>${r.opts?`<dt>Answer options</dt><dd>${esc(r.opts)}</dd>`:''}${r.who?`<dt>Who is asked</dt><dd>${esc(r.who)}</dd>`:''}${r.note?`<dt>Coder's note</dt><dd>${esc(r.note)}</dd>`:''}</dl>${printed(r,seen)}${simHtml(r)}</div>`}
function show(html){const d=$('detail');d.innerHTML=html+'<p style="margin:10px 0 0"><button type="button" class="lk" data-close="1">Close</button></p>';d.hidden=false;d.scrollIntoView({behavior:'smooth',block:'nearest'});d.focus({preventScroll:true})}
function openCell(key){const [i,code]=key.split('|'),s=D.surveys[+i],c=COLS.find(x=>x.code===code),a=by[key]||[];sel=key;grid();
 show(`<p class="eyb">${esc(s.place)} · ${esc(s.name)}</p><h3>${c.rel?'':c.n+'. '}${esc(c.title)}</h3>${refBox(c)}<p class="note" style="margin:0">${a.length} question${a.length===1?'':'s'} in this questionnaire on this topic.</p>${a.map(r=>qHtml(r)).join('')}`)}
function openCol(code){const c=COLS.find(x=>x.code===code),a=D.rows.filter(r=>r.item===code).sort((x,y)=>RANK[x.al]-RANK[y.al]||x.s-y.s),n=new Set(a.map(r=>r.s)).size;sel=null;grid();
 show(`<p class="eyb">${c.rel?'Related topic':'EGRISS question '+c.n+' of '+D.model.length}</p><h3>${esc(c.title)}</h3>${refBox(c)}<p class="note" style="margin:0">Asked by ${n} of ${NS} questionnaires${a.length>n?', in '+a.length+' questions':''}. Closest wording first.</p>${a.map(r=>qHtml(r,true)).join('')}`)}
function openRow(i){const s=D.surveys[i],a=D.rows.filter(r=>r.s===i).sort((x,y)=>x.ord-y.ord),miss=D.model.filter(m=>!by[i+'|'+m.code]);sel=null;grid();
 show(`<p class="eyb">${esc(s.place)}</p><h3>${esc(s.name)}</h3><p class="note" style="margin:4px 0 0"><b style="color:var(--egriss-ink)">${KIND[s.kind][0]}.</b> ${KIND[s.kind][1]} Asks ${nAsked(i)} of the ${D.model.length} EGRISS questions.${miss.length?' Not asked: '+miss.map(m=>esc(m.title)).join(', ')+'.':''}</p><p class="note" style="margin:6px 0 0">Its identification questions, in the order they are asked.</p>${(seen=>a.map(r=>qHtml(r,false,true,seen)).join(''))(new Set())}`);history.replaceState(null,'','#q='+i)}
document.addEventListener('click',e=>{const t=e.target.closest('[data-cell],[data-col],[data-row],[data-close]');if(!t)return;
 if(t.dataset.close){$('detail').hidden=true;sel=null;grid();history.replaceState(null,'',location.pathname+location.search);return}
 if(t.dataset.cell)openCell(t.dataset.cell);else if(t.dataset.col)openCol(t.dataset.col);else openRow(+t.dataset.row)});

/* by question */
$('bq').innerHTML=COLS.map((c,k)=>{const cnt={};AL.forEach(a=>cnt[a]=0);let n=0;for(let i=0;i<NS;i++){const b=best(i,c.code);if(b){cnt[b]++;n++}}
 return (k===0?'<div class="h">The 13 EGRISS questions</div>':k===D.model.length?'<div class="h">Related topics</div>':'')+`<button type="button" class="t" data-col="${c.code}"><i>${c.rel?'':c.n}</i>${esc(c.title)}</button><div class="b" role="img" aria-label="${n} of ${NS} questionnaires: ${AL.filter(a=>cnt[a]).map(a=>ALN[a]+' '+cnt[a]).join(', ')||'none'}">${AL.filter(a=>cnt[a]).map(a=>`<i style="width:${cnt[a]/NS*100}%;background:var(--c-${a})" title="${ALN[a]}: ${cnt[a]}"></i>`).join('')}</div><span class="n">${n} of ${NS}</span>`}).join('');

kinds();grid();
/* a link can open one questionnaire: compared.html#q=29 */
{const m=/^#q=(\d+)$/.exec(location.hash);if(m&&D.surveys[+m[1]])openRow(+m[1])}
</script>
</body></html>
"""


def render():
    d = data()
    blob = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    n = len(d["surveys"])
    return (PAGE
            .replace("__EGRISSFONTS__", EG.FONTS)
            .replace("__EGRISSTOKENS__", EG.TOKENS)
            .replace("__EGRISSBASE__", EG.BASE)
            .replace("__EGRISSMAST__", EG.masthead(
                here="compared.html",
                eyebrow="Reference · Questionnaires compared",
                title="How %d questionnaires ask the identification questions" % n,
                lede="Questionnaires already used or drafted, set against the 13 EGRISS "
                     "identification questions: which questions each one asks, how close the "
                     "wording is, and whether its questions can tell refugees and internally "
                     "displaced people apart."))
            .replace("__EGRISSFOOT__", EG.sitefoot(
                "Summarised in the "
                '<a href="https://egrisstats.github.io/egriss-portal/#idq">EGRISS portal</a> '
                "&middot; ratings are one coder&rsquo;s judgement &middot; "
                '<a href="questions.html">build a questionnaire</a>'))
            .replace("__DATA__", blob)), d


def main():
    html, d = render()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
    else:
        from paths import OUT
        out = OUT / NAME
    out.write_text(html, encoding="utf-8")
    print("wrote %s (%.2f MB): %d questionnaires, %d questions"
          % (out, out.stat().st_size / 1e6, len(d["surveys"]), len(d["rows"])))


if __name__ == "__main__":
    main()
