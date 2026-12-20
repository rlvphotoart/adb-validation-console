import os
import stat
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from platform_tools import PlatformToolsManager, parse_devices
from command_library import COMMANDS
from adb_validation_console import classify_manual, filter_lines

class CoreTests(unittest.TestCase):
    def fake(self, folder):
        p=folder/'adb.exe'
        p.write_text('#!/usr/bin/env python3\nimport os,sys,time\n'
                     'if "sleep" in sys.argv: time.sleep(4)\n'
                     'print("CWD="+os.getcwd())\nprint("ARGS="+repr(sys.argv[1:]))\n')
        p.chmod(p.stat().st_mode | stat.S_IXUSR)
        return p

    def test_discovery_order_and_arguments(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root); source=root/'source'; cwd=root/'cwd'; configured=root/'configured'
            for p in (source,cwd,configured): p.mkdir()
            first=self.fake(source); self.fake(cwd); self.fake(configured)
            manager=PlatformToolsManager(str(configured),source=str(source/'app.py'),cwd=str(cwd),which=lambda _:None)
            self.assertEqual(manager.detect(),first.resolve())
            self.assertEqual(manager.argv(['shell','getprop','ro.build.type'],'10.19.229.1:5555'),
                             [str(first.resolve()),'-s','10.19.229.1:5555','shell','getprop','ro.build.type'])
            if os.name == 'nt':
                return  # Windows cannot execute a shebang script named adb.exe.
            result=manager.run(['shell','getprop','ro.build.type'],'SERIAL WITH SPACE')
            self.assertEqual(result.returncode,0)
            self.assertIn('CWD='+str(source.resolve()),result.stdout)
            self.assertIn("'SERIAL WITH SPACE'",result.stdout)

    @unittest.skipIf(os.name == 'nt', 'Requires an executable POSIX shebang fixture')
    def test_timeout_and_cancel(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root); self.fake(folder)
            manager=PlatformToolsManager(source=str(folder/'app.py'),cwd=root,which=lambda _:None); manager.detect()
            self.assertTrue(manager.run(['sleep'],timeout=.2).timed_out)
            event=threading.Event(); timer=threading.Timer(.2,event.set); timer.start()
            result=manager.run(['sleep'],timeout=5,stop=event)
            self.assertNotEqual(result.returncode,0)
            self.assertLess(result.duration,2)

    def test_subprocess_arguments_with_mock_adb(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root); adb=folder/'adb.exe'; adb.write_bytes(b'MZ')
            manager=PlatformToolsManager(source=str(folder/'app.py'),cwd=root,which=lambda _:None)
            self.assertEqual(manager.detect(),adb.resolve())
            process=Mock(returncode=0)
            process.communicate.return_value=(b'ok\n',b'')
            with patch('platform_tools.subprocess.Popen',return_value=process) as launch:
                result=manager.run(['shell','getprop','ro.build.type'],'SERIAL WITH SPACE')
            self.assertEqual(result.stdout,'ok\n')
            self.assertEqual(launch.call_args.args[0],
                             [str(adb.resolve()),'-s','SERIAL WITH SPACE','shell','getprop','ro.build.type'])
            self.assertEqual(launch.call_args.kwargs['cwd'],folder.resolve())

    def test_device_parse_filter_and_safety(self):
        data='List of devices attached\nUSB123\tdevice product:x model:y\n10.0.0.1:5555\tunauthorized\n'
        devices=parse_devices(data)
        self.assertEqual([(x.serial,x.state) for x in devices],[('USB123','device'),('10.0.0.1:5555','unauthorized')])
        long_listing='List of devices attached\n192.168.1.50:5555      device product:x model:IVI transport_id:2\nR58M123                offline transport_id:1\n\n'
        self.assertEqual([(x.serial,x.state) for x in parse_devices(long_listing)],[('192.168.1.50:5555','device'),('R58M123','offline')])
        self.assertEqual(parse_devices('* daemon not running; starting now at tcp:5037\n* daemon started successfully\nList of devices attached\n'),[])
        self.assertEqual(filter_lines('touch event\nbluetooth event','touch'),'touch event')
        self.assertEqual(classify_manual(['shell','pm','clear','com.test.app']),'DESTRUCTIVE')
        self.assertEqual(classify_manual(['shell','setenforce','0']),'BLOCKED')
        for args in (['push','a','b'],['tcpip','5555'],['install','x.apk']):  # ADB mode: command word comes first
            self.assertEqual(classify_manual(args),'CAUTION',args)
        self.assertEqual(classify_manual(['shell','getprop']),'SAFE')

    def test_manual_risk_levels_for_state_changing_commands(self):
        for args in (['remount'],['sideload','ota.zip'],['disable-verity'],['shell','rm','/sdcard/x']):
            self.assertEqual(classify_manual(args),'DESTRUCTIVE',args)
        for args in (['tcpip'],['kill-server'],['disconnect'],['shell','settings','put','global','x','1'],['shell','svc','wifi','disable'],['shell','input','tap','1','2']):
            self.assertEqual(classify_manual(args),'CAUTION',args)
        for args in (['shell','dumpsys','input'],['shell','getprop','ro.build.type'],['devices','-l']):
            self.assertEqual(classify_manual(args),'SAFE',args)

    def test_config_defaults_are_not_shared_and_save_failure_is_reported(self):
        from config_manager import Config, DEFAULT
        with tempfile.TemporaryDirectory() as d:
            first=Config(Path(d)/'a.json'); first.data['favorites'].append('X')
            self.assertEqual(DEFAULT['favorites'],[])
            self.assertTrue(first.save())
            blocker=Path(d)/'file'; blocker.write_text('')
            self.assertFalse(Config(blocker/'c.json').save())  # parent is a file: mkdir fails with OSError

    def test_copy_without_console_selection_keeps_clipboard(self):
        import tkinter as tk
        from adb_validation_console import App
        app=Mock(); app.console.get.side_effect=tk.TclError
        App._copy_selection(app)
        app.clipboard_clear.assert_not_called()

    def test_choose_tools_accepts_plain_adb(self):
        from adb_validation_console import App
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'adb').write_text('')
            app=Mock(); app.tools.detect.return_value=None; app.config_data.data={}
            with patch('adb_validation_console.filedialog.askdirectory',return_value=d), patch('adb_validation_console.messagebox') as box:
                App.choose_tools(app)
            box.showerror.assert_not_called()
            self.assertEqual(app.tools.adb,(Path(d)/'adb').resolve())

    def _app(self,**kw):
        app=Mock(busy=0); app._track.return_value=threading.Event(); app.configure_mock(**kw); return app

    def _run_job(self,app):
        app.worker.call_args.args[0]()  # run the background job synchronously
        return [c.args for c in app.ui.call_args_list]

    def test_snapshot_failure_is_reported_and_releases_busy(self):
        from adb_validation_console import App
        with tempfile.TemporaryDirectory() as d:
            blocker=Path(d)/'file'; blocker.write_text('')
            app=self._app()
            App._collection(app,[('X',['shell','id'],True)],blocker/'r.txt','S')  # parent is a file: open fails
            calls=self._run_job(app)
        self.assertIn((app._decrement,),calls)
        self.assertTrue(any(c[0] is app._release for c in calls))
        self.assertTrue(any(c[0] is app._append and 'Report failed' in c[1] for c in calls))

    def test_bundle_stores_bugreport_uncompressed_and_removes_folder(self):
        import zipfile
        from adb_validation_console import App
        def run(args,serial=None,timeout=30,stop=None):
            if args[0]=='bugreport': Path(args[1]).write_bytes(b'PK-fake')
            return Mock(argv=['adb',*args],returncode=0,stdout='ok',stderr='')
        with tempfile.TemporaryDirectory() as d, patch('adb_validation_console.OUT',Path(d)):
            app=self._app(); app.serial.return_value='S'; app.tools.run.side_effect=run
            App.bundle(app)
            calls=self._run_job(app)
            archives=list((Path(d)/'SupportBundle').glob('SupportBundle_*.zip'))
            self.assertEqual(len(archives),1)
            self.assertEqual([p for p in (Path(d)/'SupportBundle').iterdir() if p.is_dir()],[])
            with zipfile.ZipFile(archives[0]) as z:
                self.assertEqual(z.getinfo('bugreport.zip').compress_type,zipfile.ZIP_STORED)
                self.assertIn('manifest.json',z.namelist())
        self.assertIn((app._decrement,),calls)

    def test_console_is_trimmed_to_max_lines(self):
        from adb_validation_console import App, MAX_CONSOLE_LINES
        app=Mock(); app.console.index.return_value=f'{MAX_CONSOLE_LINES+2}.0'
        App._append(app,'line\n','meta')
        app.console.delete.assert_called_once_with('1.0',f'end-{MAX_CONSOLE_LINES}l')

    def test_device_details_fetched_only_when_selection_changes(self):
        from adb_validation_console import App
        from platform_tools import Device
        app=Mock(); app.serial.return_value='S'; app.devices=[Device('S','device')]; app.page='Dashboard'; app._detail_key=None
        App._device_selected(app); App._device_selected(app)
        self.assertEqual(app.worker.call_count,1)
        app._detail_key=None  # what _finish does after a user command
        App._device_selected(app)
        self.assertEqual(app.worker.call_count,2)

    def test_screenshot_timeout_kills_adb(self):
        import subprocess
        from adb_validation_console import App
        process=Mock(); process.communicate.side_effect=subprocess.TimeoutExpired('adb',30); process.poll.return_value=None
        app=self._app(); app.serial.return_value='S'; app.tools.start.return_value=process; app.tools.argv.return_value=['adb']
        App.screenshot(app); self._run_job(app)
        process.kill.assert_called_once()

    def test_presets_pass_their_danger_level(self):
        from adb_validation_console import App
        app=Mock()
        App.run_preset(app,'ADB Root')
        self.assertEqual(app.execute.call_args.args[2],'CAUTION')
        App.run_preset(app,'Dumpsys audio')
        self.assertEqual(app.execute.call_args.args[2],'SAFE')

    def test_reconnect_runs_nothing_in_preview(self):
        from adb_validation_console import App
        app=Mock(preview_mode=True)
        with patch('adb_validation_console.messagebox') as box:
            App.reconnect_target(app)
        box.showinfo.assert_called_once()
        app.target.assert_not_called(); app.tools.run.assert_not_called(); app.worker.assert_not_called()
        self.assertIn('Dumpsys audio',COMMANDS)

if __name__=='__main__': unittest.main()
