"""ADB Validation Console: portable Windows desktop front end for Android Platform Tools."""
from __future__ import annotations
import datetime as dt
import collections
import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from command_library import COMMANDS, INFO_PROPS, SNAPSHOT
from config_manager import BASE, Config
from platform_tools import PlatformToolsManager, parse_devices, friendly_error
from remote_browser import RemoteEntry, child_path, display_size, list_command, normalize_remote_path, parent_path, parse_long_listing, safe_push_target

OUT = BASE / 'ADB_Output'
MAX_CONSOLE_LINES = 50000
# "Road map" design direction (approved December 2026): paper ground, ink sidebar, road red/yellow.
# Text tokens are WCAG-checked (>= 4.5:1 on their surface); state is always also given by text, never colour alone.
_ROAD_COMMON = dict(SIDEBAR='#1D1C1A', SIDEBAR_TEXT='#E6DFCC', SIDEBAR_MUTED='#9D9580', SIDEBAR_HOVER='#2E2C28',
                    SIDEBAR_LINE='#3A3833', SIDEBAR_FOCUS='#F3EEE2', YELLOW='#F0BD2B', ONYELLOW='#1D1C1A',
                    PRIMARY='#C8312A', ONPRIMARY='#FFFFFF', ROAD_RED='#C8312A', ROAD_RED_EDGE='#A52A24',
                    ROAD_YELLOW='#F0BD2B', ROAD_YELLOW_EDGE='#B88C12',
                    CONSOLE='#1D1C1A', CONSOLE_TEXT='#E9E2CF', CONSOLE_MUTED='#9D9580', CONSOLE_CMD='#F3D27A',
                    CONSOLE_OK='#8FD19E', CONSOLE_ERR='#FF9C8F', CONSOLE_WARN='#F0BD2B', CONSOLE_SELECT='#4A4436')
THEMES = {
    'paper': dict(_ROAD_COMMON, BG='#F3EEE2', PANEL='#FFFDF7', HEADER='#FFFDF7', CARD='#F3EEE2', CARD_HOVER='#EBE4D3',
                  BORDER='#D6CDB8', INPUT_BORDER='#8A816C', TEXT='#1D1C1A', MUTED='#5D584E', ACCENT='#21598F',
                  ONACCENT='#FFFFFF', GREEN='#2F7D46', AMBER='#8A6A0C', RED='#C8312A', BLUE='#21598F',
                  GREEN_BG='#DCEBDD', GREEN_FG='#1F5A31', AMBER_BG='#FBEEC4', AMBER_FG='#6B5208',
                  RED_BG='#F6D9D5', RED_FG='#8F201A', NEUTRAL_BG='#EBE4D3', SELECT_BG='#FBEEC4', ROAD_GAP='#FFFDF7'),
    'night': dict(_ROAD_COMMON, BG='#181713', PANEL='#211F1A', HEADER='#211F1A', CARD='#2A2721', CARD_HOVER='#34302A',
                  BORDER='#3B372E', INPUT_BORDER='#7D7563', TEXT='#F3EEE2', MUTED='#B6AD99', ACCENT='#7FB2E5',
                  ONACCENT='#111111', GREEN='#6CC487', AMBER='#E5B53A', RED='#EF6A5F', BLUE='#7FB2E5',
                  GREEN_BG='#1F3527', GREEN_FG='#9FE0B0', AMBER_BG='#3A3013', AMBER_FG='#F5D27A',
                  RED_BG='#3F1F1B', RED_FG='#FFAEA4', NEUTRAL_BG='#2A2721', SELECT_BG='#3A3013', ROAD_GAP='#211F1A'),
}
def theme_name(saved):
    """Map a saved/CLI theme value to a Road map theme. Pre-redesign values ('dark'/'light') start on paper."""
    return saved if saved in THEMES else 'paper'
def _saved_theme():
    try: return json.loads((BASE / 'adb_console_config.json').read_text(encoding='utf-8')).get('theme', 'paper')
    except (OSError, ValueError, AttributeError): return 'paper'
_theme = 'night' if '--night' in sys.argv else ('paper' if '--paper' in sys.argv or '--light' in sys.argv else theme_name(_saved_theme()))
globals().update(THEMES[_theme])

# Fonts: the design uses Barlow / Barlow Condensed / IBM Plex Mono. No font files are bundled; the first
# installed family of each chain wins (Windows: Bahnschrift + Segoe UI + Consolas, macOS: Avenir Next + Menlo).
UI_FONTS = ['Barlow', 'Segoe UI', 'Helvetica Neue', 'SF Pro Text', 'Helvetica', 'DejaVu Sans']
HEAD_FONTS = [('Barlow Condensed SemiBold', 'normal'), ('Barlow Condensed', 'bold'), ('Bahnschrift SemiBold Condensed', 'normal'),
              ('Bahnschrift Condensed', 'bold'), ('Bahnschrift', 'bold'), ('Avenir Next Condensed', 'bold'), ('Arial Narrow', 'bold'),
              ('DejaVu Sans Condensed', 'bold'), ('Helvetica', 'bold')]
MONO_FONTS = ['IBM Plex Mono', 'Cascadia Mono', 'Consolas', 'SF Mono', 'Menlo', 'DejaVu Sans Mono', 'Courier']
UI_FONT = 'Segoe UI' if os.name == 'nt' else 'Helvetica'
HEAD_FONT, HEAD_WEIGHT = 'Helvetica', 'bold'
MONO_FONT = 'Consolas' if os.name == 'nt' else 'Courier'

def pick_font(available, candidates, fallback):
    """First candidate whose family is installed (case-insensitive). Candidates may be names or (name, weight)."""
    lower = {name.lower() for name in available}
    for candidate in candidates:
        name = candidate[0] if isinstance(candidate, tuple) else candidate
        if name.lower() in lower: return candidate
    return fallback

def resolve_fonts(root):
    global UI_FONT, HEAD_FONT, HEAD_WEIGHT, MONO_FONT
    from tkinter import font as tkfont
    available = tkfont.families(root)
    UI_FONT = pick_font(available, UI_FONTS, UI_FONT)
    HEAD_FONT, HEAD_WEIGHT = pick_font(available, HEAD_FONTS, (HEAD_FONT, HEAD_WEIGHT))
    MONO_FONT = pick_font(available, MONO_FONTS, MONO_FONT)

def head(size): return (HEAD_FONT, size, HEAD_WEIGHT)

def risk_style(level):
    """(label, foreground, background) for a risk chip."""
    return {'SAFE': ('SAFE', GREEN_FG, GREEN_BG), 'CAUTION': ('CAUTION', AMBER_FG, AMBER_BG),
            'DESTRUCTIVE': ('DESTRUCTIVE', RED_FG, RED_BG)}.get(level, (level, MUTED, NEUTRAL_BG))

EVIDENCE_CHECKS = ['Running Processes', 'Audio State', 'Car Service', 'Resolution', 'Third Party Packages', 'Touchscreen']

def evidence_status(returncode, stdout='', stderr='', timed_out=False):
    """Outcome of one evidence command, as shown in the Dashboard evidence table."""
    text = f'{stdout}\n{stderr}'.lower()
    if timed_out: return 'TIMEOUT'
    if 'permission denial' in text or 'permission denied' in text or 'securityexception' in text: return 'PERMISSION DENIED'
    return 'CAPTURED' if returncode == 0 else 'FAILED'

def status_style(status):
    """(label, foreground, background, icon) for an evidence status badge; the text always names the state."""
    if status == 'CAPTURED': return ('CAPTURED', GREEN_FG, GREEN_BG, 'check')
    if status == 'RUNNING': return ('RUNNING', AMBER_FG, AMBER_BG, 'loader')
    if status in ('PERMISSION DENIED', 'FAILED', 'TIMEOUT'): return (status, RED_FG, RED_BG, 'x')
    return ('NOT RUN', MUTED, NEUTRAL_BG, None)

def parse_adb_version(text):
    """(adb protocol version, platform-tools version) from `adb version` output; '' when absent."""
    adb = re.search(r'Android Debug Bridge version\s+(\S+)', text or '')
    tools = re.search(r'^Version\s+(\S+)', text or '', re.M)
    return (adb.group(1) if adb else '', tools.group(1).split('-')[0] if tools else '')

def route_stages(s):
    """Connection route for the Dashboard: list of (key, title, detail, state, icon); state is ok/warn/pending/fail.
    `s` keys: adb (True/False/None), adb_version, server ('up'/'down'/None), serial, device_state, android,
    build, root, permission_limited, evidence_done, evidence_failed, evidence_total, preview."""
    stages = []
    adb = s.get('adb')
    if adb: stages.append(('laptop', 'This laptop', f"ADB {s.get('adb_version') or 'ready'}", 'ok', 'laptop'))
    elif adb is False: stages.append(('laptop', 'This laptop', 'adb not found', 'fail', 'laptop'))
    else: stages.append(('laptop', 'This laptop', 'looking for adb…', 'pending', 'laptop'))
    server = s.get('server')
    if not adb: stages.append(('server', 'ADB server', 'not started', 'pending', 'server'))
    elif server == 'up': stages.append(('server', 'ADB server', 'port 5037 · up', 'ok', 'server'))
    elif server == 'down': stages.append(('server', 'ADB server', 'not responding', 'fail', 'server'))
    else: stages.append(('server', 'ADB server', 'checking…', 'pending', 'server'))
    serial, state = s.get('serial') or '', s.get('device_state') or ''
    tcp = ':' in serial
    link_title = 'TCP/IP link' if tcp else ('USB link' if serial else 'Device link')
    if not serial or server != 'up': link = ('link', link_title, 'no device', 'pending', 'network')
    elif state == 'device':
        link = ('link', link_title, (f"port {serial.rsplit(':', 1)[1]} · online" if tcp else 'usb · online'), 'ok', 'network' if tcp else 'usb')
    elif state == 'offline': link = ('link', link_title, 'offline', 'fail', 'network' if tcp else 'usb')
    else: link = ('link', link_title, f'{state} · accept on device' if state == 'unauthorized' else state, 'warn', 'network' if tcp else 'usb')
    stages.append(link)
    android = s.get('android') or ''
    title = f'IVI · Android {android}' if android and android != '—' else 'Device'
    if link[3] != 'ok': stages.append(('device', title, 'waiting for link', 'pending', 'car'))
    elif not s.get('build'): stages.append(('device', title, 'reading properties…', 'pending', 'car'))
    else:
        detail = f"root: {(s.get('root') or '—').lower()} · {s.get('build')}"
        stages.append(('device', title, detail, 'warn' if s.get('permission_limited') else 'ok', 'car'))
    done, total, failed = s.get('evidence_done', 0), s.get('evidence_total', 0), s.get('evidence_failed', 0)
    detail = f'{done} of {total} ready'
    state = 'ok' if total and done == total else ('warn' if done or failed else 'pending')
    stages.append(('evidence', 'Evidence pack', detail, state, 'flag'))
    return stages

# Icons: one consistent 24-unit line set (after Lucide, ISC licence), drawn as Canvas strokes, no font glyphs.
ICONS = {
    'map': [('poly', (3,6, 9,3, 15,6, 21,3, 21,18, 15,21, 9,18, 3,21, 3,6)), ('line', (9,3, 9,18)), ('line', (15,6, 15,21))],
    'plug': [('line', (9,2, 9,8)), ('line', (15,2, 15,8)), ('poly', (6,8, 18,8, 18,13, 14,17, 10,17, 6,13, 6,8)), ('line', (12,17, 12,22))],
    'phone': [('rect', (6,2, 18,22)), ('dot', (12,18))],
    'logs': [('poly', (6,3, 19,3, 19,21, 6,21, 6,3)), ('line', (9.5,8, 15.5,8)), ('line', (9.5,12, 15.5,12)), ('line', (9.5,16, 13,16))],
    'camera': [('poly', (2,8, 7,8, 9,5, 15,5, 17,8, 22,8, 22,20, 2,20, 2,8)), ('circle', (12,13.5, 3.5))],
    'folder': [('poly', (2,5, 9,5, 11,8, 22,8, 22,20, 2,20, 2,5))],
    'pulse': [('poly', (2,12, 6,12, 9,4, 15,20, 18,12, 22,12))],
    'monitor': [('rect', (2,3, 22,16)), ('line', (8,21, 16,21)), ('line', (12,16, 12,21))],
    'apps': [('rect', (2,4, 22,20)), ('line', (2,8.5, 22,8.5)), ('line', (14,4, 14,8.5)), ('line', (18,4, 18,8.5))],
    'wifi': [('arc', (12,20, 14, 45, 90)), ('arc', (12,20, 9.5, 45, 90)), ('arc', (12,20, 5, 45, 90)), ('dot', (12,19.5))],
    'bluetooth': [('poly', (7,7, 17,17, 12,22, 12,2, 17,7, 7,17))],
    'car': [('poly', (5,17, 3,17, 2,16, 2,12, 4.5,8, 15,8, 18,11.5, 21,12.5, 22,14, 22,16, 21,17, 19,17)), ('line', (9,17, 15,17)),
            ('circle', (7,17, 2.2)), ('circle', (17,17, 2.2))],
    'terminal': [('poly', (4,17, 10,11, 4,5)), ('line', (12,19, 20,19))],
    'star': [('poly', (12,2.5, 14.9,8.6, 21.5,9.3, 16.6,13.8, 17.9,20.4, 12,17.1, 6.1,20.4, 7.4,13.8, 2.5,9.3, 9.1,8.6, 12,2.5))],
    'clock': [('circle', (12,12, 9.5)), ('poly', (12,6.5, 12,12, 15.5,14))],
    'sliders': [('line', (3,6, 21,6)), ('line', (3,12, 21,12)), ('line', (3,18, 21,18)), ('fcircle', (8,6, 2)), ('fcircle', (16,12, 2)), ('fcircle', (10,18, 2))],
    'laptop': [('rect', (4,5, 20,15)), ('line', (2,19, 22,19))],
    'server': [('rect', (3,3, 21,10)), ('rect', (3,14, 21,21)), ('dot', (7,6.5)), ('dot', (7,17.5))],
    'network': [('rect', (9,2, 15,8)), ('rect', (2,16, 8,22)), ('rect', (16,16, 22,22)), ('line', (12,8, 12,12)),
                ('poly', (5,16, 5,12, 19,12, 19,16))],
    'usb': [('line', (12,2, 12,20)), ('poly', (9,5, 12,2, 15,5)), ('poly', (12,14, 7,10, 7,7)), ('poly', (12,12, 17,9, 17,7)), ('circle', (12,20, 1.8))],
    'flag': [('line', (5,22, 5,3)), ('poly', (5,3, 19,3, 16,8, 19,13, 5,13))],
    'refresh': [('arc', (12,12, 8, 30, 260)), ('poly', (20,4, 20,9, 15,9))],
    'info': [('circle', (12,12, 9.5)), ('line', (12,11, 12,16.5)), ('dot', (12,7.5))],
    'check': [('poly', (4,12.5, 9.5,18, 20,6))],
    'x': [('line', (6,6, 18,18)), ('line', (18,6, 6,18))],
    'loader': [('line', (12,2.5, 12,6.5)), ('line', (12,17.5, 12,21.5)), ('line', (2.5,12, 6.5,12)), ('line', (17.5,12, 21.5,12)),
               ('line', (5.3,5.3, 8.1,8.1)), ('line', (15.9,15.9, 18.7,18.7)), ('line', (5.3,18.7, 8.1,15.9)), ('line', (15.9,8.1, 18.7,5.3))],
    'route': [('circle', (6,19, 2.5)), ('circle', (18,5, 2.5)), ('poly', (8.5,19, 17,19, 17,12, 7,12, 7,5, 15.5,5))],
    'checks': [('poly', (3,6, 5,8, 8.5,4.5)), ('poly', (3,13, 5,15, 8.5,11.5)), ('line', (12,6, 21,6)), ('line', (12,13, 21,13)), ('line', (3,19.5, 21,19.5))],
    'console': [('rect', (3,3, 21,21)), ('poly', (7,9, 10.5,12, 7,15)), ('line', (12.5,15, 17,15))],
    'shield': [('poly', (12,2.5, 20,5.5, 20,12, 12,21.5, 4,12, 4,5.5, 12,2.5))],
    'chevron': [('poly', (6,9, 12,15, 18,9))],
}

