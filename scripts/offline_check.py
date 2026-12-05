"""Run public operations and loopback API in an externally isolated network namespace."""
import socket,subprocess,sys,os,json,tempfile,urllib.request,time,threading,queue
from pathlib import Path
from aethergeometry import GeometryEngine
from aethergeometry.experiments import new_project,request_for
def main():
    # sysfs is mount-namespace scoped and may still expose host interfaces.
    # Query the active network namespace through the socket interface API
    # and independently through /proc/net/dev, which resolves to self/net/dev.
    host_ns=sys.argv[1]
    active_ns=os.readlink("/proc/self/ns/net")
    if active_ns==host_ns:raise RuntimeError("network namespace was not isolated")
    interfaces={name for _,name in socket.if_nameindex()}
    proc_interfaces={line.split(":",1)[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:] if ":" in line}
    if interfaces!={"lo"} or proc_interfaces!={"lo"}:
        raise RuntimeError(f"unexpected interfaces: socket={interfaces}, proc={proc_interfaces}")
    # Verify both IP families have no external route; never probe before isolation.
    for family,address in ((socket.AF_INET,("192.0.2.1",443)),(socket.AF_INET6,("2001:db8::1",443,0,0))):
        try:
            with socket.socket(family) as sock:
                sock.settimeout(.5);sock.connect(address)
        except OSError:pass
        else:raise RuntimeError("unexpected external route")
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
            if os.readlink(f"/proc/{proc.pid}/ns/net")!=active_ns:raise RuntimeError("server escaped isolated namespace")
            url=None;logs=[]
            deadline=time.monotonic()+30
            while time.monotonic()<deadline:
                try:l=lines.get(timeout=.5)
                except queue.Empty:
                    if proc.poll() is not None:break
                    continue
                logs.append(l)
                if l.startswith("AetherGeometry: http://"):url=l.split()[-1];break
            assert url,logs
            deadline=time.monotonic()+20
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
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
    print(json.dumps({"network_interfaces":sorted(interfaces),"proc_interfaces":sorted(proc_interfaces),"host_network_namespace":host_ns,"isolated_network_namespace":active_ns,"browser":"real Chromium","result":"ok","scope":"isolated Linux network namespace"}))
if __name__=="__main__":main()
