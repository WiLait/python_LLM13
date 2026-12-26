from scripts.geo_audit import *
import unittest,tempfile

class Cases(unittest.TestCase):
    def setUp(self):
        self.row=dict(zip(FIELDS,["N01","brand","A","1","ok","1","1","2","0","0"]))
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file=Path(tmp.name)/"responses.csv"

    def test_summary(self):
        save(self.file,FIELDS,[self.row,dict(self.row,system="B")])
        rows=list(summarize(list(read(self.file))))
        save(self.file.parent/"summary.csv",rows[0].keys(),rows)
        self.assertEqual(sum(r["intent"]=="ИТОГО" for r in rows),2)

    def test_header(self):
        save(self.file,FIELDS[1:],[])
        with self.assertRaisesRegex(ValueError,"query_id"):list(read(self.file))

    def test_duplicate(self):
        save(self.file,FIELDS,[self.row]*2)
        with self.assertRaisesRegex(ValueError,"Дубликат"):list(read(self.file))

    def test_unavailable(self):
        save(self.file,FIELDS,[self.row,dict(self.row,run="2",status="unavailable")])
        r=next(summarize(list(read(self.file))))
        self.assertEqual((r["attempts"],r["ok"],r["completion_pct"]),(2,1,50))

    def test_empty(self):
        save(self.file,FIELDS,[dict(self.row,status="error")])
        self.assertEqual(next(summarize(list(read(self.file))))["mention_pct"],"н/д")