def draw_icon(canvas, name, x, y, size, color, width=1.75, tags=()):
    """Draw icon `name` with its top-left corner at (x, y) and the given pixel size."""
    k = size / 24.0
    w = max(1.0, width * k * 1.15)
    pt = lambda seq: [v * k + (x if i % 2 == 0 else y) for i, v in enumerate(seq)]
    for kind, data in ICONS.get(name, ()):
        if kind == 'line' or kind == 'poly':
            canvas.create_line(*pt(data), fill=color, width=w, capstyle='round', joinstyle='round', tags=tags)
        elif kind == 'rect':
            canvas.create_rectangle(*pt(data), outline=color, width=w, tags=tags)
        elif kind in ('circle', 'fcircle', 'dot'):
            cx, cy = pt(data[:2]); r = (data[2] if len(data) > 2 else 1.1) * k
            fill = color if kind != 'circle' else ''
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, fill=fill or '', width=w if kind != 'dot' else 1, tags=tags)
        elif kind == 'arc':
            cx, cy = pt(data[:2]); r = data[2] * k
            canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=data[3], extent=data[4], style='arc', outline=color, width=w, tags=tags)

class Icon(tk.Canvas):
    def __init__(self, parent, name, size=18, color=None, background=None):
        bg = background or parent.cget('bg')
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0, takefocus=0)
        self.name, self.size = name, size
        self.recolor(color or TEXT, bg)
    def recolor(self, color, background=None):
        if background: self.configure(bg=background)
        self.delete('all'); draw_icon(self, self.name, 0, 0, self.size, color)

def log_level_tag(line):
    """Logcat threadtime lines carry the level as the 5th token; return a Text tag name."""
    parts = line.split(None, 5)
    if len(parts) > 4 and len(parts[4]) == 1 and parts[4] in 'VDIWEF':
        return 'lvl_' + ('E' if parts[4] == 'F' else parts[4])
    return ''

for folder in ('Bugreports','Logcat','Screenshots','ScreenRecords','Pulls','Reports','SupportBundle'):
    (OUT / folder).mkdir(parents=True, exist_ok=True)

def stamp(): return dt.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
def clock(): return dt.datetime.now().strftime('%H:%M:%S')
def safe_serial(serial): return re.sub(r'[^A-Za-z0-9._-]', '_', serial or 'device')
def filter_lines(text, expression):
    if not expression: return text
    try: rx = re.compile(expression, re.I)
    except re.error: rx = re.compile(re.escape(expression), re.I)
    return '\n'.join(line for line in text.splitlines() if rx.search(line))

def classify_manual(args):
    low = [x.lower() for x in args]
    joined = ' ' + ' '.join(low)  # leading space so ' push '/' tcpip '/' install' also match the first ADB-mode word
    if any(x in joined for x in ('factory reset','format ','wipe','unlock','flash ','setenforce','rm -','mkfs')):
        return 'BLOCKED'
    destructive = ('pm clear','uninstall','disable-user','reboot',' rm ',' remount',' sideload','disable-verity','enable-verity')
    if any(x in joined for x in destructive):
        return 'DESTRUCTIVE'
    if any(x in joined for x in ('root','unroot','logcat -c','screenrecord',' input ',' push ',' tcpip',' install','am force-stop','monkey -p','pm enable',
                                 'kill-server',' disconnect','settings put',' svc ')):
        return 'CAUTION'
    return 'SAFE'

class Tooltip:
    def __init__(self, widget, text):
        self.widget=widget; self.text=text; self.popup=None
        widget.bind('<Enter>',self.show,add='+')
        widget.bind('<Leave>',self.hide,add='+')
        widget.bind('<ButtonPress>',self.hide,add='+')
    def show(self,event=None):
        if self.popup or not self.text:return
        self.popup=tk.Toplevel(self.widget); self.popup.wm_overrideredirect(True)
        self.popup.wm_geometry(f'+{self.widget.winfo_rootx()+10}+{self.widget.winfo_rooty()+self.widget.winfo_height()+4}')
        tk.Label(self.popup,text=self.text,bg=SIDEBAR,fg=SIDEBAR_TEXT,padx=9,pady=6,highlightbackground=SIDEBAR_LINE,highlightthickness=1,
                 font=(UI_FONT,9),justify='left').pack()
    def hide(self,event=None):
        if self.popup:self.popup.destroy(); self.popup=None

def _activate_keys(widget,callback):
    widget.bind('<Return>',lambda e:callback()); widget.bind('<space>',lambda e:callback()); widget.bind('<KP_Enter>',lambda e:callback())

class FlatButton(tk.Frame):
    """Focusable button with an optional Canvas icon. kind: 'default' (ink outline), 'primary' (road red), 'quiet'."""
    def __init__(self,parent,text,command,icon=None,kind='default',font=None,padx=14,pady=7):
        self.kind=kind; self.command=command
        bg,fg,border=self._colors(parent)
        super().__init__(parent,bg=border,padx=1,pady=1,cursor='hand2',takefocus=1,highlightthickness=2,
                         highlightbackground=parent.cget('bg'),highlightcolor=ACCENT)
        self.inner=tk.Frame(self,bg=bg,padx=padx,pady=pady); self.inner.pack(fill='both',expand=True)
        self.icon=Icon(self.inner,icon,16,fg,bg) if icon else None
        if self.icon: self.icon.pack(side='left',padx=(0,8))
        self.label=tk.Label(self.inner,text=text,bg=bg,fg=fg,font=font or (UI_FONT,10,'bold'))
        self.label.pack(side='left')
        for w in (self,self.inner,self.label)+((self.icon,) if self.icon else ()):
            w.bind('<Button-1>',lambda e:self.invoke()); w.bind('<Enter>',lambda e:self._hover(True)); w.bind('<Leave>',lambda e:self._hover(False))
        _activate_keys(self,self.invoke)
    def _colors(self,parent):
        if self.kind=='primary': return PRIMARY,ONPRIMARY,PRIMARY
        if self.kind=='quiet': return parent.cget('bg'),TEXT,BORDER
        return PANEL,TEXT,TEXT
    def _hover(self,on):
        if self.kind=='primary': bg=ROAD_RED_EDGE if on else PRIMARY
        else: bg=CARD_HOVER if on else self._colors(self.master)[0]
        for w in (self.inner,self.label): w.configure(bg=bg)
        if self.icon: self.icon.configure(bg=bg)
    def invoke(self):
        self.focus_set()
        if self.command: self.command()

class Dropdown(tk.Frame):
    def __init__(self,parent,variable,choices=(),width=26,on_select=None,background=None,icon=None,mono=False):
        background=background or BG
        super().__init__(parent,bg=background,highlightbackground=BORDER,highlightcolor=ACCENT,highlightthickness=1,padx=4)
        self.variable=variable; self.choices=list(choices); self.on_select=on_select
        if icon: Icon(self,icon,16,MUTED,background).pack(side='left',padx=(6,0))
        self.label=tk.Label(self,textvariable=variable,bg=background,fg=TEXT,font=(MONO_FONT if mono else UI_FONT,10),
                            width=width,anchor='w',padx=8,pady=6,cursor='hand2',takefocus=1)
        self.label.pack(side='left')
        self.arrow=Icon(self,'chevron',16,MUTED,background)
        self.arrow.pack(side='right',padx=(0,6))
        self.menu=tk.Menu(self,tearoff=0,bg=PANEL,fg=TEXT,activebackground=YELLOW,activeforeground=ONYELLOW,bd=0,font=(UI_FONT,10))
        for widget in (self,self.label,self.arrow): widget.bind('<Button-1>',self.show)
        self.label.bind('<Return>',self.show); self.label.bind('<space>',self.show)
        self.label.bind('<FocusIn>',lambda e:self.configure(highlightbackground=ACCENT,highlightthickness=2))
        self.label.bind('<FocusOut>',lambda e:self.configure(highlightbackground=BORDER,highlightthickness=1))
    def __setitem__(self,key,value):
        if key!='values': raise KeyError(key)
        self.choices=list(value)
    def show(self,event=None):
        self.menu.delete(0,'end')
        if not self.choices: self.menu.add_command(label='No options available',state='disabled')
        for choice in self.choices:
            self.menu.add_command(label=choice,command=lambda value=choice:self.select(value))
        try: self.menu.tk_popup(self.winfo_rootx(),self.winfo_rooty()+self.winfo_height())
        finally: self.menu.grab_release()
    def select(self,value):
        self.variable.set(value)
        if self.on_select:self.on_select()

class NavItem(tk.Frame):
    """Sidebar entry: icon + label, focusable, Enter/Space activate; active = road-yellow fill with ink text."""
    def __init__(self,parent,text,icon,command):
        super().__init__(parent,bg=SIDEBAR,cursor='hand2',takefocus=1,highlightthickness=2,
                         highlightbackground=SIDEBAR,highlightcolor=SIDEBAR_FOCUS,padx=10,pady=6)
        self.command=command; self.active=False
        self.icon=Icon(self,icon,18,SIDEBAR_TEXT,SIDEBAR); self.icon.pack(side='left',padx=(0,11))
        self.label=tk.Label(self,text=text,bg=SIDEBAR,fg=SIDEBAR_TEXT,font=(UI_FONT,10),anchor='w')
        self.label.pack(side='left',fill='x',expand=True)
        for w in (self,self.icon,self.label):
            w.bind('<Button-1>',lambda e:self.invoke()); w.bind('<Enter>',lambda e:self._paint(True)); w.bind('<Leave>',lambda e:self._paint(False))
        _activate_keys(self,self.invoke)
    def invoke(self): self.focus_set(); self.command()
    def set_active(self,active): self.active=active; self._paint(False)
    def _paint(self,hover):
        bg=YELLOW if self.active else (SIDEBAR_HOVER if hover else SIDEBAR)
        fg=ONYELLOW if self.active else SIDEBAR_TEXT
        self.configure(bg=bg); self.label.configure(bg=bg,fg=fg,font=(UI_FONT,10,'bold' if self.active else 'normal'))
        self.icon.recolor(fg,bg)

def badge(parent,text,fg,bg,icon=None,font=None):
    """Status/risk badge: tinted fill, dark text from the same hue, optional icon. Text always names the state."""
    box=tk.Frame(parent,bg=bg,padx=7,pady=2)
    if icon: Icon(box,icon,12,fg,bg).pack(side='left',padx=(0,5))
    tk.Label(box,text=text,bg=bg,fg=fg,font=font or head(9)).pack(side='left')
    return box

