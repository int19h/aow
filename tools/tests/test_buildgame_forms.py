import unittest
from pathlib import Path

import buildgame


FORMS = Path(__file__).resolve().parents[2] / 'data' / 'forms' / 'AoWEd'
TARGETS = ('HERORESOURCEEDITFORM', 'SIGNEDITFORM', 'UNITRESOURCEEDITFORM')


def original_form(name):
    name = 'T' + name
    for kind, resource, language, data in buildgame.resources(buildgame.GAME / 'AoWEd.exe'):
        if isinstance(resource, str) and resource.upper() == name.upper():
            return data
    raise AssertionError(name)


def without_position(data, wanted_order):
    reader = buildgame.DFMObjectReader(data)
    reader.component()
    positions = [start for start, name, order in reader.objects if order == wanted_order]
    for start in sorted(positions, reverse=True):
        data = data[:start] + data[start + 3:]
    return data


def without_zero_positions(data):
    return without_position(data, 0)


class ZeroChildPositions(unittest.TestCase):
    def test_restores_shipped_payloads(self):
        for name in TARGETS:
            original = original_form(name)
            with self.subTest(name=name):
                converted = without_zero_positions(original)
                restored = buildgame.zero_positioned_dfm(
                    converted, (FORMS / (name.lower() + '.txt')).read_text(encoding='latin1'))
                self.assertEqual(restored, original)

    def test_other_form_payloads_unchanged(self):
        for source in sorted(FORMS.glob('*.txt')):
            with self.subTest(source=source.name):
                original = original_form(source.stem)
                restored = buildgame.zero_positioned_dfm(original, source.read_text(encoding='latin1'))
                self.assertEqual(restored, original)

    def test_object_name_mismatch_rejected(self):
        original = original_form('HERORESOURCEEDITFORM')
        converted = without_zero_positions(original)
        text = (FORMS / 'heroresourceeditform.txt').read_text(encoding='latin1')
        with self.assertRaisesRegex(RuntimeError, 'WrongSheet'):
            buildgame.zero_positioned_dfm(converted, text.replace('GeneralSheet', 'WrongSheet'))

    def test_missing_nonzero_position_rejected(self):
        original = original_form('HERORESOURCEEDITFORM')
        converted = without_position(original, 1)
        text = (FORMS / 'heroresourceeditform.txt').read_text(encoding='latin1')
        with self.assertRaisesRegex(RuntimeError, 'DFM object does not match text'):
            buildgame.zero_positioned_dfm(converted, text)


if __name__ == '__main__':
    unittest.main()
