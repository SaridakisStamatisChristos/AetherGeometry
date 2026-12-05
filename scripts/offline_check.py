"""Run public operations and loopback API in an externally isolated network namespace."""
import socket,subprocess,sys,os,json,tempfile,urllib.request,time,threading,queue
from pathlib import Path
from aethergeometry import GeometryEngine
from aethergeometry.experiments import new_project,request_for
def main():
    # RFC 5737 address: the isolated environment must have no external route.
    try:
        with socket.socket() as sock:
            sock.settimeout(.5);sock.connect(("192.0.2.1",443))
    except OSError:pass
    else:raise RuntimeError("unexpected external route")
    assert set(os.listdir("/sys/class/net"))=={"lo"},"network namespace contains non-loopback interface"
    p=new_project("voronoi");r=GeometryEngine().run(p,request_for(p));assert r.status=="ok"
    with tempfile.TemporaryDirectory() as td:
        from aethergeometry.render import render
        render(p,format="svg",out=Path(td)/"figure.svg")
        proc=subprocess.Popen([sys.executable,"-m","aethergeometry","serve","--workspace",td,"--port","0"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        lines=queue.Queue()
        def read():
            for line in proc.stdout:lines.put(line)
        threading.Thread(target=read,daemon=True).start()
        try:
            url=None
            deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                try:l=lines.get(timeout=.5)
                except queue.Empty:continue
                if l.startswith("AetherGeometry: http://"):url=l.split()[-1];break
            assert url
            while True:
                try:
                    with urllib.request.urlopen(url+"/api/v1/ready",timeout=1) as response:
                        assert json.load(response)["ready"];break
                except OSError:
                    if time.monotonic()>deadline:raise
                    time.sleep(.1)
            from playwright.sync_api import sync_playwright,expect
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                page=browser.new_page();page.goto(url)
                expect(page.locator("#revision")).to_contain_text("Revision 0")
                page.locator("#run").click();expect(page.locator("#quality")).to_contain_text("ok",timeout=30000)
                assert json.loads(page.locator("#diagnostics").inner_text())["output"]["area"]==12
                browser.close()
        finally:
            proc.terminate();proc.wait(timeout=10)
    print(json.dumps({"network_interfaces":["lo"],"browser":"real Chromium","result":"ok","scope":"isolated Linux network namespace"}))
if __name__=="__main__":main()
