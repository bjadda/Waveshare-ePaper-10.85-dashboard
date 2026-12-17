"""Keep public examples independent of device configuration and active accounts."""
import base64
import io
import json
import re
import unittest

from PIL import Image

from tools import build_demo as demo


class DemoGalleryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page = demo.LAYOUT.read_text(encoding="utf-8")
        cls.data = json.loads(page.split(demo.TAG)[1].split("</script>")[0])

    def test_editor_and_native_examples_stay_together(self):
        fixture, _, fields, _ = demo.example()
        self.assertEqual(fixture, self.data["demo"])
        self.assertEqual(set(self.data["demo"]), {"time","currency","values","events","prices"})
        self.assertEqual(self.data["demo"]["values"]["repo"].split("/")[0], "example")
        self.assertEqual(fields["p1pct"]["device"], "Printer 1")
        self.assertEqual(fields["p2pct"]["device"], "Printer 2")
        native = demo.ink_render.CATALOG["templates"]
        self.assertEqual(set(self.data["profiles"]), set(native))
        self.assertEqual(set(self.data["thumbs"]), set(native))
        for key in native:
            with self.subTest(dashboard=key):
                self.assertEqual(self.data["profiles"][key]["tiles"], native[key])
                raw = base64.b64decode(self.data["thumbs"][key], validate=True)
                with Image.open(io.BytesIO(raw)) as frame:
                    self.assertEqual(frame.size, (1360,480))
                    self.assertEqual(frame.mode, "1")
                    self.assertFalse(frame.info, "Strip metadata from public examples")
                    frame.verify()

    def test_example_geometry_uses_field_ids(self):
        known = set(demo.hub_sources.catalog()) | {"time", "dateFull", "dateLong"}
        found = set()
        for rows in list(self.data["texts"].values()) + [list(self.data["heads"].values())]:
            for text, *_ in rows:
                self.assertNotRegex(text, r"\d+\s*(°C|kW|ppm|%|km)\b")
                found.update(re.findall(r"\{(\w+)\}", text))
        self.assertLessEqual(found, known)
        self.assertTrue({"grid","charge","living","p1pct","p2pct"} <= found)
        for rows in self.data["steps"].values():
            for row in rows:
                self.assertIn(row[4], {"charge","print1","print2"})
