PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS penerima (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_penerima TEXT NOT NULL UNIQUE,
    nama TEXT NOT NULL,
    no_hp TEXT,
    alamat TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS akun (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('PETUGAS', 'PENERIMA')),
    penerima_id INTEGER UNIQUE,
    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
    harus_ganti_password INTEGER NOT NULL DEFAULT 1 CHECK (harus_ganti_password IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (penerima_id) REFERENCES penerima(id),
    CHECK (
        (role = 'PETUGAS' AND penerima_id IS NULL)
        OR (role = 'PENERIMA' AND penerima_id IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS barang_bantuan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_barang TEXT NOT NULL UNIQUE,
    nama TEXT NOT NULL,
    kategori TEXT NOT NULL CHECK (kategori IN ('MAKANAN', 'PAKAIAN', 'BARANG_RAPUH', 'LAINNYA')),
    satuan TEXT NOT NULL,
    stok INTEGER NOT NULL DEFAULT 0 CHECK (stok >= 0),
    berat_satuan REAL NOT NULL CHECK (berat_satuan >= 0),
    aktif INTEGER NOT NULL DEFAULT 1 CHECK (aktif IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detail_makanan (
    barang_id INTEGER PRIMARY KEY,
    tanggal_kedaluwarsa TEXT NOT NULL,
    FOREIGN KEY (barang_id) REFERENCES barang_bantuan(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS detail_pakaian (
    barang_id INTEGER PRIMARY KEY,
    ukuran TEXT NOT NULL,
    FOREIGN KEY (barang_id) REFERENCES barang_bantuan(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS detail_barang_rapuh (
    barang_id INTEGER PRIMARY KEY,
    wajib_pelindung INTEGER NOT NULL DEFAULT 1 CHECK (wajib_pelindung IN (0, 1)),
    FOREIGN KEY (barang_id) REFERENCES barang_bantuan(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kebutuhan_penerima (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    penerima_id INTEGER NOT NULL,
    barang_id INTEGER,
    nama_kebutuhan TEXT NOT NULL,
    jumlah REAL NOT NULL CHECK (jumlah > 0),
    satuan TEXT NOT NULL,
    catatan TEXT,
    FOREIGN KEY (penerima_id) REFERENCES penerima(id),
    FOREIGN KEY (barang_id) REFERENCES barang_bantuan(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS paket_bantuan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_paket TEXT NOT NULL UNIQUE,
    penerima_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'MENUNGGU_DIPROSES'
        CHECK (status IN ('MENUNGGU_DIPROSES', 'SEDANG_DISIAPKAN', 'SIAP_DIAMBIL', 'SUDAH_DITERIMA')),
    batas_berat REAL CHECK (batas_berat IS NULL OR batas_berat > 0),
    total_berat REAL NOT NULL DEFAULT 0 CHECK (total_berat >= 0),
    isi_terkunci INTEGER NOT NULL DEFAULT 0 CHECK (isi_terkunci IN (0, 1)),
    stok_dikurangi INTEGER NOT NULL DEFAULT 0 CHECK (stok_dikurangi IN (0, 1)),
    lokasi_ambil TEXT,
    waktu_ambil TEXT,
    dibuat_oleh INTEGER NOT NULL,
    dikonfirmasi_oleh INTEGER,
    diserahkan_oleh INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TEXT,
    received_at TEXT,
    FOREIGN KEY (penerima_id) REFERENCES penerima(id),
    FOREIGN KEY (dibuat_oleh) REFERENCES akun(id),
    FOREIGN KEY (dikonfirmasi_oleh) REFERENCES akun(id),
    FOREIGN KEY (diserahkan_oleh) REFERENCES akun(id)
);

CREATE TABLE IF NOT EXISTS item_paket (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paket_id INTEGER NOT NULL,
    barang_id INTEGER NOT NULL,
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    pelindung INTEGER NOT NULL DEFAULT 0 CHECK (pelindung IN (0, 1)),
    berat_pelindung REAL NOT NULL DEFAULT 0 CHECK (berat_pelindung >= 0),
    FOREIGN KEY (paket_id) REFERENCES paket_bantuan(id) ON DELETE CASCADE,
    FOREIGN KEY (barang_id) REFERENCES barang_bantuan(id),
    UNIQUE (paket_id, barang_id)
);

CREATE TABLE IF NOT EXISTS riwayat_paket (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paket_id INTEGER NOT NULL,
    akun_id INTEGER NOT NULL,
    aktivitas TEXT NOT NULL,
    status_sebelum TEXT,
    status_sesudah TEXT,
    keterangan TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paket_id) REFERENCES paket_bantuan(id),
    FOREIGN KEY (akun_id) REFERENCES akun(id)
);

CREATE INDEX IF NOT EXISTS idx_paket_penerima ON paket_bantuan(penerima_id);
CREATE INDEX IF NOT EXISTS idx_paket_status ON paket_bantuan(status);
CREATE INDEX IF NOT EXISTS idx_item_paket ON item_paket(paket_id);
CREATE INDEX IF NOT EXISTS idx_riwayat_paket ON riwayat_paket(paket_id);
CREATE INDEX IF NOT EXISTS idx_kebutuhan_penerima ON kebutuhan_penerima(penerima_id);
