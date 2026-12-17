"""Profile style inheritance is opt-in and never selects a data source."""
import copy
import unittest
from dashboard import ink_render as ink


def sample():
    layouts = {name:copy.deepcopy(ink.TEMPLATES[name]) for name in ('daylight', 'grove', 'postmark')}
    return dict(layouts=layouts, activeSet='set-1-2', displayAll=dict(mode='theme'),
                sets=[dict(id='set-1-2',label='Day',minutes=5,boards=['daylight','grove'],order=['daylight']),
                      dict(id='set-3-4',label='Snapshots',minutes=10,boards=['postmark'],order=['postmark'])],
                appearances={'daylight':dict(base=ink.THEMES['daylight'],parts={'0':ink.THEMES['grove']})})


class ProfileStyles(unittest.TestCase):
    def test_legacy_copy_capacity_survives_new_stock_layouts(self):
        state = sample()
        state['layouts'] = dict(ink.TEMPLATES)
        for i in range(237):
            state['layouts']['copy-2-' + str(i)] = ink.TEMPLATES['daylight']
        self.assertEqual(len(ink.validate(state)['layouts']), 237 + len(ink.TEMPLATES))
        state['layouts']['copy-2-238'] = ink.TEMPLATES['daylight']
        with self.assertRaises(ValueError):
            ink.validate(state)

    def pixels(self, state, key):
        return ink.render(ink.validate(state), {}, now=1767225600, board=key).tobytes()

    def test_inheritance_includes_unselected_members_without_changing_the_playlist(self):
        original = sample()
        linked = copy.deepcopy(original)
        linked['sets'][0]['profileStyle'] = ink.THEMES['orbit']
        self.assertNotEqual(self.pixels(linked,'grove'),self.pixels(original,'grove'))
        self.assertEqual(self.pixels(linked,'postmark'),self.pixels(original,'postmark'))
        clean = ink.validate(linked)
        self.assertEqual(clean['layouts'],ink.validate(original)['layouts'])
        self.assertEqual(clean['sets'][0]['order'],['daylight'])
        self.assertEqual(clean['sets'][0]['minutes'],5)
        manual = copy.deepcopy(original)
        manual['appearances']['daylight']['base'] = ink.THEMES['orbit']
        self.assertEqual(self.pixels(manual,'daylight'),self.pixels(linked,'daylight'))

    def test_independent_override_and_reset(self):
        state = sample()
        expected = self.pixels(state,'daylight')
        state['sets'][0]['profileStyle'] = ink.THEMES['orbit']
        state['appearances']['daylight']['independent'] = True
        self.assertEqual(self.pixels(state,'daylight'),expected)
        state['appearances']['daylight'].pop('independent')
        self.assertNotEqual(self.pixels(state,'daylight'),expected)

    def test_round_trip_and_reject_invalid_values(self):
        original = ink.validate(sample())
        self.assertEqual(original, ink.validate(original))
        self.assertNotIn('profileStyle',original['sets'][0])
        original['sets'][0]['profileStyle']={'font':999}
        with self.assertRaises(ValueError):
            ink.validate(original)
