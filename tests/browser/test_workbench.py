"""Real installed server and Chromium. Block any non-loopback page request."""
import json,os,subprocess,sys,time,urllib.request,threading,queue
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright,expect
from aethergeometry.experiments import new_project,request_for
from aethergeometry import GeometryEngine

@pytest.fixture
def server(tmp_path):
    root=tmp_path/"workspace"
    proc=subprocess.Popen([sys.executable,"-m","aethergeometry","serve","--workspace",str(root),"--port","0"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
    lines=queue.Queue()
    def read():
        for line in proc.stdout:lines.put(line)
    thread=threading.Thread(target=read,daemon=True);thread.start()
    try:
        until=time.monotonic()+40;url=None;logs=[]
        while time.monotonic()<until:
            try:line=lines.get(timeout=.5)
            except queue.Empty:
                if proc.poll() is not None:break
                continue
            logs.append(line)
            if line.startswith("AetherGeometry: http://"):url=line.split()[-1];break
        assert url,logs
        until=time.monotonic()+20
        while True:
            try:
                with urllib.request.urlopen(url+"/api/v1/ready",timeout=1) as r:
                    if json.load(r)["ready"]:break
            except OSError:
                if time.monotonic()>until:raise
                time.sleep(.1)
        yield url,root
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)

def test_live_workbench(server,tmp_path):
    url,root=server
    evidence=Path(os.environ.get("AETHER_EVIDENCE",str(tmp_path/"evidence")));evidence.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True)
        context=browser.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
        blocked=[];errors=[]
        def intercept(route):
            if route.request.url.startswith(url+"/"):route.continue_()
            else:blocked.append(route.request.url);route.abort()
        context.route("**/*",intercept)
        page=context.new_page();page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url);expect(page.locator("#revision")).to_contain_text("Revision 0")
        def run():
            page.locator("#run").click()
            expect(page.locator("#quality")).to_contain_text("ok",timeout=30000)
            return json.loads(page.locator("#diagnostics").inner_text())
        def load(name):
            old=page.locator("#revision").inner_text()
            page.locator("#gallery").select_option(name);page.locator("#load").click()
            expect(page.locator("#revision")).not_to_have_text(old,timeout=15000)
            expect(page.locator("#quality")).to_have_text("No current run")
        def export(fmt,file):
            page.locator("#format").select_option(fmt);page.locator("#export").click()
            expect(page.locator("#download")).to_be_visible(timeout=60000)
            with page.expect_download() as download:page.locator("#download").click()
            download.value.save_as(evidence/file)
        baseline=run()
        oracle=GeometryEngine().run(new_project(),request_for(new_project()))
        assert baseline["output"]["area"]==oracle.output["area"]==12
        export("json","browser-result.json")
        assert json.loads((evidence/"browser-result.json").read_text())["input_hash"]==baseline["input_hash"]
        export("svg","browser-figure.svg");export("png","browser-figure.png")
        page.screenshot(path=str(evidence/"workbench-1440.png"),full_page=True)
        load("triangle-centers")
        page.locator("#objects button").filter(has_text="c · point").click()
        old=page.locator("#revision").inner_text()
        page.locator("#data").fill('{"coordinates":[0,6]}');page.locator("#apply").click()
        expect(page.locator("#revision")).not_to_have_text(old)
        out=run();assert out["output"]["circumcenter"]==[1.5,3.0]
        old=page.locator("#revision").inner_text();page.locator("#undo").click()
        expect(page.locator("#revision")).not_to_have_text(old)
        assert run()["output"]["circumcenter"]==[1.5,2.0]
        old=page.locator("#revision").inner_text()
        marker=page.locator('#view circle[data-id="c"]');box=marker.bounding_box();assert box
        page.mouse.move(box["x"]+box["width"]/2,box["y"]+box["height"]/2);page.mouse.down()
        page.mouse.move(box["x"]+box["width"]/2+24,box["y"]+box["height"]/2-20,steps=6);page.mouse.up()
        expect(page.locator("#revision")).not_to_have_text(old,timeout=15000)
        old=page.locator("#revision").inner_text();page.locator("#view").focus();page.keyboard.press("ArrowRight")
        expect(page.locator("#revision")).not_to_have_text(old)
        for template in ("hull","delaunay","voronoi","nearest","mesh-inspect","mesh-section","circle-line","orientation","repair","hole-overlay"):
            load(template);out=run();assert out["output"]
        load("mesh-section");out=run();assert abs(out["output"]["area"]-1)<1e-10
        expect(page.locator("#sectionView")).to_be_visible()
        page.set_viewport_size({"width":1024,"height":768})
        page.screenshot(path=str(evidence/"mesh-section-1024.png"),full_page=True)
        rev=page.locator("#revision").inner_text();page.reload();expect(page.locator("#revision")).to_have_text(rev)
        assert run()["output"]["area"]==1
        # Reopen a blank workspace, upload original point data and compute using stable IDs.
        page.once("dialog",lambda d:d.accept("2"))
        old=page.locator("#revision").inner_text();page.locator("#blank").click()
        expect(page.locator("#revision")).not_to_have_text(old)
        page.locator("#importFile").set_input_files({"name":"sites.csv","mimeType":"text/csv","buffer":b"id,x,y\na,0,0\nb,1,0\nc,1,1\nd,0,1\ne,.5,.5\n"})
        page.locator("#importFormat").select_option("csv")
        old=page.locator("#revision").inner_text();page.locator("#import").click()
        expect(page.locator("#revision")).not_to_have_text(old)
        for op,params in (("point_set.hull",{"trace":True}),("point_set.delaunay",{}),("point_set.voronoi",{"window":[-1,-1,2,2]}),("point_set.nearest",{"q":[0,0],"k":2})):
            page.locator("#operation").select_option(op);page.locator("#parameters").fill(json.dumps(params))
            out=run();assert out["output"]
        assert out["output"]["neighbors"][0]["site_id"]=="a"
        page.locator("#operation").select_option("point_set.voronoi");page.locator("#parameters").fill('{"window":[-1,-1,2,2]}')
        run()
        page.locator("#dataTable button").filter(has_text="e").click()
        assert page.locator("#view circle").count()>=5
        page.locator("#saveRequest").click()
        expect(page.locator("#quality")).to_have_text("No current run")
        run()
        page.locator("#frameCount").fill("3");page.locator("#frameCount").dispatch_event("change")
        export("frames","browser-frames.zip")
        import zipfile
        with zipfile.ZipFile(evidence/"browser-frames.zip") as z:
            m=json.loads(z.read("manifest.json"));assert m["frames"]==3
            assert m["semantics"]=="presentation-only result reveal"
            assert all(x["input_hash"]==m["input_hash"] for x in m["artifacts"])
        export("bundle","browser-project.zip")
        page.locator("#importFormat").select_option("bundle")
        page.locator("#importFile").set_input_files(str(evidence/"browser-project.zip"))
        old=page.locator("#revision").inner_text();page.locator("#import").click()
        expect(page.locator("#revision")).not_to_have_text(old)
        assert abs(run()["output"]["area"]-9)<1e-8
        page.locator("#theme").click();expect(page.locator("body")).to_have_class("dark")
        page.screenshot(path=str(evidence/"voronoi-dark-1024.png"),full_page=True)
        assert not blocked,blocked
        assert not errors,errors
        context.close();browser.close()
