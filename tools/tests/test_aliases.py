"""A key that an alias file gives twice is an error for every reader of alias files."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import addrcheck
import match
import modules
import ownership


class DuplicateKeys(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='aliases-'))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = self.dir / 'alias.json'
        self.path.write_text('{"U.F":"A","U.G":"C","U.F":"B"}')

    def test_every_reader_refuses(self):
        named = r'U\.F appears twice in .*alias\.json'
        with mock.patch.object(modules, '_list_alias_paths', return_value=[self.path]):
            for read in (lambda: modules.load_aliases(self.path), lambda: modules.alias_paths('fixture'),
                         lambda: ownership._alias_map.__wrapped__('fixture'),
                         lambda: addrcheck.Inputs(['--alias', str(self.path), 'a', 'b', 'c', 'd'])):
                with self.assertRaisesRegex(ValueError, named):
                    read()
        with mock.patch('sys.argv', ['match.py', '--alias', str(self.path), 'a', 'b', 'c', 'd']), \
                self.assertRaisesRegex(ValueError, named):
            match.main()

    def test_part_slices_come_from_the_selected_source(self):
        aliases = self.dir / 'AoWEPACK' / 'aliases'
        aliases.mkdir(parents=True)
        for name, text in (('P3.json', '{}'), ('P3a.json', '{"FUN_1": "Slice"}'), ('P2.json', '{}')):
            (aliases / name).write_text(text)
        with modules.using_source(self.dir):
            self.assertEqual(['P3.json', 'P3a.json'], [p.name for p in modules.alias_paths('P3')])
            self.assertEqual(['P2.json'], [p.name for p in modules.alias_paths('P2')])

    def test_across_two_files_and_without_duplicates(self):
        other = self.dir / 'other.json'
        self.path.write_text('{"U.F":"A"}')
        other.write_text('{"U.G":"A"}')
        with mock.patch.object(modules, '_list_alias_paths', return_value=[self.path, other]):
            self.assertEqual(modules.alias_paths('fixture'), [self.path, other])
            other.write_text('{"U.F":"B"}')
            with self.assertRaisesRegex(ValueError, 'overrides'):
                modules.alias_paths('fixture')
        other.write_text(json.dumps(['U.F']))
        with self.assertRaisesRegex(ValueError, 'not an object'):
            modules.load_aliases(other)


if __name__ == '__main__':
    unittest.main()
