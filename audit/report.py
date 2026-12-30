# audit/report.py
"""Write report.json (for the computer) and report.html (for a person)."""
from pathlib import Path
from jinja2 import Environment
from audit import advice
from audit.decide import settle
from audit.models import StageResult
from audit.settings import read_input
from audit.stage import file_for, load, main, proof_items, results_of
from audit.watch import for_report
from audit.words import approved_by, clock, say

SOURCE = {"speech": "Speech", "screen": "Screen text", "visual": "Pictures", "sound": "Music and sound", "caption": "Caption", "gemini": "Google Gemini"}
STATE = {"done": "read", "nothing": "nothing found", "not_given": "not given yet", "wrong_language": "NOT read: other language",
         "partial": "partly read", "failed": "NOT read"}
CARD = {"listen": "Listen and confirm", "look": "Look and confirm", "legal": "Legal: a person decides",
        "proof": "Needs proof", "ask_brand": "Ask the brand"}
PART = {"hook": "Hook", "intro": "Introduction", "product": "Product", "claim": "Claims and offer", "ending": "Ending", "other": "Other talk",
        "opening": "First seconds", "early": "First half", "middle": "Second half"}
FIX = {"caption": "Change the caption or post settings", "edit": "Edit the video", "voice_over": "Re-record or trim the words",
       "reshoot": "Film this part again", "ask_brand": "Ask the brand", "person": "A person decides"}


def collect(run_dir, results=None, decision=None) -> dict:
    """results and decision are given again after a person has reviewed something."""
    run_dir = Path(run_dir)
    last = 2 if file_for(run_dir, "verify", 2).exists() else 1
    context, timeline, facts = (load(run_dir, s).data if s != "timeline" else load(run_dir, s)
                                for s in ("context", "timeline", "prepare"))
    rules = {r["id"]: r for r in context["rules"]}
    logo = set(timeline.data.get("logo_ids", []))
    items = {i.id: i for i in proof_items(run_dir, last)}
    watched = load(run_dir, "watch")
    decision = decision or load(run_dir, "decide").data
    waiting = {i for ids in decision["waiting_groups"].values() for i in ids}
    rows = []
    for r in (results_of(run_dir, "verify", last) if results is None else results):
        item = items.get(r.proof_id or "")
        found = r.result != "met" and r.quote != ""
        rows.append({**r.model_dump(), "found": found, "confirmed_rule": rules[r.rule_id]["status"] == "confirmed", "rule": rules[r.rule_id]["text"], "rule_source": rules[r.rule_id]["source"],
                     "why": why(rules[r.rule_id]), "frame": item.frame if item else None, "fix": advice.fix_for(rules[r.rule_id], r.model_dump(), item.source if item else "", context["form"]["state"]),
                     "proof_source": SOURCE[item.source] if item else "", "line": item.text if item else "",
                     "group": "must_fix" if r.rule_id in decision["creator_may_see"] else
                              "waiting" if r.rule_id in waiting else "quiet" if settle(r) == "quiet" else "good"})
    rows.sort(key=lambda r: (not r["found"], r["result"] != "not_met", r["start"] or 0))
    tips = load(run_dir, "tips")
    tips = tips.data if tips.status == "done" else {"tips": [], "good": [], "parts": []}
    good = list(tips["good"])
    good += [say("good.code_right", right=r["quote"], at=clock(r["start"])) for r in rows
             if r["group"] == "good" and rules[r["rule_id"]]["check"] == "exact_code" and r["start"] is not None]
    differ = watched.data.get("differences") or timeline.data.get("differences", [])
    doubtful = {r["proof_id"] for r in rows if r["found"] and r["review"] != "no_problem"} | {d["speech_id"] for d in differ}
    srt = advice.subtitles(items.values(), doubtful | {i.replaces for i in items.values() if i.id in doubtful}, run_dir / "subtitles.srt")
    seen = load(run_dir, "product")
    stages = {f.stem: load(run_dir, f.stem) for f in run_dir.glob("*.json") if f.stem not in ("input", "report", "pack", "compare")
              and not f.stem.endswith("_2")}
    given = read_input(run_dir)
    return {
        "decision": decision, "input": {k: given[k] for k in ("original_name", "video", "sha256", "today")},
        "brand": context["brand"], "brief": context["brief"], "never_say": context["never_say"], "form": context["form"],
        "seconds": facts["seconds"], "results": rows, "questions": context["questions"],
        "left_out": context["left_out"], "coverage": [{**c.model_dump(), "label": "NOT checked" if c.source == "sound" and stages["sound"].status == "skipped"
                      else STATE[c.status]} for c in timeline.coverage],
        "watch": for_report(watched) if file_for(run_dir, "watch").exists() else None,
        "tips": tips["tips"], "areas": tips.get("areas", []), "good": good, "parts": [{**p, "title": PART[p["name"]]} for p in tips["parts"]],
        "parts_note": load(run_dir, "parts").data.get("note", ""), "subtitles": srt, "sentences_approved": approved_by(),
        "message": advice.message(context["brand"], context["form"]["state"], rows, decision["waiting"], good, tips["tips"]),
        "photos": seen.data if seen.status == "done" else {}, "proof_files": [f"proof/{p.name}" for p in sorted((run_dir / "proof").glob("*"))],
        "differences": differ,
        "not_built": [s.data["note"] for s in stages.values() if s.status == "skipped" and "note" in s.data],
        "timeline": [i.model_dump() for i in timeline.items if not i.block and i.id not in logo],
        "logo_text": [i.model_dump() for i in timeline.items if i.id in logo],
        "stages": {n: {"status": s.status, "seconds": s.seconds, "error": s.error} for n, s in stages.items()},
        "versions": {k: v for s in stages.values() for k, v in s.versions.items()}}


