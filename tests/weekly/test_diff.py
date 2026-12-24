import json
import runpy
import unittest
from pathlib import Path

diff = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'tools/robloxdocs/diff-api-dumps.py'))


class VisibilityTests(unittest.TestCase):
    def test_visibility_survives_json(self):
        private = 'RobloxSecurity'
        for before, after, expected in [
            (None, ('None', private), True),
            (None, (private, 'None'), True),
            (('None', private), None, True),
            (('None', private), (private, private), True),
            ((private, private), (private, 'None'), True),
            ((private, private), ('RobloxScriptSecurity', private), False),
            (None, (private, private), False),
        ]:
            def dump(pair):
                members = [] if pair is None else [
                    dict(Name='Presence', MemberType='Property', Security=dict(zip(('Read', 'Write'), pair)))
                ]
                return dict(Classes=[dict(Name='Player', Members=members)], Enums=[])

            with self.subTest(before=before, after=after):
                event, = diff['diff'](dump(before), dump(after))
                for e in (event, json.loads(json.dumps(event))):
                    self.assertEqual(diff['developer_visible'](e), expected)
