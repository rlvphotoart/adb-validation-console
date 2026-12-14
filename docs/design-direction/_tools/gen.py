import sys, pathlib
from tokens import T
OUT=pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True,exist_ok=True)

IC={ # simple 24px stroke icons (original geometric drawings, Lucide-style; replace with Lucide ISC files in production)
'home':'<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
'plug':'<path d="M9 2v6M15 2v6"/><path d="M6 8h12v4a6 6 0 0 1-12 0z"/><path d="M12 18v4"/>',
'info':'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
'logs':'<path d="M4 5h16M4 10h16M4 15h10M4 20h7"/>',
'folder':'<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
'display':'<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
'apps':'<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
'net':'<path d="M2 9a15 15 0 0 1 20 0M5 13a10 10 0 0 1 14 0M8.5 16.5a5 5 0 0 1 7 0"/><path d="M12 20v.01"/>',
'bt':'<path d="M7 7l10 10-5 4V3l5 4L7 17"/>',
'car':'<path d="M5 16V11l2-5h10l2 5v5"/><path d="M3 16h18v3H3z"/><path d="M7 13h.01M17 13h.01"/>',
'diag':'<path d="M3 12h4l3-8 4 16 3-8h4"/>',
'shell':'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M13 15h4"/>',
'star':'<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.2 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
'clock':'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
'gear':'<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2"/>',
'search':'<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
'refresh':'<path d="M20 11a8 8 0 0 0-14-4L4 9"/><path d="M4 4v5h5"/><path d="M4 13a8 8 0 0 0 14 4l2-2"/><path d="M20 20v-5h-5"/>',
'copy':'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
'save':'<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v5h7V3M8 21v-7h8v7"/>',
'trash':'<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/>',
'stop':'<rect x="6" y="6" width="12" height="12" rx="2"/>',
'play':'<path d="M7 4l13 8-13 8z"/>',
'pause':'<path d="M8 5v14M16 5v14"/>',
'chev':'<path d="M6 9l6 6 6-6"/>',
'dev':'<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
'cam':'<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
'cmd':'<path d="M9 6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3z"/>',
}
def ic(n,s=18): return f'<svg class="ic" width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IC[n]}</svg>'

NAV=[('WORKSPACE',[('Dashboard','home'),('Connection','plug'),('Device Info','info')]),
     ('CAPTURE',[('Logs','logs'),('Files','folder'),('Display','display')]),
     ('SYSTEM',[('Apps','apps'),('Network','net'),('Bluetooth','bt'),('Automotive','car'),('Diagnostics','diag')]),
     ('UTILITIES',[('Shell','shell'),('Favorites','star'),('History','clock'),('Settings','gear')])]
CHECKS=[('Running Processes','adb shell ps -A','SAFE'),('Audio State','adb shell dumpsys audio','SAFE'),('Bluetooth State','adb shell dumpsys bluetooth_manager','SAFE'),
        ('Wi-Fi Dump','adb shell dumpsys wifi','SAFE'),('Car Service','adb shell dumpsys car_service','SAFE'),('Install APK…','adb install -r <file>','CAUTION'),
        ('Reboot Device','adb reboot','DESTRUCTIVE')]
LOGS=[('17:22:41.108','I','ActivityManager','Start proc 2841:com.android.car.settings for service'),
('17:22:41.212','D','CarService','Connected to vehicle HAL, properties=412'),
('17:22:41.390','I','AudioFlinger','Output device changed: BUS00_MEDIA'),
('17:22:41.511','W','BluetoothAdapter','Scan callback delayed (8 ms over budget)'),
('17:22:41.802','D','WifiService','RSSI -58 dBm, link 866 Mbps'),
('17:22:42.004','E','CarAudioService','Zone 1 volume group not found: group=3'),
('17:22:42.117','I','SystemUI','Navigation bar mode: gestural'),
('17:22:42.390','D','VehicleHal','set(PERF_VEHICLE_SPEED) ok'),
('17:22:42.655','W','InputDispatcher','Slow event dispatch: 214 ms to display 0'),
('17:22:42.981','I','ActivityManager','Displayed com.android.car.settings/.Home: +412ms'),
('17:22:43.220','D','CarService','Heartbeat ok'),
('17:22:43.844','E','MediaProvider','Failed to open /storage/emulated/0/Music: ENOENT'),
('17:22:44.012','I','BluetoothMedia','Connected profile A2DP to device "Sample Phone"'),
('17:22:44.390','D','CarService','Heartbeat ok')]
def logrows(cls_prefix='lg'):
    lv={'I':'info','D':'dbg','W':'warn','E':'err'}
    return ''.join(f'<div class="ln {lv[l]}"><span class="n">{i+1}</span><span class="t">{t}</span><span class="lv">{l}</span><span class="tag">{g}</span><span class="m">{m}</span></div>' for i,(t,l,g,m) in enumerate(LOGS))

