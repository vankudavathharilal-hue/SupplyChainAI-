"""Streamlit integration check, skipped only if Streamlit is unavailable."""
import importlib.util
import unittest
from pathlib import Path

@unittest.skipUnless(importlib.util.find_spec("streamlit"),"Streamlit unavailable")
class AppTests(unittest.TestCase):
    def test_app_and_scenario(self):
        from streamlit.testing.v1 import AppTest
        root=Path(__file__).resolve().parents[1]
        app=AppTest.from_file(str(root/"app.py"),default_timeout=60).run()
        self.assertFalse(app.exception, [str(e) for e in app.exception])
        self.assertTrue(any(m.label=="Demand units" for m in app.metric))
        button=next(b for b in app.button if b.label=="Run scenario")
        button.click().run()
        self.assertFalse(app.exception,[str(e) for e in app.exception])
        self.assertTrue(any(m.label=="Forecast (units)" for m in app.metric))
