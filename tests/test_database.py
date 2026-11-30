import os, sys, tempfile, unittest
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from library.database import Database

class DatabaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(os.path.join(self.tmp.name,"test.db"))
        self.db.save_book("isbn-1","Тестовая книга","Автор Тестов",2020,"Роман",2)
        self.reader=self.db.add_reader("Иван Иванов","123")
    def tearDown(self): self.tmp.cleanup()
    def test_issue_decreases_available_and_return_restores(self):
        loan=self.db.issue(self.reader,"isbn-1")
        self.assertEqual(self.db.list_books()[0]["available_copies"],1)
        self.db.return_loan(loan)
        self.assertEqual(self.db.list_books()[0]["available_copies"],2)
    def test_limit_five_active_loans(self):
        for i in range(5):
            isbn=f"batch-{i}"
            self.db.save_book(isbn,f"Книга {i}",f"Автор {i}",2020,"Роман",1)
            self.db.issue(self.reader,isbn)
        self.db.save_book("batch-6","Шестая","Автор 6",2020,"Роман",1)
        with self.assertRaises(ValueError): self.db.issue(self.reader,"batch-6")
    def test_renew_once(self):
        loan=self.db.issue(self.reader,"isbn-1")
        self.db.renew(loan)
        with self.assertRaises(ValueError): self.db.renew(loan)
    def test_blocked_reader_cannot_borrow(self):
        self.db.toggle_reader(self.reader)
        with self.assertRaises(ValueError): self.db.issue(self.reader,"isbn-1")
if __name__=="__main__": unittest.main()
