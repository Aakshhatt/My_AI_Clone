import base64
import os
import secrets
import time
import tempfile
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from groq import Groq
from fishaudio import FishAudio
from fishaudio.types import ReferenceAudio
from fishaudio.utils import save

about_me = """
My name is Akshat Saxena. I am from Lucknow. I talk in a friendly, simple way.
I am a B.Tech CSE (Artificial Intelligence) student at Babu Banarasi Das University,
graduating in 2027. I am a full-stack web developer with 2.5 years of Python experience.
I am looking for a tech role, preferably in AI and machine learning.
Skills: Python, JavaScript, C++, C, SQL, Next.js, Django, Flask, REST APIs, MySQL,
PostgreSQL, Supabase, LLM integration, RAG, NLP, scikit-learn, Power BI, Docker, Git.
Experience: virtual intern at 1M1B (ongoing), freelance work, a month as ticketing
management partner with BookMyShow, venue volunteer at Ekana Stadium.
Projects: InvoiceAI Pro (ongoing GST invoicing platform with voice-based invoices,
shared with about 10 users); a RAG document Q&A system (Flask, Docker, Groq, tested on
50+ documents); AI-Learninghub (career learning roadmaps); an emergency and accident
response system (team project, I did most of the backend, frontend and APIs); ARIA (AI
to-do planner); Arizen-6 RoboDog (team project, I did most of the software and servo
programming); a sentiment analysis tool (about 78% accuracy).
Achievements: winner in tech competitions at IIT Roorkee and IIT BHU, two-time Smart
India Hackathon team leader, runner-up at The Real Alpha 1.0.
Leadership: head of AAINA, the university cultural and literary club (20+ members).
Winner or finalist in debates.
"""

INTRO_LINK = "https://app.heygen.com/videos/intro-cebf0e4828334de79d18072498f11686"
VOICE_FILE = "my_voice.mp4"

# Put the exact words from your recording in a file called sample_words.txt
with open("sample_words.txt", encoding="utf-8") as f:
    sample_words = f.read().strip()
with open(VOICE_FILE, "rb") as f:
    sample = f.read()

client = Groq()
fish = FishAudio()

SYSTEM = (
    "You are Akshat's AI clone. Talk in a chill, relaxed, friendly tone, like chatting with a friend. "
    "Use first person and one short sentence of at most 20 words. No emojis. "
    "Jokes and general chat are fine. For facts about Akshat, use only those below; if you don't know, say so. "
    "Never promise anything for him or share contact or family details. "
    "If asked, say you are an AI.\n" + about_me
)


app = FastAPI()
answers = {}  # only the clone's own answers can be turned into speech

PASSWORD = os.environ.get("CLONE_PASSWORD", "")
ONLINE = "PORT" in os.environ  # hosting services set PORT
if ONLINE and not PASSWORD:
    raise SystemExit("Set CLONE_PASSWORD before putting this online.")
recent = []  # times of recent requests


@app.middleware("http")
async def protect(request: Request, call_next):
    if PASSWORD:
        try:
            kind, value = request.headers.get("authorization", "").split(" ", 1)
            given = base64.b64decode(value).decode().split(":", 1)[1]
            ok = kind == "Basic" and secrets.compare_digest(given.encode(), PASSWORD.encode())
        except Exception:
            ok = False
        if not ok:
            time.sleep(1)  # slows down password guessing
            return Response("Password needed", 401, {"WWW-Authenticate": "Basic"})
    if request.url.path != "/":
        now = time.time()
        recent[:] = [t for t in recent if now - t < 3600]
        if len(recent) >= 200 or int(request.headers.get("content-length", 0)) > 3_000_000:
            return Response("Limit reached. Try later.", 429)
        recent.append(now)
    return await call_next(request)



@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("INTRO_LINK", INTRO_LINK)


@app.post("/chat")
def chat(data: dict):
    history = [
        {"role": m["role"], "content": str(m["content"])[:500]}
        for m in data.get("history", [])[-8:]
        if m.get("role") in ("user", "assistant")
    ]
    reply = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "system", "content": SYSTEM}] + history,
    )
    key = uuid.uuid4().hex
    answers[key] = reply.choices[0].message.content
    return {"id": key, "answer": answers[key]}


@app.post("/listen")
async def listen(request: Request):
    result = client.audio.transcriptions.create(
        file=("question.webm", await request.body()), model="whisper-large-v3-turbo"
    )
    return {"text": result.text.strip()}


