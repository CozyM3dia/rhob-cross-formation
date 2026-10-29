# Pipeline Jurnal 2 — cara mengulang

Semua skrip memakai `.venv` di folder ini (Python 3.11, torch CPU). Jalankan dari folder `Jurnal 2`.

```bash
.venv/Scripts/python.exe 01_siapkan_data.py          # unduh + hash FORCE/RealPore, QC, gugus spasial
.venv/Scripts/python.exe 02_eksperimen.py primer     # Sognefjord/Statfjord, semua model, λ bersarang, stress test
.venv/Scripts/python.exe 02_eksperimen.py luas       # 20 formasi, within vs pooled-other (replikasi)
.venv/Scripts/python.exe 03_statistik.py primer      # H1-H6, Holm, bootstrap hierarkis
.venv/Scripts/python.exe 03_statistik.py luas
.venv/Scripts/python.exe 04_sample_efficiency.py     # H7
.venv/Scripts/python.exe 05_dampak_dan_core.py       # net reservoir, PHIT, core sebagai cek eksternal
.venv/Scripts/python.exe 06_core_shift.py            # pergeseran core-log per sumur (data-driven)
.venv/Scripts/python.exe 07_konfirmatori.py          # SEKALI: leaderboard + hidden test FORCE
.venv/Scripts/python.exe 08_kgs_eksternal.py         # Kansas (KGS), basin berbeda
.venv/Scripts/python.exe 09_ekspor_las.py            # LAS prediksi untuk IP/Petrel
.venv/Scripts/python.exe 12_gambar_naskah.py         # gambar naskah F1–F10 → hasil/gambar_naskah/ (hanya baca hasil/, tanpa eksperimen ulang)
.venv/Scripts/python.exe 13_sensitivitas_hierarkis.py # post hoc: CI H1 konfirmasi hierarkis (hanya baca hasil/ dan data_cache/)
```
Skrip `10_sensitivitas_tanpa_qc.py` dan `11_tambahan_eksploratif.py` juga ada di folder ini (analisis eksploratif).

## Interactive Petrophysics (via MCP IP)
Database proyek IP: `ip_db/` (salinan templat bawaan IP + sumur kita; tiga sumur contoh IP tetap ada). Skrip yang dijalankan di dalam IP:
- `ip_import_prediksi.py`: impor LAS observasi + prediksi sebagai sumur IP (set `OBS`, `PRED_WITHIN`, `PRED_CROSS`).
- Alur porositas IP (`ip_porosity_workflow`) menghasilkan set `PETRO_OBS`, `PETRO_W_RDG`, `PETRO_W_MLP`, `PETRO_X_RDG`, `PETRO_X_MLP` (kurva BHF, VSH, PHID, PHIT, PHIE).
- `ip_batch_siapkan.py` (manifest 35 unit, venv) dan `ip_batch_impor.py` (dijalankan di dalam IP per potongan: `START, END = 2, 20; exec(open(...).read())`): impor batch semua target primer + paritas. Ringkasan: `hasil/ip_data/ringkasan_batch.csv`.
- `ip_plot_log.py`: tampilan log dari kurva IP ke `hasil/gambar_ip/*.png`.
Sumur IP: 35 unit primer (`31/3-3`, `25/5-1`, dan 33 sumur `<sumur> [<formasi>]`). Gambar tambahan dari kurva IP (dibuat oleh Python di dalam IP, bukan screenshot GUI): `hasil/gambar_ip/crossplot_histogram_RHOB_25_5-1_31_3-3.png` (crossplot RHOB terukur vs Ridge dan histogram residual, QC |DRHO| ≤ 0,15) dan `drho_qc_31_3-1_Statfjord.png` (contoh QC DRHO). Crossplot GUI IP (screenshot layar lewat computer use, tanpa filter QC DRHO): `GUI_IP_crossplot_{25_5-1,31_3-3}_RHOB_{WRDG,XRDG}_vs_RHOB.png`. Histogram GUI selisih (kurva `OBS:RES_WRDG` / `OBS:RES_XRDG` = prediksi − terukur, dibuat di `ip_db` dengan QC |DRHO| ≤ 0,15): `GUI_IP_histogram_{25_5-1,31_3-3}_RES_{WRDG,XRDG}.png`. Kurva RES hanya ada di database IP, tidak di LAS. Screenshot GUI: `hasil/gambar_ip/GUI_IP_log_*.png` (dan `*_computer_use.png`, diambil 28 Okt 2026 lewat computer use); format plot `J2_RHOB_PHIT.plt` (File → Load Plot Format). Buka folder `ip_db` di IP untuk melihat sumur dan membuat plot log dengan template IP sendiri.

## Berkas
| Berkas | Isi |
|---|---|
| `PROTOKOL_BEKU.md` | Protokol dan hipotesis terdaftar, plus penyimpangan |
| `j2lib.py` | Data, QC, gugus spasial, metrik |
| `j2models.py` | Gardner, Ridge, HGB, RF, MLP, PI-A, PI-B |
| `hasil/` | Semua keluaran (CSV/JSON/pkl, LAS ekspor). `manifest_data.json` berisi SHA-256 data |
| `data_cache/` | Salinan lokal data sumber (FORCE NOLD 2.0, RealPore CC-BY 4.0, KGS). **Jangan diredistribusi** |
| `.venv/` | Environment terisolasi |

## Pustaka
`pustaka/DAFTAR_PUSTAKA.md` (status tiap makalah), `pustaka/references.bib`, `pustaka/pdf/` (14 PDF terbuka terverifikasi), `pustaka/oilcoder/main.zip` (hanya dibaca, tidak dijalankan). Skrip: `pustaka_cek.py` (cek OA), `pustaka_unduh.py` (unduh legal + verifikasi judul).

## Lisensi dan atribusi
- FORCE 2020: NOLD 2.0 (Zenodo 4351156). RealPore: © GeoProvider https://geoprovider.no/ , CC-BY 4.0 (Zenodo 4419060).
- KGS LAS: data publik Kansas Geological Survey; halaman arsip melarang pengemasan ulang atau penjualan. Hanya dipakai untuk analisis lokal.
- OilCoder (MIT menurut README) hanya disitasi; tidak ada kode yang disalin.

## Reprodusibilitas
Seed model dan sampling tetap (`seed=1` untuk sampel baris, `seed=0..2` untuk MLP, `random_state=0` untuk HGB/RF). Hasil MLP bisa berbeda tipis antar versi torch/CPU. Versi paket tercatat di `.venv`.