class ScrollPane(ttk.Frame):
    def __init__(self,parent,width=None,background=BG,pad=(20,16)):
        super().__init__(parent)
        self.canvas=tk.Canvas(self,background=background,highlightthickness=0,width=width or 1)
        self.scrollbar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview,
                                     style='Road.Vertical.TScrollbar')
        self.canvas.configure(yscrollcommand=self._scrolled)
        self.scrollbar.pack(side='right',fill='y')
        self.canvas.pack(side='left',fill='both',expand=True)
        self.content=tk.Frame(self.canvas,bg=background,padx=pad[0],pady=pad[1])
        self.window=self.canvas.create_window((0,0),window=self.content,anchor='nw')
        self.content.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.window,width=e.width))
        self.canvas.bind('<MouseWheel>',self._wheel)
        self.content.bind('<MouseWheel>',self._wheel)
    def _scrolled(self,first,last):
        """Show the scrollbar only when the content is taller than the pane."""
        self.scrollbar.set(first,last)
        needed=float(first)>0.0 or float(last)<1.0
        if needed and not self.scrollbar.winfo_ismapped(): self.scrollbar.pack(side='right',fill='y',before=self.canvas)
        elif not needed and self.scrollbar.winfo_ismapped(): self.scrollbar.pack_forget()
    def _wheel(self,event):
        if self.scrollbar.winfo_ismapped(): self.canvas.yview_scroll(-1 if event.delta>0 else 1,'units')
    def reset(self): self.canvas.yview_moveto(0)

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        resolve_fonts(self)
        self.config_data = Config()
        self.preview_mode = '--preview' in sys.argv
        self.tools = PlatformToolsManager(self.config_data.data['platform_tools'], source=__file__)
        self.jobs = queue.Queue()
        self.devices = []
        self.stream = None
        self.active_stops = []
        self.busy = 0
        self.page = 'Dashboard'
        self.last_args = None
        self.last_device = None
        self.browser_location = '/sdcard'
        self.browser_request_id = 0
        self.browser_items = {}
        # Connection-route state (Dashboard): filled from adb version, adb devices, getprop and evidence runs.
        self.adb_found = None
        self.adb_version = ''
        self.tools_version = ''
        self.server_state = None
        self.device_info = {}
        self.evidence = {}
        self.recent = collections.deque(maxlen=300)
        self.title('ADB Validation Console')
        self.geometry(self.config_data.data.get('geometry','1500x900'))
        self.minsize(1100,650)
        self.configure(bg=BG)
        self._style()
        self._layout()
        self._shortcuts()
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.after(100,self._drain)
        self.after(300,self._startup)
        self.after(12000,self._periodic_refresh)

    def _style(self):
        s = ttk.Style(self)
        s.theme_use('clam')
        f=(UI_FONT,10)
        s.configure('.', background=BG, foreground=TEXT, fieldbackground=PANEL, font=f, bordercolor=BORDER, focuscolor=ACCENT,
                    selectbackground=SELECT_BG, selectforeground=TEXT)
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=PANEL, foreground=TEXT)
        # default = ink outline on panel; primary (Accent) = road red, one per view; quiet = hairline, for toolbars
        base=dict(background=PANEL, foreground=TEXT, padding=(13,6), borderwidth=1, bordercolor=TEXT,
                  lightcolor=PANEL, darkcolor=PANEL, focuscolor=ACCENT, relief='raised', font=(UI_FONT,10,'bold'))
        s.configure('TButton', **base)
        s.map('TButton', background=[('pressed',BORDER),('active',CARD_HOVER)], bordercolor=[('focus',ACCENT)],
              lightcolor=[('active',CARD_HOVER)], darkcolor=[('active',CARD_HOVER)])
        s.configure('Accent.TButton', **{**base,'background':PRIMARY,'foreground':ONPRIMARY,'bordercolor':PRIMARY,'lightcolor':PRIMARY,'darkcolor':PRIMARY})
        s.map('Accent.TButton', background=[('active',ROAD_RED_EDGE)], lightcolor=[('active',ROAD_RED_EDGE)], darkcolor=[('active',ROAD_RED_EDGE)],
              bordercolor=[('focus',ACCENT)], foreground=[('active',ONPRIMARY)])
        s.configure('Danger.TButton', **{**base,'foreground':RED})
        s.configure('Caution.TButton', **{**base,'foreground':AMBER})
        s.configure('Quiet.TButton', **{**base,'background':PANEL,'bordercolor':BORDER,'lightcolor':PANEL,'darkcolor':PANEL,'foreground':TEXT,
                                        'padding':(9,3),'font':(UI_FONT,9)})
        s.map('Quiet.TButton', background=[('active',CARD_HOVER)], lightcolor=[('active',CARD_HOVER)], darkcolor=[('active',CARD_HOVER)],
              bordercolor=[('focus',ACCENT),('active',INPUT_BORDER)])
        s.configure('TEntry', padding=6, fieldbackground=BG, foreground=TEXT, bordercolor=INPUT_BORDER, lightcolor=BG, darkcolor=BG, insertcolor=TEXT)
        s.map('TEntry', bordercolor=[('focus',ACCENT)], lightcolor=[('focus',ACCENT)], darkcolor=[('focus',ACCENT)])
        s.configure('TCombobox', padding=5, fieldbackground=BG, foreground=TEXT)
        s.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=30, borderwidth=0, font=f)
        s.map('Treeview', background=[('selected',SELECT_BG)], foreground=[('selected',TEXT)])
        s.configure('Treeview.Heading', background=PANEL, foreground=MUTED, borderwidth=0, relief='flat', padding=(8,6), font=head(9))
        s.map('Treeview.Heading', background=[('active',CARD)])
        s.configure('Road.Vertical.TScrollbar',background=BORDER,troughcolor=BG,
                    arrowcolor=MUTED,bordercolor=BG,darkcolor=BORDER,lightcolor=BORDER,
                    relief='flat',borderwidth=0,width=10)
        s.map('Road.Vertical.TScrollbar',background=[('disabled',BG),('active',INPUT_BORDER)],arrowcolor=[('disabled',BORDER)])
        s.configure('Side.Vertical.TScrollbar',background=SIDEBAR_LINE,troughcolor=SIDEBAR,arrowcolor=SIDEBAR_MUTED,bordercolor=SIDEBAR,
                    darkcolor=SIDEBAR_LINE,lightcolor=SIDEBAR_LINE,relief='flat',borderwidth=0,width=8,gripcount=0)
        s.map('Side.Vertical.TScrollbar',background=[('disabled',SIDEBAR),('active','#4A4436')],arrowcolor=[('disabled',SIDEBAR_LINE)],
              darkcolor=[('disabled',SIDEBAR)],lightcolor=[('disabled',SIDEBAR)])
        s.configure('TCheckbutton',background=BG,foreground=TEXT,font=(UI_FONT,9),indicatorbackground=PANEL,indicatorforeground=TEXT)
        s.map('TCheckbutton',foreground=[('active',TEXT)],background=[('active',BG)])
        s.configure('TRadiobutton',background=PANEL,foreground=TEXT,font=f,indicatorbackground=PANEL,indicatorforeground=TEXT)
        s.map('TRadiobutton',background=[('active',PANEL)])
        s.configure('TPanedwindow',background=BORDER)
        s.configure('Sash',sashthickness=6,gripcount=0,background=BORDER)

    NAV_GROUPS=[('Session',[('Dashboard','map'),('Connection','plug'),('Device Info','phone')]),
                ('Evidence',[('Logs','logs'),('Files','folder'),('Diagnostics','pulse')]),
                ('Checks',[('Display','monitor'),('Apps','apps'),('Network','wifi'),('Bluetooth','bluetooth'),('Automotive','car'),('Shell','terminal')]),
                ('Tools',[('Favorites','star'),('History','clock'),('Settings','sliders')])]

    def _layout(self):
        # Sidebar: brand, grouped navigation, platform-tools footer.
        side=tk.Frame(self,bg=SIDEBAR,width=232); side.pack(side='left',fill='y'); side.pack_propagate(False)
        brand=tk.Frame(side,bg=SIDEBAR,padx=18,pady=18); brand.pack(fill='x')
        shield=tk.Canvas(brand,width=34,height=28,bg=SIDEBAR,highlightthickness=0); shield.pack(side='left',padx=(0,10))
        shield.create_polygon(2,2, 32,2, 32,16, 26,24, 17,27, 8,24, 2,16, fill=PRIMARY,outline=PRIMARY,smooth=False)
        shield.create_text(17,13,text='ADB',fill='#FFFFFF',font=head(9))
        words=tk.Frame(brand,bg=SIDEBAR); words.pack(side='left')
        tk.Label(words,text='Validation Console',bg=SIDEBAR,fg='#EFE8D6',font=head(13)).pack(anchor='w')
        tk.Label(words,text='Local · no cloud calls',bg=SIDEBAR,fg='#B8AF9A',font=(UI_FONT,9)).pack(anchor='w')
        foot=tk.Frame(side,bg=SIDEBAR,padx=14,pady=0); foot.pack(side='bottom',fill='x')
        tk.Frame(foot,bg=SIDEBAR_LINE,height=1).pack(fill='x')
        self.tools_label=tk.StringVar(value='platform-tools —')
        tk.Label(foot,textvariable=self.tools_label,bg=SIDEBAR,fg=SIDEBAR_MUTED,font=(UI_FONT,9),anchor='w',padx=10,pady=10).pack(fill='x')
        self.sidepane=ScrollPane(side,background=SIDEBAR,pad=(12,0))
        self.sidepane.scrollbar.configure(style='Side.Vertical.TScrollbar')
        self.sidepane.pack(fill='both',expand=True)
        sidebar=self.sidepane.content
        self.nav_buttons={}
        for group,pages in self.NAV_GROUPS:
            tk.Label(sidebar,text=group.upper(),bg=SIDEBAR,fg=SIDEBAR_MUTED,font=head(8),anchor='w').pack(fill='x',padx=12,pady=(12,4))
            for p,icon in pages:
                b=NavItem(sidebar,'Device info' if p=='Device Info' else p,icon,lambda x=p:self.show_page(x))
                b.pack(fill='x',pady=1); self.nav_buttons[p]=b
        # Right column: header, detail strip, page body + docked session console, command preview.
        right=tk.Frame(self,bg=BG); right.pack(side='left',fill='both',expand=True)
        header=tk.Frame(right,bg=HEADER,padx=28,pady=14); header.pack(fill='x')
        self.page_title=tk.StringVar(value='Dashboard')
        tk.Label(header,textvariable=self.page_title,bg=HEADER,fg=TEXT,font=head(20)).pack(side='left')
        if self.preview_mode:
            tag=tk.Frame(header,bg=TEXT,padx=2,pady=2); tag.pack(side='left',padx=(16,0))
            tk.Label(tag,text='SAMPLE DATA',bg=HEADER,fg=TEXT,font=head(8),padx=7,pady=1).pack()
            Tooltip(tag,'Preview mode: built-in sample device and results. No ADB command is executed.')
        capture=FlatButton(header,'Capture snapshot',self.snapshot,icon='camera',kind='primary'); capture.pack(side='right')
        Tooltip(capture,'Save a validation report (properties, services, dumpsys) to ADB_Output/Reports')
        refresh=FlatButton(header,'Refresh',self.refresh_devices,icon='refresh'); refresh.pack(side='right',padx=(0,12))
        Tooltip(refresh,'Refresh devices (F5)')
        self.device_var = tk.StringVar(value='No devices detected')
        self.selector = Dropdown(header,self.device_var,width=28,on_select=self._device_selected,background=BG,icon='phone',mono=True)
        self.selector.pack(side='right',padx=(0,12))
        self.header_rule=tk.Frame(right,bg=BORDER,height=1); self.header_rule.pack(fill='x')
        self.status = tk.StringVar(value='SEARCHING')
        self.connection_state=tk.StringVar(value='NO DEVICE')
        self.detail_strip=tk.Frame(right,bg=BG,padx=28,pady=9)
        self.detail = tk.StringVar(value='No device selected  ·  Android —  ·  Build —  ·  Root —  ·  SELinux —')
        self._pill(self.detail_strip,self.connection_state,AMBER).pack(side='right')
        self._pill(self.detail_strip,self.status,BLUE).pack(side='right',padx=(0,6))
        tk.Label(self.detail_strip,textvariable=self.detail,bg=BG,fg=MUTED,font=(MONO_FONT,9),anchor='w').pack(side='left',fill='x',expand=True)
        self.preview=tk.StringVar(value='—')
        footer=tk.Frame(right,bg=HEADER,padx=28,pady=7); footer.pack(side='bottom',fill='x')
        tk.Frame(right,bg=BORDER,height=1).pack(side='bottom',fill='x')
        tk.Label(footer,text='COMMAND',bg=HEADER,fg=TEXT,font=head(9)).pack(side='left',padx=(0,12))
        self.preview_label=tk.Label(footer,textvariable=self.preview,bg=HEADER,fg=MUTED,
                                    font=(MONO_FONT,9),anchor='w',cursor='hand2',takefocus=1,highlightthickness=1,
                                    highlightbackground=HEADER,highlightcolor=ACCENT)
        self.preview_label.pack(side='left',fill='x',expand=True)
        self.preview_label.bind('<Button-1>',lambda e:self._copy_preview())
        self.preview_label.bind('<Return>',lambda e:self._copy_preview())
        Tooltip(self.preview_label,'Click to copy the displayed ADB command')
        body = ttk.Panedwindow(right,orient='vertical'); body.pack(fill='both',expand=True)
        self.body=body
        self.mainpane=ScrollPane(body,background=BG,pad=(28,22)); body.add(self.mainpane,weight=3)
        self.main=self.mainpane.content; self.host=self.main
        lower=tk.Frame(body,bg=BG,padx=28,pady=12); body.add(lower,weight=2); self.lower=lower
        bar=tk.Frame(lower,bg=BG); bar.pack(fill='x')
        Icon(bar,'console',18,TEXT,BG).pack(side='left',padx=(0,8))
        tk.Label(bar,text='SESSION CONSOLE',bg=BG,fg=TEXT,font=head(11)).pack(side='left')
        self.running = tk.StringVar(value='IDLE')
        self._pill(bar,self.running,GREEN).pack(side='left',padx=12)
        for title,cmd in [('Stop',self.stop),('Clear',self.clear_console),('Copy',self.copy_console),('Save',self.save_console),('Open output',lambda:self.open_folder(OUT))]:
            ttk.Button(bar,text=title,command=cmd,width=len(title)+2,style='Quiet.TButton').pack(side='right',padx=2)
        searchbar=tk.Frame(lower,bg=BG); searchbar.pack(fill='x',pady=(8,8))
        tk.Label(searchbar,text='Find',bg=BG,fg=MUTED,font=(UI_FONT,9)).pack(side='left')
        self.search_var=tk.StringVar(); se=ttk.Entry(searchbar,textvariable=self.search_var,width=28); se.pack(side='left',padx=8)
        se.bind('<Return>',lambda e:self.find_output())
        ttk.Button(searchbar,text='Next',width=6,command=self.find_output,style='Quiet.TButton').pack(side='left')
        self.autoscroll=tk.BooleanVar(value=True); ttk.Checkbutton(searchbar,text='Auto-scroll',variable=self.autoscroll).pack(side='left',padx=12)
        self.wrap=tk.BooleanVar(value=False); ttk.Checkbutton(searchbar,text='Wrap',variable=self.wrap,command=self.set_wrap).pack(side='left')
        self.counts=tk.StringVar(value='0 lines · 0 errors · 0 warnings')
        tk.Label(searchbar,textvariable=self.counts,bg=BG,fg=MUTED,font=(MONO_FONT,9)).pack(side='right')
        console_frame=tk.Frame(lower,bg=CONSOLE); console_frame.pack(fill='both',expand=True)
        self.console=self._console_text(console_frame)
        console_scroll=ttk.Scrollbar(console_frame,orient='vertical',command=self.console.yview,style='Side.Vertical.TScrollbar')
        self.console.configure(yscrollcommand=console_scroll.set)
        self.console.pack(side='left',fill='both',expand=True); console_scroll.pack(side='right',fill='y')
        self.show_page('Dashboard')

    def _console_text(self,parent,height=None):
        text=tk.Text(parent,bg=CONSOLE,fg=CONSOLE_TEXT,insertbackground=CONSOLE_TEXT,selectbackground=CONSOLE_SELECT,selectforeground='#FFFFFF',
                     font=(MONO_FONT,10),wrap='none',relief='flat',state='disabled',padx=14,pady=10,spacing1=2,spacing3=2,
                     highlightthickness=2,highlightbackground=CONSOLE,highlightcolor=ACCENT,**({'height':height} if height else {}))
        text.tag_config('cmd',foreground=CONSOLE_CMD); text.tag_config('err',foreground=CONSOLE_ERR); text.tag_config('meta',foreground=CONSOLE_MUTED)
        text.tag_config('ok',foreground=CONSOLE_OK)
        for lvl,col in (('V',CONSOLE_MUTED),('D',CONSOLE_MUTED),('I',CONSOLE_TEXT),('W',CONSOLE_WARN),('E',CONSOLE_ERR)):
            text.tag_config('lvl_'+lvl,foreground=col)
        text.tag_raise('sel')
        return text

    def _console_visible(self,visible):
        shown=str(self.lower) in [str(p) for p in self.body.panes()]
        if visible and not shown:
            self.body.add(self.lower,weight=2)
            self.after(60,self._place_sash)
        elif not visible and shown: self.body.forget(self.lower)
    def _place_sash(self):
        try: self.body.sashpos(0,int(self.body.winfo_height()*0.6))
        except tk.TclError: pass

    def _pill(self,parent,variable,color):
        return tk.Label(parent,textvariable=variable,bg=PANEL,fg=color,font=(MONO_FONT,9,'bold'),padx=8,pady=3,
                        highlightbackground=BORDER,highlightthickness=1)

    def _shortcuts(self):
        self.bind('<F5>',lambda e:self.refresh_devices())
        self.bind('<Control-f>',lambda e:self.find_output())
        self.bind('<Control-l>',lambda e:self.clear_console())
        self.bind('<Control-k>',lambda e:self.show_page('Shell'))
        self.bind('<Control-s>',lambda e:self.save_console())
        self.bind('<Control-c>',lambda e:self._copy_selection())
        if sys.platform=='darwin':
            self.bind('<Command-l>',lambda e:self.clear_console())
            self.bind('<Command-k>',lambda e:self.show_page('Shell'))
            self.bind('<Command-s>',lambda e:self.save_console())

    def _drain(self):
        try:
            while True:
                callback,args=self.jobs.get_nowait(); callback(*args)
        except queue.Empty: pass
        self.after(80,self._drain)

    def ui(self,callback,*args): self.jobs.put((callback,args))
    def worker(self,fn): threading.Thread(target=fn,daemon=True).start()
    def _startup(self):
        if self.preview_mode:
            self.status.set('PREVIEW')
            self.connection_state.set('SAMPLE DEVICE')
            self.selector['values']=['10.19.229.1:5555  [sample]']
            self.device_var.set('10.19.229.1:5555  [sample]')
            self.detail.set('Device: 10.19.229.1:5555  ·  TCP/IP  ·  Android: 14  ·  Build: userdebug  ·  Root: NO  ·  SELinux: Enforcing  [SAMPLE]')
            self.adb_found=True; self.adb_version='1.0.41'; self.tools_version='35.0.2'; self.server_state='up'
            self.device_info=dict(serial='10.19.229.1:5555',state='device',android='14',build='userdebug',root='NO',
                                  selinux='Enforcing',model='[SAMPLE] IVI_Validation_Unit')
            for name,(when,status) in {'Running Processes':('14:02:11','CAPTURED'),'Audio State':('14:02:19','CAPTURED'),
                                       'Car Service':('14:02:24','PERMISSION DENIED'),'Resolution':('14:01:58','CAPTURED'),
                                       'Third Party Packages':('14:01:52','CAPTURED'),'Touchscreen':('14:02:31','RUNNING')}.items():
                self.evidence[name]={'time':when,'status':status}
            self._append('[14:02:11] > adb shell ps -A\n','cmd')
            self._append('412 lines captured  [SAMPLE]\n','ok')
            self._append('[14:02:24] > adb shell dumpsys car_service\n','cmd')
            self._append('Permission Denial: requires android.car.permission.CAR_DIAGNOSTICS  [SAMPLE]\n','err')
            self._append('[14:02:31] > adb shell dmesg  (filter: touch)\n','cmd')
            self._append('Preview mode: sample fixtures only, no ADB command was executed.\n','meta')
            self._refresh_dashboard()
            return
        if not self.tools.detect():
            self.adb_found=False; self._refresh_dashboard()
            self.status.set('ADB MISSING')
            messagebox.showwarning('Platform Tools','adb.exe was not found. Select the Platform Tools folder.')
            self.choose_tools()
        if self.tools.adb:
            self.adb_found=True
            self.status.set('ADB READY')
            self.execute(['version'],device=False,timeout=10)
            self.refresh_devices()
        self._refresh_dashboard()

    def choose_tools(self):
        folder=filedialog.askdirectory(title='Select Platform Tools Folder')
        if not folder: return
        self.tools.configured=folder
        if not self.tools.detect() or self.tools.directory.resolve()!=Path(folder).resolve():
            # A local adb has higher priority; a selected directory must contain adb.exe (Windows) or adb (macOS/Linux).
            adb=next((Path(folder)/n for n in ('adb.exe','adb') if (Path(folder)/n).is_file()),None)
            if not adb:
                messagebox.showerror('Platform Tools','Selected folder does not contain adb.exe or adb.'); return
            self.tools.adb=adb.resolve()
        self.config_data.data['platform_tools']=folder; self.config_data.save()
        self.adb_found=True
        self.status.set('ADB READY')
        self.refresh_devices()
        if self.page=='Settings': self.show_page('Settings')

    def _periodic_refresh(self):
        if self.tools.adb and self.stream is None: self.refresh_devices(silent=True)
        self.after(max(5,int(self.config_data.data.get('refresh_seconds',12)))*1000,self._periodic_refresh)

    def refresh_devices(self,silent=False):
        if self.preview_mode: return
        if not self.tools.adb: return
        def job():
            try:
                r=self.tools.run(['devices','-l'],timeout=10)
                self.ui(self._set_devices,r.stdout,r.stderr,not silent)
            except Exception as e: self.ui(self._append,f'Device refresh failed: {e}\n','err')
        self.worker(job)

    def _set_devices(self,out,err,log):
        previous=self.device_var.get(); self.devices=parse_devices(out)
        if 'List of devices attached' in out: self.server_state='up'
        elif err.strip(): self.server_state='down'
        labels=[f'{d.serial}  [{d.state}]' for d in self.devices]
        self.selector['values']=labels
        chosen=next((x for x in labels if x.startswith(previous.split('  [')[0]+'  [')),labels[0] if labels else 'No devices detected')
        self.device_var.set(chosen)
        if log: self._append(f'[{clock()}] > adb devices -l\n{out}{err}\n','meta')
        self._device_selected()

    def serial(self,required=True):
        if self.preview_mode:
            if required: messagebox.showinfo('Preview mode','This preview does not execute ADB commands.')
            return None
        value=self.device_var.get().split('  [')[0]
        device=next((d for d in self.devices if d.serial==value),None)
        if required and (not device or device.state!='device'):
            messagebox.showwarning('Device unavailable','Select an authorized, online device. Refresh devices if needed.')
            return None
        return value if device else None

    def _device_selected(self):
        serial=self.serial(False)
        d=next((d for d in self.devices if d.serial==serial),None)
        if not d:
            self._detail_key=None
            self.device_info={}
            self.connection_state.set('NO DEVICE')
            self.detail.set('Device: none  ·  Android: —  ·  Build: —  ·  Root: —  ·  SELinux: —')
            if self.page=='Files' and getattr(self,'browser_source_key',None) is not None:
                self.browser_source_key=None
                self.browse_remote(self.browser_location)
            self._refresh_dashboard()
            return
        self.connection_state.set('CONNECTED' if d.state=='device' else d.state.upper())
        if self.page=='Files' and getattr(self,'browser_source_key',None)!=(serial,d.state):
            self.browser_source_key=(serial,d.state)
            self.browse_remote(self.browser_location)
        # Periodic refresh calls this every few seconds; only query the device when the selection changed or a command ran since.
        if getattr(self,'_detail_key',None)==(serial,d.state): return
        self._detail_key=(serial,d.state)
        if self.device_info.get('serial')!=serial or self.device_info.get('state')!=d.state:
            self.device_info={'serial':serial,'state':d.state}
        ctype='TCP/IP' if ':' in serial else 'USB'
        self.detail.set(f'Device: {serial}  ·  {ctype}  ·  {d.state}  ·  Android: …  ·  Build: …  ·  Root: …  ·  SELinux: …')
        self._refresh_dashboard()
        if d.state!='device': return
        def job():
            vals=[]
            for args in (['shell','getprop','ro.build.version.release'],['shell','getprop','ro.build.type'],['shell','id'],['shell','getenforce'],
                         ['shell','getprop','ro.product.model']):
                try: vals.append(self.tools.run(args,serial,timeout=6).stdout.strip())
                except Exception: vals.append('—')
            self.ui(self._set_detail,serial,ctype,vals)
        self.worker(job)

    def _set_detail(self,serial,ctype,vals):
        if serial!=self.serial(False): return
        root='YES' if 'uid=0(' in vals[2] else 'NO'
        self.detail.set(f'Device: {serial}  ·  {ctype}  ·  Android: {vals[0] or "—"}  ·  Build: {vals[1] or "—"}  ·  Root: {root}  ·  SELinux: {vals[3] or "—"}')
        self.device_info.update(serial=serial,android=vals[0] or '—',build=vals[1] or '—',root=root,selinux=vals[3] or '—',
                                model=(vals[4] if len(vals)>4 else '') or '—')
        self._refresh_dashboard()

    def _append(self,text,tag=''):
        self.console.configure(state='normal')
        if tag: self.console.insert('end',text,tag)
        else:
            for line in text.splitlines(True): self.console.insert('end',line,log_level_tag(line))
        if int(self.console.index('end-1c').split('.')[0])>MAX_CONSOLE_LINES:  # live logcat would otherwise grow without limit; full logs are on disk
            self.console.delete('1.0',f'end-{MAX_CONSOLE_LINES}l')
        self.console.configure(state='disabled')
        self.recent.append((text,tag))
        if self.page=='Dashboard': self._mini_append(text,tag)
        if not getattr(self,'_counts_pending',False):
            self._counts_pending=True; self.after(250,self._update_counts)
        if self.autoscroll.get(): self.console.see('end')

    def _mini_append(self,text,tag=''):
        """Mirror of the session console inside the Dashboard Target panel (the docked console is hidden there)."""
        mini=getattr(self,'mini_console',None)
        if mini is None or not mini.winfo_exists(): return
        mini.configure(state='normal')
        if tag: mini.insert('end',text,tag)
        else:
            for line in text.splitlines(True): mini.insert('end',line,log_level_tag(line))
        if int(mini.index('end-1c').split('.')[0])>400: mini.delete('1.0','end-400l')
        mini.configure(state='disabled'); mini.see('end')

    def _finish(self,result,filtered=None,label=''):
        self.busy=max(0,self.busy-1); self.running.set('RUNNING' if self.busy or self.stream else 'IDLE')
        text=filtered if filtered is not None else result.stdout
        if text: self._append(text + ('' if text.endswith('\n') else '\n'))
        if result.stderr: self._append(result.stderr + ('' if result.stderr.endswith('\n') else '\n'),'err')
        note=f'Exit Code: {result.returncode}  ·  Duration: {result.duration:.2f}s'
        if result.timed_out: note+='  ·  TIMEOUT'
        friendly=friendly_error(result)
        self._append(note+'\n'+(friendly+'\n' if friendly else '')+'\n','err' if result.returncode else 'meta')
        self._detail_key=None  # a command (e.g. adb root) may have changed what the header shows
        self.config_data.add_history({'timestamp':dt.datetime.now().isoformat(timespec='seconds'),'device':self.last_device or '',
                                      'command':result.argv[1:],'exit_code':result.returncode})
        if label=='connect':
            output=(result.stdout+result.stderr).lower()
            if 'connected to' in output or 'already connected' in output: self.connection_state.set('CONNECTED')
            elif 'unauthorized' in output or 'authenticate' in output: self.connection_state.set('UNAUTHORIZED')
            elif 'offline' in output: self.connection_state.set('OFFLINE')
            else: self.connection_state.set('FAILED')
        if label in EVIDENCE_CHECKS:
            self._mark_evidence(label,evidence_status(result.returncode,result.stdout,result.stderr,result.timed_out))
        if list(result.argv[-1:])==['version'] and result.returncode==0:
            self.adb_version,self.tools_version=parse_adb_version(result.stdout)
            self._refresh_dashboard()
        if label in ('connect','disconnect','devices'): self.refresh_devices(silent=True)
        if label=='browser-push' and self.page=='Files': self.browse_remote(self.browser_location)

    def _mark_evidence(self,label,status):
        if label not in EVIDENCE_CHECKS: return
        self.evidence[label]={'time':clock(),'status':status}
        self._refresh_dashboard(table=True)

    def execute(self,args,device=True,danger='SAFE',timeout=30,filter_text='',label=''):
        if self.preview_mode:
            messagebox.showinfo('Preview mode','This preview does not execute ADB commands.'); return
        if not self.tools.adb: messagebox.showerror('ADB missing','Select a Platform Tools folder first.'); return
        serial=self.serial() if device else None
        if device and not serial: return
        try: argv=self.tools.argv(list(args),serial)
        except Exception as e: messagebox.showerror('Command error',str(e)); return
        display=subprocess.list2cmdline(argv)
        self.preview.set(display)
        if danger=='BLOCKED': messagebox.showerror('Blocked command','This operation is outside the safe validation scope.'); return
        if danger!='SAFE':
            message='This will reboot the IVI/device. Continue?' if args and args[0]=='reboot' else f'{danger}: Execute this command on {serial or "ADB server"}?\n\n{display}'
            if not messagebox.askyesno('Confirm ADB command',message): return
        self.last_args=list(args); self.last_device=serial
        self._append(f'[{clock()}] > {display}\n','cmd')
        self.busy+=1; self.running.set('RUNNING')
        if label in EVIDENCE_CHECKS: self._mark_evidence(label,'RUNNING')
        cancel=self._track()
        def job():
            try:
                result=self.tools.run(list(args),serial,timeout,stop=cancel)
                filtered=filter_lines(result.stdout,filter_text) if filter_text else None
                self.ui(self._finish,result,filtered,label)
            except Exception as e:
                self.ui(self._append,f'Execution failed: {e}\n','err')
                self.ui(self._decrement)
                if label in EVIDENCE_CHECKS: self.ui(self._mark_evidence,label,'FAILED')
            finally:
                self.ui(self._release,cancel)
        self.worker(job)

    def _decrement(self): self.busy=max(0,self.busy-1); self.running.set('RUNNING' if self.busy or self.stream else 'IDLE')
    def _track(self):
        """Cancel event for a background job; Stop sets every tracked event."""
        cancel=threading.Event(); self.active_stops.append(cancel); return cancel
    def _release(self,cancel):
        if cancel in self.active_stops: self.active_stops.remove(cancel)
    def run_preset(self,name):
        c=COMMANDS[name]; self.execute(c.args,c.device,c.danger_level,60,c.filter_text,name)

    def stop(self):
        for event in self.active_stops: event.set()
        if self.stream:
            process=self.stream; self.stream=None
            try: process.terminate()
            except OSError: pass
            self.running.set('RUNNING' if self.busy else 'IDLE')
            self._append(f'[{clock()}] Stream stopped by user.\n','meta')

    def start_stream(self,args,filter_text='',kind='stream'):
        if self.preview_mode:
            messagebox.showinfo('Preview mode','This preview does not execute ADB commands.'); return
        if self.stream: messagebox.showinfo('Stream running','Stop the current stream first.'); return
        serial=self.serial()
        if not serial: return
        argv=self.tools.argv(args,serial); self.preview.set(subprocess.list2cmdline(argv))
        self._append(f'[{clock()}] > {subprocess.list2cmdline(argv)}\n','cmd')
        self.running.set('RUNNING · '+kind.upper())
        try: process=self.tools.start(args,serial)
        except Exception as e: self._append(str(e)+'\n','err'); self.running.set('IDLE'); return
        self.stream=process
        def job():
            start=time.monotonic()
            logfile=OUT/'Logcat'/f'logcat_{safe_serial(serial)}_{stamp()}.txt' if kind=='logcat' else None
            try:
                # stdout is line-oriented; stderr is drained after process exits.
                with logfile.open('w',encoding='utf-8') if logfile else open(os.devnull,'w') as saved:
                    for raw in iter(process.stdout.readline,b''):
                        line=raw.decode('utf-8','replace')
                        if logfile: saved.write(line)
                        if not filter_text or filter_lines(line,filter_text): self.ui(self._append,line,'')
                        if process.poll() is not None: break
                err=process.stderr.read().decode('utf-8','replace')
                process.wait()
                if err: self.ui(self._append,err,'err')
                if logfile: self.ui(self._append,f'Logcat saved: {logfile}\n','meta')
                self.ui(self._stream_done,process,time.monotonic()-start)
            except Exception as e: self.ui(self._append,f'Stream failed: {e}\n','err'); self.ui(self._stream_done,process,0)
        self.worker(job)

    def _stream_done(self,process,duration):
        if self.stream is process: self.stream=None
        self.running.set('RUNNING' if self.busy else 'IDLE')
        self._append(f'Exit Code: {process.returncode}  ·  Duration: {duration:.2f}s\n','meta')

    def _clear_main(self):
        for w in self.main.winfo_children(): w.destroy()
        self.mini_console=None; self.route_canvas=None; self.evidence_host=None
    def title_in(self,title,subtitle=''):
        self.page_title.set('Device info' if title=='Device Info' else title)
        if subtitle: tk.Label(self.main,text=subtitle,bg=BG,fg=MUTED,font=(UI_FONT,10),anchor='w',justify='left',wraplength=980).pack(fill='x',pady=(0,14))
    def panel(self,parent,title,icon=None,subtitle='',pack=True):
        """Road-map panel: off-white card, hairline border, condensed uppercase title with icon."""
        box=tk.Frame(parent,bg=PANEL,highlightbackground=BORDER,highlightcolor=BORDER,highlightthickness=1,padx=20,pady=16)
        if pack: box.pack(fill='x',pady=(0,18))
        headrow=tk.Frame(box,bg=PANEL); headrow.pack(fill='x')
        if icon: Icon(headrow,icon,18,TEXT,PANEL).pack(side='left',padx=(0,9))
        tk.Label(headrow,text=title.upper(),bg=PANEL,fg=TEXT,font=head(11)).pack(side='left')
        if subtitle: tk.Label(box,text=subtitle,bg=PANEL,fg=MUTED,font=(UI_FONT,10),anchor='w',justify='left',wraplength=940).pack(fill='x',pady=(4,0))
        content=tk.Frame(box,bg=PANEL); content.pack(fill='both',expand=True,pady=(12,0))
        box.headrow=headrow; box.content=content
        return box
    SECTION_ICONS={'Identity and security':'shield','Live logcat':'logs','Filter presets':'sliders','Kernel and input':'terminal',
                   'Inspect':'apps','Package actions':'apps','Device file browser':'folder','Direct transfer':'folder',
                   'Permission diagnostics':'shield','Display state':'monitor','Capture':'camera','Input controls':'monitor',
                   'Evidence collection':'flag','System checks':'checks','Dumpsys services':'server','Reboot controls':'refresh',
                   'Command bar':'terminal','Saved presets':'star','Command history':'clock','Platform Tools':'server','Appearance':'sliders',
                   'TCP/IP target':'network','ADB transport':'plug','Interfaces and connectivity':'wifi','Service diagnostics':'bluetooth',
                   'Android Automotive':'car'}
    def section(self,title,subtitle=''):
        box=self.panel(self.main,title,self.SECTION_ICONS.get(title),subtitle)
        self.host=box.content
        return box.content
    def row(self):
        f=tk.Frame(self.host,bg=self.host.cget('bg')); f.pack(fill='x',pady=3); return f
    def button(self,parent,text,fn,accent=False):
        b=ttk.Button(parent,text=text,command=fn,width=0,style='Accent.TButton' if accent else 'TButton'); b.pack(side='left',padx=(0,8),pady=3); return b
    def _table_head(self,table,labels):
        for col,label in enumerate(labels):
            tk.Label(table,text=label.upper(),bg=PANEL,fg=MUTED,font=head(9),anchor='w',padx=10,pady=6).grid(row=0,column=col,sticky='nsew')
        tk.Frame(table,bg=TEXT,height=2).grid(row=1,column=0,columnspan=len(labels),sticky='ew')
    def presets(self,names):
        """Quick checks as a table: Check · Command · Risk · Run (right-click toggles favourite)."""
        names=[n for n in names if n in COMMANDS]
        if not names:return
        table=tk.Frame(self.host,bg=PANEL); table.pack(fill='x',pady=(2,8))
        table.grid_columnconfigure(1,weight=1)
        self._table_head(table,('Check','Command','Risk',''))
        for i,name in enumerate(names):
            c=COMMANDS[name]
            label,fg,bg=risk_style(c.danger_level)
            raw='adb '+subprocess.list2cmdline(c.args)
            r=2+i*2
            title=tk.Label(table,text=name,bg=PANEL,fg=TEXT,font=(UI_FONT,10),anchor='w',padx=10,pady=8)
            cmd=tk.Label(table,text=raw if len(raw)<=70 else raw[:67]+'…',bg=PANEL,fg=TEXT,font=(MONO_FONT,9),anchor='w',padx=10)
            chip_cell=tk.Frame(table,bg=PANEL,padx=10); chip=badge(chip_cell,label,fg,bg); chip.pack(anchor='w',pady=7)
            run=ttk.Button(table,text='Run',width=5,style='Quiet.TButton',command=lambda n=name:self.run_preset(n))
            title.grid(row=r,column=0,sticky='nsew'); cmd.grid(row=r,column=1,sticky='nsew'); chip_cell.grid(row=r,column=2,sticky='nsew'); run.grid(row=r,column=3,padx=8,pady=4)
            tk.Frame(table,bg=BORDER,height=1).grid(row=r+1,column=0,columnspan=4,sticky='ew')
            for widget in (title,cmd,chip_cell,chip)+tuple(chip.winfo_children()):
                widget.bind('<Button-3>',lambda e,n=name:self.favorite(n)); widget.bind('<Button-2>',lambda e,n=name:self.favorite(n))
                widget.bind('<Double-1>',lambda e,n=name:self.run_preset(n))
            Tooltip(title,f'{raw}\nRisk: {c.danger_level}. Right-click to toggle favourite')
    def field(self,parent,label,variable,width=30):
        tk.Label(parent,text=label,bg=parent.cget('bg'),fg=MUTED,font=(UI_FONT,10)).pack(side='left',padx=(0,6))
        e=ttk.Entry(parent,textvariable=variable,width=width,font=(MONO_FONT,10)); e.pack(side='left',padx=(0,12)); return e
    def text_box(self,height=12):
        frame=tk.Frame(self.host,bg=CONSOLE); frame.pack(fill='x',pady=8)
        box=self._console_text(frame,height); box.configure(state='normal'); box.pack(fill='both',expand=True)
        return box

    def show_page(self,page):
        descriptions={
            'Dashboard':'Start a validation session and capture evidence from one place.',
            'Connection':'Discover USB devices and manage the remembered TCP/IP target.',
            'Device Info':'Inspect build identity, root and security state.',
            'Logs':'Capture live Android and kernel diagnostics with local filtering.',
            'Apps':'Inspect packages, activities and processes; confirm device changes.',
            'Files':'Browse device storage, transfer artifacts and inspect factory paths read-only.',
            'Display':'Capture the screen, record video and send key events.',
            'Network':'Inspect interfaces, routes, connectivity and ADB TCP state.',
            'Bluetooth':'Review Bluetooth service state, properties and logcat.',
            'Automotive':'Inspect vehicle and IVI services without assuming vendor availability.',
            'Diagnostics':'Generate reports, inspect services and collect support evidence.',
            'Shell':'Run a single ADB or Android shell command with full preview.',
            'Favorites':'Quick access to frequently used presets.',
            'History':'Review and repeat commands from recent sessions.',
            'Settings':'Verify the ADB executable and local storage locations.'}
        self.page=page; self._clear_main(); self.mainpane.reset(); self.host=self.main
        dashboard=page=='Dashboard'
        if dashboard: self.detail_strip.pack_forget()
        else: self.detail_strip.pack(fill='x',after=self.header_rule)
        self._console_visible(not dashboard)
        self.title_in(page,'' if dashboard else descriptions.get(page,''))
        for name,button in self.nav_buttons.items(): button.set_active(name==page)
        self.after_idle(lambda p=page:self._reveal_nav(p))
        if page=='Dashboard':
            self.dashboard_page()
        elif page=='Connection': self.connection_page()
        elif page=='Device Info':
            self.section('Identity and security','Collect a structured device profile, then inspect individual security signals.')
            r=self.row(); self.button(r,'Full Device Info',self.full_info,True)
            self.info_box=self.text_box(12)
            self.presets(['Check Root','Check SELinux','Verified Boot','VBMeta State','ADB Root','ADB Unroot'])
        elif page=='Logs': self.logs_page()
        elif page=='Apps': self.apps_page()
        elif page=='Files': self.files_page()
        elif page=='Display': self.display_page()
        elif page=='Network':
            self.section('Interfaces and connectivity')
            self.presets(['IP Addresses','Routes','Neighbors','Dumpsys connectivity','Dumpsys wifi','Ping','ADB TCP Port','Persistent ADB Port'])
        elif page=='Bluetooth':
            self.section('Service diagnostics')
            self.presets(['Bluetooth State','Bluetooth Properties']); r=self.row(); self.button(r,'Bluetooth Logcat',lambda:self.start_stream(['logcat'],'bluetooth',kind='logcat'))
        elif page=='Automotive':
            self.section('Android Automotive','Availability varies by product build; unavailable services return their ADB error.')
            self.presets(['Car Service','Service List','Audio State','Media Sessions']); self.custom_service()
        elif page=='Diagnostics': self.diagnostics_page()
        elif page=='Shell': self.shell_page()
        elif page=='Favorites': self.favorites_page()
        elif page=='History': self.history_page()
        elif page=='Settings': self.settings_page()

    def _reveal_nav(self,page):
        button=self.nav_buttons.get(page)
        if not button or not button.winfo_exists(): return
        canvas=self.sidepane.canvas
        top=canvas.canvasy(0)
        bottom=top+canvas.winfo_height()
        y=button.winfo_y()
        if y<top or y+button.winfo_height()>bottom:
            total=max(1,self.sidepane.content.winfo_height())
            canvas.yview_moveto(max(0,(y-24)/total))

    # ---------------------------------------------------------------- Dashboard
    def _route_input(self):
        d=self.device_info or {}
        statuses=[self.evidence.get(n,{}).get('status') for n in EVIDENCE_CHECKS]
        return dict(adb=self.adb_found,adb_version=self.adb_version,server=self.server_state,serial=d.get('serial'),
                    device_state=d.get('state'),android=d.get('android'),build=d.get('build'),root=d.get('root'),
                    permission_limited='PERMISSION DENIED' in statuses,evidence_done=statuses.count('CAPTURED'),
                    evidence_failed=sum(s in ('PERMISSION DENIED','FAILED','TIMEOUT') for s in statuses),
                    evidence_total=len(EVIDENCE_CHECKS))

    def _refresh_dashboard(self,table=False):
        """Redraw the parts of the Dashboard driven by live state (route, target list, evidence table, footer)."""
        osname='Windows' if os.name=='nt' else ('macOS' if sys.platform=='darwin' else 'Linux')
        if self.preview_mode: self.tools_label.set(f'platform-tools {self.tools_version} · sample')
        elif self.tools_version: self.tools_label.set(f'platform-tools {self.tools_version} · {osname}')
        elif self.adb_found is False: self.tools_label.set('platform-tools not found')
        else: self.tools_label.set(f'platform-tools — · {osname}')
        if self.page!='Dashboard': return
        self._draw_route()
        d=self.device_info or {}
        for key,var in getattr(self,'target_vars',{}).items():
            if key=='android':
                value=d.get('android') or '—'
            else: value=d.get(key) or '—'
            var.set(value)
        if table: self._render_evidence()

    def _draw_route(self):
        c=getattr(self,'route_canvas',None)
        if c is None or not c.winfo_exists(): return
        c.delete('all')
        w=c.winfo_width()
        if w<300: return
        stages=route_stages(self._route_input())
        n=len(stages); left,right=8,w-8; inset=76; ry=48
        xs=[left+inset+i*((right-inset)-(left+inset))/(n-1) for i in range(n)]
        segs=[(left if i==0 else xs[i], right if i==n-2 else xs[i+1], stages[i][3]) for i in range(n-1)]
        order=[0,n-2]+list(range(1,n-2))
        for i in order:
            x0,x1,state=segs[i]
            cap='round' if i in (0,n-2) else 'butt'
            if state in ('ok','warn'):
                fill,edge=(ROAD_RED,ROAD_RED_EDGE) if state=='ok' else (ROAD_YELLOW,ROAD_YELLOW_EDGE)
                for width,color in ((19,edge),(16,ROAD_GAP),(10,fill)):
                    c.create_line(x0,ry,x1,ry,width=width,fill=color,capstyle=cap)
            else:
                c.create_line(x0,ry,x1,ry,width=3,fill=INPUT_BORDER,dash=(6,5),capstyle='butt')
        rings={'ok':GREEN,'warn':ROAD_YELLOW_EDGE,'pending':TEXT,'fail':RED}
        glyph={'ok':GREEN,'warn':AMBER,'pending':TEXT,'fail':RED}
        for i,(x,(key,title,detail,state,icon)) in enumerate(zip(xs,stages)):
            c.create_oval(x-21,ry-21,x+21,ry+21,fill=PANEL,outline=rings[state],width=3)
            draw_icon(c,icon,x-10,ry-10,20,glyph[state])
            c.create_text(x,ry-34,text=str(i),fill=MUTED,font=(MONO_FONT,8,'bold'))
            c.create_text(x,ry+38,text=title,fill=TEXT,font=head(11))
            c.create_text(x,ry+57,text=detail,fill=MUTED,font=(MONO_FONT,9))

    def _quick_tile(self,parent,col,icon,title,text,command):
        outer=tk.Frame(parent,bg=PANEL,takefocus=1,highlightthickness=2,highlightbackground=PANEL,highlightcolor=ACCENT,cursor='hand2')
        outer.grid(row=0,column=col,sticky='nsew',padx=(0 if col==0 else 4,0))
        tile=tk.Frame(outer,bg=CARD,highlightbackground=BORDER,highlightthickness=1,padx=12,pady=12); tile.pack(fill='both',expand=True)
        ic=Icon(tile,icon,20,TEXT,CARD); ic.pack(anchor='w')
        t=tk.Label(tile,text=title,bg=CARD,fg=TEXT,font=(UI_FONT,11,'bold'),anchor='w'); t.pack(fill='x',pady=(8,3))
        s=tk.Label(tile,text=text,bg=CARD,fg=MUTED,font=(UI_FONT,9),anchor='w',justify='left',wraplength=135); s.pack(fill='x')
        def paint(on):
            bg=CARD_HOVER if on else CARD
            for w in (tile,t,s): w.configure(bg=bg)
            ic.recolor(TEXT,bg)
        for w in (outer,tile,ic,t,s):
            w.bind('<Button-1>',lambda e:(outer.focus_set(),command())); w.bind('<Enter>',lambda e:paint(True)); w.bind('<Leave>',lambda e:paint(False))
        _activate_keys(outer,command)

    def _render_evidence(self):
        host=getattr(self,'evidence_host',None)
        if host is None or not host.winfo_exists(): return
        for w in host.winfo_children(): w.destroy()
        table=tk.Frame(host,bg=PANEL); table.pack(fill='x')
        table.grid_columnconfigure(0,weight=3); table.grid_columnconfigure(1,weight=4)
        self._table_head(table,('Evidence','Command','Time','Status',''))
        for i,name in enumerate(EVIDENCE_CHECKS):
            c=COMMANDS[name]; r=2+i*2
            args=list(c.args[1:] if c.args[:1]==('shell',) else c.args)
            cmd=' '.join(args)+(f'  | {c.filter_text.split("|")[-1]}' if c.filter_text else '')
            entry=self.evidence.get(name,{})
            label,fg,bg,icon=status_style(entry.get('status'))
            cells=[tk.Label(table,text=name[0]+name[1:].lower(),bg=PANEL,fg=TEXT,font=(UI_FONT,10),anchor='w',padx=10,pady=9),
                   tk.Label(table,text=cmd,bg=PANEL,fg=TEXT,font=(MONO_FONT,10),anchor='w',padx=10),
                   tk.Label(table,text=entry.get('time','—'),bg=PANEL,fg=TEXT if entry else MUTED,font=(MONO_FONT,10),anchor='w',padx=10)]
            for col,cell in enumerate(cells): cell.grid(row=r,column=col,sticky='nsew')
            chip_cell=tk.Frame(table,bg=PANEL,padx=10); chip_cell.grid(row=r,column=3,sticky='nsew')
            badge(chip_cell,label,fg,bg,icon).pack(anchor='w',pady=8)
            run=ttk.Button(table,text='Run',width=5,style='Quiet.TButton',command=lambda n=name:self.run_preset(n)); run.grid(row=r,column=4,padx=(6,0),pady=4)
            tk.Frame(table,bg=BORDER,height=1).grid(row=r+1,column=0,columnspan=5,sticky='ew')
            raw='adb '+subprocess.list2cmdline(c.args)
            for widget in cells+[chip_cell]:
                widget.bind('<Double-1>',lambda e,n=name:self.run_preset(n))
                widget.bind('<Button-3>',lambda e,n=name:self.favorite(n)); widget.bind('<Button-2>',lambda e,n=name:self.favorite(n))
            Tooltip(cells[0],f'{raw}\nRisk: {c.danger_level}. Double-click or Run to capture; right-click to toggle favourite')

    def dashboard_page(self):
        route=self.panel(self.main,'Connection route','route')
        route.content.pack_configure(pady=(4,0))
        self.route_canvas=tk.Canvas(route.content,bg=PANEL,height=116,highlightthickness=0)
        self.route_canvas.pack(fill='x')
        self.route_canvas.bind('<Configure>',lambda e:self._draw_route())
        grid=tk.Frame(self.main,bg=BG); grid.pack(fill='both',expand=True)
        grid.grid_columnconfigure(0,weight=1); grid.grid_columnconfigure(1,minsize=380,weight=0)
        quick=self.panel(grid,'Quick checks','checks',pack=False); quick.grid(row=0,column=0,sticky='nsew',padx=(0,22))
        target=self.panel(grid,'Target','phone',pack=False); target.grid(row=0,column=1,sticky='nsew')
        tiles=tk.Frame(quick.content,bg=PANEL); tiles.pack(fill='x')
        for col in range(4): tiles.grid_columnconfigure(col,weight=1,uniform='tile')
        for col,(icon,title,text,fn) in enumerate([
                ('info','Device info','Build, security and identity properties',self.full_info),
                ('logs','Live logcat','Stream all levels, saved to the Logcat folder',lambda:self.start_stream(['logcat'],kind='logcat')),
                ('camera','Snapshot','Validation report: props, services, dumpsys',self.snapshot),
                ('bluetooth','Bluetooth state','Adapter, bonded devices, profiles',lambda:self.run_preset('Bluetooth State'))]):
            self._quick_tile(tiles,col,icon,title,text,fn)
        self.evidence_host=tk.Frame(quick.content,bg=PANEL); self.evidence_host.pack(fill='x',pady=(14,0))
        self._render_evidence()
        more=tk.Frame(quick.content,bg=PANEL); more.pack(fill='x',pady=(14,0))
        for text,fn in [('Bugreport',self.bugreport),('Screenshot',self.screenshot),('Support bundle',self.bundle),('Open command bar',lambda:self.show_page('Shell'))]:
            self.button(more,text,fn)
        kv=tk.Frame(target.content,bg=PANEL); kv.pack(fill='x')
        kv.grid_columnconfigure(1,weight=1)
        self.target_vars={}
        for i,(key,label) in enumerate([('model','Model'),('android','Android'),('build','Build type'),('serial','Serial'),('root','Root'),('selinux','SELinux')]):
            var=tk.StringVar(value='—'); self.target_vars[key]=var
            tk.Label(kv,text=label,bg=PANEL,fg=MUTED,font=(UI_FONT,10),anchor='w',width=11).grid(row=i,column=0,sticky='w',pady=3)
            tk.Label(kv,textvariable=var,bg=PANEL,fg=TEXT,font=(MONO_FONT,10),anchor='w').grid(row=i,column=1,sticky='w',pady=3)
        sub=tk.Frame(target.content,bg=PANEL); sub.pack(fill='x',pady=(18,0))
        Icon(sub,'console',18,TEXT,PANEL).pack(side='left',padx=(0,9))
        tk.Label(sub,text='SESSION CONSOLE',bg=PANEL,fg=TEXT,font=head(11)).pack(side='left')
        ttk.Button(sub,text='Clear',width=6,style='Quiet.TButton',command=self.clear_console).pack(side='right')
        ttk.Button(sub,text='Stop',width=6,style='Quiet.TButton',command=self.stop).pack(side='right',padx=(0,4))
        frame=tk.Frame(target.content,bg=CONSOLE); frame.pack(fill='both',expand=True,pady=(10,0))
        self.mini_console=self._console_text(frame,11); self.mini_console.configure(wrap='word',font=(MONO_FONT,9),width=38)
        self.mini_console.pack(fill='both',expand=True)
        for text,tag in list(self.recent)[-80:]: self._mini_append(text,tag)
        note=tk.Frame(target.content,bg=PANEL); note.pack(fill='x',pady=(10,0))
        Icon(note,'shield',14,MUTED,PANEL).pack(side='left',padx=(0,6))
        tk.Label(note,text='Preview mode · sample device, no command executed' if self.preview_mode else 'Runs locally through your adb · no cloud calls',
                 bg=PANEL,fg=MUTED,font=(UI_FONT,9),anchor='w',justify='left',wraplength=330).pack(side='left')
        self._refresh_dashboard()

    def connection_page(self):
        self.section('TCP/IP target','Your last target is stored locally and can be changed at any time.')
        r=self.row()
        self.ip=tk.StringVar(value=self.config_data.data['target_ip']); self.port=tk.StringVar(value=self.config_data.data['target_port'])
        self.field(r,'IP',self.ip,20); self.field(r,'Port',self.port,8)
        for text,fn in [('Connect',self.connect),('Disconnect',self.disconnect),('Reconnect',self.reconnect_target)]: self.button(r,text,fn)
        self.section('ADB transport','USB and server changes are confirmed before execution.')
        self.presets(['ADB Devices','ADB Kill Server','ADB Start Server','ADB Reconnect','ADB USB','ADB TCP/IP 5555'])

    def target(self):
        ip=(self.ip.get() if hasattr(self,'ip') else self.config_data.data['target_ip']).strip()
        port=(self.port.get() if hasattr(self,'port') else self.config_data.data['target_port']).strip()
        if not re.fullmatch(r'[A-Za-z0-9.:-]+',ip) or not port.isdigit() or not 1<=int(port)<=65535:
            messagebox.showerror('Invalid target','Enter a valid IP/hostname and TCP port.'); return None
        self.config_data.data.update(target_ip=ip,target_port=port); self.config_data.save()
        return f'{ip}:{port}'
    def connect(self):
        target=self.target()
        if target: self.execute(['connect',target],device=False,label='connect')
    def disconnect(self):
        target=self.target()
        if target: self.execute(['disconnect',target],device=False,danger='CAUTION',label='disconnect')
    def reconnect_target(self):
        if self.preview_mode:  # calls tools.run directly, so execute()'s preview guard does not apply
            messagebox.showinfo('Preview mode','This preview does not execute ADB commands.'); return
        target=self.target()
        if not target:return
        if not messagebox.askyesno('Reconnect target',f'Disconnect and reconnect {target}?'):return
        self.preview.set('adb disconnect '+target+'  →  adb connect '+target)
        self.busy+=1; self.running.set('RUNNING · RECONNECT')
        def job():
            try:
                for args in (['disconnect',target],['connect',target]):
                    r=self.tools.run(args,timeout=20)
                    self.ui(self._append,f'[{clock()}] > {subprocess.list2cmdline(r.argv)}\n{r.stdout}{r.stderr}Exit Code: {r.returncode}\n','meta')
            except Exception as e:self.ui(self._append,f'Reconnect failed: {e}\n','err')
            self.ui(self._decrement); self.ui(self.refresh_devices,True)
        self.worker(job)

    def full_info(self):
        serial=self.serial()
        if not serial:return
        self.running.set('RUNNING · DEVICE INFO'); self.busy+=1
        def job():
            lines=[]
            for prop in INFO_PROPS:
                try: r=self.tools.run(['shell','getprop',prop],serial,timeout=8); value=r.stdout.strip() or friendly_error(r) or '—'
                except Exception as e: value=str(e)
                lines.append(f'{prop:<40} {value}')
            for label,args in [('uname',['shell','uname','-a']),('id',['shell','id']),('SELinux',['shell','getenforce'])]:
                try: r=self.tools.run(args,serial,timeout=8); value=r.stdout.strip() or friendly_error(r) or '—'
                except Exception as e: value=str(e)
                lines.append(f'{label:<40} {value}')
            self.ui(self._info_done,'\n'.join(lines))
        self.worker(job)
    def _info_done(self,text):
        self._decrement(); self._append(f'[{clock()}] Full Device Info\n{text}\n','meta')
        if self.page=='Device Info': self.info_box.delete('1.0','end'); self.info_box.insert('end',text)

    def logs_page(self):
        self.section('Live logcat','Streams are saved to the local Logcat folder while the console applies your filter.')
        r=self.row()
        self.button(r,'Live Logcat',self.live_logcat,True)
        self.button(r,'Stop Logcat',self.stop)
        self.button(r,'Clear Logcat',lambda:self.run_preset('Clear Logcat'))
        self.button(r,'Save Console',self.save_console)
        self.button(r,'Save Logcat Dump',self.save_logcat)
        r=self.row(); self.log_level=tk.StringVar(value='Verbose')
        ttk.Label(r,text='Level').pack(side='left')
        Dropdown(r,self.log_level,['Error','Warning','Info','Debug','Verbose'],width=11,background=PANEL).pack(side='left',padx=5)
        self.log_filter=tk.StringVar(); self.field(r,'Python filter (regex or text)',self.log_filter,35)
        presets=['ActivityManager','AndroidRuntime','Bluetooth','Wi-Fi','Audio','Media','Car','Navigation','Touch','USB','SELinux','Crash','ANR']
        self.section('Filter presets','Choose a term, then start the live stream.')
        for i in range(0,len(presets),7):
            row=self.row()
            for term in presets[i:i+7]: ttk.Button(row,text=term,width=0,style='Quiet.TButton',command=lambda x=term:self.log_filter.set(x)).pack(side='left',padx=(0,6),pady=2)
        self.section('Kernel and input')
        self.presets(['Kernel Log','Touchscreen','Kernel USB','Kernel Wi-Fi','Kernel Bluetooth','Kernel Errors','Input Devices','Input Capabilities'])
        r=self.row(); self.button(r,'Live Touch Events',lambda:self.start_stream(['shell','getevent'],kind='touch'))
        self.button(r,'Find Touchscreen Input Device',self.find_touch)
    def live_logcat(self):
        levels={'Error':'E','Warning':'W','Info':'I','Debug':'D','Verbose':'V'}
        level=levels.get(self.log_level.get(),'V')
        self.start_stream(['logcat',f'*:{level}'],self.log_filter.get(),kind='logcat')
    def save_logcat(self):
        serial=self.serial()
        if not serial:return
        path=OUT/'Logcat'/f'logcat_{safe_serial(serial)}_{stamp()}.txt'
        self.capture_to_file(['logcat','-d'],path,serial,60)
    def find_touch(self):
        serial=self.serial()
        if not serial:return
        def job():
            try:
                r=self.tools.run(['shell','cat','/proc/bus/input/devices'],serial,timeout=15)
                blocks=[b for b in r.stdout.split('\n\n') if re.search('touch|synaptics|novatek',b,re.I)]
                self.ui(self._append,'Touchscreen candidates:\n'+'\n\n'.join(blocks or ['None found'])+'\n','meta')
            except Exception as e:self.ui(self._append,str(e)+'\n','err')
        self.worker(job)

    def apps_page(self):
        self.section('Inspect','Read package, process and activity state.')
        self.presets(['List Packages','System Packages','Third Party Packages','Running Processes','Top Activity','Activity Stack','CPU Snapshot'])
        self.section('Package actions','Actions that change device state require confirmation.')
        r=self.row(); self.package=tk.StringVar(); self.field(r,'Package',self.package,40)
        self.button(r,'Search Packages',lambda:self.execute(['shell','pm','list','packages'],filter_text=self.package.get().strip()))
        actions=[('Package Info',['shell','dumpsys','package'],'SAFE'),('Force Stop',['shell','am','force-stop'],'CAUTION'),
                 ('Clear App Data',['shell','pm','clear'],'DESTRUCTIVE'),('Launch App',['shell','monkey','-p'],'CAUTION'),
                 ('Uninstall',['uninstall'],'DESTRUCTIVE'),('Disable',['shell','pm','disable-user','--user','0'],'DESTRUCTIVE'),('Enable',['shell','pm','enable'],'CAUTION')]
        for i in range(0,len(actions),4):
            row=self.row()
            for name,prefix,danger in actions[i:i+4]:
                self.button(row,name,lambda n=name,p=prefix,d=danger:self.package_action(n,p,d))
        r=self.row(); self.process_filter=tk.StringVar(); self.field(r,'Process/package filter',self.process_filter,35)
        self.button(r,'Filtered Processes',lambda:self.execute(['shell','ps','-A'],filter_text=self.process_filter.get()))
    def package_action(self,name,prefix,danger):
        pkg=self.package.get().strip()
        if not re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',pkg):
            messagebox.showerror('Package required','Enter a valid Android package name.'); return
        args=prefix+[pkg]+(['1'] if name=='Launch App' else [])
        self.execute(args,danger=danger,timeout=60)

    def files_page(self):
        self.section('Device file browser','Browse the selected Android device without changing its files. Double-click a folder to open it.')
        r=self.row()
        self.browser_path=tk.StringVar(value=self.browser_location)
        path_entry=self.field(r,'DEVICE PATH',self.browser_path,58)
        path_entry.bind('<Return>',lambda e:self.browse_remote(self.browser_path.get()))
        self.button(r,'Go',lambda:self.browse_remote(self.browser_path.get()),True)
        self.button(r,'Up',lambda:self.browse_remote(parent_path(self.browser_location)))
        self.button(r,'Refresh',lambda:self.browse_remote(self.browser_location))
        r=self.row()
        for label,path in [('Internal storage','/sdcard'),('Temporary','/data/local/tmp'),('Factory','/factory'),('Vendor factory','/mnt/vendor/factory')]:
            self.button(r,label,lambda p=path:self.browse_remote(p))
        r=self.row(); self.browser_filter=tk.StringVar()
        filter_entry=self.field(r,'FILTER NAMES',self.browser_filter,32)
        filter_entry.bind('<KeyRelease>',lambda e:self._filter_browser())
        self.browser_status=tk.StringVar(value='Choose an online device to browse its files.')
        tk.Label(self.host,textvariable=self.browser_status,bg=PANEL,fg=MUTED,font=(MONO_FONT,9),anchor='w').pack(fill='x',pady=(6,8))
        tree_frame=tk.Frame(self.host,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        tree_frame.pack(fill='x',pady=(0,9))
        self.file_tree=ttk.Treeview(tree_frame,columns=('type','size','modified','permissions'),show='tree headings',height=12,selectmode='browse')
        self.file_tree.heading('#0',text='Name'); self.file_tree.column('#0',width=360,minwidth=180,stretch=True)
        for key,label,width in [('type','Type',85),('size','Size',90),('modified','Modified',175),('permissions','Permissions',115)]:
            self.file_tree.heading(key,text=label); self.file_tree.column(key,width=width,stretch=False,anchor='w')
        self.file_tree.tag_configure('folder',foreground=BLUE)
        self.file_tree.tag_configure('link',foreground=AMBER)
        self.file_tree.tag_configure('file',foreground=TEXT)
        tree_scroll=ttk.Scrollbar(tree_frame,orient='vertical',command=self.file_tree.yview,style='Road.Vertical.TScrollbar')
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        self.file_tree.pack(side='left',fill='both',expand=True); tree_scroll.pack(side='right',fill='y')
        self.file_tree.bind('<Double-1>',lambda e:self.browser_open_selected())
        self.file_tree.bind('<Return>',lambda e:self.browser_open_selected())
        self.file_tree.bind('<<TreeviewSelect>>',lambda e:self._browser_selected())
        self.browser_items={}
        r=self.row()
        self.button(r,'Open folder',self.browser_open_selected)
        self.button(r,'Pull selected…',self.browser_pull_selected)
        self.button(r,'Push file here…',self.browser_push_here)
        self.button(r,'Open local pulls',lambda:self.open_folder(OUT/'Pulls'))
        self.section('Direct transfer','For a path you already know, use the remote path field below.')
        r=self.row(); self.remote=tk.StringVar(value='/data/local/tmp/'); self.field(r,'Remote path',self.remote,38)
        self.button(r,'Push File',self.push_file); self.button(r,'Pull File',self.pull_file)
        self.section('Permission diagnostics','These checks remain read-only.')
        self.presets(['Factory Directory','Factory Context','Vendor Factory Directory','Vendor Factory Context','Factory Mounts','SELinux Denials'])
        self.browse_remote(self.browser_location)

    def browse_remote(self,path):
        try: path=normalize_remote_path(path)
        except ValueError as e: messagebox.showerror('Invalid device path',str(e)); return
        self.browser_location=path
        self.browser_request_id+=1
        request=self.browser_request_id
        if self.page!='Files' or not self.file_tree.winfo_exists(): return
        self.browser_path.set(path)
        self.browser_items={}
        self.browser_entries=[]
        self.file_tree.delete(*self.file_tree.get_children())
        if self.preview_mode:
            samples={'/sdcard':[('DCIM','Folder'),('Documents','Folder'),('Download','Folder'),('validation_notes.txt','File')],
                     '/sdcard/Download':[('bugreport_example.zip','File'),('logcat_example.txt','File')]}
            entries=[RemoteEntry(name,child_path(path,name),kind,None,'—','—') for name,kind in samples.get(path,[])]
            self._render_browser(entries,path,'SAMPLE LISTING · No ADB commands run in preview mode.')
            return
        serial=self.serial(False)
        device=next((d for d in self.devices if d.serial==serial),None)
        if not self.tools.adb or not device or device.state!='device':
            self.browser_status.set('Select an online, authorized device to browse its files.')
            return
        args=list_command(path)
        argv=self.tools.argv(args,serial)
        self.preview.set(subprocess.list2cmdline(argv))
        self.browser_status.set(f'Loading {path} from {serial}…')
        self.busy+=1; self.running.set('RUNNING · FILE BROWSER')
        cancel=self._track()
        def job():
            try:
                result=self.tools.run(args,serial,timeout=25,stop=cancel)
                entries,skipped=parse_long_listing(result.stdout,path) if result.returncode==0 else ([],[])
                self.ui(self._browser_finished,request,serial,path,result,entries,skipped)
            except Exception as e:
                self.ui(self._browser_failed,request,str(e))
            finally:
                self.ui(self._release,cancel)
        self.worker(job)

    def _browser_finished(self,request,serial,path,result,entries,skipped):
        self._decrement()
        if request!=self.browser_request_id or self.page!='Files' or serial!=self.serial(False): return
        if result.returncode!=0 or result.timed_out:
            error=friendly_error(result) or result.stderr.strip() or result.stdout.strip() or 'Listing failed.'
            self.browser_status.set(error)
            self._append(f'[{clock()}] > {subprocess.list2cmdline(result.argv)}\n{error}\n','err')
            return
        message=f'{len(entries)} item(s) in {path}'
        if skipped: message+=f' · {len(skipped)} listing line(s) could not be parsed'
        self._render_browser(entries,path,message)
        self._append(f'[{clock()}] > {subprocess.list2cmdline(result.argv)}\n{message}\n','meta')

    def _browser_failed(self,request,error):
        self._decrement()
        if request==self.browser_request_id and self.page=='Files': self.browser_status.set(error)
        self._append(f'Device file browser: {error}\n','err')

    def _render_browser(self,entries,path,status):
        if self.page!='Files' or not self.file_tree.winfo_exists(): return
        self.browser_location=path; self.browser_path.set(path)
        self.browser_entries=entries; self.browser_status.set(status)
        self._filter_browser()

    def _filter_browser(self):
        if self.page!='Files' or not self.file_tree.winfo_exists(): return
        needle=self.browser_filter.get().casefold()
        self.file_tree.delete(*self.file_tree.get_children())
        self.browser_items={}
        for index,entry in enumerate(getattr(self,'browser_entries',[])):
            if needle and needle not in entry.name.casefold(): continue
            iid=str(index)
            self.file_tree.insert('', 'end',iid=iid,text=('▸  ' if entry.kind=='Folder' else '    ')+entry.name,
                                  values=(entry.kind,display_size(entry.size),entry.modified,entry.permissions),
                                  tags=(entry.kind.lower(),))
            self.browser_items[iid]=entry

    def _selected_remote(self):
        ids=self.file_tree.selection() if self.page=='Files' and self.file_tree.winfo_exists() else ()
        return self.browser_items.get(ids[0]) if ids else None

    def _browser_selected(self):
        entry=self._selected_remote()
        if entry:
            self.browser_status.set(f'{entry.kind}: {entry.path}'+(f'  →  {entry.target}' if entry.target else ''))
            self.remote.set(entry.path)

    def browser_open_selected(self):
        entry=self._selected_remote()
        if not entry: return
        if entry.kind in ('Folder','Link'): self.browse_remote(entry.path)
        else: self.browser_status.set(f'File selected: {entry.path} · Use Pull selected to copy it locally.')

    def browser_pull_selected(self):
        entry=self._selected_remote()
        if not entry: messagebox.showinfo('Select a file','Select a file or folder in the device browser first.'); return
        if not self.serial(): return
        if entry.kind=='Folder' and not messagebox.askyesno('Pull folder',f'Copy the entire folder from the device?\n\n{entry.path}'):
            return
        destination=filedialog.askdirectory(title='Choose local destination',initialdir=str(OUT/'Pulls'))
        if destination: self.execute(['pull',entry.path,destination],timeout=600)

    def browser_push_here(self):
        if not safe_push_target(self.browser_location):
            messagebox.showwarning('Read-only location','Push is limited to /sdcard and /data/local/tmp from the file browser.')
            return
        if not self.serial(): return
        local=filedialog.askopenfilename(title='Choose a file to push to this device folder')
        if local:
            destination=self.browser_location.rstrip('/')+'/'
            self.execute(['push',local,destination],danger='CAUTION',timeout=300,label='browser-push')
    def push_file(self):
        if not safe_push_target(self.remote.get().strip()):
            messagebox.showwarning('Read-only location','Push is limited to /sdcard and /data/local/tmp from the Files page.')
            return
        local=filedialog.askopenfilename(title='Choose file to push')
        if local:self.execute(['push',local,self.remote.get().strip()],danger='CAUTION',timeout=300)
    def pull_file(self):
        remote=self.remote.get().strip(); destination=filedialog.askdirectory(title='Choose pull destination',initialdir=str(OUT/'Pulls'))
        if remote and destination:self.execute(['pull',remote,destination],timeout=300)

    def display_page(self):
        self.section('Display state')
        self.presets(['Display Info','Window Info','Resolution','Density'])
        self.section('Capture')
        r=self.row(); self.button(r,'Screenshot',self.screenshot,True); self.button(r,'Start Recording',self.start_recording)
        self.button(r,'Stop Recording',self.stop); self.button(r,'Pull Recording',self.pull_recording)
        self.section('Input controls','Keyevents change the device UI and require confirmation.')
        self.presets(['Home','Back','Recent Apps','Volume Up','Volume Down','Mute','Power'])
        r=self.row(); self.keyevent=tk.StringVar(); self.field(r,'Custom keyevent',self.keyevent,22)
        self.button(r,'Send',self.send_keyevent)
    def send_keyevent(self):
        key=self.keyevent.get().strip().upper()
        if re.fullmatch(r'(KEYCODE_[A-Z0-9_]+|[0-9]+)',key): self.execute(['shell','input','keyevent',key],danger='CAUTION')
        else: messagebox.showerror('Invalid keyevent','Use KEYCODE_NAME or a numeric Android key code.')
    def screenshot(self):
        serial=self.serial()
        if not serial:return
        path=OUT/'Screenshots'/f'screenshot_{safe_serial(serial)}_{stamp()}.png'
        self.preview.set(subprocess.list2cmdline(self.tools.argv(['exec-out','screencap','-p'],serial)))
        self.running.set('RUNNING · SCREENSHOT'); self.busy+=1
        def job():
            p=None
            try:
                p=self.tools.start(['exec-out','screencap','-p'],serial,binary=True)
                data,err=p.communicate(timeout=30)
                if p.returncode or not data.startswith(b'\x89PNG'):
                    self.ui(self._append,f'Screenshot failed: {err.decode("utf-8","replace")}\n','err')
                else:
                    path.write_bytes(data); self.ui(self._append,f'Screenshot saved: {path}\n','meta')
            except Exception as e:
                if p and p.poll() is None: p.kill()  # e.g. timeout on a stuck device: don't leave adb running
                self.ui(self._append,f'Screenshot failed: {e}\n','err')
            self.ui(self._decrement)
        self.worker(job)
    def start_recording(self): self.start_stream(['shell','screenrecord','/sdcard/validation_recording.mp4'],kind='recording')
    def pull_recording(self):
        path=OUT/'ScreenRecords'/f'recording_{stamp()}.mp4'
        self.execute(['pull','/sdcard/validation_recording.mp4',str(path)],timeout=300)

    def diagnostics_page(self):
        self.section('Evidence collection','Long tasks run in the background. Use Stop to cancel.')
        r=self.row()
        for title,fn in [('Generate Bugreport…',self.bugreport_as),('Timestamped Bugreport',self.bugreport),
                         ('Capture Validation Snapshot',self.snapshot),('Collect Debug Bundle',self.bundle)]: self.button(r,title,fn)
        self.section('System checks')
        self.presets(['Check Root','Check SELinux','Verified Boot','VBMeta State','Kernel Log','Touchscreen','Kernel Errors',
                      'Storage Overview','Mount Table','Uptime','Date','Memory','CPU Info'])
        self.section('Dumpsys services')
        self.presets([n for n in COMMANDS if n.startswith('Dumpsys ')])
        self.section('Reboot controls','These actions interrupt the IVI/device and always require confirmation.')
        self.presets(['Reboot Android','Reboot Recovery','Reboot Bootloader'])
        self.custom_service()
    def custom_service(self):
        row=self.row(); service=tk.StringVar(); self.field(row,'Custom dumpsys service',service,25)
        self.button(row,'Run',lambda:self.execute(['shell','dumpsys',service.get().strip()]) if re.fullmatch(r'[\w.]+',service.get().strip()) else messagebox.showerror('Invalid service','Enter a service name.'))

    def bugreport(self):
        serial=self.serial()
        if not serial:return
        path=OUT/'Bugreports'/f'bugreport_{safe_serial(serial)}_{stamp()}.zip'
        self.capture_to_file(['bugreport',str(path)],path,serial,900,direct=True)
    def bugreport_as(self):
        serial=self.serial()
        if not serial:return
        chosen=filedialog.asksaveasfilename(title='Save Bugreport',initialdir=str(OUT/'Bugreports'),
                                            initialfile=f'bugreport_{safe_serial(serial)}_{stamp()}.zip',
                                            defaultextension='.zip',filetypes=[('ZIP archive','*.zip')])
        if chosen:
            path=Path(chosen)
            self.capture_to_file(['bugreport',str(path)],path,serial,900,direct=True)
    def capture_to_file(self,args,path,serial,timeout,direct=False):
        display=subprocess.list2cmdline(self.tools.argv(args,serial)); self.preview.set(display)
        self._append(f'[{clock()}] > {display}\n','cmd'); self.busy+=1; self.running.set('RUNNING · CAPTURE')
        cancel=self._track()
        def job():
            try:
                result=self.tools.run(args,serial,timeout,stop=cancel)
                if not direct and result.returncode==0: path.write_text(result.stdout,encoding='utf-8')
                self.ui(self._append,f'{result.stdout}{result.stderr}\nExit Code: {result.returncode} · Duration: {result.duration:.2f}s\nSaved: {path if path.exists() else "No output file produced"}\n','meta' if result.returncode==0 else 'err')
            except Exception as e:self.ui(self._append,f'Capture failed: {e}\n','err')
            self.ui(self._decrement)
            self.ui(self._release,cancel)
        self.worker(job)

    def snapshot(self):
        serial=self.serial()
        if not serial:return
        path=OUT/'Reports'/f'ValidationSnapshot_{stamp()}.txt'
        self._collection(SNAPSHOT,path,serial)
    def _collection(self,items,path,serial):
        self.busy+=1; self.running.set('RUNNING · REPORT')
        cancel=self._track()
        def job():
            try:
                path.parent.mkdir(parents=True,exist_ok=True)  # the folder may have been deleted while the app was open
                with path.open('w',encoding='utf-8') as f:
                    f.write(f'ADB Validation Console\nCaptured: {dt.datetime.now().isoformat()}\nDevice: {serial}\n')
                    for label,args,needs_device in items:
                        if cancel.is_set(): f.write('\nCANCELLED BY USER\n'); break
                        try:
                            r=self.tools.run(args,serial if needs_device else None,timeout=90,stop=cancel)
                            content=f'\n=== {label} ===\n$ {subprocess.list2cmdline(r.argv)}\n{r.stdout}{r.stderr}\nExit: {r.returncode} · Duration: {r.duration:.2f}s\n'
                        except Exception as e: content=f'\n=== {label} ===\nERROR: {e}\n'
                        f.write(content); self.ui(self._append,f'{label}: complete\n','meta')
                self.ui(self._append,f'Report saved: {path}\n','meta')
            except Exception as e: self.ui(self._append,f'Report failed: {e}\n','err')
            finally: self.ui(self._decrement); self.ui(self._release,cancel)
        self.worker(job)
    def bundle(self):
        serial=self.serial()
        if not serial:return
        import zipfile
        folder=OUT/'SupportBundle'/stamp(); folder.mkdir(parents=True,exist_ok=True)
        items=SNAPSHOT+[(name,args,True) for name,args in [
            ('Logcat',['logcat','-d']),('Kernel',['shell','dmesg']),('Packages',['shell','pm','list','packages']),
            ('Processes',['shell','ps','-A']),('System',['shell','getprop'])]]
        self.busy+=1; self.running.set('RUNNING · SUPPORT BUNDLE')
        cancel=self._track()
        def job():
            try:
                manifest=[]
                for i,(label,args,device) in enumerate(items,1):
                    if cancel.is_set(): manifest.append({'status':'cancelled'}); break
                    filename=f'{i:02d}_{re.sub("[^A-Za-z0-9_-]","_",label)}.txt'
                    try:
                        r=self.tools.run(args,serial if device else None,timeout=90,stop=cancel)
                        (folder/filename).write_text(f'$ {subprocess.list2cmdline(r.argv)}\nExit: {r.returncode}\n{r.stdout}\n{r.stderr}',encoding='utf-8')
                        manifest.append({'name':label,'exit_code':r.returncode,'file':filename})
                    except Exception as e: manifest.append({'name':label,'error':str(e)})
                    self.ui(self._append,f'Bundle: {label}\n','meta')
                bug=folder/'bugreport.zip'
                if not cancel.is_set():
                    try:
                        r=self.tools.run(['bugreport',str(bug)],serial,timeout=900,stop=cancel)
                        manifest.append({'name':'Bugreport','exit_code':r.returncode,'file':bug.name if bug.exists() else None,'stderr':r.stderr})
                    except Exception as e: manifest.append({'name':'Bugreport','error':str(e)})
                (folder/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
                archive=folder.parent/f'SupportBundle_{folder.name}.zip'
                with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
                    for p in folder.iterdir():  # bugreport.zip is already compressed: store it as-is
                        z.write(p,p.name,compress_type=zipfile.ZIP_STORED if p.suffix=='.zip' else None)
                shutil.rmtree(folder)  # only after the archive is complete, so a failure keeps the loose files
                self.ui(self._append,f'Support bundle saved: {archive}\n','meta')
            except Exception as e: self.ui(self._append,f'Support bundle failed: {e} (collected files stay in {folder})\n','err')
            finally: self.ui(self._decrement); self.ui(self._release,cancel)
        self.worker(job)

    def shell_page(self):
        self.section('Command bar','Enter one ADB or Android shell command. The complete argv appears in the preview bar.')
        r=self.row(); self.mode=tk.StringVar(value='Shell')
        ttk.Radiobutton(r,text='ADB shell command',variable=self.mode,value='Shell').pack(side='left',padx=8)
        ttk.Radiobutton(r,text='ADB command',variable=self.mode,value='ADB').pack(side='left',padx=8)
        r=self.row(); self.manual=tk.StringVar(); entry=self.field(r,'Command',self.manual,75); entry.focus_set()
        self.button(r,'Run',self.run_manual,True); entry.bind('<Return>',lambda e:self.run_manual())
        tk.Label(self.host,text='Examples:  getprop ro.build.type  ·  ls -la /  ·  dumpsys audio  ·  pm list packages',bg=PANEL,fg=MUTED,
                 font=(MONO_FONT,9),wraplength=900,justify='left').pack(anchor='w',pady=8)
    def run_manual(self):
        raw=self.manual.get().strip()
        if not raw:return
        try: args=shlex.split(raw,posix=True)
        except ValueError as e: messagebox.showerror('Command syntax',str(e)); return
        if self.mode.get()=='Shell': args=['shell',*args]
        self.execute(args,device=not(args[0] in ('devices','connect','disconnect','start-server','kill-server','version')),danger=classify_manual(args),timeout=120)

    def favorite(self,name):
        items=self.config_data.data.get('favorites',[])
        if name in items: items.remove(name)
        else: items.append(name)
        self.config_data.data['favorites']=items; self.config_data.save()
        if self.page=='Favorites': self.show_page('Favorites')
        else: self._append(f'{name}: {"removed from" if name not in items else "added to"} favorites\n','meta')
    def favorites_page(self):
        self.section('Saved presets','Right-click a command tile to add or remove it.')
        self.presets([n for n in self.config_data.data.get('favorites',[]) if n in COMMANDS])
    def history_page(self):
        self.section('Command history','Select a row, then run it again on the selected device or copy its command.')
        frame=tk.Frame(self.host,bg=PANEL,highlightbackground=BORDER,highlightthickness=1); frame.pack(fill='both',expand=True)
        tree=ttk.Treeview(frame,columns=('time','device','command','exit'),show='headings',height=16)
        for key,width in [('time',160),('device',180),('command',700),('exit',65)]: tree.heading(key,text=key.title()); tree.column(key,width=width)
        rows=self.config_data.data.get('history',[])
        for i,r in enumerate(rows): tree.insert('', 'end',iid=str(i),values=(r.get('timestamp',''),r.get('device',''),subprocess.list2cmdline(r.get('command',[])),r.get('exit_code','')))
        tree.pack(fill='both',expand=True)
        r=self.row()
        def selected():
            ids=tree.selection(); return rows[int(ids[0])] if ids else None
        def again():
            item=selected()
            if not item: return
            command=item['command'][2:] if item['command'][:1]==['-s'] else item['command']  # history keeps the recorded -s SERIAL; re-run on the selected device
            self.execute(command,device=bool(item.get('device')),danger=classify_manual(command),timeout=120)
        def copy():
            item=selected()
            if item: self.clipboard_clear(); self.clipboard_append(subprocess.list2cmdline(item['command']))
        self.button(r,'Run Again',again); self.button(r,'Copy Command',copy)
    def settings_page(self):
        self.section('Platform Tools','The application directory wins over saved settings. ADB uses this directory as cwd.')
        for key,value in (('ADB',self.tools.adb or 'Missing'),('Platform Tools',self.tools.directory if self.tools.adb else 'Missing')):
            line=tk.Frame(self.host,bg=PANEL); line.pack(fill='x',pady=3)
            tk.Label(line,text=key,bg=PANEL,fg=MUTED,font=(UI_FONT,10),width=14,anchor='w').pack(side='left')
            tk.Label(line,text=str(value),bg=PANEL,fg=TEXT,font=(MONO_FONT,10),anchor='w',wraplength=820,justify='left').pack(side='left')
        r=self.row(); self.button(r,'Select Platform Tools Folder',self.choose_tools); self.button(r,'ADB Version',lambda:self.execute(['version'],device=False))
        self.section('Appearance','Road map: Paper is the default; Night keeps the same layout on a dark ground. Applies after restarting.')
        r=self.row(); self.theme_choice=tk.StringVar(value=_theme)
        ttk.Radiobutton(r,text='Paper',variable=self.theme_choice,value='paper',command=self.save_theme).pack(side='left',padx=(0,12))
        ttk.Radiobutton(r,text='Night',variable=self.theme_choice,value='night',command=self.save_theme).pack(side='left')
        for key,value in (('Config',self.config_data.path),('Output',OUT)):
            line=tk.Frame(self.host,bg=PANEL); line.pack(fill='x',pady=(8,0))
            tk.Label(line,text=key,bg=PANEL,fg=MUTED,font=(UI_FONT,10),width=14,anchor='w').pack(side='left')
            tk.Label(line,text=str(value),bg=PANEL,fg=TEXT,font=(MONO_FONT,10),anchor='w',wraplength=820,justify='left').pack(side='left')

    def _update_counts(self):
        self._counts_pending=False
        lines=int(self.console.index('end-1c').split('.')[0])-1
        errors=len(self.console.tag_ranges('lvl_E'))//2+len(self.console.tag_ranges('err'))//2
        warnings=len(self.console.tag_ranges('lvl_W'))//2
        self.counts.set(f'{lines} lines · {errors} errors · {warnings} warnings')
    def save_theme(self):
        self.config_data.data['theme']=self.theme_choice.get(); self.config_data.save()
        messagebox.showinfo('Appearance','Restart the application to apply the '+self.theme_choice.get()+' theme.')
    def clear_console(self):
        self.console.configure(state='normal'); self.console.delete('1.0','end'); self.console.configure(state='disabled'); self._update_counts()
    def copy_console(self): self.clipboard_clear(); self.clipboard_append(self.console.get('1.0','end-1c'))
    def _copy_preview(self):
        if self.preview.get()!='—':
            self.clipboard_clear(); self.clipboard_append(self.preview.get())
    def _copy_selection(self):
        try: text=self.console.get('sel.first','sel.last')
        except tk.TclError: return  # no console selection: leave the clipboard (and any entry-field copy) alone
        self.clipboard_clear(); self.clipboard_append(text)
    def save_console(self):
        path=filedialog.asksaveasfilename(initialdir=str(OUT/'Logcat'),initialfile=f'console_{stamp()}.txt',defaultextension='.txt',filetypes=[('Text','*.txt')])
        if path: Path(path).write_text(self.console.get('1.0','end-1c'),encoding='utf-8')
    def find_output(self):
        term=self.search_var.get()
        if not term:return
        start=self.console.index('insert +1c'); found=self.console.search(term,start,stopindex='end',nocase=True)
        if not found: found=self.console.search(term,'1.0',stopindex='end',nocase=True)
        if found:
            self.console.tag_remove('sel','1.0','end'); self.console.tag_add('sel',found,f'{found}+{len(term)}c'); self.console.mark_set('insert',found); self.console.see(found)
    def set_wrap(self): self.console.configure(wrap='word' if self.wrap.get() else 'none')
    def open_folder(self,path):
        if os.name=='nt': os.startfile(str(path))
        elif sys.platform=='darwin': subprocess.Popen(['open',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        else: messagebox.showinfo('Output folder',str(path))
    def close(self):
        self.stop(); self.config_data.data['geometry']=self.geometry(); self.config_data.save(); self.destroy()

if __name__=='__main__': App().mainloop()
