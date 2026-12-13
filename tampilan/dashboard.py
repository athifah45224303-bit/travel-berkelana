"""Halaman dashboard ringkasan."""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta

import pandas as pd
import streamlit as st

import auth
import components as ui
import database as db
from utils import rupiah, tanggal_indo


def _render_dashboard_owner() -> None:
    ui.page_header(
        "Dashboard Owner",
        "Ringkasan agregat kinerja Berkelana Travel tanpa detail pelanggan atau transaksi.",
    )

    hari_ini = date.today()
    jenis_periode = st.selectbox(
        "Jenis periode",
        ("Bulan berjalan", "Bulan penuh terakhir", "Rentang tanggal khusus"),
        key="jenis_periode_dashboard_owner",
    )
    awal_bulan_ini = hari_ini.replace(day=1)
    awal_bulan_lalu = (awal_bulan_ini - timedelta(days=1)).replace(day=1)

    if jenis_periode == "Bulan berjalan":
        tanggal_dari, tanggal_sampai = awal_bulan_ini, hari_ini
        jumlah_hari_pembanding = min(
            hari_ini.day,
            monthrange(awal_bulan_lalu.year, awal_bulan_lalu.month)[1],
        )
        pembanding_dari = awal_bulan_lalu
        pembanding_sampai = awal_bulan_lalu + timedelta(
            days=jumlah_hari_pembanding - 1
        )
    elif jenis_periode == "Bulan penuh terakhir":
        tanggal_dari = awal_bulan_lalu
        tanggal_sampai = awal_bulan_ini - timedelta(days=1)
        pembanding_sampai = tanggal_dari - timedelta(days=1)
        pembanding_dari = pembanding_sampai.replace(day=1)
    else:
        rentang = st.date_input(
            "Periode dashboard",
            value=(hari_ini - timedelta(days=29), hari_ini),
            format="DD/MM/YYYY",
            key="periode_dashboard_owner",
        )
        if isinstance(rentang, (tuple, list)) and len(rentang) == 2:
            tanggal_dari, tanggal_sampai = rentang
        elif isinstance(rentang, (tuple, list)):
            st.info("Pilih tanggal akhir untuk menerapkan filter periode.")
            return
        else:
            tanggal_dari = tanggal_sampai = rentang

        jumlah_hari = (tanggal_sampai - tanggal_dari).days + 1
        pembanding_sampai = tanggal_dari - timedelta(days=1)
        pembanding_dari = pembanding_sampai - timedelta(days=jumlah_hari - 1)

    if tanggal_sampai < tanggal_dari:
        st.error("Tanggal akhir periode tidak boleh sebelum tanggal awal.")
        return
    jumlah_hari = (tanggal_sampai - tanggal_dari).days + 1

    periode = db.ringkasan_periode(tanggal_dari, tanggal_sampai)
    pembanding = db.ringkasan_periode(pembanding_dari, pembanding_sampai)

    def perubahan(nilai_sekarang: int, nilai_lama: int) -> str:
        if nilai_lama == 0:
            return "Pembanding periode sebelumnya nol"
        persentase = ((nilai_sekarang - nilai_lama) / nilai_lama) * 100
        tanda = "+" if persentase >= 0 else ""
        return f"{tanda}{persentase:.1f}% dibanding periode sebelumnya"

    ui.judul_bagian(
        "KPI periode",
        f"{tanggal_indo(tanggal_dari.isoformat())} s.d. "
        f"{tanggal_indo(tanggal_sampai.isoformat())} · "
        f"{jumlah_hari} hari",
    )
    kolom_periode = st.columns(3)
    with kolom_periode[0]:
        ui.metrik(
            "Transaksi aktif",
            f"{periode['jumlah_transaksi']}",
            perubahan(periode["jumlah_transaksi"], pembanding["jumlah_transaksi"]),
        )
    with kolom_periode[1]:
        ui.metrik(
            "Tiket terjual",
            f"{periode['jumlah_tiket']}",
            perubahan(periode["jumlah_tiket"], pembanding["jumlah_tiket"]),
        )
    with kolom_periode[2]:
        ui.metrik(
            "Pendapatan",
            rupiah(periode["pendapatan"]),
            perubahan(periode["pendapatan"], pembanding["pendapatan"]),
            aksen=True,
        )

    ringkasan = db.ringkasan_dashboard()
    metrik = [
        ("Pelanggan terdaftar", ringkasan["total_pelanggan"]),
        ("Rute aktif", ringkasan["rute_aktif"]),
        ("Pemesanan aktif", ringkasan["total_pemesanan"]),
        ("Tiket terjual", ringkasan["total_tiket"]),
        ("Pendapatan aktif", rupiah(ringkasan["total_pendapatan"])),
        ("Rata-rata transaksi", rupiah(ringkasan["rata_rata_transaksi"])),
    ]
    ui.judul_bagian("Kondisi saat ini", "KPI tidak berubah ketika periode dashboard diubah")
    kolom = st.columns(3)
    for index, (label, nilai) in enumerate(metrik):
        with kolom[index % 3]:
            ui.metrik(label, str(nilai), "Ringkasan transaksi aktif")

    data_csv = [
        {"Jenis": "Kondisi saat ini", "Metrik": label, "Nilai": nilai}
        for label, nilai in metrik
    ]
    data_csv.extend(
        [
            {"Jenis": "Periode", "Metrik": "Tanggal awal", "Nilai": tanggal_dari.isoformat()},
            {"Jenis": "Periode", "Metrik": "Tanggal akhir", "Nilai": tanggal_sampai.isoformat()},
            {"Jenis": "Pembanding", "Metrik": "Tanggal awal", "Nilai": pembanding_dari.isoformat()},
            {"Jenis": "Pembanding", "Metrik": "Tanggal akhir", "Nilai": pembanding_sampai.isoformat()},
            {"Jenis": "Periode", "Metrik": "Transaksi aktif", "Nilai": periode["jumlah_transaksi"]},
            {"Jenis": "Periode", "Metrik": "Tiket terjual", "Nilai": periode["jumlah_tiket"]},
            {"Jenis": "Periode", "Metrik": "Pendapatan aktif", "Nilai": periode["pendapatan"]},
            {"Jenis": "Pembanding", "Metrik": "Transaksi aktif", "Nilai": pembanding["jumlah_transaksi"]},
            {"Jenis": "Pembanding", "Metrik": "Tiket terjual", "Nilai": pembanding["jumlah_tiket"]},
            {"Jenis": "Pembanding", "Metrik": "Pendapatan aktif", "Nilai": pembanding["pendapatan"]},
        ]
    )
    for rute in periode["rute"]:
        data_csv.append(
            {
                "Jenis": "Rute periode",
                "Metrik": rute["rute"],
                "Nilai": (
                    f"{rute['jumlah_transaksi']} transaksi; "
                    f"{rute['jumlah_tiket']} tiket; "
                    f"{rupiah(rute['pendapatan'])}"
                ),
            }
        )
    ui.judul_bagian(
        "Rute pada periode terpilih",
        "Jumlah tiket aktif per rute · satuan tiket",
    )
    if periode["rute"]:
        rute_df = pd.DataFrame(periode["rute"])
        grafik = rute_df.set_index("rute")[["jumlah_tiket"]]
        grafik.columns = ["Tiket terjual"]
        st.bar_chart(grafik, color="#1e68af", height=260)
        tabel = rute_df[["rute", "jumlah_transaksi", "jumlah_tiket", "pendapatan"]].copy()
        tabel.columns = ["Rute", "Transaksi aktif", "Tiket terjual", "Pendapatan aktif (Rp)"]
        st.dataframe(tabel, hide_index=True, width="stretch")
    else:
        st.info("Belum ada transaksi aktif pada periode terpilih.")

    ui.judul_bagian(
        "Prioritas tindak lanjut",
        "Keberangkatan 7 hari ke depan dengan kursi kosong terbanyak",
    )
    prioritas = db.prioritas_keberangkatan()
    if prioritas:
        tabel_prioritas = pd.DataFrame(
            [
                {
                    "Keberangkatan": (
                        f"{item['tanggal_keberangkatan']} {item['jam_keberangkatan']}"
                    ),
                    "Rute": f"{item['kota_asal']} → {item['kota_tujuan']}",
                    "Jadwal": item["kode_jadwal"] or "-",
                    "Tiket terjual": item["tiket_terjual"],
                    "Kursi kosong": item["kursi_kosong"],
                    "Tindak lanjut": (
                        "Promosikan jadwal" if item["kursi_kosong"] else "Pantau keberangkatan"
                    ),
                }
                for item in prioritas
            ]
        )
        st.dataframe(tabel_prioritas, hide_index=True, width="stretch")
        for item in prioritas:
            data_csv.append(
                {
                    "Jenis": "Prioritas saat ini",
                    "Metrik": (
                        f"{item['kode_jadwal'] or item['kode_rute']} "
                        f"{item['tanggal_keberangkatan']} {item['jam_keberangkatan']}"
                    ),
                    "Nilai": f"{item['kursi_kosong']} kursi kosong; promosikan jadwal",
                }
            )
    else:
        st.info("Tidak ada keberangkatan dalam 7 hari ke depan untuk diprioritaskan.")

    st.download_button(
        "Unduh CSV ringkasan",
        data=pd.DataFrame(data_csv).to_csv(index=False).encode("utf-8-sig"),
        file_name="ringkasan-berkelana.csv",
        mime="text/csv",
        key="unduh_ringkasan_owner",
    )


