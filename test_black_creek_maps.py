"""Guard geography and staged disclosure in the player-facing location maps."""
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
NS = {'s': 'http://www.w3.org/2000/svg'}
DOC = (ROOT / 'Блэк-Крик_сценарий.md').read_text(encoding='utf-8-sig')


class MapTests(unittest.TestCase):
    def test_every_map_is_valid_local_and_script_free(self):
        manifest = json.loads((ROOT / 'assets/maps/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest), 14)
        self.assertEqual(len({item['file'] for item in manifest}), 14)
        for item in manifest:
            with self.subTest(file=item['file']):
                self.assertIn(item['file'], DOC)
                tree = ET.parse(ROOT / item['file'])
                self.assertEqual(tree.getroot().get('viewBox'), '0 0 1200 860')
                for node in tree.iter():
                    self.assertNotIn(node.tag.split('}')[-1], ('script', 'foreignObject', 'image'))
                    self.assertFalse(any(key.lower().startswith('on') or key.endswith('href')
                                         for key in node.attrib))

    def test_town_variants_keep_same_streets_and_buildings(self):
        paths, buildings = [], []
        for file in sorted((ROOT / 'assets/maps').glob('town-*.svg')):
            tree = ET.parse(file)
            content = ' '.join(tree.getroot().itertext())
            for street in ('ГЛАВНАЯ УЛИЦА', 'СОСНОВАЯ УЛИЦА', 'ЦЕРКОВНЫЙ ПЕРЕУЛОК'):
                self.assertIn(street, content)
            paths.append([node.get('d') for node in tree.findall('.//s:path', NS)
                          if node.get('class') == 'road'])
            buildings.append([dict(node.attrib) for node in tree.findall('.//s:rect', NS)])
            pins = [node for node in tree.findall('.//s:path', NS) if node.get('class') == 'pin']
            self.assertEqual(len(pins), int(file.name != 'town-overview.svg'))
        self.assertTrue(all(value == paths[0] for value in paths))
        self.assertTrue(all(value == buildings[0] for value in buildings))
        self.assertIn('ровно три улицы', DOC)
        self.assertNotIn('У нас всего две улицы', DOC)

    def test_early_maps_do_not_disclose_caves_or_world_secret(self):
        for file in (ROOT / 'assets/maps').glob('*.svg'):
            content = ' '.join(ET.parse(file).getroot().itertext()).lower()
            for secret in ('шоггот', 'щит', 'тело', 'культ'):
                self.assertNotIn(secret, content)
            if file.name != 'region-caves.svg':
                self.assertNotIn('пещер', content)
                self.assertNotIn('водосброс', content)
            if file.name == 'region-road.svg':
                self.assertNotIn('пикап', content)
        caves = (ROOT / 'assets/maps/region-caves.svg').read_text(encoding='utf-8')
        self.assertIn('600 м', caves)
        self.assertIn('400 м', caves)
        self.assertIn('после их обнаружения', caves)


if __name__ == '__main__':
    unittest.main()
