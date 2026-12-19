# Protokol beku — Jurnal 2

Dibekukan: 28 Oktober 2026, sebelum menjalankan eksperimen penuh. Perubahan sesudah ini harus dicatat di bagian "Penyimpangan" bawah dengan alasan dan waktu.

## Pengungkapan (apa yang sudah dilihat sebelum beku)
- Dua sumur pilot (31/3-3, 25/5-1) pada `HASIL_BASELINE_ANTAR_FORMASI.md`: MAE ridge/RF.
- Pemeriksaan eksploratif leave-one-family-out (12 keluarga Sognefjord, 24 Statfjord) dan transfer Sognefjord↔Statfjord memakai FORCE train (`scratchpad/cek_independen.py`): ridge ≈ RF, shift antarformasi terlihat. Hasil itu **membentuk hipotesis di bawah**, jadi bukan konfirmasi.
- **Belum dilihat**: `leaderboard_test_features.csv` dan `hidden_test.csv` (hanya ukuran file). Keduanya dipakai sebagai set konfirmasi tak tersentuh, dijalankan satu kali dengan konfigurasi beku (`run_konfirmatori.py`).

## Pertanyaan
Saat seluruh kurva RHOB sumur uji hilang dan direkonstruksi dari GR, NPHI, DTC: (a) berapa besar penurunan kinerja saat berpindah formasi, (b) kapan prior fisika densitas–neutron membantu atau merugikan, (c) apakah ada diagnostik berbasis input saja yang memprediksi penurunan, (d) berapa sumur target diperlukan untuk menutup gap, (e) apakah selisih berdampak pada net reservoir.

