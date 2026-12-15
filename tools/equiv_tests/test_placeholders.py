"""A build inventory reads the tree that was compiled, and records repo paths."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import modules
import placeholders


class PlaceholderSourceTests(unittest.TestCase):
    def test_build_tree_path_is_recorded_as_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'src' / 'src' / 'delphi3' / 'AbilityP' / 'UnitAb.pas'
            path.parent.mkdir(parents=True)
            path.write_text('unit UnitAb;', encoding='latin1')
            with modules.using_source(path.parents[1]):
                self.assertEqual('src/delphi3/AbilityP/UnitAb.pas', placeholders._rel(path))
        live = modules.ROOT / 'src' / 'delphi3' / 'AbilityP' / 'UnitAb.pas'
        self.assertEqual('src/delphi3/AbilityP/UnitAb.pas', placeholders._rel(live))

    def test_inventory_reads_aliases_from_the_build_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'src' / 'src' / 'delphi3'
            alias = root / 'Gfxepack' / 'match-aliases.json'
            alias.parent.mkdir(parents=True)
            alias.write_text(json.dumps({'FUN_1': 'FromBuild'}), encoding='utf-8')
            host = Path(tmp) / 'hosts' / 'Gfxepack'
            host.mkdir(parents=True)
            (host / 'matchtest.exe').write_bytes(b'')
            (host / 'matchtest.map').write_text('', encoding='latin1')
            seen = {}

            def stop(name, exe, map_path):
                seen['source'] = str(modules.SOURCE)
                seen['text'] = modules.alias_paths(name)[0].read_text(encoding='utf-8')
                raise FileNotFoundError('stop')

            with patch('placeholders.modules.match_argv', stop):
                with self.assertRaises(FileNotFoundError):
                    placeholders.inventory(tmp)
            self.assertIn('FromBuild', seen['text'])
            self.assertEqual(Path(seen['source']).resolve(), root.resolve())

    def test_rel_follows_the_source_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'tree' / 'src' / 'delphi3'
            path = root / 'AbilityP' / 'UnitAb.pas'
            path.parent.mkdir(parents=True)
            path.write_text('unit UnitAb;', encoding='latin1')
            with modules.using_source(root):
                self.assertEqual('src/delphi3/AbilityP/UnitAb.pas', placeholders._rel(path))

    def test_part_slices_resolve_under_using_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            aliases = Path(tmp) / 'AoWEPACK' / 'aliases'
            aliases.mkdir(parents=True)
            (aliases / 'P3.json').write_text('{}', encoding='utf-8')
            (aliases / 'P3a.json').write_text('{"FUN_1": "Slice"}', encoding='utf-8')
            (aliases / 'P2.json').write_text('{}', encoding='utf-8')
            with modules.using_source(tmp):
                self.assertEqual(['P3.json', 'P3a.json'], [p.name for p in modules.alias_paths('P3')])
                self.assertEqual(['P2.json'], [p.name for p in modules.alias_paths('P2')])


if __name__ == '__main__':
    unittest.main()