def vars_css(theme_key,names):
    t=T[theme_key]
    return ''.join(f'--{k}:{t[k]};' for k in names)
KEYS=['bg','surface','sidebar','text','muted','accent','onaccent','safe','caution','danger','safebg','cautionbg','dangerbg','console','consoletext']

COMMON='''*{box-sizing:border-box;margin:0}
html,body{height:100%}
body{background:#888;display:flex;align-items:center;justify-content:center}
.win{width:1280px;height:800px;display:flex;flex-direction:column;overflow:hidden;color:var(--text);background:var(--bg);font-size:13px;line-height:1.4}
.ic{flex:none}
button{font:inherit;color:inherit;cursor:pointer}
.mono{font-family:var(--mono)}
.themebtn{position:fixed;right:10px;top:10px;font:12px system-ui;padding:4px 10px;border-radius:6px;border:1px solid #666;background:#fff;color:#111}
'''

# ---------- Direction A : Meridian ----------
def css_A():
    return COMMON+'''
:root{--font:-apple-system,"SF Pro Text","Inter","Helvetica Neue",Arial,sans-serif;--mono:"SF Mono","JetBrains Mono",Menlo,monospace;--line:#D4D4DA;--shadow:0 1px 2px rgba(0,0,0,.06),0 4px 14px rgba(0,0,0,.05)}
[data-theme=dark]{--line:#3F3F43;--shadow:none}
.win{font-family:var(--font);border-radius:12px}
.tb{height:52px;display:flex;align-items:center;gap:12px;padding:0 16px;background:var(--surface);border-bottom:1px solid var(--line)}
.tb .title{font-weight:600;font-size:15px}
.seg{display:flex;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:2px}
.seg span{padding:4px 10px;border-radius:6px;font-size:12px;color:var(--muted)}
.seg .on{background:var(--surface);color:var(--text);box-shadow:var(--shadow);font-weight:500}
.sp{flex:1}
.pop{display:flex;align-items:center;gap:8px;height:32px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--safe)}
.btn{height:32px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:var(--surface);display:inline-flex;align-items:center;gap:6px;font-weight:500}
.btn.p{background:var(--accent);color:var(--onaccent);border-color:transparent}
.btn.c{color:var(--caution)}.btn.d{color:var(--danger)}
.btn.ic-only{padding:0;width:32px;justify-content:center}
.main{flex:1;display:flex;min-height:0}
.side{width:224px;background:var(--sidebar);border-right:1px solid var(--line);padding:14px 10px;overflow:hidden}
.grp{font-size:11px;font-weight:600;color:var(--muted);padding:12px 10px 4px;letter-spacing:.02em}
.nav{display:flex;gap:10px;align-items:center;height:30px;padding:0 10px;border-radius:7px;color:var(--text)}
.nav .ic{color:var(--accent)}
.nav.on{background:var(--accent);color:var(--onaccent)}.nav.on .ic{color:var(--onaccent)}
.content{flex:1;min-width:0;display:flex;flex-direction:column}
.page{flex:1;padding:22px 28px;overflow:hidden}
h1{font-size:26px;font-weight:700;letter-spacing:-.01em}
.sub{color:var(--muted);margin:2px 0 18px;font-size:14px}
.row{display:grid;gap:14px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.lab{font-size:12px;color:var(--muted)}
.val{font-size:20px;font-weight:600;margin-top:4px;display:flex;gap:8px;align-items:center}
h2{font-size:15px;font-weight:600;margin:20px 0 10px}
.chip{display:inline-flex;align-items:center;gap:5px;height:20px;padding:0 8px;border-radius:10px;font-size:11px;font-weight:600}
.chip.SAFE{background:var(--safebg);color:var(--safe)}.chip.CAUTION{background:var(--cautionbg);color:var(--caution)}.chip.DESTRUCTIVE{background:var(--dangerbg);color:var(--danger)}
.chk{display:flex;flex-direction:column;gap:6px}.chk b{font-weight:600}.chk code{font-family:var(--mono);font-size:11.5px;color:var(--muted)}
.chk .h{display:flex;justify-content:space-between;align-items:center}
.step{display:flex;gap:10px;align-items:center}.step i{font-style:normal;width:24px;height:24px;border-radius:12px;background:var(--bg);border:1px solid var(--line);display:flex;align-items:center;justify-content:center;font-weight:600;font-size:12px;color:var(--accent)}
.dock{height:210px;border-top:1px solid var(--line);background:var(--surface);display:flex;flex-direction:column}
.dh{height:40px;display:flex;align-items:center;gap:10px;padding:0 16px;border-bottom:1px solid var(--line)}
.dh b{font-weight:600}
.cons{flex:1;background:var(--console);font-family:var(--mono);font-size:12px;padding:10px 16px;overflow:hidden;color:var(--consoletext)}
.ln{display:grid;grid-template-columns:34px 96px 16px 140px 1fr;gap:10px;height:21px;align-items:center;white-space:nowrap}
.ln .n{color:var(--muted);text-align:right}.ln .t{color:var(--muted)}.ln .tag{color:var(--accent)}
.ln.warn .lv,.ln.warn .m{color:var(--caution)}.ln.err .lv,.ln.err .m{color:var(--danger)}.ln.err{background:var(--dangerbg)}.ln.warn{background:var(--cautionbg)}
.ln .lv{font-weight:700}
.status{height:26px;display:flex;gap:18px;align-items:center;padding:0 16px;border-top:1px solid var(--line);color:var(--muted);font-size:12px;background:var(--surface)}
.field{height:32px;display:flex;align-items:center;gap:8px;padding:0 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--muted);min-width:260px}
.chkbox{display:flex;gap:6px;align-items:center;color:var(--text)}.chkbox i{width:16px;height:16px;border-radius:4px;background:var(--accent);display:inline-block}.chkbox i.off{background:transparent;border:1.5px solid var(--muted)}
'''
def body_A(page):
    nav=''.join(f'<div class="grp">{g.title()}</div>'+''.join(f'<div class="nav {"on" if n==("Dashboard" if page=="dash" else "Logs") else ""}">{ic(i)}<span>{n}</span></div>' for n,i in items) for g,items in NAV)
    tb=f'''<div class="tb"><span class="title">ADB Validation Console</span><div class="seg"><span class="on">Sample device</span><span>Live ADB</span></div><div class="sp"></div>
<div class="pop">{ic("dev",16)}<span class="mono" style="font-size:12px">10.19.229.1:5555</span><span class="dot"></span>{ic("chev",14)}</div><button class="btn ic-only" aria-label="Refresh">{ic("refresh",16)}</button></div>'''
    if page=='dash':
        checks=''.join(f'<div class="card chk"><div class="h"><b>{n}</b><span class="chip {d}">{d.title() if d!="DESTRUCTIVE" else "Destructive"}</span></div><code>{c}</code></div>' for n,c,d in CHECKS[:6])
        main=f'''<div class="page"><h1>Dashboard</h1><div class="sub">Start a validation session and capture evidence from one place.</div>
<div class="row" style="grid-template-columns:repeat(3,1fr)"><div class="card"><div class="lab">ADB engine</div><div class="val">Preview</div></div><div class="card"><div class="lab">Device state</div><div class="val"><span class="dot"></span>Sample device</div></div><div class="card"><div class="lab">Default target</div><div class="val mono" style="font-size:18px">10.19.229.1:5555</div></div></div>
<h2>Start here</h2><div class="row" style="grid-template-columns:repeat(4,1fr)">{''.join(f'<div class="card step"><i>{n}</i><div><b>{t}</b><div class="lab">{s}</div></div></div>' for n,t,s in [(1,'Connect','Discover or connect a target'),(2,'Device info','Build and security details'),(3,'Live logcat','Watch device events'),(4,'Snapshot','Save a validation report')])}</div>
<h2>Evidence &amp; quick checks</h2><div class="row" style="grid-template-columns:repeat(3,1fr)">{checks}</div></div>
<div class="dock"><div class="dh"><b>Session console</b><span class="chip SAFE">Idle</span><div class="sp"></div><button class="btn">{ic("copy",15)}Copy</button><button class="btn">{ic("trash",15)}Clear</button><button class="btn d">{ic("stop",15)}Stop</button></div>
<div class="cons">{logrows()[:0]}<div class="ln"><span class="n">1</span><span class="t">17:22:41.108</span><span class="lv">›</span><span class="tag">adb</span><span class="m">adb devices -l</span></div><div class="ln"><span class="n">2</span><span class="t">17:22:41.220</span><span class="lv"></span><span class="tag">out</span><span class="m">10.19.229.1:5555  device  product:example model:IVI_Validation_Unit</span></div><div class="ln"><span class="n">3</span><span class="t">17:22:41.221</span><span class="lv"></span><span class="tag">exit</span><span class="m" style="color:var(--safe)">Exit 0 · 0.12 s</span></div></div></div>'''
    else:
        main=f'''<div class="page" style="padding:0;display:flex;flex-direction:column"><div style="padding:18px 28px 12px"><h1>Logs</h1><div class="sub" style="margin-bottom:0">Live logcat from the selected device.</div></div>
<div class="dh" style="border-top:1px solid var(--line);background:var(--surface)"><div class="seg"><span class="on">All</span><span>Info</span><span>Warn</span><span>Error</span></div><div class="field">{ic("search",15)}Find in log</div><div class="chkbox"><i></i>Auto-scroll</div><div class="chkbox"><i class="off"></i>Wrap</div><div class="sp"></div><button class="btn">{ic("pause",15)}Pause</button><button class="btn">{ic("copy",15)}Copy</button><button class="btn">{ic("save",15)}Save</button><button class="btn d">{ic("trash",15)}Clear</button></div>
<div class="cons" style="flex:1">{logrows()}</div></div>'''
        main=main
    return f'<div class="win">{tb}<div class="main"><div class="side">{nav}</div><div class="content">{main}<div class="status"><span class="dot"></span><span>Sample device · Android 14 · user build · SELinux Enforcing</span><div class="sp"></div><span class="mono">adb -s 10.19.229.1:5555 logcat -v threadtime</span></div></div></div></div>'

