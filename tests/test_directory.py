import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('directory', ROOT/'scripts/build_directory.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
VERIFY = Path(os.environ['AILEE_VERIFY'])
COMMIT = '0'*40

class DirectoryTests(unittest.TestCase):
    def test_active_record_qualifies_and_hash_agrees(self):
        record, = module.read_records(ROOT/'listings')
        now = record['body']['issued_at']
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'site'
            result = module.build(ROOT, out, VERIFY, now, COMMIT)
            self.assertEqual(result['active_provider_listings'],1)
            self.assertEqual(result['active_request_listings'],0)
            self.assertEqual(result['public_feed_sha256'],hashlib.sha256((out/'feed.json').read_bytes()).hexdigest())
            self.assertEqual(json.loads((out/'feed.json').read_bytes()), [record])
            self.assertEqual(len(list((out/'issuers').iterdir())),1)
            self.assertFalse(result['funding_verified'])
            self.assertFalse(result['work_authorized'])
    def test_expired_record_disappears(self):
        record, = module.read_records(ROOT/'listings')
        now = record['body']['listing']['entry']['expires_at']
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'site'
            result = module.build(ROOT, out, VERIFY, now, COMMIT)
            self.assertEqual(result['active_provider_listings'],0)
            self.assertEqual(result['expired_or_opted_out'],1)
            self.assertEqual((out/'feed.json').read_bytes(),b'[]\n')
            self.assertEqual(list((out/'issuers').iterdir()),[])
    def test_empty_catalog(self):
        module.verify_records([], VERIFY, 100)
        self.assertEqual(module.active_records([], 100),[])
    def test_duplicate_field_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); (d/'a.json').write_text('{"body":{},"body":{},"signature":""}')
            with self.assertRaises(ValueError): module.read_records(d)
    def test_opt_out_not_active(self):
        record, = module.read_records(ROOT/'listings')
        record['body']['listing']['entry']['opt_in']=False
        self.assertEqual(module.active_records([record],record['body']['issued_at']),[])
    def test_repeat_build_has_same_feed_bytes(self):
        record, = module.read_records(ROOT/'listings')
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a'; b=Path(tmp)/'b'
            module.build(ROOT,a,VERIFY,record['body']['issued_at'],COMMIT)
            module.build(ROOT,b,VERIFY,record['body']['issued_at'],COMMIT)
            self.assertEqual((a/'feed.json').read_bytes(),(b/'feed.json').read_bytes())
            self.assertEqual((a/'status.json').read_bytes(),(b/'status.json').read_bytes())
            with self.assertRaises(ValueError): module.build(ROOT,a,VERIFY,record['body']['issued_at'],COMMIT)
if __name__ == '__main__': unittest.main()
