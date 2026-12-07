"""Gerbang login dan pendaftaran Admin awal atau Petugas yang menunggu persetujuan."""

from __future__ import annotations

import streamlit as st

import auth
import components as ui
import database as db

FITUR = (
    ("Kelola pelanggan, rute, tarif, dan kursi", "data master perjalanan"),
    ("Pemesanan tiket dengan denah kursi real-time", "tanpa kursi bentrok"),
    ("Nota, riwayat transaksi, dan log aktivitas", "jejak audit otomatis"),
)


def _panel_brand() -> None:
    logo = ui.logo_data_uri()
    gambar = (
        f'<img src="{logo}" alt="Logo Berkelana Travel">'
        if logo
        else '<div class="bk-auth-monogram">BT</div>'
    )
    butir = "".join(
        f'<li><span class="tick"></span><span><b>{judul}</b> — {ketika}</span></li>'
        for judul, ketika in FITUR
    )
    st.markdown(
        f"""
        <div class="bk-auth-brand">
            {gambar}
            <div class="name">Berkelana Travel</div>
            <div class="tag">Sistem Administrasi Perjalanan</div>
            <ul class="list">{butir}</ul>
            <div class="foot">Python · Streamlit · SQLite — data tersimpan lokal</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _kartu_daftar(admin_pertama: bool) -> None:
    if admin_pertama:
        judul = "Daftar Admin pertama"
        keterangan = "Buat akun Admin awal untuk menyiapkan sistem."
    else:
        judul = "Daftar akun Petugas"
        keterangan = "Akun baru perlu disetujui Admin sebelum dapat digunakan."
    st.markdown(
        f'<h3 class="bk-auth-title">{judul}</h3>'
        f'<p class="bk-auth-sub">{keterangan}</p>',
        unsafe_allow_html=True,
    )
    with st.form("form_daftar", clear_on_submit=True):
        username = st.text_input(
            "Username",
            placeholder="Contoh: athifah",
            key="daftar_username",
            help="3-30 karakter: huruf, angka, titik, garis bawah, atau tanda hubung.",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Minimal 8 karakter",
            key="daftar_password",
        )
        konfirmasi = st.text_input(
            "Ulangi password",
            type="password",
            key="daftar_konfirmasi",
        )
        daftar = st.form_submit_button("Daftar sekarang", type="primary", width="stretch")

    if not daftar:
        return

    if password != konfirmasi:
        st.error("Konfirmasi password tidak sama dengan password.")
        return
    try:
        pengguna = auth.daftar_mandiri(username, password)
    except db.KesalahanBisnis as exc:
        st.error(str(exc))
        return
    except auth.KesalahanAutentikasi as exc:
        st.error(str(exc))
        return

    if pengguna["disetujui"]:
        auth.buka_sesi(pengguna)
        ui.set_flash(
            "success",
            f"Akun Admin {pengguna['username']} berhasil dibuat. Selamat datang!",
        )
        st.rerun()
    st.success(
        "Pendaftaran berhasil. Akun Petugas menunggu persetujuan Admin. "
        "Setelah disetujui, silakan masuk dengan username dan password ini."
    )


def _kartu_masuk() -> None:
    st.markdown(
        '<h3 class="bk-auth-title">Masuk</h3>'
        '<p class="bk-auth-sub">Gunakan akun yang sudah terdaftar.</p>',
        unsafe_allow_html=True,
    )
    with st.form("form_login"):
        username = st.text_input(
            "Username",
            placeholder="Masukkan username",
            key="login_username",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Masukkan password",
            key="login_password",
        )
        masuk = st.form_submit_button("Masuk", type="primary", width="stretch")

    if not masuk:
        return

    try:
        pengguna = auth.login(username, password)
    except auth.KesalahanAutentikasi as exc:
        st.error(str(exc))
        return

    ui.set_flash("success", f"Login berhasil. Halo, {pengguna['username']}!")
    st.rerun()


def render() -> None:
    st.markdown('<div style="height:.6rem"></div>', unsafe_allow_html=True)
    with st.container(key="bk_auth_card"):
        brand, formulir = st.columns([1.02, 1], gap="small")
        with brand:
            _panel_brand()
        with formulir:
            belum_ada_akun = not db.daftar_pengguna()
            if belum_ada_akun:
                st.markdown(
                    '<div class="bk-auth-hint">'
                    '<span class="bk-auth-hint-icon">i</span>'
                    "<span><b>Belum ada akun.</b> Daftarkan akun Admin pertama "
                    "untuk mulai memakai sistem.</span></div>",
                    unsafe_allow_html=True,
                )
                tab_daftar, tab_masuk = st.tabs(["Daftar", "Masuk"])
                with tab_daftar:
                    _kartu_daftar(admin_pertama=True)
                with tab_masuk:
                    _kartu_masuk()
            else:
                st.info(
                    "Pendaftaran mandiri membuat akun Petugas yang menunggu "
                    "persetujuan Admin."
                )
                tab_masuk, tab_daftar = st.tabs(["Masuk", "Daftar"])
                with tab_masuk:
                    _kartu_masuk()
                with tab_daftar:
                    _kartu_daftar(admin_pertama=False)
            st.markdown(
                '<div class="bk-auth-foot">'
                "Password disimpan sebagai hash bcrypt, tidak pernah dalam bentuk teks biasa."
                "</div>",
                unsafe_allow_html=True,
            )
