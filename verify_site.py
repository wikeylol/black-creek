"""Check the deployed file set, project-relative URLs and HTML fragments."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, f"Duplicate anchor: {attrs['id']}"
            self.ids.add(attrs['id'])
        for key in ('href', 'src'):
            if key in attrs:
                self.links.append(attrs[key])


def main():
    root = (Path(__file__).parent / 'dist').resolve()
    pages = {p.resolve(): Page(p.read_text(encoding='utf-8'))
             for p in root.rglob('*.html')}
    assert (root / 'index.html') in pages, 'Missing home page'
    count = 0
    for path, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            assert not url.path.startswith('/'), f'Root-relative URL breaks project Pages: {link}'
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            assert target.is_relative_to(root), f'Link escapes site: {link}'
            assert target.is_file(), f'Missing site file: {link}'
            if url.fragment and target in pages:
                assert unquote(url.fragment) in pages[target].ids, f'Missing anchor: {link}'
            count += 1
    # The image screen constructs its URL in JavaScript, so verify the whole gallery too.
    import json
    source = Path(__file__).parent
    for folder in ('illustrations', 'photos', 'maps'):
        for asset in (source / 'assets' / folder).iterdir():
            if asset.suffix.lower() in ('.png', '.jpg', '.jpeg', '.svg'):
                assert (root / 'assets' / folder / asset.name).is_file(), asset.name
    for photo in json.loads((root / 'assets/photos/manifest.json').read_text(encoding='utf-8')):
        assert (root / photo['file']).is_file(), photo['file']
    for excluded in ('.git', '.github', 'tmp', 'AGENTS.md', 'КОНТЕКСТ_РЕШЕНИЙ.md', 'ПЕРЕПИСКА_ПОЛНАЯ.md'):
        assert not (root / excluded).exists(), f'Unexpected site content: {excluded}'
    print(f'Site OK: {len(pages)} HTML pages, {count} local links, all gallery assets present.')


if __name__ == '__main__':
    main()