# ---------- Direction B : Fluent Bench ----------
def css_B():
    return COMMON+'''
:root{--font:"Segoe UI Variable Text","Segoe UI","Inter",system-ui,sans-serif;--mono:"Cascadia Mono","Cascadia Code",Consolas,monospace;--line:#D0D0D0;--stroke:#E0E0E0;--shadow:0 2px 4px rgba(0,0,0,.08)}
[data-theme=dark]{--line:#505050;--stroke:#3A3A3A;--shadow:0 2px 4px rgba(0,0,0,.3)}
.win{font-family:var(--font);border-radius:8px;font-size:14px}
.title{height:40px;display:flex;align-items:center;gap:10px;padding:0 12px;font-size:12px;color:var(--muted)}
.logo{width:18px;height:18px;border-radius:4px;background:var(--accent)}
.sp{flex:1}.main{flex:1;display:flex;min-height:0}
.side{width:260px;padding:4px 8px;background:var(--bg)}
.grp{font-size:12px;font-weight:600;color:var(--muted);padding:14px 12px 4px}
.nav{position:relative;display:flex;gap:12px;align-items:center;height:36px;padding:0 12px;border-radius:4px;margin:2px 0}
.nav.on{background:var(--surface);box-shadow:var(--shadow)}
.nav.on:before{content:"";position:absolute;left:0;top:9px;bottom:9px;width:3px;border-radius:2px;background:var(--accent)}
.nav .ic{color:var(--text)}.nav.on .ic{color:var(--accent)}
.content{flex:1;min-width:0;display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--stroke);border-right:0;border-bottom:0;border-top-left-radius:8px}
.cmdbar{height:56px;display:flex;align-items:center;gap:8px;padding:0 24px;border-bottom:1px solid var(--stroke)}
.cmdbar h1{font-size:24px;font-weight:600;margin-right:12px}
.page{flex:1;padding:20px 24px;overflow:hidden;background:var(--bg)}
.sub{color:var(--muted);margin-bottom:16px}
.btn{height:32px;padding:0 12px;border-radius:4px;border:1px solid var(--line);background:var(--surface);display:inline-flex;align-items:center;gap:8px}
.btn.p{background:var(--accent);color:var(--onaccent);border-color:transparent}
.btn.c{border-color:var(--caution)}.btn.d{border-color:var(--danger);color:var(--danger)}.btn.sub2{border-color:transparent;background:transparent}
.combo{display:flex;align-items:center;gap:8px;height:32px;padding:0 10px;border:1px solid var(--line);border-bottom:2px solid var(--accent);border-radius:4px;background:var(--surface);min-width:240px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--safe)}
.row{display:grid;gap:12px}.card{background:var(--surface);border:1px solid var(--stroke);border-radius:8px;padding:16px;box-shadow:var(--shadow)}
.lab{color:var(--muted);font-size:12px}.val{font-size:20px;font-weight:600;margin-top:4px;display:flex;gap:8px;align-items:center}
h2{font-size:16px;font-weight:600;margin:20px 0 10px}
.infobar{display:flex;gap:10px;align-items:center;padding:10px 14px;border-radius:4px;border:1px solid var(--stroke);border-left:4px solid var(--accent);background:var(--surface);margin-bottom:14px}
.chip{display:inline-flex;align-items:center;gap:6px;height:22px;padding:0 8px;border-radius:4px;font-size:12px;font-weight:600}
.chip.SAFE{background:var(--safebg);color:var(--safe)}.chip.CAUTION{background:var(--cautionbg);color:var(--caution)}.chip.DESTRUCTIVE{background:var(--dangerbg);color:var(--danger)}
.chk{display:flex;flex-direction:column;gap:6px;padding:12px 14px}.chk .h{display:flex;justify-content:space-between;align-items:center}.chk b{font-weight:600}.chk code{font-family:var(--mono);font-size:12px;color:var(--muted)}
.dock{height:200px;background:var(--surface);border-top:1px solid var(--stroke);display:flex;flex-direction:column}
.dh{height:44px;display:flex;align-items:center;gap:8px;padding:0 24px;border-bottom:1px solid var(--stroke)}
.cons{flex:1;background:var(--console);font-family:var(--mono);font-size:12.5px;padding:8px 24px;overflow:hidden;color:var(--consoletext)}
.ln{display:grid;grid-template-columns:34px 96px 16px 150px 1fr;gap:10px;height:22px;align-items:center;white-space:nowrap}
.ln .n,.ln .t{color:var(--muted)}.ln .n{text-align:right}.ln .tag{color:var(--accent)}.ln .lv{font-weight:700}
.ln.warn .lv,.ln.warn .m{color:var(--caution)}.ln.err .lv,.ln.err .m{color:var(--danger)}.ln.err{background:var(--dangerbg)}
.field{height:32px;display:flex;gap:8px;align-items:center;padding:0 10px;border:1px solid var(--line);border-radius:4px;min-width:260px;color:var(--muted);background:var(--surface)}
.status{height:28px;display:flex;gap:18px;align-items:center;padding:0 24px;font-size:12px;color:var(--muted);border-top:1px solid var(--stroke);background:var(--surface)}
.tgl{display:flex;gap:8px;align-items:center}.tgl i{width:38px;height:20px;border-radius:10px;background:var(--accent);position:relative}.tgl i:after{content:"";position:absolute;right:4px;top:4px;width:12px;height:12px;border-radius:6px;background:var(--onaccent)}.tgl i.off{background:transparent;border:1px solid var(--muted)}.tgl i.off:after{right:auto;left:4px;background:var(--muted)}
'''
def body_B(page):
    nav=''.join(f'<div class="grp">{g.title()}</div>'+''.join(f'<div class="nav {"on" if n==("Dashboard" if page=="dash" else "Logs") else ""}">{ic(i,20)}<span>{n}</span></div>' for n,i in items) for g,items in NAV)
    ttl='<div class="title"><span class="logo"></span>ADB Validation Console<div class="sp"></div><span>Sample mode</span></div>'
    dev=f'<div class="combo">{ic("dev",16)}<span>10.19.229.1:5555</span><span class="dot"></span><div class="sp"></div>{ic("chev",14)}</div><button class="btn">{ic("refresh",16)}Refresh</button>'
    if page=='dash':
        checks=''.join(f'<div class="card chk"><div class="h"><b>{n}</b><span class="chip {d}">{d.title() if d!="DESTRUCTIVE" else "Destructive"}</span></div><code>{c}</code></div>' for n,c,d in CHECKS[:6])
        body=f'''<div class="cmdbar"><h1>Dashboard</h1><div class="sp"></div>{dev}</div><div class="page"><div class="infobar">{ic("info",18)}<span><b>Preview mode.</b> Sample data is shown; no ADB commands are executed.</span></div>
<div class="row" style="grid-template-columns:repeat(3,1fr)"><div class="card"><div class="lab">ADB engine</div><div class="val">Preview</div></div><div class="card"><div class="lab">Device state</div><div class="val"><span class="dot"></span>Sample device</div></div><div class="card"><div class="lab">Default target</div><div class="val mono" style="font-size:18px">10.19.229.1:5555</div></div></div>
<h2>Start here</h2><div class="row" style="grid-template-columns:repeat(4,1fr)">{''.join(f'<div class="card" style="padding:12px 14px"><b>{n}. {t}</b><div class="lab">{s}</div></div>' for n,t,s in [(1,'Connect','Discover or connect a target'),(2,'Device info','Build and security details'),(3,'Live logcat','Watch device events'),(4,'Snapshot','Save a validation report')])}</div>
<h2>Evidence &amp; quick checks</h2><div class="row" style="grid-template-columns:repeat(3,1fr)">{checks}</div></div>
<div class="dock"><div class="dh"><b>Session console</b><span class="chip SAFE">Idle</span><div class="sp"></div><button class="btn sub2">{ic("copy",16)}Copy</button><button class="btn sub2">{ic("trash",16)}Clear</button><button class="btn d">{ic("stop",16)}Stop</button></div>
<div class="cons"><div class="ln"><span class="n">1</span><span class="t">17:22:41.108</span><span class="lv">›</span><span class="tag">adb</span><span class="m">adb devices -l</span></div><div class="ln"><span class="n">2</span><span class="t">17:22:41.220</span><span class="lv"></span><span class="tag">out</span><span class="m">10.19.229.1:5555  device  product:example model:IVI_Validation_Unit</span></div></div></div>'''
    else:
        body=f'''<div class="cmdbar"><h1>Logs</h1><div class="sp"></div>{dev}</div><div class="dh" style="background:var(--surface)"><div class="field">{ic("search",16)}Find in log</div><button class="btn">All levels{ic("chev",14)}</button><div class="tgl"><i></i>Auto-scroll</div><div class="tgl"><i class="off"></i>Wrap</div><div class="sp"></div><button class="btn p">{ic("play",16)}Start</button><button class="btn">{ic("pause",16)}Pause</button><button class="btn sub2">{ic("save",16)}Save</button><button class="btn d">{ic("trash",16)}Clear</button></div>
<div class="cons" style="flex:1">{logrows()}</div>'''
    return f'<div class="win">{ttl}<div class="main"><div class="side">{nav}</div><div class="content">{body}<div class="status"><span class="dot"></span>Sample device · Android 14 · user · SELinux Enforcing<div class="sp"></div><span class="mono">adb -s 10.19.229.1:5555 logcat -v threadtime</span></div></div></div></div>'

