# -*- coding: utf-8 -*-
"""Dashboard Performa Vendor (Streamlit).

Cara menjalankan:
    pip install -r requirements.txt
    streamlit run app.py

Berkas data dibaca dari folder `out/` (hasil notebook 24083010098_EAS_DPPSD(A).ipynb) atau, bila tidak ada, dari `data_demo/`:
dashboard_po.csv, sla_per_kelompok.csv, ringkasan_durasi_segmen.csv,
log_pembersihan.csv, profil_kolom.csv, ahp_bobot.json. Nama vendor sudah berupa kode (V-001 dan seterusnya).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import altair as alt
import streamlit as st

_BASE = Path(__file__).parent
# Memakai out/ (hasil notebook) bila ada, kalau tidak memakai data_demo/ (versi online).
OUT = _BASE / 'out' if (_BASE / 'out' / 'dashboard_po.csv').exists() else _BASE / 'data_demo'
# Bobot AHP dibaca dari out/ahp_bobot.json (ditulis notebook). Urutan: indeks lead time, indeks P90, kepatuhan SLA, keterlambatan terhadap P75.
try:
    _j = json.loads((OUT / 'ahp_bobot.json').read_text(encoding='utf-8'))
    _w, CR = _j['w'], round(float(_j['cr']), 3)
except Exception:
    _w, CR = [0.263, 0.141, 0.455, 0.141], 0.004
BOBOT = dict(zip(['idx_lt', 'idx_p90', 'patuh', 'telat'], _w))
NAMA_SEGMEN = {
    'd_po_konfirmasi': 'PO ke konfirmasi vendor',
    'd_konfirmasi_move1': 'Konfirmasi ke pengiriman pertama',
    'd_move1_move2': 'Pengiriman pertama ke terakhir',
    'd_move2_invoice': 'Barang tiba ke invoice',
    'lt_po_barang': 'PO ke barang tiba (lead time)',
}

st.set_page_config(page_title='Dashboard Performa Vendor', layout='wide')


@st.cache_data
def muat():
    po = pd.read_csv(OUT / 'dashboard_po.csv')
    sla = pd.read_csv(OUT / 'sla_per_kelompok.csv')
    seg = pd.read_csv(OUT / 'ringkasan_durasi_segmen.csv', index_col=0)
    log = pd.read_csv(OUT / 'log_pembersihan.csv')
    prof = pd.read_csv(OUT / 'profil_kolom.csv', index_col=0)
    return po, sla, seg, log, prof


def batang(data, kategori, nilai, seri=None, urut=None, tinggi=None, maks=None):
    """Diagram batang horizontal. Bila ada beberapa seri, batang saling menimpa (bukan ditumpuk)."""
    d = data.reset_index(drop=True)
    sumbu_x = alt.X(nilai + ':Q', stack=None, title=None, scale=alt.Scale(domain=[0, maks]) if maks else alt.Scale(zero=True))
    pilihan = dict(
        y=alt.Y(kategori + ':N', sort=urut, title=None, axis=alt.Axis(labelLimit=320)),
        x=sumbu_x,
    )
    if seri:
        pilihan['color'] = alt.Color(seri + ':N', title=None, sort=None)
        pilihan['tooltip'] = [kategori, seri, nilai]
    else:
        pilihan['tooltip'] = [kategori, nilai]
    grafik = (alt.Chart(d).mark_bar() if seri else alt.Chart(d).mark_bar(color='#0068c9')).encode(**pilihan)
    if tinggi:
        grafik = grafik.properties(height=tinggi)
    st.altair_chart(grafik, use_container_width=True)


def fmt(x, d=1):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return '-'
    return f'{x:,.{d}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def statistik_vendor(df, min_po):
    """Metrik per vendor dan skor komposit AHP (min-max di antara vendor yang ditampilkan)."""
    g = df.groupby('vendor')
    v = pd.DataFrame({
        'n_po': g.size(),
        'median_lt': g['lt'].median(),
        'idx_lt': g['idx_lt'].median(),
        'idx_p90': g['idx_lt'].quantile(0.9),
        'patuh': g['patuh_sla'].mean() * 100,
        'telat': g['telat_sla'].mean(),
        'kelompok': g['kelompok'].agg(lambda s: s.value_counts().index[0]),
    })
    ok = v[v['n_po'] >= min_po].copy()
    if ok.empty:
        ok['skor'] = []
        ok['peringkat'] = []
        return v, ok

    def mm(s, arah):
        lo, hi = s.min(), s.max()
        z = (s - lo) / (hi - lo) if hi > lo else s * 0
        return z if arah > 0 else 1 - z

    skor = (BOBOT['idx_lt'] * mm(ok['idx_lt'], -1) + BOBOT['idx_p90'] * mm(ok['idx_p90'], -1)
            + BOBOT['patuh'] * mm(ok['patuh'], 1) + BOBOT['telat'] * mm(ok['telat'], -1))
    ok['skor'] = 100 * skor
    ok = ok.sort_values('skor', ascending=False)
    ok['peringkat'] = range(1, len(ok) + 1)
    return v, ok


po, sla, seg, log, prof = muat()

# ---------------- filter (sidebar) ----------------
st.sidebar.title('Filter')
tahun = st.sidebar.selectbox('Tahun PO dibuat', ['Semua'] + sorted(po['tahun'].unique().tolist()))
kelompok = st.sidebar.selectbox('Kelompok barang', ['Semua'] + sorted(po['kelompok'].unique().tolist()))
min_po = st.sidebar.slider('Minimum PO per vendor', 1, 100, 10)
halaman = st.sidebar.radio('Halaman', ['Ringkasan', 'Ranking vendor', 'Bottleneck proses', 'Detail vendor', 'Kualitas data'])

df = po.copy()
if tahun != 'Semua':
    df = df[df['tahun'] == tahun]
if kelompok != 'Semua':
    df = df[df['kelompok'] == kelompok]
semua_v, dinilai = statistik_vendor(df, min_po) if len(df) else (pd.DataFrame(), pd.DataFrame())

st.title('Dashboard Performa Vendor')
st.caption('Data PO PT PAL Indonesia (Persero), nama vendor disamarkan dengan kode karena data bersifat rahasia.')

# ---------------- 1. Ringkasan ----------------
if halaman == 'Ringkasan':
    c = st.columns(4)
    c[0].metric('PO dianalisis', fmt(len(df), 0))
    c[1].metric('Median lead time PO (hari)', fmt(df['lt'].median()) if len(df) else '-')
    c[2].metric('PO patuh SLA (≤ P75 kelompok)', (fmt(df['patuh_sla'].mean() * 100) + '%') if len(df) else '-')
    c[3].metric(f'Vendor dinilai (≥ {min_po} PO)', f'{len(dinilai)} dari {len(semua_v)}')
    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader('Median lead time per kelompok barang dan SLA P75 (hari)')
        k = df.groupby('kelompok')['lt'].median().rename('Median lead time')
        k = pd.concat([k, sla.set_index('kelompok')['P75'].rename('SLA P75')], axis=1).dropna(subset=['Median lead time'])
        k = k.sort_values('Median lead time', ascending=False)
        pj = k.reset_index().rename(columns={k.index.name or 'index': 'Kelompok'})
        pj = pj.melt(id_vars='Kelompok', var_name='Ukuran', value_name='Hari').dropna()
        pj = pj.sort_values(['Ukuran'], ascending=True, key=lambda c: c.map({'SLA P75': 0, 'Median lead time': 1}))
        batang(pj, 'Kelompok', 'Hari', seri='Ukuran', urut=k.index.tolist(), tinggi=380)
    with kanan:
        st.subheader('Jumlah PO per tahun pembuatan')
        th = df.groupby('tahun').size().rename('Jumlah PO').reset_index()
        th['tahun'] = th['tahun'].astype(str)
        batang(th, 'tahun', 'Jumlah PO', urut=th['tahun'].tolist(), tinggi=380)
    st.caption('Hanya PO yang barangnya sudah tiba yang dihitung. PO yang belum selesai belum masuk.')

# ---------------- 2. Ranking vendor ----------------
elif halaman == 'Ranking vendor':
    if dinilai.empty:
        st.info('Tidak ada vendor yang memenuhi minimum PO pada filter ini.')
    else:
        kiri, kanan = st.columns([3, 2])
        with kiri:
            st.subheader(f'Peringkat skor vendor ({len(dinilai)} vendor)')
            tabel = dinilai.reset_index()[['peringkat', 'vendor', 'n_po', 'median_lt', 'patuh', 'telat', 'skor']]
            tabel.columns = ['#', 'Vendor', 'PO', 'Median LT (hari)', 'Patuh SLA (%)', 'Telat rata-rata (hari)', 'Skor']
            st.dataframe(tabel.round(1), hide_index=True, use_container_width=True, height=470)
        with kanan:
            st.subheader('10 vendor teratas')
            ta = dinilai.head(10).reset_index()[['vendor', 'skor']]
            batang(ta, 'vendor', 'skor', urut=ta['vendor'].tolist(), maks=100)
            st.subheader('10 vendor terbawah')
            tb = dinilai.tail(10).reset_index()[['vendor', 'skor']]
            batang(tb, 'vendor', 'skor', urut=tb['vendor'].tolist(), maks=100)
        st.caption(f"Bobot AHP: indeks lead time {BOBOT['idx_lt']}, indeks P90 {BOBOT['idx_p90']}, kepatuhan SLA {BOBOT['patuh']}, "
                   f"keterlambatan terhadap P75 {BOBOT['telat']} (CR {CR}). Skor memakai min-max di antara vendor yang ditampilkan.")

# ---------------- 3. Bottleneck proses ----------------
elif halaman == 'Bottleneck proses':
    st.subheader('Median durasi per segmen proses (hari)')
    s = seg.copy()
    s.index = [NAMA_SEGMEN.get(i, i) for i in s.index]
    sg = s.drop(index=NAMA_SEGMEN['lt_po_barang'])[['P90', 'median']].rename(columns={'median': 'Median'})
    sg = sg.reset_index().rename(columns={'index': 'Segmen'})
    sg = sg.melt(id_vars='Segmen', var_name='Ukuran', value_name='Hari')
    batang(sg, 'Segmen', 'Hari', seri='Ukuran', urut=list(dict.fromkeys(sg['Segmen'])), tinggi=300)
    st.dataframe(s.rename(columns={'n': 'Baris', 'median': 'Median'}), use_container_width=True)
    st.caption('Halaman ini memakai seluruh baris yang punya kedua tanggal dan tidak terpengaruh filter.')

# ---------------- 4. Detail vendor ----------------
elif halaman == 'Detail vendor':
    daftar = sorted(po['vendor'].unique())
    vendor = st.selectbox('Vendor', daftar)
    a = df[df['vendor'] == vendor]
    if a.empty:
        st.info('Vendor ini tidak punya PO pada filter yang dipilih.')
    else:
        st_v = semua_v.loc[vendor]
        c = st.columns(4)
        c[0].metric('Vendor', vendor)
        c[1].metric('Jumlah PO', len(a))
        c[2].metric('Median lead time (hari)', fmt(st_v['median_lt']))
        c[3].metric('Patuh SLA', fmt(st_v['patuh']) + '%')
        kiri, kanan = st.columns(2)
        with kiri:
            st.subheader('Sebaran lead time PO (jumlah PO per rentang hari)')
            batas = [-1, 15, 30, 45, 60, 90, 120, 180, 270, np.inf]
            label = ['0-15', '16-30', '31-45', '46-60', '61-90', '91-120', '121-180', '181-270', '>270']
            cnt = pd.cut(a['lt'], bins=batas, labels=label).value_counts().reindex(label).fillna(0)
            ct = cnt.rename('Jumlah PO').reset_index()
            ct.columns = ['Rentang', 'Jumlah PO']
            ct['Rentang'] = ct['Rentang'].astype(str)
            batang(ct, 'Rentang', 'Jumlah PO', urut=label, tinggi=380)
        with kanan:
            st.subheader('Ringkasan')
            if vendor in dinilai.index:
                rk = f"{int(dinilai.loc[vendor, 'peringkat'])} dari {len(dinilai)}"
                sk = fmt(dinilai.loc[vendor, 'skor'])
            else:
                rk, sk = f'belum dinilai (PO kurang dari {min_po})', '-'
            ring = pd.DataFrame({'Nilai': [rk, sk, fmt(st_v['idx_lt'], 2), fmt(st_v['idx_p90'], 2), fmt(st_v['telat']), st_v['kelompok']]},
                                index=['Peringkat', 'Skor', 'Indeks lead time (median)', 'Indeks lead time (P90)',
                                       'Telat rata-rata terhadap P75 (hari)', 'Kelompok barang utama'])
            st.table(ring)
        st.subheader('Daftar PO')
        st.dataframe(a[['no_po', 'kategori', 'tgl_po', 'barang_tiba', 'lt', 'sla_p75', 'patuh_sla']]
                     .rename(columns={'no_po': 'No. PO', 'kategori': 'Kategori', 'tgl_po': 'Tgl PO', 'barang_tiba': 'Barang tiba',
                                      'lt': 'Lead time', 'sla_p75': 'SLA P75', 'patuh_sla': 'Patuh SLA'}),
                     hide_index=True, use_container_width=True)

# ---------------- 5. Kualitas data ----------------
else:
    st.subheader('Kelengkapan kolom tanggal (% baris terisi)')
    tgl = prof[prof.index.str.contains('tgl_|planning_date')].copy()
    tgl['Terisi (%)'] = (100 - tgl['persen_kosong']).round(1)
    tg = tgl['Terisi (%)'].rename_axis('Kolom').reset_index()
    batang(tg, 'Kolom', 'Terisi (%)', urut=tg['Kolom'].tolist(), maks=100, tinggi=300)
    st.subheader('Rekap pembersihan dan flag')
    st.dataframe(log.rename(columns={'aturan': 'Aturan', 'baris_terdampak': 'Baris terdampak', 'keterangan': 'Keterangan'}),
                 hide_index=True, use_container_width=True)
    st.caption('Tidak ada baris yang dibuang. Baris bermasalah hanya diberi penanda.')