def why(rule) -> str:
    if rule["check"] in ("other_brand", "product", "music"):
        return "This is our own check. A person decides."
    if rule["campaign"] != "all":
        return "It is in the campaign brief."
    if rule["brand"] != "all":
        return "It is a rule for this brand."
    return "It is a law or platform rule."


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{{ d.brand }}: {{ d.input.original_name }}</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f5f5f2;color:#1c1c1a}main{max-width:1080px;margin:auto;padding:20px}
h1{font-size:28px;margin:0 0 4px}h2{font-size:20px;margin:32px 0 8px}section,.top{background:#fff;border:1px solid #ddd;border-radius:8px;padding:16px;margin:10px 0}
.top{display:flex;gap:24px;flex-wrap:wrap}.top video{width:230px;max-height:420px;background:#000;border-radius:6px}.top>div{flex:1;min-width:280px}
.decision{border-left:8px solid #b26a00;padding-left:14px}.decision.fix,.decision.stop{border-color:#b3261e}.decision.ready{border-color:#1b6e3c}
.row{border-top:1px solid #e6e6e2;padding:10px 0;display:flex;gap:14px}.row:first-of-type{border-top:0}.row img{width:84px;height:auto;align-self:start;border-radius:4px}
button.t{font:inherit;border:1px solid #888;background:#fff;border-radius:4px;padding:0 8px;cursor:pointer}q{background:#fff3c4}small,.dim{color:#5a5a55}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:6px 8px;border-top:1px solid #e6e6e2;vertical-align:top}textarea{width:100%;box-sizing:border-box;font:inherit;padding:10px}summary{cursor:pointer;font-weight:600}
</style><main>
{% macro time(t) %}{% if t is not none %}<button class="t" data-t="{{ t }}">▶ {{ t|clock }}</button>{% endif %}{% endmacro %}
{% macro row(r) %}<div class="row">{% if r.frame %}<img src="{{ r.frame }}" alt="Proof frame">{% endif %}<div>
<b>{{ r.rule }}</b> {{ time(r.start) }}<br>
{% if r.quote %}{{ r.proof_source }}: <q>{{ r.quote }}</q> in “{{ r.line }}”<br>{% endif %}{{ r.reason }}{% if r.review %}<br><b>A person said: {{ "this is a problem" if r.review == "problem" else "not a problem" }}.</b>{% endif %}
{% if r.group == "must_fix" %}<br><b>What to do ({{ fixname[r.fix.kind] }}):</b> {{ r.fix.do }} {{ r.fix.done }}{% elif r.found and r.fix.kind != "person" %}<br><span class="dim">If you agree that it is a problem ({{ fixname[r.fix.kind] }}): {{ r.fix.do }}</span>{% endif %}
<br><small>{{ r.why }}{% if not r.confirmed_rule %} Nobody has confirmed this rule yet.{% endif %} Source: {{ r.rule_source }}</small></div></div>{% endmacro %}
<h1>{{ d.brand }}: video check</h1><div class="dim">{{ d.input.original_name }} · {{ d.seconds|clock }} · checked on {{ d.input.today }} · brief: {{ d.brief or "none" }}</div>
<div class="top"><video id="v" src="{{ d.input.video }}" controls preload="metadata"></video><div>
<div class="decision {{ {'Changes needed':'fix','Do not publish':'stop','Ready for your sign-off':'ready'}.get(d.decision.decision,'') }}">
<h1>{{ d.decision.decision }}</h1>
<b>{{ d.decision.must_fix }}</b> to fix · <b>{{ d.decision.waiting }}</b> waiting for a person ({{ d.results|selectattr("group","equalto","waiting")|selectattr("found")|list|length }} found, please confirm) · <b>{{ d.decision.checks_done }}</b> of <b>{{ d.decision.checks_total }}</b> checks finished</div>
<p>{% if d.decision.must_fix == 0 %}No must-fix problem was found so far. {% endif %}{% if d.decision.waiting %}The tool was not sure about {{ d.decision.waiting }} checks, so a person must look.{% endif %} A person always signs off.</p>
<p><b>Never-say list:</b> {{ d.never_say }}</p></div></div>
<h2>What the tool read</h2><section><table>{% for c in d.coverage %}<tr><td><b>{{ source[c.source] }}</b></td><td>{{ c.label }}</td><td>{{ c.note }}</td></tr>{% endfor %}</table>
{% if d.not_built %}<p><b>Not checked in this version:</b></p><ul>{% for n in d.not_built %}<li>{{ n }}</li>{% endfor %}</ul>{% endif %}</section>
{% if d.watch %}<h2>What Gemini saw</h2><section><p>{{ d.watch.note }}</p>{% if d.watch.used %}
{% if d.watch.message %}<p><b>Main message:</b> {{ d.watch.message }} <small>AI's idea.</small></p>{% endif %}
{% if d.watch.compared %}<table><tr><th>Time<th>What<th>Our tools<th>Gemini<th>Result</tr>{% for c in d.watch.compared %}<tr><td>{{ time(c.start) }}</td><td>{{ c.what }}</td><td>{{ c.ours }}</td><td>{{ c.gemini }}</td><td>{{ c.result }}</td></tr>{% endfor %}</table>{% endif %}
{% if d.watch.sections %}<details><summary>The video, part by part</summary><table>{% for s in d.watch.sections %}<tr><td>{{ time(s.start) }}</td><td><b>{{ s.purpose }}</b></td><td>{{ s.what }}</td></tr>{% endfor %}</table></details>{% endif %}
{% if d.watch.products %}<details><summary>Product moments</summary><table>{% for p in d.watch.products %}<tr><td>{{ time(p.start) }}</td><td>{{ p.what }}</td></tr>{% endfor %}</table></details>{% endif %}{% endif %}</section>{% endif %}
{% set fix = order(d.results|selectattr("group","equalto","must_fix")|list) %}
<h2>Must fix ({{ fix|length }})</h2><section>{% for r in fix %}{{ row(r) }}{% else %}Nothing proven so far.{% endfor %}</section>
{% set likely = d.results|selectattr("group","equalto","waiting")|selectattr("found")|list %}
<h2>Found, please confirm ({{ likely|length }})</h2><section><p>The tool found these in the video. A person must confirm them before the creator is told.</p>{% for r in likely %}{{ row(r) }}{% else %}Nothing found.{% endfor %}</section>
<h2>Other checks waiting for a person ({{ d.decision.waiting - likely|length }})</h2>
{% for key, ids in d.decision.waiting_groups.items() %}{% set rest = d.results|rejectattr("found")|selectattr("rule_id","in",ids)|list %}{% if rest %}<section><details><summary>{{ card[key] }} ({{ rest|length }})</summary>{% for r in rest %}{{ row(r) }}{% endfor %}</details></section>{% endif %}{% endfor %}
{% if d.photos.closest or d.photos.logo_at %}<h2>Compare with the brand's photos</h2><section><p>The tool only finds the closest pictures. It cannot say that it is the same product.</p>
{% for c in d.photos.closest %}<div class="row"><img src="{{ c.photo }}" alt="Brand photo"><div>Brand photo: {{ c.name }}</div>{% for m in c.moments %}<div><img src="{{ m.frame }}" alt="Frame"><br>{{ time(m.time) }}</div>{% endfor %}</div>{% endfor %}
{% if d.photos.logo_at %}<p>The logo seems to be at {% for m in d.photos.logo_at %}{{ time(m.time) }} {% endfor %}</p>{% endif %}</section>{% endif %}
{% if d.proof_files %}<h2>Proof files ({{ d.proof_files|length }})</h2><section><p>The tool did not read them. A person must open and check them.</p>{% for p in d.proof_files %}<a href="{{ p|urlencode }}">{{ p }}</a><br>{% endfor %}</section>{% endif %}
{% if d.differences %}<h2>Speech and screen text differ ({{ d.differences|length }})</h2><section><p>The tool may have misheard, or the subtitle may be wrong. Please listen.</p><table><tr><th>Time<th>Heard<th>On screen</tr>
{% for x in d.differences %}<tr><td>{{ time(x.start) }}</td><td>{{ x.heard }}</td><td>{{ x.shown or "no subtitle" }}{% if x.gemini %} <small>Gemini heard: {{ x.gemini }}</small>{% endif %}</td></tr>{% endfor %}</table></section>{% endif %}
{% for key, title, text in [("reminder", "Before posting", "A video cannot show these. Check them when you post."), ("note", "Good to know", "The tool found these. They look normal, so it does not ask."), ("nothing_found", "Checked, nothing found", "The tool searched and found nothing. It can miss something, so watch the whole video before you sign off."), ("not_read", "Nothing found, but not all words were read", "Please listen to the video for these.")] %}
{% set some = d.results|selectattr("group","equalto","quiet")|selectattr("quiet","equalto",key)|list %}{% if some %}<h2>{{ title }} ({{ some|length }})</h2><section><details><summary>{{ text }}</summary>{% for r in some %}{{ row(r) }}{% endfor %}</details></section>{% endif %}{% endfor %}
{% set good = d.results|selectattr("group","equalto","good")|list %}
<h2>Checked and fine ({{ good|length }})</h2><section>{% for r in good %}{{ row(r) }}{% else %}No check is fully finished yet.{% endfor %}</section>
{% if d.good %}<h2>What is good</h2><section><ul>{% for g in d.good %}<li>{{ g }}</li>{% endfor %}</ul></section>{% endif %}
{% if d.areas %}<h2>Improvement areas</h2><section><p>These are only ideas. They never change the decision.</p>
{% for a in d.areas %}<div class="row"><div><b>{{ a.title }}: {{ {"good":"Good","better":"Can be better","unknown":"Could not tell"}[a.state] }}</b>{% if a.note %}<br>{{ a.note }}{% endif %}
{% if a.checks %}<br><b>{{ a.checks|selectattr("state","equalto","found")|list|length }} of {{ a.checks|length }} points found</b> <small>AI's idea, from {{ a.by }}</small>{% for c in a.checks %}<br>{{ {"found":"Yes","missing":"Not found","unsure":"Not sure"}[c.state] }}: {{ c.name }}{% if c.quote %} {{ time(c.start) }} "{{ c.quote }}"{% endif %}{% endfor %}{% endif %}
{% for p in a.points %}<p>{{ time(p.start) }} <b>What to do:</b> {{ p.text }}{% if p.by_ai %} <small>AI's idea. It is not in the message.</small>{% endif %}<br><b>Why:</b> {{ p.why }}<br><b>Done when:</b> {{ p.done }}</p>{% endfor %}</div></div>{% endfor %}</section>
{% elif d.parts %}<h2>Ideas for each part ({{ d.tips|length }})</h2><section><p>These are only ideas. They never change the decision. {{ d.parts_note }}</p>
{% for p in d.parts %}<div class="row"><div><b>{{ p.title }}</b> {{ time(p.start) }} to {{ p.end|clock }}<br>{% for t in d.tips if t.part == p.key %}{{ t.text }}{% if t.by_ai %} <small>AI's idea. It is not in the message.</small>{% endif %}<br>{% else %}<span class="dim">No idea from the tool for this part.</span>{% endfor %}</div></div>{% endfor %}</section>{% endif %}
{% if d.message %}<h2>Message for the creator</h2><section>{% if d.decision.waiting %}<p><b>Do not send it yet.</b> {{ d.decision.waiting }} checks still wait for a person.</p>{% endif %}
<textarea id="m" readonly rows="16">{{ d.message }}</textarea><br><button class="t" id="copy">Copy</button>{% if not d.sentences_approved %} <small>Nobody has approved these ready-made sentences yet.</small>{% endif %}
{% if d.subtitles %}<p><a href="{{ d.subtitles.file }}" download>Subtitle file</a>: {{ d.subtitles.lines }} subtitles, made from what was heard. {% if d.subtitles.check %}{{ d.subtitles.check }} spoken lines are marked [CHECK]. Correct them first.{% endif %} Read all of it before you use it.</p>{% endif %}</section>{% endif %}
{% if d.questions %}<h2>Questions for the brand ({{ d.questions|length }})</h2><section><ul>{% for q in d.questions %}<li>{{ q.question }} <span class="dim">{{ q.why }}</span></li>{% endfor %}</ul></section>{% endif %}
<h2>Everything that was read</h2><section><details><summary>{{ d.timeline|length }} lines</summary><table>{% for i in d.timeline %}<tr><td>{{ time(i.start) }}</td><td>{{ source[i.source] }}</td><td>{{ i.text }}{% if i.source == "screen" %} <small>seen in {{ i.readings }} frames</small>{% endif %}</td></tr>{% endfor %}</table></details>
{% if d.logo_text %}<details><summary>{{ d.logo_text|length }} readings of small text that stays in one place, such as a logo</summary><p>Small text is often misread. The rules still search it.</p><table>{% for i in d.logo_text %}<tr><td>{{ time(i.start) }}</td><td>{{ i.text }}</td></tr>{% endfor %}</table></details>{% endif %}</section>
<section><details><summary>Time and versions</summary><table>{% for n, s in d.stages.items() %}<tr><td>{{ n }}</td><td>{{ s.status }}</td><td>{{ s.seconds }} s</td><td>{{ s.error }}</td></tr>{% endfor %}</table>
<p>{% for k, v in d.versions.items() %}{{ k }} {{ v }}; {% endfor %}</p><p>Rules left out, because they do not fit this video: {{ d.left_out|join(", ") or "none" }}</p></details></section>
</main><script>document.querySelectorAll("button.t").forEach(b=>b.onclick=()=>{const v=document.getElementById("v");v.currentTime=Math.max(0,b.dataset.t-0.3);v.play();v.scrollIntoView({behavior:"smooth",block:"center"})});const c=document.getElementById("copy");if(c)c.onclick=()=>{document.getElementById("m").select();document.execCommand("copy");c.textContent="Copied"}</script></html>"""


def html(data: dict) -> str:
    env = Environment(autoescape=True)        # text from a video can never become page code
    env.filters["clock"] = clock
    return env.from_string(PAGE).render(d=data, source=SOURCE, card=CARD, fixname=FIX, order=advice.in_order)


def work(run_dir, pass_no):
    data = collect(run_dir)
    groups = [r["group"] for r in data["results"]]
    d = data["decision"]
    if (groups.count("must_fix"), groups.count("waiting"), groups.count("quiet"), len(groups)) != (d["must_fix"], d["waiting"], d["quiet"], d["checks_total"]):
        raise ValueError("the counts in the report do not match the decision")
    (Path(run_dir) / "report.html").write_text(html(data), encoding="utf-8")
    return StageResult(status="done", data=data)


if __name__ == "__main__":
    main("report", work)