# ---------- Direction C : Pitlane ----------
def css_C():
    return COMMON+'''
:root{--font:"Inter","Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;--mono:"JetBrains Mono","Cascadia Mono",Menlo,Consolas,monospace;--line:#262B33;--hover:#171B21}
[data-theme=light]{--line:#DCE0E6;--hover:#EEF0F3}
.win{font-family:var(--font);font-size:12.5px;border-radius:8px;border:1px solid var(--line)}
.top{height:44px;display:flex;align-items:center;gap:10px;padding:0 12px;border-bottom:1px solid var(--line);background:var(--sidebar)}
.brand{display:flex;gap:8px;align-items:center;font-weight:600;width:196px}.logo{width:20px;height:20px;border-radius:5px;background:var(--accent)}
.palette{flex:1;max-width:460px;height:28px;display:flex;align-items:center;gap:8px;padding:0 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--muted)}
.palette kbd{margin-left:auto;font:11px var(--mono);border:1px solid var(--line);border-radius:4px;padding:0 5px}
.sp{flex:1}.main{flex:1;display:flex;min-height:0}
.side{width:208px;background:var(--sidebar);border-right:1px solid var(--line);padding:8px 8px;overflow:hidden}
.grp{font-size:11px;font-weight:500;color:var(--muted);padding:12px 8px 4px}
.nav{display:flex;gap:9px;align-items:center;height:28px;padding:0 8px;border-radius:6px;color:var(--muted)}
.nav.on{background:var(--hover);color:var(--text)}.nav.on .ic{color:var(--accent)}
.nav .k{margin-left:auto;font:10.5px var(--mono);color:var(--muted)}
.content{flex:1;min-width:0;display:flex;flex-direction:column}
.page{flex:1;padding:16px 20px;overflow:hidden}
h1{font-size:18px;font-weight:600;letter-spacing:-.01em}.sub{color:var(--muted);margin:2px 0 14px}
.pill{display:inline-flex;align-items:center;gap:6px;height:24px;padding:0 8px;border:1px solid var(--line);border-radius:6px;font:11.5px var(--mono);background:var(--surface)}
.dot{width:7px;height:7px;border-radius:50%;background:var(--safe)}
.btn{height:28px;padding:0 10px;border-radius:6px;border:1px solid var(--line);background:var(--surface);display:inline-flex;align-items:center;gap:6px;font-weight:500}
.btn.p{background:var(--accent);color:var(--onaccent);border-color:transparent}.btn.c{color:var(--caution)}.btn.d{color:var(--danger)}
.row{display:grid;gap:10px}.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.lab{font-size:11px;color:var(--muted);text-transform:none}.val{font-size:17px;font-weight:600;margin-top:3px;display:flex;gap:7px;align-items:center}
h2{font-size:12px;font-weight:600;color:var(--muted);margin:18px 0 8px}
.chip{display:inline-flex;align-items:center;gap:5px;height:18px;padding:0 6px;border-radius:4px;font:600 10.5px var(--mono)}
.chip.SAFE{background:var(--safebg);color:var(--safe)}.chip.CAUTION{background:var(--cautionbg);color:var(--caution)}.chip.DESTRUCTIVE{background:var(--dangerbg);color:var(--danger)}
table{width:100%;border-collapse:collapse}th{font-weight:500;color:var(--muted);text-align:left;font-size:11px;padding:6px 12px;border-bottom:1px solid var(--line)}
td{padding:0 12px;height:30px;border-bottom:1px solid var(--line)}td.m{font-family:var(--mono);font-size:11.5px;color:var(--muted)}tr:hover td{background:var(--hover)}
.dock{height:230px;border-top:1px solid var(--line);display:flex;flex-direction:column;background:var(--console)}
.dh{height:36px;display:flex;align-items:center;gap:8px;padding:0 12px;border-bottom:1px solid var(--line);background:var(--sidebar)}
.cons{flex:1;background:var(--console);font-family:var(--mono);font-size:12px;padding:6px 0;overflow:hidden;color:var(--consoletext)}
.ln{display:grid;grid-template-columns:44px 96px 18px 150px 1fr;gap:10px;height:20px;align-items:center;white-space:nowrap;padding-right:12px}
.ln .n,.ln .t{color:var(--muted)}.ln .n{text-align:right;border-right:1px solid var(--line);padding-right:8px}.ln .tag{color:var(--accent)}.ln .lv{font-weight:700}
.ln.warn .lv,.ln.warn .m{color:var(--caution)}.ln.err .lv,.ln.err .m{color:var(--danger)}.ln.err{background:var(--dangerbg)}.ln.dbg .m{color:var(--muted)}
.field{height:26px;display:flex;gap:6px;align-items:center;padding:0 8px;border:1px solid var(--line);border-radius:6px;min-width:240px;color:var(--muted);background:var(--bg)}
.status{height:24px;display:flex;gap:16px;align-items:center;padding:0 12px;font:11px var(--mono);color:var(--muted);border-top:1px solid var(--line);background:var(--sidebar)}
.lvl{display:flex;gap:4px}.lvl span{font:600 10.5px var(--mono);padding:2px 6px;border-radius:4px;border:1px solid var(--line);color:var(--muted)}.lvl .on{background:var(--accent);color:var(--onaccent);border-color:transparent}
'''
def body_C(page):
    nav=''
    n_i=0
    for g,items in NAV:
        nav+=f'<div class="grp">{g.title()}</div>'
        for n,i in items:
            n_i+=1
            on='on' if n==('Dashboard' if page=='dash' else 'Logs') else ''
            nav+=f'<div class="nav {on}">{ic(i,16)}<span>{n}</span><span class="k">{"G "+n[0] if n in("Dashboard","Logs","Shell") else ""}</span></div>'
    top=f'''<div class="top"><div class="brand"><span class="logo"></span>ADB Console</div><div class="palette">{ic("search",14)}Run a command or jump to a page…<kbd>Ctrl K</kbd></div><div class="sp"></div>
<span class="pill">{ic("dev",13)}10.19.229.1:5555<span class="dot"></span>{ic("chev",12)}</span><span class="chip CAUTION">SAMPLE</span><button class="btn">{ic("refresh",14)}Refresh</button></div>'''
    if page=='dash':
        rows=''.join(f'<tr><td><b>{n}</b></td><td class="m">{c}</td><td><span class="chip {d}">{d}</span></td><td style="text-align:right"><button class="btn" style="height:22px">{ic("play",12)}Run</button></td></tr>' for n,c,d in CHECKS)
        body=f'''<div class="page"><h1>Dashboard</h1><div class="sub">Validation session · evidence capture and quick checks</div>
<div class="row" style="grid-template-columns:repeat(4,1fr)"><div class="card"><div class="lab">ADB engine</div><div class="val">Preview</div></div><div class="card"><div class="lab">Device</div><div class="val"><span class="dot"></span>Sample</div></div><div class="card"><div class="lab">Target</div><div class="val mono" style="font-size:14px;margin-top:6px">10.19.229.1:5555</div></div><div class="card"><div class="lab">Android / Build / SELinux</div><div class="val mono" style="font-size:14px;margin-top:6px">14 · user · Enforcing</div></div></div>
<h2>Workflow</h2><div style="display:flex;gap:8px"><button class="btn p">{ic("plug",14)}1 Connect</button><button class="btn">{ic("info",14)}2 Device info</button><button class="btn">{ic("logs",14)}3 Live logcat</button><button class="btn">{ic("cam",14)}4 Snapshot</button></div>
<h2>Quick checks</h2><div class="card" style="padding:0"><table><tr><th>Check</th><th>Command</th><th>Risk</th><th></th></tr>{rows}</table></div></div>
<div class="dock"><div class="dh"><b>Console</b><span class="chip SAFE">IDLE</span><div class="sp"></div><button class="btn" style="height:22px">{ic("copy",12)}Copy</button><button class="btn" style="height:22px">{ic("trash",12)}Clear</button><button class="btn d" style="height:22px">{ic("stop",12)}Stop</button></div>
<div class="cons"><div class="ln"><span class="n">1</span><span class="t">17:22:41.108</span><span class="lv">›</span><span class="tag">adb</span><span class="m">adb devices -l</span></div><div class="ln"><span class="n">2</span><span class="t">17:22:41.220</span><span class="lv"></span><span class="tag">out</span><span class="m">10.19.229.1:5555  device  product:example model:IVI_Validation_Unit</span></div><div class="ln"><span class="n">3</span><span class="t">17:22:41.221</span><span class="lv"></span><span class="tag">exit</span><span class="m" style="color:var(--safe)">0 · 0.12 s</span></div></div></div>'''
    else:
        body=f'''<div style="padding:14px 20px 10px"><h1>Logs</h1></div><div class="dh" style="background:var(--surface)"><div class="lvl"><span class="on">ALL</span><span>V</span><span>D</span><span>I</span><span>W</span><span>E</span></div><div class="field">{ic("search",13)}Filter  tag:Car* level:W+<span class="sp"></span></div><span class="pill">Auto-scroll ✓</span><span class="pill">Wrap ✗</span><div class="sp"></div><button class="btn">{ic("pause",14)}Pause</button><button class="btn">{ic("save",14)}Save</button><button class="btn d">{ic("trash",14)}Clear</button></div>
<div class="cons" style="flex:1">{logrows()}</div>'''
    return f'<div class="win">{top}<div class="main"><div class="side">{nav}</div><div class="content">{body}<div class="status"><span style="color:var(--safe)">● connected</span><span>14 lines</span><span>2 errors · 2 warnings</span><div class="sp"></div><span>adb -s 10.19.229.1:5555 logcat -v threadtime</span></div></div></div></div>'

D={'A':('meridian',css_A,body_A,['A-light','A-dark']),'B':('fluent-bench',css_B,body_B,['B-light','B-dark']),'C':('pitlane',css_C,body_C,['C-light','C-dark'])}
for k,(slug,cssf,bodyf,themes) in D.items():
    for page,pname in (('dash','dashboard'),('logs','logs')):
        tv=''.join(f'[data-theme={"light" if "light" in th else "dark"}]{{{vars_css(th,KEYS)}}}' for th in themes)
        default='dark' if k=='C' else 'light'
        html=f'''<!doctype html><html lang="en" data-theme="{default}"><head><meta charset="utf-8"><title>{slug} — {pname}</title><meta name="viewport" content="width=1280">
<style>{tv}{cssf()}</style></head><body><button class="themebtn" onclick="var h=document.documentElement;h.dataset.theme=h.dataset.theme==='dark'?'light':'dark'">Toggle light / dark</button>{bodyf(page)}
<script>var q=new URLSearchParams(location.search).get('theme');if(q)document.documentElement.dataset.theme=q;if(q)document.querySelector('.themebtn').remove()</script></body></html>'''
        (OUT/f'{k}-{slug}-{pname}.html').write_text(html)
print('ok')