@app.get("/voice/{key}")
def voice(key: str):
    if key not in answers:
        raise HTTPException(404)
    audio = fish.tts.convert(
        text=answers[key], format="wav", model="s3-pro-free",
        references=[ReferenceAudio(audio=sample, text=sample_words)],
    )
    path = os.path.join(tempfile.mkdtemp(), "reply.wav")
    save(audio, path)
    with open(path, "rb") as f:
        return Response(f.read(), media_type="audio/wav")

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Akshat's AI clone</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@700&family=Plus+Jakarta+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{--bg:#eef0fb;--card:#fff;--ink:#181a2f;--mute:#6b6f8a;--line:#e4e6f3;--bot:#f1f2fa;--a:#5b4cf0;--b:#8b5cf6;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#0f1020;--card:#181a30;--ink:#eef0ff;--mute:#9ea2c4;--line:#2a2d4a;--bot:#232643}}
*{box-sizing:border-box;margin:0}
body{font-family:'Plus Jakarta Sans',system-ui,sans-serif;background:radial-gradient(circle at 50% 0,rgba(139,92,246,.25),transparent 60%),var(--bg);color:var(--ink);height:100vh;display:grid;place-items:center;padding:16px}
main{width:100%;max-width:720px;height:100%;max-height:820px;background:var(--card);border:1px solid var(--line);border-radius:28px;box-shadow:0 30px 70px rgba(40,30,120,.18);display:flex;flex-direction:column;overflow:hidden}
header{display:flex;align-items:center;gap:14px;padding:18px 22px;border-bottom:1px solid var(--line)}
.face{width:48px;height:48px;border-radius:50%;background:linear-gradient(135deg,var(--a),var(--b));color:#fff;display:grid;place-items:center;font-weight:700}
h1{font-size:1.05rem}header p{font-size:.8rem;color:var(--mute)}
header a{margin-left:auto;font-size:.85rem;font-weight:600;color:var(--a);text-decoration:none;border:1px solid var(--line);border-radius:99px;padding:8px 14px;white-space:nowrap}
#log{flex:1;overflow-y:auto;padding:22px;display:flex;flex-direction:column;gap:12px}
.msg{max-width:80%;padding:12px 16px;border-radius:20px;line-height:1.5;white-space:pre-wrap}
.bot{background:var(--bot);border-bottom-left-radius:6px;align-self:flex-start}
.me{background:linear-gradient(135deg,var(--a),var(--b));color:#fff;border-bottom-right-radius:6px;align-self:flex-end}
.play{display:block;margin-top:8px;font:600 .78rem inherit;color:var(--a);background:none;border:0;cursor:pointer}
#chips{display:flex;gap:8px;overflow-x:auto;padding:0 22px 12px}
#chips button{white-space:nowrap;background:none;color:var(--ink);border:1px solid var(--line);border-radius:99px;padding:8px 14px;font:inherit;font-size:.83rem;cursor:pointer}
form{display:flex;gap:8px;margin:0 16px 8px;padding:6px 6px 6px 18px;border:1px solid var(--line);border-radius:99px}
form:focus-within{border-color:var(--a)}
input{flex:1;min-width:0;border:0;outline:0;background:none;color:var(--ink);font:inherit}
form button{width:44px;height:44px;border-radius:50%;border:0;cursor:pointer;display:grid;place-items:center;background:var(--bot);color:var(--ink)}
#send{background:linear-gradient(135deg,var(--a),var(--b));color:#fff}
#mic.on{background:#e5484d;color:#fff;animation:pulse 1.2s infinite}
@keyframes pulse{50%{box-shadow:0 0 0 9px rgba(229,72,77,.18)}}
svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
#status{text-align:center;font-size:.75rem;color:var(--mute);padding-bottom:10px;min-height:28px}
#end{align-self:center;margin-bottom:12px;background:none;border:1px solid #e5484d;color:#e5484d;border-radius:99px;padding:7px 16px;font:600 .82rem inherit;cursor:pointer}
#end[hidden]{display:none}
#reset{margin-left:auto;background:none;border:0;color:var(--mute);font:600 .85rem inherit;cursor:pointer}
header a{margin-left:0}
#stage{display:flex;flex-direction:column;align-items:center;gap:10px;padding:20px 0 6px}
#orb{--level:0;width:92px;height:92px;border-radius:50%;border:0;cursor:pointer;background:radial-gradient(circle at 32% 28%,#fff,#b9a6ff 22%,var(--a) 65%,#2e1f8f);transform:scale(calc(1 + var(--level)*.35));transition:transform .1s;box-shadow:0 0 0 calc(6px + var(--level)*22px) rgba(139,92,246,.18),0 16px 34px rgba(91,76,240,.4);animation:breathe 4s ease-in-out infinite}
.listening #orb{background:radial-gradient(circle at 32% 28%,#fff,#ffb3b5 22%,#e5484d 65%,#8f1f2a)}
.thinking #orb{animation:breathe .8s ease-in-out infinite}
.speaking #orb{animation:talk .55s ease-in-out infinite alternate}
#mood{font-size:.82rem;color:var(--mute);font-weight:600}
@keyframes breathe{50%{filter:brightness(1.18)}}
@keyframes talk{to{transform:scale(1.12);box-shadow:0 0 0 18px rgba(139,92,246,.14)}}
.msg{animation:pop .25s ease-out}
@keyframes pop{from{opacity:0;transform:translateY(8px)}}
.dots::after{content:'●●●';letter-spacing:3px;animation:breathe 1s infinite;opacity:.55}
#chips button{transition:transform .15s,border-color .15s}
#chips button:hover{transform:translateY(-2px);border-color:var(--a)}
@media(max-height:700px){#stage{padding:8px 0}#orb{width:60px;height:60px}}
@media(max-width:520px){.face,#reset{display:none}header a{margin-left:auto}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
button:focus-visible,a:focus-visible{outline:3px solid var(--b);outline-offset:2px}
/* premium skin */
:root{--bg:#090b16;--card:rgba(20,23,42,.82);--ink:#f4f1ea;--mute:#a7a9bf;--line:rgba(231,200,131,.2);--bot:rgba(255,255,255,.06);--a:#d9b56a;--b:#f3dca6;color-scheme:dark}
body{background:radial-gradient(700px 500px at var(--x,50%) var(--y,0%),rgba(217,181,106,.16),transparent 70%),linear-gradient(160deg,#141936,#090b16 60%)}
main{backdrop-filter:blur(20px);box-shadow:0 40px 90px #000a,inset 0 1px 0 rgba(255,255,255,.08)}
h1{font-family:'Cormorant Garamond',Georgia,serif;font-size:1.45rem}
.face,.me,#send{background:linear-gradient(135deg,#c99d4a,#f6e2ae);color:#181405}
.bot{border:1px solid var(--line)}
#orb{background:radial-gradient(circle at 32% 28%,#fffdf5,#f3dca6 24%,#b8862f 66%,#4a3410);box-shadow:0 0 0 calc(6px + var(--level)*22px) rgba(217,181,106,.14),0 18px 44px rgba(217,181,106,.35)}
.tools{display:flex;justify-content:center;gap:8px;padding-bottom:4px}
.tools button,.play{background:none;border:1px solid var(--line);color:var(--a);border-radius:99px;padding:5px 12px;font:600 .76rem inherit;cursor:pointer}
.play{display:inline-block;margin:8px 8px 0 0}
/* calm mode: chat, mic and send only */
#stage,.tools,#reset,.play:first-of-type{display:none}
#chips{flex-wrap:wrap;justify-content:center;overflow:visible}
#chips button:nth-child(n+4){display:none}
#chips[hidden]{display:none}
body{background:var(--bg)}
.msg{animation:none}
#status{font-size:.85rem}
#reset{display:block}.play:first-of-type{display:inline-block}
header button.nav{background:none;border:1px solid var(--line);color:var(--ink);border-radius:99px;padding:7px 12px;font:600 .8rem inherit;cursor:pointer}
#list{display:flex;flex-direction:column;gap:6px;padding:12px 22px;max-height:40%;overflow-y:auto;border-bottom:1px solid var(--line)}
#list[hidden]{display:none}
#list button{text-align:left;background:var(--bot);border:0;color:var(--ink);border-radius:12px;padding:9px 12px;font:inherit;cursor:pointer}
@media(max-width:520px){#reset{display:block}header p{display:none}}
</style></head><body>
<main>
<header><div class="face">AS</div><div><h1>Akshat's AI clone</h1><p>An AI, not Akshat. It can be wrong.</p></div>
<button type="button" id="reset">New chat</button><button type="button" class="nav" id="chats">Chats</button>
<a href="INTRO_LINK" target="_blank">Watch intro</a></header>
<div id="list" hidden></div>
<div id="stage"><button type="button" id="orb" aria-label="Start or send voice"></button><span id="mood">Tap the orb to talk</span></div>
<div class="tools"><button type="button" id="mute" aria-pressed="false">Voice on</button><button type="button" id="save">Save chat</button></div>
<div id="log" aria-live="polite"><div class="msg bot">Hey! I'm Akshat's AI clone. Type a question, or tap the mic and just talk.</div></div>
<div id="chips"><button>Tell me about yourself</button><button>What have you built?</button><button>Tell me a joke</button><button>What are your skills?</button><button>Why should we hire you?</button></div>
<form id="form"><input id="text" placeholder="Type a message" maxlength="300" autocomplete="off" aria-label="Message">
<button type="button" id="mic" aria-label="Record a voice message"><svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></button>
<button id="send" aria-label="Send"><svg viewBox="0 0 24 24"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button></form>
<div id="status"></div>
<button type="button" id="stop" class="play" hidden style="align-self:center;margin-bottom:8px">Stop answering</button>
<button type="button" id="end" hidden>End conversation</button>
</main>
<script>
const $=id=>document.getElementById(id), history=[], player=new Audio();
let ctl=new AbortController(), chatId=Date.now(), recorder, busy=false, live=false, muted=false;
const say=t=>$('status').textContent=t;
const moods={idle:'Tap the orb to talk',listening:"I'm listening",thinking:'Thinking',speaking:'Speaking'};
function mood(m){document.querySelector('main').className=m;$('mood').textContent=moods[m];$('orb').style.setProperty('--level',0)}
function bubble(text,who){const d=document.createElement('div');d.className='msg '+who;d.textContent=text;$('log').append(d);$('log').scrollTop=1e9;return d}
async function post(url,options){const r=await fetch(url,{...options,signal:ctl.signal});if(!r.ok)throw new Error(r.status);return r}
async function ask(q){
  q=q.trim(); if(!q||busy)return; busy=true; ctl=new AbortController(); $('stop').hidden=false; $('text').value='';
  $('chips').hidden=true; bubble(q,'me'); history.push({role:'user',content:q}); say('');mood('thinking');const dots=bubble('','bot dots');
  try{
    const data=await (await post('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history})})).json();
    history.push({role:'assistant',content:data.answer});
    dots.remove();const box=bubble(data.answer,'bot');
    const c=document.createElement('button');c.className='play';c.textContent='Copy';
    c.onclick=()=>navigator.clipboard.writeText(data.answer).then(()=>c.textContent='Copied');box.append(c);
    const again=document.createElement('button');again.className='play';again.textContent='Retry';
    again.onclick=()=>{if(busy||box!==$('log').lastElementChild)return;player.pause();history.splice(-2);box.previousElementSibling.remove();box.remove();ask(q)};
    box.append(again);store();$('stop').hidden=muted;
    if(muted){mood('idle');busy=false;setTimeout(listen,2500);return}
    say('Preparing my voice...');
    try{
      const url=URL.createObjectURL(await (await post('/voice/'+data.id,{method:'GET'})).blob());
      const b=document.createElement('button');b.className='play';b.textContent='▶ Play voice';
      const play=()=>{player.src=url;player.play().catch(()=>stopLive('Tap Play voice to listen, then tap the mic.'))};
      b.onclick=play;box.append(b);play();say('');
    }catch(e){mood('idle');say("Voice isn't available right now.");setTimeout(listen,2500)}
  }catch(e){dots.remove();mood('idle');history.pop();stopLive(ctl.signal.aborted?'Stopped.':"Couldn't answer just now. Try again in a minute.")}
  busy=false;$('stop').hidden=true;
}
$('form').onsubmit=e=>{e.preventDefault();ask($('text').value)};
document.querySelectorAll('#chips button').forEach(b=>b.onclick=()=>ask(b.textContent));
function stopLive(message){
  mood('idle');
  live=false;$('end').hidden=true;say(message||'');
  if(recorder&&recorder.state==='recording')recorder.stop();
}
async function listen(){
  if(!live||busy||(recorder&&recorder.state==='recording'))return;
  try{
    const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true}}), parts=[];
    const ctx=new AudioContext(), meter=ctx.createAnalyser(); ctx.createMediaStreamSource(stream).connect(meter);
    const wave=new Float32Array(meter.fftSize), started=Date.now();
    let spoke=false, last=started, floor=1, timer;
    recorder=new MediaRecorder(stream);
    recorder.ondataavailable=e=>parts.push(e.data);
    recorder.onstop=async()=>{
      clearInterval(timer);ctx.close();stream.getTracks().forEach(t=>t.stop());$('mic').classList.remove('on');
      if(!live)return;
      if(!spoke){stopLive("I didn't hear anything. Tap the mic to talk again.");return}
      mood('thinking');say('Listening back...');
      try{
        const d=await (await post('/listen',{method:'POST',body:new Blob(parts)})).json();
        if(!live)return;
        say('');
        if(d.text)ask(d.text);else listen();
      }catch(e){stopLive("I couldn't hear that. Tap the mic to try again.")}
    };
    recorder.start();$('mic').classList.add('on');mood('listening');say('Listening. Just stop talking when you are done.');
    timer=setInterval(()=>{
      meter.getFloatTimeDomainData(wave);
      const level=Math.sqrt(wave.reduce((t,v)=>t+v*v,0)/wave.length), now=Date.now();
      $('orb').style.setProperty('--level',Math.min(1,level*8));
      floor=Math.min(floor,Math.max(level,.003));
      if(level>Math.max(.02,floor*3)){spoke=true;last=now}
      if((spoke&&now-last>1500)||(!spoke&&now-started>8000)||now-started>20000)recorder.stop();
    },100);
  }catch(e){stopLive('Please allow microphone access.')}
}
player.onplay=()=>mood('speaking');
player.onpause=()=>{if(document.querySelector('main').className==='speaking')mood('idle')};
player.onended=()=>{mood('idle');setTimeout(listen,400)};
$('orb').onclick=()=>$('mic').click();
$('reset').onclick=()=>{if(busy)return;player.pause();stopLive('');history.length=0;[...$('log').children].slice(1).forEach(c=>c.remove())};
$('end').onclick=()=>{player.pause();stopLive('Conversation ended.')};
$('mic').onclick=()=>{
  if(recorder&&recorder.state==='recording'){recorder.stop();return}
  if(busy)return;
  player.pause();live=true;$('end').hidden=false;listen();
};
$('mute').onclick=()=>{muted=!muted;$('mute').textContent=muted?'Voice off':'Voice on';$('mute').setAttribute('aria-pressed',muted);if(muted){player.pause();if(!busy)setTimeout(listen,400)}};
$('save').onclick=()=>{
  if(!history.length){say('Nothing to save yet.');return}
  const text=history.map(m=>(m.role==='user'?'You: ':'AI clone: ')+m.content).join('\n\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text]));a.download='chat-with-ai-clone.txt';a.click();
};
$('orb').onclick=()=>{ // tap while speaking to interrupt
  if(!player.paused){player.pause();live=true;$('end').hidden=false;listen()}else $('mic').click();
};
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('end').click()});
document.addEventListener('pointermove',e=>{document.body.style.setProperty('--x',e.clientX+'px');document.body.style.setProperty('--y',e.clientY+'px')});
const saved=()=>{try{return JSON.parse(localStorage.getItem('chats'))||[]}catch(e){return[]}};
function store(){
  if(!history.length)return;
  const all=saved().filter(c=>c.id!==chatId);
  all.unshift({id:chatId,title:history[0].content.slice(0,50),messages:history});
  try{localStorage.setItem('chats',JSON.stringify(all.slice(0,15)))}catch(e){}
}
function open_(chat){
  player.pause();stopLive('');chatId=chat?chat.id:Date.now();
  history.length=0;[...$('log').children].slice(1).forEach(c=>c.remove());
  (chat?chat.messages:[]).forEach(m=>{history.push(m);bubble(m.content,m.role==='user'?'me':'bot')});
  $('chips').hidden=!!chat;$('list').hidden=true;
}
$('reset').onclick=()=>{if(!busy)open_()};
$('chats').onclick=()=>{
  const list=$('list');list.hidden=!list.hidden;list.textContent='';
  saved().forEach(c=>{const b=document.createElement('button');b.textContent=c.title;b.onclick=()=>{if(!busy)open_(c)};list.append(b)});
  if(!list.children.length)list.textContent='No saved chats yet.';
};
$('stop').onclick=()=>{ctl.abort();player.pause();stopLive('Stopped.');$('stop').hidden=true};
</script></body></html>"""


uvicorn.run(app, host="0.0.0.0" if ONLINE else "127.0.0.1",
            port=int(os.environ.get("PORT", 7860)))
