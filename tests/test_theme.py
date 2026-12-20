import unittest
import adb_validation_console as app


def _contrast(a, b):
    def lum(h):
        h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class ThemeTests(unittest.TestCase):
    def test_both_themes_define_same_tokens(self):
        self.assertEqual(set(app.THEMES['paper']), set(app.THEMES['night']))

    def test_text_tokens_meet_wcag_aa(self):
        for name, t in app.THEMES.items():
            for fg, bg in (('TEXT', 'PANEL'), ('MUTED', 'PANEL'), ('MUTED', 'BG'), ('TEXT', 'BG'), ('ONPRIMARY', 'PRIMARY'),
                           ('ONYELLOW', 'YELLOW'), ('SIDEBAR_TEXT', 'SIDEBAR'), ('SIDEBAR_MUTED', 'SIDEBAR'),
                           ('GREEN_FG', 'GREEN_BG'), ('AMBER_FG', 'AMBER_BG'), ('RED_FG', 'RED_BG'), ('MUTED', 'NEUTRAL_BG'),
                           ('CONSOLE_TEXT', 'CONSOLE'), ('CONSOLE_MUTED', 'CONSOLE'), ('CONSOLE_ERR', 'CONSOLE'),
                           ('GREEN', 'PANEL'), ('AMBER', 'PANEL'), ('RED', 'PANEL'), ('BLUE', 'PANEL')):
                self.assertGreaterEqual(_contrast(t[fg], t[bg]), 4.5, f'{name}: {fg} on {bg}')

    def test_legacy_theme_values_start_on_paper(self):
        self.assertEqual(app.theme_name('dark'), 'paper')
        self.assertEqual(app.theme_name('light'), 'paper')
        self.assertEqual(app.theme_name('night'), 'night')

    def test_risk_chip_has_text_label_for_every_level(self):
        for level in ('SAFE', 'CAUTION', 'DESTRUCTIVE'):
            self.assertEqual(app.risk_style(level)[0], level)

    def test_logcat_level_tags(self):
        line = '01-01 10:00:00.000  100  200 E Tag: boom'
        self.assertEqual(app.log_level_tag(line), 'lvl_E')
        self.assertEqual(app.log_level_tag('01-01 10:00:00.000  100  200 F Tag: x'), 'lvl_E')
        self.assertEqual(app.log_level_tag('plain output line'), '')

    def test_pick_font_prefers_first_installed(self):
        self.assertEqual(app.pick_font(['Consolas', 'Menlo'], app.MONO_FONTS, 'Courier'), 'Consolas')
        self.assertEqual(app.pick_font(['ibm plex mono', 'Consolas'], app.MONO_FONTS, 'Courier'), 'IBM Plex Mono')
        self.assertEqual(app.pick_font([], app.MONO_FONTS, 'Courier'), 'Courier')
        self.assertEqual(app.pick_font(['Bahnschrift SemiBold Condensed'], app.HEAD_FONTS, ('X', 'bold')),
                         ('Bahnschrift SemiBold Condensed', 'normal'))

    def test_every_icon_used_exists(self):
        used = {icon for _, pages in app.App.NAV_GROUPS for _, icon in pages}
        used |= set(app.App.SECTION_ICONS.values()) | {s[4] for s in app.route_stages({})}
        used |= {'route', 'checks', 'console', 'shield', 'chevron', 'camera', 'refresh', 'info', 'check', 'x', 'loader', 'usb'}
        self.assertEqual(used - set(app.ICONS), set())


class RouteTests(unittest.TestCase):
    def states(self, **kw):
        return [(s[0], s[3]) for s in app.route_stages(kw)]

    def test_nothing_known_is_pending(self):
        self.assertEqual([s for _, s in self.states()], ['pending'] * 5)

    def test_missing_adb_fails_first_stop(self):
        self.assertEqual(self.states(adb=False)[0], ('laptop', 'fail'))

    def test_full_tcp_route(self):
        stages = app.route_stages(dict(adb=True, adb_version='1.0.41', server='up', serial='10.0.0.2:5555', device_state='device',
                                       android='14', build='userdebug', root='NO', evidence_done=6, evidence_total=6))
        self.assertEqual([s[3] for s in stages], ['ok'] * 5)
        self.assertEqual(stages[0][2], 'ADB 1.0.41')
        self.assertEqual(stages[2][1:3], ('TCP/IP link', 'port 5555 · online'))
        self.assertEqual(stages[3][1:3], ('IVI · Android 14', 'root: no · userdebug'))

    def test_usb_unauthorized_and_permission_limited(self):
        base = dict(adb=True, server='up', serial='R58M', android='13', build='user', root='NO')
        self.assertEqual(app.route_stages(dict(base, device_state='unauthorized'))[2][1:4],
                         ('USB link', 'unauthorized · accept on device', 'warn'))
        self.assertEqual(app.route_stages(dict(base, device_state='unauthorized'))[3][3], 'pending')
        self.assertEqual(app.route_stages(dict(base, device_state='offline'))[2][3], 'fail')
        limited = app.route_stages(dict(base, device_state='device', permission_limited=True, evidence_done=2, evidence_total=6))
        self.assertEqual(limited[3][3], 'warn')
        self.assertEqual(limited[4][2:4], ('2 of 6 ready', 'warn'))

    def test_server_down(self):
        self.assertEqual(self.states(adb=True, server='down')[1], ('server', 'fail'))


class EvidenceTests(unittest.TestCase):
    def test_status_classification(self):
        self.assertEqual(app.evidence_status(0, 'USER PID ...'), 'CAPTURED')
        self.assertEqual(app.evidence_status(0, 'Permission Denial: requires android.car.permission.X'), 'PERMISSION DENIED')
        self.assertEqual(app.evidence_status(1, '', 'ls: /factory: Permission denied'), 'PERMISSION DENIED')
        self.assertEqual(app.evidence_status(1, '', 'error'), 'FAILED')
        self.assertEqual(app.evidence_status(0, '', '', timed_out=True), 'TIMEOUT')

    def test_status_badges_name_the_state(self):
        for status in ('CAPTURED', 'RUNNING', 'PERMISSION DENIED', 'FAILED', 'TIMEOUT'):
            self.assertEqual(app.status_style(status)[0], status)
        self.assertEqual(app.status_style(None)[0], 'NOT RUN')

    def test_evidence_checks_are_presets(self):
        for name in app.EVIDENCE_CHECKS:
            self.assertIn(name, app.COMMANDS)

    def test_parse_adb_version(self):
        out = 'Android Debug Bridge version 1.0.41\nVersion 35.0.2-12147458\nInstalled as /x/adb\n'
        self.assertEqual(app.parse_adb_version(out), ('1.0.41', '35.0.2'))
        self.assertEqual(app.parse_adb_version(''), ('', ''))


if __name__ == '__main__':
    unittest.main()