def render() -> None:
    role = auth.role_sekarang()
    if role == "pemilik":
        _render_dashboard_owner()
        return
    if role == "admin":
        _render_dashboard_admin()
        return
    st.error("Role ini tidak memiliki akses ke dashboard.")


def _render_dashboard_admin() -> None:
    ui.hero(
        "Selamat datang di Berkelana Travel",
        "Pantau pelanggan, rute, pemesanan, keterisian kursi, dan pendapatan "
        "Berkelana Travel. Semua data tersimpan lokal di SQLite.",
        tanggal_indo(date.today()),
    )

    ringkasan = db.ringkasan_dashboard()

    kolom = st.columns(3)
    with kolom[0]:
        ui.metrik(
            "Pelanggan terdaftar",
            f"{ringkasan['total_pelanggan']:,}".replace(",", "."),
            "Data pelanggan unik (nama + telepon)",
        )
    with kolom[1]:
        ui.metrik(
            "Rute aktif",
            f"{ringkasan['rute_aktif']:,}".replace(",", "."),
            f"Dari total {ringkasan['total_rute']} rute terdaftar",
        )
    with kolom[2]:
        ui.metrik(
            "Pemesanan aktif",
            f"{ringkasan['total_pemesanan']:,}".replace(",", "."),
            f"{ringkasan['total_tiket']} tiket terjual",
        )

    kolom2 = st.columns(3)
    with kolom2[0]:
        ui.metrik(
            "Total pendapatan",
            f"Rp{ringkasan['total_pendapatan']:,}".replace(",", "."),
            f"Rata-rata Rp{ringkasan['rata_rata_transaksi']:,} per transaksi".replace(
                ",", "."
            ),
            aksen=True,
        )
    with kolom2[1]:
        ui.metrik(
            "7 hari ke depan",
            f"{ringkasan['pemesanan_7_hari']:,}".replace(",", "."),
            f"{ringkasan['tiket_7_hari']} tiket · "
            f"{ringkasan['jadwal_mendatang']} jadwal aktif",
        )
    with kolom2[2]:
        ui.metrik(
            "Kursi siap dijual",
            f"{ringkasan['kursi_aktif']:,}".replace(",", "."),
            f"Dari total {ringkasan['total_kursi']} kursi",
        )

    ui.judul_bagian("Keberangkatan terdekat", "6 jadwal berikutnya")
    kiri, kanan = st.columns([1.16, 1])

    with kiri:
        jadwal = db.keberangkatan_mendatang(6)
        if not jadwal:
            ui.empty_state(
                "Belum ada jadwal mendatang",
                "Buat pemesanan baru agar jadwal keberangkatan muncul di sini.",
            )
        else:
            for item in jadwal:
                ui.kartu_jadwal(item, ringkasan["kursi_aktif"])

    with kanan:
        ui.judul_bagian("Rute terpopuler", "Berdasarkan tiket terjual")
        populer = db.rute_terpopuler(5)
        if not populer:
            ui.empty_state("Belum ada data rute", "Rute populer muncul setelah ada pemesanan.")
        else:
            df_populer = pd.DataFrame(populer).set_index("rute")[["jumlah_tiket"]]
            df_populer.columns = ["Tiket terjual"]
            st.bar_chart(df_populer, color="#1e68af", height=212)
            for item in populer[:3]:
                st.markdown(
                    f"<div style='display:flex;justify-content:space-between;gap:1rem;"
                    f"font-size:.8rem;padding:.24rem 0;border-bottom:1px solid #eef2f4'>"
                    f"<span>{ui.esc(item['rute'])}</span>"
                    f"<b style='color:#1e68af'>{item['jumlah_tiket']} tiket</b></div>",
                    unsafe_allow_html=True,
                )

    ui.judul_bagian("Pemesanan terbaru", "Diurutkan dari transaksi yang paling baru dibuat")
    terbaru = db.pemesanan_terbaru(7)
    if not terbaru:
        ui.empty_state("Belum ada pemesanan", "Mulai dari menu Pemesanan Tiket.")
    else:
        df = pd.DataFrame(terbaru)
        tampil = pd.DataFrame(
            {
                "Kode": df["kode_pemesanan"],
                "Status": df["status_pemesanan"].map(
                    {"aktif": "Aktif", "batal": "Dibatalkan"}
                ),
                "Pelanggan": df["nama_pelanggan"],
                "Rute": df["kota_asal"] + " → " + df["kota_tujuan"],
                "Kode jadwal": df["kode_jadwal"].fillna("-"),
                "Keberangkatan": df["tanggal_keberangkatan"].map(tanggal_indo),
                "Jam": df["jam_keberangkatan"],
                "Kursi": df["nomor_kursi"],
                "Tiket": df["jumlah_pesan_tiket"],
                "Total": df["total_harga"].map(lambda x: f"Rp{int(x):,}".replace(",", ".")),
            }
        )
        st.dataframe(tampil, hide_index=True, width="stretch", height=302)

    bawah_kiri, bawah_kanan = st.columns([1, 1])
    with bawah_kiri:
        ui.judul_bagian("Jadwal paling padat", "Okupansi kursi aktif")
        padat = db.jadwal_padat(5)
        if not padat:
            st.caption("Belum ada jadwal mendatang.")
        else:
            for item in padat:
                label = (
                    f"{item.get('kode_jadwal') or item['kode_rute']} · "
                    f"{item['kota_asal']} → {item['kota_tujuan']} · "
                    f"{item['tanggal_keberangkatan']} {item['jam_keberangkatan']}"
                )
                st.progress(
                    min(int(item["persentase"]), 100) / 100,
                    text=f"{label} — {item['persentase']}% ({item['tiket']}/{item['kapasitas']} kursi)",
                )

    with bawah_kanan:
        ui.judul_bagian("Pendapatan per tanggal", "10 tanggal terakhir yang memiliki transaksi")
        pendapatan = db.pendapatan_per_tanggal(10)
        if not pendapatan:
            st.caption("Belum ada data pendapatan.")
        else:
            df_pendapatan = pd.DataFrame(pendapatan)
            df_pendapatan["tanggal"] = df_pendapatan["tanggal_keberangkatan"].map(
                lambda x: tanggal_indo(x).split(", ")[1]
            )
            df_pendapatan = df_pendapatan.set_index("tanggal")[["pendapatan"]]
            df_pendapatan.columns = ["Pendapatan (Rp)"]
            st.area_chart(df_pendapatan, color="#5c9fd6", height=235)

    st.markdown(
        """
        <div class="bk-note" style="margin-top:1.2rem">
            <b>Catatan operasional:</b> harga pada transaksi dikunci saat pemesanan dibuat,
            sehingga perubahan tarif rute tidak mengubah nota lama. Kursi yang sudah dipesan
            pada rute, tanggal, dan jam yang sama otomatis tidak dapat dipilih kembali.
        </div>
        """,
        unsafe_allow_html=True,
    )
