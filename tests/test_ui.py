import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt5 import QtCore, QtWidgets
from PyQt5.QtTest import QTest

from artifact_drop_calculator import ArtifactDropCalculator


class CalculatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.app.setStyle("Fusion")

    def setUp(self):
        self.w = ArtifactDropCalculator()
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.close)

    def stat(self, name):
        return self.w.sub_list.findItems(name, QtCore.Qt.MatchExactly)[0]

    def click_stat(self, name):
        view = self.w.sub_list
        view.scrollToItem(self.stat(name))
        QTest.mouseClick(view.viewport(), QtCore.Qt.LeftButton,
                         pos=view.visualItemRect(self.stat(name)).center())

    def test_select_and_clear_any(self):
        self.assertEqual(self.w.drop_label.text(), "10%")
        self.assertEqual(self.w.run_label.text(), "10.585%")
        self.assertFalse(self.stat("HP").flags() & QtCore.Qt.ItemIsEnabled)
        self.assertTrue(self.stat("HP%").flags() & QtCore.Qt.ItemIsEnabled)
        self.click_stat("CRIT Rate%")
        self.click_stat("CRIT DMG%")
        self.assertEqual(self.w.drop_label.text(), "0.526958%")
        self.w.subcount_combo.setCurrentIndex(1)
        self.assertEqual(self.w.drop_label.text(), "0.343833%")
        self.w.subcount_combo.setCurrentIndex(2)
        self.assertEqual(self.w.drop_label.text(), "0.183125%")
        self.w.set_combo.setCurrentText("Either Set")
        self.assertEqual(self.w.drop_label.text(), "0.36625%")
        self.w.clear_button.click()
        self.assertEqual(self.w.drop_label.text(), "4%")

    def test_change_main_and_selection_limit(self):
        self.w.piece_combo.setCurrentText("Circlet of Logos")
        self.click_stat("CRIT Rate%")
        self.click_stat("CRIT DMG%")
        self.w.main_stat_combo.setCurrentText("CRIT Rate%")
        self.assertFalse(self.stat("CRIT Rate%").isSelected())
        self.assertTrue(self.stat("CRIT DMG%").isSelected())
        for s in ["ATK", "ATK%", "DEF"]:
            self.click_stat(s)
        self.assertFalse(self.stat("HP%").flags() & QtCore.Qt.ItemIsEnabled)
        self.w.subcount_combo.setCurrentIndex(1)
        self.assertEqual(self.w.drop_label.text(), "0%")
        self.assertEqual(self.w.expected_runs_label.text(), "—")
        self.click_stat("DEF")
        self.assertNotEqual(self.w.drop_label.text(), "0%")

    def test_farm_inputs_update_immediately(self):
        self.w.piece_combo.setCurrentText("Goblet of Eonothem")
        self.w.main_stat_combo.setCurrentText("Elemental Mastery")
        self.assertEqual(self.w.result_label.text(), "23.399328%")
        self.assertEqual(self.w.expected_days_label.text(), "41.74 days")
        self.assertEqual(self.w.cost_label.text(), "2,000 Resin")
        self.w.runs_spin.setValue(0)
        self.assertEqual(self.w.result_label.text(), "0%")
        self.w.daily_resin_spin.setValue(90)
        self.w.runs_spin.setValue(9)
        self.assertEqual(self.w.time_label.text(), "2.00 days")
        self.assertEqual(self.w.expected_days_label.text(), "83.48 days")
        self.w.runs_spin.setValue(self.w.runs_spin.maximum())
        self.assertEqual(self.w.result_label.text(), ">99.999999%")

    def test_bundled_reference_in_dark_mode(self):
        self.w.darkmode_checkbox.click()
        contents = []

        def read_document():
            dialog = self.app.activeModalWidget()
            browser = dialog.findChild(QtWidgets.QTextBrowser)
            contents.append(browser.toHtml())
            dialog.reject()

        QtCore.QTimer.singleShot(0, read_document)
        self.w.sources_button.click()
        self.assertIn("keqingmains.com", contents[0])
        self.assertIn("support.hoyoverse.com", contents[0])
        self.assertIn("Worked checks", contents[0])
