"""Compile the visual editor for the Pi and, optionally, an offline HTML file."""
import gzip
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent


def build(standalone=None):
    def source(name):
        return (here / name).read_text(encoding='utf8')
    styles = ['hub.css', 'photos.css', 'editions.css']
    scripts = ['sharing.js', 'photos.js', 'editions.js', 'hub.js']
    html = source('layout.html').replace('/* HUB CSS */', '\n'.join(map(source, styles)), 1)
    js = source('visual.js').replace('/* HUB JS */', '\n'.join(map(source, scripts)), 1)
    # The built-in artwork is trusted source, never a project setting or a DOM
    # override. Ship it once in the script, including in editable HTML exports.
    tag = '<script id="dataset" type="application/json">'
    before, data = html.split(tag)
    atlas, after = data.split('</script>', 1)
    json.loads(atlas)
    html = before + after
    marker = "/* BUILT_IN_ATLAS */'{}'"
    assert js.count(marker) == 1
    js = js.replace(marker, json.dumps(atlas, ensure_ascii=False).replace('<', '\\u003c'))
    assert html.count('<script src="/editor.js"></script>') == 1 and '</script' not in js.lower()
    for name, content in [('index.html',html), ('editor.js',js)]:
        data = content.encode('utf8')
        (here / name).write_bytes(data)
        (here / (name+'.gz')).write_bytes(gzip.compress(data, compresslevel=3, mtime=0))
    if standalone:
        Path(standalone).write_text(html.replace('<script src="/editor.js"></script>', '<script>'+js+'</script>'), encoding='utf8')


if __name__ == '__main__':
    build(*sys.argv[1:])
