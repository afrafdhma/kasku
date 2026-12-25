#!/usr/bin/env python3
"""kasku - pencatat keuangan pribadi di terminal berbasis SQLite."""

import argparse
import sqlite3
import sys
from datetime import date
from typing import Dict, List, Optional, Tuple


SCHEMA = """
CREATE TABLE IF NOT EXISTS transaksi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tanggal TEXT NOT NULL,
    jenis TEXT NOT NULL CHECK(jenis IN ('masuk', 'keluar')),
    kategori TEXT NOT NULL,
    jumlah INTEGER NOT NULL CHECK(jumlah > 0),
    catatan TEXT DEFAULT ''
);
"""


def connect_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    conn.commit()
    return conn


def add_transaction(
    conn: sqlite3.Connection,
    jenis: str,
    kategori: str,
    jumlah: int,
    catatan: str = "",
    tanggal: Optional[str] = None,
) -> int:
    if jenis not in ("masuk", "keluar"):
        raise ValueError("jenis harus 'masuk' atau 'keluar'")
    if jumlah <= 0:
        raise ValueError("jumlah harus lebih dari 0")
    kategori = kategori.strip().lower()
    if not kategori:
        raise ValueError("kategori tidak boleh kosong")
    tgl = tanggal or date.today().isoformat()
    cur = conn.execute(
        "INSERT INTO transaksi (tanggal, jenis, kategori, jumlah, catatan) VALUES (?, ?, ?, ?, ?)",
        (tgl, jenis, kategori, int(jumlah), catatan.strip()),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_transactions(conn: sqlite3.Connection, bulan: Optional[str] = None) -> List[Dict]:
    if bulan:
        rows = conn.execute(
            "SELECT * FROM transaksi WHERE tanggal LIKE ? ORDER BY tanggal DESC, id DESC",
            (f"{bulan}%",),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM transaksi ORDER BY tanggal DESC, id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def monthly_summary(conn: sqlite3.Connection, bulan: str) -> Dict:
    rows = conn.execute(
        """
        SELECT jenis, kategori, SUM(jumlah) AS total
        FROM transaksi
        WHERE tanggal LIKE ?
        GROUP BY jenis, kategori
        ORDER BY jenis, total DESC
        """,
        (f"{bulan}%",),
    ).fetchall()

    total_masuk = 0
    total_keluar = 0
    per_kategori: List[Dict] = []
    for r in rows:
        item = {"jenis": r["jenis"], "kategori": r["kategori"], "total": int(r["total"])}
        per_kategori.append(item)
        if r["jenis"] == "masuk":
            total_masuk += item["total"]
        else:
            total_keluar += item["total"]

    return {
        "bulan": bulan,
        "total_masuk": total_masuk,
        "total_keluar": total_keluar,
        "saldo": total_masuk - total_keluar,
        "per_kategori": per_kategori,
    }


def format_rupiah(n: int) -> str:
    sign = "-" if n < 0 else ""
    s = f"{abs(n):,}".replace(",", ".")
    return f"{sign}Rp{s}"


def format_summary(summary: Dict) -> str:
    lines = [
        f"Rekap Keuangan Bulan {summary['bulan']}",
        "=" * 40,
        f"Total Masuk  : {format_rupiah(summary['total_masuk'])}",
        f"Total Keluar : {format_rupiah(summary['total_keluar'])}",
        f"Saldo        : {format_rupiah(summary['saldo'])}",
        "",
        "Per Kategori:",
    ]
    if not summary["per_kategori"]:
        lines.append("  (belum ada transaksi)")
    else:
        for item in summary["per_kategori"]:
            lines.append(
                f"  [{item['jenis']:<6}] {item['kategori']:<16} {format_rupiah(item['total'])}"
            )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kasku",
        description="Pencatat keuangan pribadi di terminal berbasis SQLite.",
    )
    parser.add_argument("--db", default="kasku.db", help="Path database SQLite (default: kasku.db)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("tambah", help="Tambah transaksi baru")
    p_add.add_argument("jenis", choices=["masuk", "keluar"])
    p_add.add_argument("kategori", help="Nama kategori (misal: makan, gaji, transport)")
    p_add.add_argument("jumlah", type=int, help="Nominal dalam rupiah")
    p_add.add_argument("-c", "--catatan", default="", help="Catatan tambahan")
    p_add.add_argument("-t", "--tanggal", default=None, help="Tanggal YYYY-MM-DD (default: hari ini)")

    p_list = sub.add_parser("daftar", help="Tampilkan daftar transaksi")
    p_list.add_argument("-b", "--bulan", default=None, help="Filter bulan YYYY-MM")

    p_rekap = sub.add_parser("rekap", help="Rekap bulanan per kategori")
    p_rekap.add_argument(
        "-b", "--bulan", default=date.today().strftime("%Y-%m"), help="Bulan YYYY-MM"
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    conn = connect_db(args.db)
    try:
        if args.cmd == "tambah":
            tid = add_transaction(
                conn, args.jenis, args.kategori, args.jumlah, args.catatan, args.tanggal
            )
            print(f"Transaksi #{tid} tersimpan.")
        elif args.cmd == "daftar":
            rows = list_transactions(conn, args.bulan)
            if not rows:
                print("(tidak ada transaksi)")
            for r in rows:
                print(
                    f"#{r['id']} {r['tanggal']} [{r['jenis']:<6}] {r['kategori']:<14} "
                    f"{format_rupiah(r['jumlah']):>14}  {r['catatan']}"
                )
        elif args.cmd == "rekap":
            print(format_summary(monthly_summary(conn, args.bulan)))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
