import unittest
import adb_validation_console as app

class ThemeTests(unittest.TestCase):
    def test_both_themes_define_same_tokens(self):
        self.assertEqual(set(app.THEMES['dark']), set(app.THEMES['light']))

    def test_risk_chip_has_text_label_for_every_level(self):
        for level in ('SAFE', 'CAUTION', 'DESTRUCTIVE'):
            self.assertEqual(app.risk_style(level)[0], level)

    def test_logcat_level_tags(self):
        line = '01-01 10:00:00.000  100  200 E Tag: boom'
        self.assertEqual(app.log_level_tag(line), 'lvl_E')
        self.assertEqual(app.log_level_tag('01-01 10:00:00.000  100  200 F Tag: x'), 'lvl_E')
        self.assertEqual(app.log_level_tag('plain output line'), '')

if __name__ == '__main__':
    unittest.main()
