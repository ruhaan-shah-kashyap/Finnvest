"""Optional real-browser fixture smoke tests: new learning surfaces only.

Requires Playwright with a Chromium installation. No student data, source
database or account credentials are used. This is not full app integration.
"""
import os
from pathlib import Path
import socket
import threading
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
app = FastAPI()
app.mount("/app-ui", StaticFiles(directory=root / "frontend"), name="frontend")
fixture = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="/app-ui/studio.css"><link rel="stylesheet" href="/app-ui/academy.css"><link rel="stylesheet" href="/app-ui/beta.css">
<style>body{margin:0;background:#111c27;color:#f2f6f8}
.side{border-right:1px solid #3b5160;box-sizing:border-box}
.side button{border:none;color:inherit;background:transparent;text-align:left}
.side-nav button{font:inherit}.sidefooter{font-size:13px;padding:14px}
button,input,select{font:inherit}.brand{font:700 22px system-ui}.top{padding:15px}
</style></head><body><div id="root"></div>
<script src="/app-ui/core-format.js"></script>
<script src="/app-ui/learning-studio.js"></script>
<script src="/app-ui/practice-studio.js"></script>
<script src="/app-ui/study-guide.js"></script><script src="/app-ui/academy-insights.js"></script><script src="/app-ui/classroom.js"></script><script src="/app-ui/beta-catalog.js"></script><script src="/app-ui/beta-lab.js"></script>
<script>
const S={token:'fixture',status:{status:'ready',can_access_app:true},unit:0,view:'Learn',path:[
 {number:1,title:'Money basics',lessons:[
 {id:1,title:'Budgeting',state:'completed',best_score:60,has_content:true},
 {id:2,title:'Saving and short-term goals',state:'current',has_content:true},
 {id:3,title:'Opportunity cost',state:'locked',has_content:true}]},
 {number:2,title:'Banking and planning',lessons:[
 {id:4,title:'Compare everyday costs',state:'locked',has_content:true}]}]};
const icon=()=>'<span aria-hidden="true">•</span>';
const isAdult=()=>new URLSearchParams(location.search).has('adult');
function frame(content){document.body.classList.toggle('adult-mode',isAdult());document.getElementById('root').innerHTML=
 '<div class="shell"><aside class="side"><div class="brand">finnvest.</div><nav class="side-nav" aria-label="Fixture navigation"><button onclick="navigate(\'Learn\')">Learn</button><button onclick="navigate(\'Practice\')">Practice</button><button onclick="navigate(\'Finny\')">Finny</button><button onclick="navigate(\'Insights\')">Insights</button><button onclick="navigate(\'Classroom\')">Classroom</button><button onclick="navigate(\'Testing\')">Testing</button></nav><div class="sidefooter">Fictional learning fixture</div></aside><main class="main"><header class="top">Learning studio</header><div class="page">'+content+'</div></main></div>';}
function navigate(v){S.view=v;if(v==='Practice')studioPractice();else if(v==='Insights')academyInsightsPage();else if(v==='Classroom')classroomPage();else if(v==='Testing')betaLabPage();else if(v==='Finny')frame('<section class="learning-studio"><h1>Concept guide fixture</h1>'+finnyStudyGuide()+'</section>');else learningStudio();}
function startVideoLesson(id){window.fixtureRead=id;}function openVideo(id){window.fixtureVideo=id;}
learningStudio();
</script></body></html>"""
@app.get("/")
def home():
    return HTMLResponse(fixture)
sock=socket.socket()
sock.bind(("127.0.0.1",0))
port=sock.getsockname()[1]
server=uvicorn.Server(uvicorn.Config(app,log_level="error"))
thread=threading.Thread(target=lambda:server.run(sockets=[sock]),daemon=True)
thread.start()
try:
    with sync_playwright() as pw:
        args={"args":["--no-sandbox"]} if os.environ.get("CI") else {}
        if os.environ.get("CHROMIUM_PATH"):
            args["executable_path"]=os.environ["CHROMIUM_PATH"]
        browser=pw.chromium.launch(**args)
        for width in (320,390,768,1440):
            for adult in (False,True):
                page=browser.new_page(viewport={"width":width,"height":900})
                errors=[]
                page.on("pageerror",lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{port}/"+("?adult=1" if adult else ""),wait_until="networkidle")
                assert page.locator("h1").count()==1
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,adult,"course overflow")
                page.get_by_role("button",name="Continue lesson").click()
                assert page.evaluate("window.fixtureRead") == 2
                page.get_by_role("searchbox",name="Search lessons").fill("opportunity")
                assert page.get_by_text("Opportunity cost",exact=True).is_visible()
                page.get_by_role("button",name="Practice",exact=True).click()
                page.get_by_role("button",name="Start exercise").first.click()
                page.locator(".practice-choices .choice").nth(0).click()
                assert page.get_by_text("Correct!",exact=True).is_visible()
                page.get_by_role("button",name="Next question").click()
                page.locator(".practice-choices .choice").nth(1).click()
                page.get_by_role("button",name="See results").click()
                assert page.get_by_text("2 / 2",exact=True).is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,adult,"practice overflow")
                page.get_by_role("button",name="Finny",exact=True).click()
                page.get_by_role("searchbox",name="Find a concept").fill("interest")
                page.get_by_text("Interest",exact=True).click()
                assert page.get_by_text("Example:",exact=True).is_visible()
                page.get_by_role("button",name="Insights",exact=True).click()
                assert page.get_by_role("heading",name="Your learning insights").is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,adult,"insight overflow")
                page.get_by_role("button",name="Classroom",exact=True).click()
                page.get_by_label("Learning topic").select_option("safety")
                page.get_by_label("Session length").select_option("45")
                assert page.locator(".classroom-questions>li").count()==6
                assert page.locator(".classroom-answer-key").count()==0
                page.get_by_role("button",name="Show answer key").click()
                assert page.locator(".classroom-answer-key>li").count()==6
                page.get_by_role("button",name="Hide answer key").click()
                assert page.locator(".classroom-answer-key").count()==0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,adult,"classroom overflow")
                page.get_by_role("button",name="Testing",exact=True).click()
                page.get_by_label("Observed result").select_option("fail")
                page.get_by_label("Issue type").select_option("layout")
                page.get_by_label("Impact").select_option("cosmetic")
                page.get_by_label("Frequency").select_option("once")
                page.get_by_role("button",name="Record result").click()
                assert page.get_by_text("1 of 16 scenarios recorded",exact=False).is_visible()
                page.get_by_text("Report preview",exact=True).click()
                assert page.locator(".beta-export pre").is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),(width,adult,"testing overflow")
                assert not errors,errors
                page.close()
        browser.close()
    print("Real-browser learning-studio fixtures passed at four widths for both tracks.")
finally:
    server.should_exit=True
    thread.join(timeout=5)
