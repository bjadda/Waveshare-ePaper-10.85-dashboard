"""Compile the visual editor for the Pi and, optionally, an offline HTML file."""
import gzip
from pathlib import Path
import sys

here = Path(__file__).resolve().parent


def build(standalone=None):
    def source(name):
        return (here / name).read_text(encoding='utf8')
    html = source('layout.html').replace('/* HUB CSS */', source('hub.css'), 1)
    js = source('visual.js').replace('/* HUB JS */', source('sharing.js')+'\n'+source('hub.js'), 1)
    assert html.count('<script src="/editor.js"></script>') == 1 and '</script' not in js.lower()
    for name, content in [('index.html',html), ('editor.js',js)]:
        data = content.encode('utf8')
        (here / name).write_bytes(data)
        (here / (name+'.gz')).write_bytes(gzip.compress(data, compresslevel=3, mtime=0))
    if standalone:
        Path(standalone).write_text(html.replace('<script src="/editor.js"></script>', '<script>'+js+'</script>'), encoding='utf8')


if __name__ == '__main__':
    build(*sys.argv[1:])
