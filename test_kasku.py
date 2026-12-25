import os
import tempfile
import unittest

from kasku import (
    add_transaction,
    connect_db,
    format_rupiah,
    format_summary,
    list_transactions,
    main,
    monthly_summary,
)


class TestKasku(unittest.TestCase):
    def setUp(self):
        self.conn = connect_db(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_add_and_list(self):
        add_transaction(self.conn, "masuk", "Gaji", 5000000, "gaji pokok", "2026-12-01")
        add_transaction(self.conn, "keluar", "Makan", 50000, "soto", "2026-12-02")
        add_transaction(self.conn, "keluar", "Makan", 25000, "kopi", "2026-11-28")

        dec = list_transactions(self.conn, "2026-12")
        self.assertEqual(len(dec), 2)
        self.assertEqual(len(list_transactions(self.conn)), 3)

    def test_monthly_summary(self):
        add_transaction(self.conn, "masuk", "gaji", 5000000, tanggal="2026-12-01")
        add_transaction(self.conn, "keluar", "makan", 100000, tanggal="2026-12-02")
        add_transaction(self.conn, "keluar", "makan", 50000, tanggal="2026-12-03")
        add_transaction(self.conn, "keluar", "transport", 75000, tanggal="2026-12-04")
        add_transaction(self.conn, "keluar", "makan", 20000, tanggal="2026-11-10")

        s = monthly_summary(self.conn, "2026-12")
        self.assertEqual(s["total_masuk"], 5000000)
        self.assertEqual(s["total_keluar"], 225000)
        self.assertEqual(s["saldo"], 4775000)
        self.assertIn("Rp4.775.000", format_summary(s))

    def test_validation(self):
        with self.assertRaises(ValueError):
            add_transaction(self.conn, "bonus", "gaji", 1000)
        with self.assertRaises(ValueError):
            add_transaction(self.conn, "keluar", "makan", 0)
        with self.assertRaises(ValueError):
            add_transaction(self.conn, "keluar", "   ", 1000)

    def test_cli_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "test.db")
            self.assertEqual(main(["--db", db, "tambah", "masuk", "gaji", "1000000", "-t", "2026-12-01"]), 0)
            self.assertEqual(main(["--db", db, "tambah", "keluar", "makan", "50000", "-t", "2026-12-02"]), 0)
            self.assertEqual(main(["--db", db, "rekap", "-b", "2026-12"]), 0)
            self.assertEqual(format_rupiah(-15000), "-Rp15.000")


if __name__ == "__main__":
    unittest.main()
