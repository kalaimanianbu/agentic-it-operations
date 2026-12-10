import unittest,tempfile
from pathlib import Path
import app
class WorkflowTest(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            old=app.DB; app.DB=Path(d)/'test.db'
            try:
                app.init(); i=app.create('VPN outage','All users blocked'); app.review(i,'Approved')
                with app.connect() as c:
                    row=c.execute('SELECT * FROM incidents').fetchone(); self.assertEqual((row['category'],row['priority'],row['status']),('Network','P1','Approved')); self.assertEqual(c.execute('SELECT count(*) FROM audit').fetchone()[0],5)
                with self.assertRaises(ValueError): app.review(i,'Rejected')
                with self.assertRaises(ValueError): app.create('','')
            finally: app.DB=old
    def test_connection_closed(self):
        with tempfile.TemporaryDirectory() as d:
            old = app.DB; app.DB = Path(d) / "test.db"
            try:
                with app.connect() as c:
                    c.execute("SELECT 1")
                with self.assertRaises(app.sqlite3.ProgrammingError):
                    c.execute("SELECT 1")
                with self.assertRaises(ValueError):
                    with app.connect() as failed:
                        raise ValueError("test rollback")
                with self.assertRaises(app.sqlite3.ProgrammingError):
                    failed.execute("SELECT 1")
            finally:
                app.DB = old
    def test_identity(self):
        self.assertEqual(app.classify('Password reset: application login error'), 'Identity & Access Management')
        self.assertEqual(app.prioritize('Password reset for one user', 'Identity & Access Management'), 'P3')
    def test_rejection_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            old=app.DB; app.DB=Path(d)/'test.db'
            try:
                app.init(); i=app.create('Password reset','One user needs help'); app.review(i,'Rejected'); app.init()
                with app.connect() as c:
                    self.assertEqual(c.execute('SELECT status FROM incidents WHERE id=?',(i,)).fetchone()[0],'Rejected')
                    self.assertEqual(c.execute('SELECT count(*) FROM audit WHERE incident_id=?',(i,)).fetchone()[0],5)
            finally: app.DB=old
    def test_http_query(self):
        import threading, urllib.request
        with tempfile.TemporaryDirectory() as d:
            old=app.DB; app.DB=Path(d)/'test.db'; app.init()
            server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            thread=threading.Thread(target=server.serve_forever); thread.start()
            try:
                for path in ('/?test=1','/api/state?test=1'):
                    with urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}'+path) as r: self.assertEqual(r.status,200)
            finally:
                server.shutdown(); thread.join(); server.server_close(); app.DB=old
if __name__=='__main__': unittest.main()
