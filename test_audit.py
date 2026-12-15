import unittest, tempfile, zipfile
from audit import Path, compare, reports
class Check(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        self.d=self.p/'dest'
        self.d.mkdir()
        (self.d/'renamed.jpg').write_bytes(b'abc')
        self.s=self.p/'src'
        self.s.mkdir()
    def test_same_path_size(self):
        for i,v in enumerate([b'abc',b'xyz']):
            with zipfile.ZipFile(self.s/f'{i}.zip','w') as z:
                z.writestr('album/img.jpg',v)
        self.assertEqual([r[0] for r in compare([self.s],self.d)],['Matched','Unmatched'])
    def test_no_extension(self):
        (self.s/'movie').write_bytes(b'ftypqt')
        self.assertEqual(compare([self.s],self.d)[0][0],'Unmatched')
    def test_damaged(self):
        (self.s/'part.zip').write_bytes(b'broken')
        self.assertEqual(compare([self.s],self.d)[0][0],'Unreadable')
    def test_escape(self):
        with zipfile.ZipFile(self.s/'x.zip','w') as z:
            z.writestr('<script>.jpg', b'abc')
            z.writestr('second.jpg',b'abc')
            z.writestr('meta.json',b'{}')
        out=self.p/'report'
        self.assertEqual(reports(compare([self.s],self.d),out),{'Matched':1,'Repeated match':1,'Sidecar':1})
        self.assertNotIn('<script>',(out/'audit.html').read_text(encoding='utf8'))
    def test_overlap(self):
        with self.assertRaises(ValueError): compare([self.p],self.d)
    def test_absent_twice(self):
        for name in ['a','b']: (self.s/name).write_bytes(b'xyz')
        self.assertEqual([r[0] for r in compare([self.s],self.d)],['Unmatched']*2)