## Data
- Pengembangan: FORCE 2020 `train.zip` (98 nama sumur). Formasi: Sognefjord Fm. dan Statfjord Fm. (primer); formasi lain hanya bila lolos ambang (≥6 gugus spasial, ≥500 baris QC per sumur uji).
- Tak tersentuh: `leaderboard_test_features.csv`, `hidden_test.csv`.
- Core: RealPore (CC-BY 4.0, atribusi GeoProvider https://geoprovider.no/), hanya evaluasi eksternal sekunder.
- Lisensi FORCE: NOLD 2.0. Cache lokal untuk riset, tidak diredistribusi.

## Unit dan split
- Unit analisis: **sumur uji** (bukan titik kedalaman).
- Gugus spasial: rata-rata `X_LOC`,`Y_LOC` per sumur, hierarchical **complete linkage**, ambang **20 km**. Ambang ditetapkan sekarang, tidak disetel.
- Within-formation: untuk sumur uji h pada formasi F, latih pada baris F dari semua sumur **di luar gugus h**.
- Cross-formation: latih pada baris formasi A dari sumur di luar gugus h, uji pada sumur h di formasi B.
- Setiap sumur uji punya ≥500 baris lolos QC. Maksimum 2.000 baris latih per sumur (sampel deterministik seed 1).
- Normalisasi (median/IQR) di-fit hanya pada data latih fold tersebut. Tidak ada normalisasi per sumur uji.

## QC (mask sama untuk semua model)
Baris dibuang bila: nilai tidak hingga/NaN/-999.25 pada depth, GR, NPHI, DTC, RHOB; di luar rentang fisik (RHOB 1.5–3.2, NPHI −0.05–0.8, DTC 40–200 µs/ft, GR 0–400 gAPI); |DRHO|>0.15 g/cm³; |DCAL|>1.5 in bila kolom ada. Nilai kosong DRHO/DCAL tidak dibuang (dihitung dan dilaporkan). Analisis sensitivitas tanpa mask QC dilaporkan terpisah.

## Model (budget sebanding)
1. Median training.
2. Gardner(DTC): ρ = a·(10⁶/DTC)^b, a,b di-fit pada data latih.
3. Ridge(GR,NPHI,DTC).
4. Random Forest (200 pohon, min_samples_leaf=5).
5. HistGradientBoosting (max_iter=300, lr 0.05).
6. MLP λ=0: 3→64→64→1, SiLU, Adam lr 2e-3, 40 epoch, batch 1024, weight decay 1e-4, 3 seed.
7. **PI-A**: arsitektur dan pelatihan sama dengan MLP; loss = MSE(ρ̂,ρ) + λ·mean(w·(ρ̂ − [ρ_m − NPHI_c(ρ_m−ρ_f)])²). NPHI_c = clip(NPHI,0,0.45), w=1. Prior ρ_m=2.65, ρ_f=1.00 g/cm³. Nilai ini tidak disetel pada test.
8. **PI-B**: seperti PI-A tetapi garis prior dikalibrasi pada data latih (regresi ρ ~ NPHI + NPHI·GR; gaya OilCoder).
9. Stress test misspesifikasi: PI-A dengan ρ_m ∈ {2.55, 2.65, 2.75, 2.85} pada λ ∈ {0.1, 1, 10}.
- λ untuk hasil "terpilih": pilih dari {0, 0.1, 1, 10} oleh validasi dalam (3-fold GroupKFold spasial pada data latih), tanpa menyentuh sumur uji.

## Metrik
- Primer: MAE RHOB per sumur uji (g/cm³). Sekunder: RMSE, bias, R².
- Perbedaan berpasangan per sumur; uji Wilcoxon signed-rank; CI 95% bootstrap hierarkis (resampling gugus lalu sumur) pada median selisih. Margin ekuivalensi praktis **δ = 0,005 g/cm³** (di bawah presisi alat densitas ±0,01).
- Koreksi Holm atas semua hipotesis terdaftar.
- Dampak: PHIT = (2.65−ρ)/(2.65−1.00) dipotong 0–0.45; Vsh = indeks GR linear dengan persentil 5/95 GR data latih; net reservoir = PHIT ≥ 0.10 dan Vsh ≤ 0.40 (dibekukan). Acuan = hasil dari RHOB terukur (bukan bukti hidrokarbon). Laporkan selisih ketebalan, false/missed reservoir.

## Hipotesis terdaftar
- H1: MAE cross-formation > within-formation untuk Ridge, RF, HGB, MLP (berpasangan per sumur uji).
- H2: Dalam formasi, RF, HGB, dan MLP tidak lebih baik dari Ridge melebihi δ (median selisih per sumur).
- H3: Dalam formasi, PI-A(λ terpilih) ekuivalen dengan MLP λ=0 (|median selisih| < δ).
- H4: Cross-formation, PI-A(λ terpilih) berbeda dari MLP λ=0 (dua arah; arah tidak diasumsikan).
- H5: Dengan |ρ_m − 2.65| ≥ 0.10 dan λ besar, MAE PI-A naik terhadap λ=0 (prior salah merugikan).
- H6: Skor shift berbasis input (AUC pengklasifikasi domain pada sumur uji vs data latih) berkorelasi Spearman ≥ 0.4 dengan penurunan MAE (cross − within) per sumur.
- H7: Menambah k sumur target (k = 0,1,2,4,8) menurunkan MAE secara monoton rata-rata; laporkan k saat gap tertutup 50%.
- Konfirmasi tak tersentuh: arah H1 dan H2 diuji ulang pada set konfirmasi (satu kali, tanpa penyetelan).

## Core (sekunder)
Pergeseran kedalaman diestimasi data-driven per sumur: korelasi ρ_core = (1−φ)·ρ_grain + φ·ρ_fluid dengan RHOB log pada geseran −8…+8 m langkah 0,25 m; ketidakpastian dengan bootstrap blok. Hanya sumur dengan puncak jelas (kriteria: korelasi puncak ≥ 0.5 dan lebar CI geseran ≤ 1 m) dipakai sebagai evaluasi eksternal. Duplikat kedalaman dirata-rata dan ditandai.

## Kriteria berhenti / batas klaim
Tidak mengklaim: net pay, hidrokarbon, kausalitas formasi, generalisasi antarbasin (kecuali dataset eksternal dari basin lain lolos), atau keunggulan PINN bila H3/H4 tidak mendukung. Hasil null dilaporkan penuh.

## Penyimpangan
Dicatat 28 Okt 2026 setelah `01_siapkan_data.py` (hanya hitungan ketersediaan yang sudah dilihat; belum ada hasil model dari protokol ini):
1. Sognefjord hanya punya **5 gugus spasial** (12 sumur, 11.309 baris QC) pada ambang 20 km, di bawah syarat ≥6 gugus. Tetap dipakai sebagai pasangan primer dengan label **di bawah ambang**: inferensi pada Sognefjord disebut eksploratif, bukan konfirmatori.
2. Ditambahkan **analisis luas**: seluruh formasi yang lolos ≥6 gugus (20 formasi; Sognefjord dengan 5 gugus tidak termasuk di analisis luas). Sumber cross-formation = semua formasi lain di luar gugus uji (pooled). Model: Median, Gardner, Ridge, HGB, RF, MLP λ=0 (1 seed), PI-A λ∈{0,0.1,1,10} tanpa seleksi (kurva). Dipakai untuk replikasi H1, H2, H3, H5 dan H6 pada skala banyak sumur; bukan pengganti analisis primer.
3. QC menyisihkan 7% baris valid (716.946 → 666.753); DCAL kosong 74,5%, DRHO kosong 15,6%; baris dengan nilai kosong dipertahankan sesuai protokol.
4. Hasil per-sumur memakai rata-rata MAE antar seed (model tunggal), bukan MAE ensemble seed.
5. (28 Okt 2026) **Pengolahan di Interactive Petrophysics 2026** lewat MCP IP untuk dua sumur contoh (31/3-3 Sognefjord, 25/5-1 Statfjord).
   - Versi pertama memakai alur porositas bawaan IP (PHIE, Vsh dengan titik GR formasi) dan **tidak valid untuk bukti**: berbeda dari definisi beku dan tanpa QC. Gambar versi itu diarsipkan di `hasil/gambar_ip/arsip_belum_valid/`.
   - Perbaikan (`ip_siapkan_data.py`, `ip_qc_dan_beku.py`): kurva CALI, BS, DRHO asli dimuat ke IP; QC IP memakai DRHO dengan ambang 0,15 (DCAL kosong di kedua sumur dan BS kosong di 25/5-1, jadi QC beku untuk dua sumur ini efektif hanya DRHO); definisi beku dihitung di dalam IP (Vsh linear dengan GR persentil 5/95 data latih tiap fold, PHIT = (2,65−ρ)/1,65 dibatasi 0–0,45, net = PHIT ≥ 0,10 dan Vsh ≤ 0,40).
   - **Cek paritas dengan `05_dampak_dan_core.py`: 16 perbandingan (2 sumur × dalam/lintas × Ridge/HGB/MLP/PI-A), selisih maksimum 0,0 m.** QC IP menandai 10 sampel di 25/5-1 (0 di 31/3-3), sama dengan 10 baris yang dibuang QC Python. Dengan paritas ini angka dari IP boleh dipakai sebagai bukti; 68 sumur lain belum dimuat ke IP.
6. (28 Okt 2026) **Perluasan ke 35 unit (sumur × formasi) primer di IP** (`ip_batch_siapkan.py`, `ip_batch_impor.py`, dijalankan per potongan lewat MCP IP): seluruh target primer dimuat ke database `ip_db` (33 sumur IP baru bernama `<sumur> [<formasi>]`, ditambah dua sumur sebelumnya), lengkap dengan kurva QC, kurva prediksi, dan set `J2_FROZEN`.
   - **Paritas definisi beku (IP vs `05_dampak_dan_core.py`): 280 perbandingan (35 unit × 8), 279 identik (selisih 0,0 m). Satu berbeda 0,152 m (satu sampel):** `34/8-1 [Statfjord]`, prediksi HGB dalam formasi. Sampel di 3389,105 m bernilai ρ = 2,4850021 g/cm³ (PHIT 0,09999876 < 0,10), tetapi LAS membulatkannya ke 5 desimal (2,48500 → PHIT 0,10000000 ≥ 0,10). Penyebabnya pembulatan LAS di ambang, bukan kesalahan logika.
   - **QC native IP (`ip_porosity_workflow`, DRHO > 0,15) vs QC Python: 34 dari 35 identik** (703 sampel jelek total pada 17 sumur di 33 unit baru, ditambah 10 di 25/5-1). Satu berbeda satu sampel: `31/3-1 [Statfjord]` (IP 289, Python 290); sampel di 2260,525 m bernilai |DRHO| ≈ 0,15 persis di ambang, dan penyimpanan float32 di IP memberi tepat 289. Penyebabnya presisi di ambang, bukan perbedaan aturan.
   - Rincian per sumur: `hasil/ip_data/ringkasan_batch.csv`. Dua selisih batas ini tidak mengubah kesimpulan apa pun (selisih ≤ 0,152 m pada satu perbandingan; satu sampel dari 1.694).
6. (28 Okt 2026, sesudah keputusan rujukan F3) **CI konfirmasi H1 memakai keluaran `07_konfirmatori.py`.** Rehitung per sumur yang sempat dibuat untuk gambar F3 (B = 5000, seed 1) dibuang dari `12_gambar_naskah.py` dan tidak dipakai sebagai rujukan. Alasannya: 07 adalah konfirmasi terdaftar yang dijalankan sekali, sedangkan rehitung adalah analisis tambahan. Selisihnya terutama di batas bawah RF (07: −0,0004; rehitung: 0,003), yang menentukan apakah CI menyentuh nol. Angka rehitung tetap dicatat di `hasil/gambar_naskah/KETERANGAN_GAMBAR.md` sebagai diagnostik.
7. (28 Okt 2026) **Skema bootstrap konfirmasi tidak hierarkis.** Protokol (bagian statistik) menetapkan bootstrap hierarkis (resampling gugus lalu sumur). `07_konfirmatori.py` meresample **per unit** (71 unit, B = 2000, seed 99) tanpa struktur gugus atau sumur. Dampak: unit dalam satu sumur tidak independen, sehingga CI per unit bisa terlalu sempit. Besarnya dampak belum dihitung. Status: **sensitivitas sudah dihitung** (28 Okt 2026, `13_sensitivitas_hierarkis.py`, `hasil/sensitivitas_hierarkis_konfirmatori.csv`). Skema: gugus (formasi, klaster spasial 20 km dari 19 sumur uji = 13 klaster) diambil ulang lalu nilai di dalamnya, B = 2000, seed 12345, sama dengan `boot_ci` di 03. Hasil: Ridge [0,011; 0,033], HGB [−0,001; 0,018], RF [−0,001; 0,018], MLP [0,005; 0,023]. Tidak ada CI yang berubah tanda dibanding 07; RF dan HGB tetap menyentuh nol, Ridge dan MLP tidak. Analisis ini **post hoc** dan tidak menggantikan CI 07 sebagai rujukan.
8. (29 Okt 2026, klarifikasi) **Aturan kesetaraan H3.** Protokol menulis |median selisih| < δ. `03_statistik.py` mengimplementasikan inklusi CI (kedua batas CI berada di dalam ±δ). Keduanya terpenuhi pada hasil primer (median 0, CI [0, 0]), jadi kesimpulan H3 tidak berubah. Naskah menyebut kedua kriteria dan mencatat klarifikasi ini.
