"""Offline checks for WEB286/3. Never fetch a page in this suite."""
import unittest
from reader import reduce_page, Problem

BASE = 'https://example.org/dir/index.html'

def page(source):
    body = reduce_page(source.encode(), 'text/html', 'utf8', BASE)
    fields, text = body.split(b'\r\n\r\n', 1)
    return fields.decode('ascii').split('\r\n'), text.decode('cp1252')

class Navigation(unittest.TestCase):
    def test_links(self):
        meta, text = page('<a href="../one">Hola</a><a href="/one#x">Otra vez</a>')
        self.assertEqual(meta, ['WEB3', 'L https://example.org/one'])
        self.assertEqual(text.count('[1]'), 2)

    def test_unsupported_links(self):
        for url in ['#local', 'javascript:x', 'file:///a', 'http://example.org',
                    'https://user@example.org/', 'https://example.org:8443']:
            self.assertEqual(page('<a href="'+url+'">texto</a>')[0], ['WEB3'])

    def test_bounds(self):
        meta, text = page(''.join('<a href="/%d">p</a>' % i for i in range(100)) + 'ñ'*10000)
        self.assertEqual(len(meta), 33)
        self.assertTrue(text.endswith('[Vista parcial]'))
        self.assertLessEqual(len('\r\n'.join(meta)) + 4 + len(text), 7800)

    def test_search(self):
        meta, _ = page('Buscar<form action="../" method="GET"><input type="search" name="s"></form>')
        self.assertEqual(meta, ['WEB3', 'F https://example.org/?s='])

    def test_skip_forms(self):
        for extra in ['<input type=password>', '<input type=hidden>', '<select></select>',
                      '<input name=s>', '<textarea></textarea>']:
            self.assertEqual(page('x<form><input name=q>'+extra+'</form>')[0], ['WEB3'])
        for attr in ['method="post"', 'action="https://elsewhere.example/"']:
            self.assertEqual(page('x<form '+attr+'><input name=q></form>')[0], ['WEB3'])

    def test_plain_text(self):
        body = reduce_page(b'text\x00<a href="/">link</a>', 'text/plain', None, BASE)
        self.assertEqual(body, b'WEB3\r\n\r\ntext <a href="/">link</a>')

    def test_js_only(self):
        with self.assertRaises(Problem):
            page('<title>Test</title><script>text</script>')
