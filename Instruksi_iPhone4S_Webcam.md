# iPhone 4S USB Webcam --- Panduan Backup, Instalasi, dan Pemulihan

Dokumen ini mencatat cara mencadangkan proyek, memasang dependensi,
menjalankan receiver di Linux Mint, dan gambaran porting ke Windows.

> **Status proyek saat dokumen dibuat** - iPhone: iPhone 4S, iOS 6.1.3,
> jailbreak. - Aplikasi iPhone: `4SWebcam`, Bundle ID
> `com.4swebcam`. - Protokol: TCP port `4747`, setiap frame JPEG
> diawali panjang data 4-byte (big-endian). - Receiver Linux: Python +
> FFmpeg + `v4l2loopback`. - Virtual camera Linux: `/dev/video10`, label
> `iPhone 4S Webcam`. - Target receiver terakhir: satu output 640×480 di
> `/dev/video10`, FPS mengikuti frame masuk (Follow Source).
>
> **Catatan:** eksperimen 720p belum dinyatakan berhasil. Log terakhir
> menunjukkan FFmpeg gagal mengenali ukuran JPEG (`unspecified size`)
> dan virtual camera belum selalu siap sebagai perangkat capture.
> Gunakan konfigurasi stabil yang sudah terbukti, jangan menganggap 720p
> sudah berfungsi.

------------------------------------------------------------------------

## 1. Apa saja yang wajib dicadangkan?

Cadangkan **seluruh folder proyek**, bukan hanya `receiver.py`. Minimal
simpan:

-   Source aplikasi iOS/Theos (`ios/4SWebcam/`).
-   Source receiver Linux (`linux/receiver.py`).
-   File `.deb` aplikasi iPhone yang sudah berhasil dipasang.
-   File konfigurasi, ikon, Makefile, dan skrip launcher jika ada.
-   Backup receiver yang masih berguna.
-   Dokumen ini.

Jangan jadikan `__pycache__/` sebagai file penting; itu cache Python dan
akan dibuat ulang.

### Buat arsip backup

Sesuaikan nama folder jika lokasi proyek berubah:

``` bash
cd ~/Downloads/Programs/iPhone4S-USB-Webcam
tar -czf "$HOME/iPhone4S-USB-Webcam-backup-$(date +%F).tar.gz" 4sbuild
```

Periksa arsip:

``` bash
tar -tzf ~/iPhone4S-USB-Webcam-backup-*.tar.gz | head -50
```

Simpan salinan arsip di HDD/flashdisk/cloud. Idealnya punya dua salinan
di media berbeda.

### Backup hanya folder Linux

``` bash
cd ~/Downloads/Programs/iPhone4S-USB-Webcam/4sbuild
tar -czf "$HOME/iPhone4S-linux-backup-$(date +%F).tar.gz" linux
```

### Pulihkan arsip

Contoh memulihkan backup penuh ke folder Downloads:

``` bash
mkdir -p ~/Downloads/Programs/iPhone4S-USB-Webcam
tar -xzf ~/iPhone4S-USB-Webcam-backup-YYYY-MM-DD.tar.gz \
  -C ~/Downloads/Programs/iPhone4S-USB-Webcam
```

Ganti `YYYY-MM-DD` dengan tanggal arsip yang benar. Jangan mengekstrak
ke folder proyek aktif sebelum memastikan tidak menimpa perubahan yang
masih diperlukan.

------------------------------------------------------------------------

## 2. Dependensi Linux Mint / Ubuntu

Paket utama untuk receiver dan virtual camera:

``` bash
sudo apt update
sudo apt install -y \
  python3 \
  ffmpeg \
  v4l-utils \
  v4l2loopback-dkms \
  iproxy \
  usbmuxd \
  libimobiledevice-utils
```

Keterangan:

  Paket                      Fungsi
  -------------------------- --------------------------------------------
  `python3`                  Menjalankan receiver
  `ffmpeg`                   Decode JPEG dan mengirim video ke V4L2
  `v4l-utils`                Memeriksa perangkat dan format kamera
  `v4l2loopback-dkms`        Membuat virtual camera `/dev/video10`
  `iproxy`                   Meneruskan koneksi USB iPhone ke TCP lokal
  `usbmuxd`                  Komunikasi USB dengan perangkat Apple
  `libimobiledevice-utils`   Utilitas diagnosis perangkat Apple

`iproxy` kadang tersedia melalui paket `libusbmuxd-tools`, tergantung
versi distro. Jika `iproxy` tidak ditemukan setelah instalasi, cari
paket yang menyediakannya:

``` bash
apt search iproxy
```

### Muat modul virtual camera

Hentikan receiver/FFmpeg lebih dulu (`Ctrl+C`), kemudian:

``` bash
sudo modprobe v4l2loopback devices=1 video_nr=10 \
  card_label="iPhone 4S Webcam" exclusive_caps=1
```

Verifikasi:

``` bash
ls -l /dev/video10
cat /sys/module/v4l2loopback/parameters/exclusive_caps
v4l2-ctl --list-devices
```

Dengan `exclusive_caps=1`, virtual camera dapat terlihat sebagai Video
Output sebelum proses producer (FFmpeg) aktif. Setelah producer membuka
device, aplikasi konsumen seharusnya melihatnya sebagai Video Capture.
Jalankan receiver sebelum membuka aplikasi kamera/OBS.

Jika modul sedang dipakai, jangan paksa unload. Hentikan aplikasi yang
memakai `/dev/video10` dahulu.

------------------------------------------------------------------------

## 3. Sambungkan iPhone

### Mode USB

Terminal 1:

``` bash
iproxy 4747 4747
```

Terminal 2:

``` bash
cd ~/Downloads/Programs/iPhone4S-USB-Webcam/4sbuild/linux
python3 receiver.py --host 127.0.0.1
```

Lalu buka aplikasi **4SWebcam** di iPhone dan tekan **Start**.

### Mode Wi-Fi

Cari alamat IP iPhone di jaringan Wi-Fi yang sama dengan laptop.
Jalankan receiver dengan IP tersebut:

``` bash
cd ~/Downloads/Programs/iPhone4S-USB-Webcam/4sbuild/linux
python3 receiver.py --host ALAMAT_IP_IPHONE
```

Contoh (ganti sesuai IP aktual):

``` bash
python3 receiver.py --host 192.168.1.5
```

Pastikan port TCP `4747` tidak diblokir firewall/router.

### Menghentikan

Tekan `Ctrl+C` pada terminal receiver dan terminal `iproxy`. Hentikan
streaming dari aplikasi iPhone.

------------------------------------------------------------------------

## 4. Verifikasi dan diagnosis Linux

### Periksa perangkat

``` bash
v4l2-ctl --list-devices
```

### Periksa proses yang memakai virtual camera

``` bash
sudo fuser -v /dev/video10
pgrep -af 'receiver.py|ffmpeg|ffplay|iproxy'
```

### Periksa format virtual camera

``` bash
v4l2-ctl -d /dev/video10 --all
v4l2-ctl -d /dev/video10 --get-fmt-video
```

### Tes gambar

Lakukan saat receiver sudah berjalan dan iPhone sedang streaming:

``` bash
ffplay -f v4l2 -video_size 640x480 /dev/video10
```

Jika FFplay/OBS hitam: 1. Pastikan iPhone menampilkan status streaming
aktif. 2. Pastikan receiver terhubung dan tidak berhenti. 3. Pastikan
FFmpeg menggunakan `/dev/video10` (`sudo fuser -v /dev/video10`). 4.
Pastikan producer sudah aktif sebelum membuka OBS. 5. Periksa log
receiver/FFmpeg. Jangan menyimpulkan kamera rusak hanya dari `ffplay`
sebelum producer aktif.

### Resolusi 720p

Untuk 720p, tiga hal harus cocok: 1. Aplikasi iPhone benar-benar
mengirim JPEG 1280×720. 2. Receiver mengatur output FFmpeg 1280×720. 3.
Aplikasi konsumen memilih 1280×720.

Mengubah ukuran output FFmpeg saja dapat sekadar memperbesar gambar
640×480 (upscale), bukan menghasilkan detail 720p asli. Pengujian
terakhir pernah menghasilkan
`Could not find codec parameters ... unspecified size`; jadi jangan
menganggap 720p sudah beres sebelum diuji end-to-end.

### FPS Follow Source

Receiver yang menggunakan timestamp kedatangan frame dan tidak
menetapkan `-framerate`/FPS tetap dimaksudkan untuk mengikuti cadence
frame dari iPhone. `-vsync 0` pada FFmpeg versi lama sudah deprecated;
versi baru merekomendasikan `-fps_mode passthrough`. Jangan mengganti
opsi ini secara membabi buta sebelum menguji versi FFmpeg dan output
V4L2. Hindari menambahkan `-r 15` atau `-r 30` jika ingin Follow Source.

------------------------------------------------------------------------

## 5. Membangun ulang aplikasi iPhone (opsional)

Ini hanya diperlukan jika aplikasi iPhone terhapus dan file `.deb`
cadangan tidak tersedia, atau source ingin diubah.

Theos dan toolchain iOS ARM diperlukan. Jika Theos sudah pernah
dipasang, cek:

``` bash
echo "$THEOS"
ls "$HOME/theos"
```

Contoh environment build:

``` bash
export THEOS="$HOME/theos"
export PATH="$THEOS/bin:$THEOS/toolchain/linux/iphone/bin:$PATH"
```

Masuk ke direktori proyek tweak:

``` bash
cd ~/Downloads/Programs/iPhone4S-USB-Webcam/4sbuild/ios/4SWebcam
make clean
make package
```

Paket `.deb` biasanya dihasilkan di direktori proyek. Temukan dengan:

``` bash
find . -maxdepth 2 -type f -name '*.deb' -print
```

**Paling mudah untuk pemulihan:** simpan file `.deb` yang sudah
diketahui berfungsi. Jangan bergantung pada build ulang jika toolchain
Theos/toolchain ARM tidak ikut dicadangkan.

------------------------------------------------------------------------

## 6. Apakah bisa dipakai di Windows?

**Bisa secara konsep, tetapi receiver Linux saat ini tidak bisa langsung
dijalankan apa adanya di Windows.**

Alasannya: - Linux menggunakan V4L2 dan `/dev/video10`. - Windows
menggunakan DirectShow/Media Foundation dan perangkat kamera virtual
Windows. - `v4l2loopback` adalah modul kernel Linux, bukan driver
Windows. - Protokol dari iPhone (TCP port 4747 + JPEG length-prefix)
dapat tetap dipakai; bagian yang perlu diganti adalah backend output
kamera virtual.

### Rancangan port Windows

Komponen yang diperlukan: 1. Aplikasi iPhone 4S yang sama (selama
jaringan dan port dapat dijangkau). 2. Python 3 untuk receiver TCP. 3.
FFmpeg untuk decode JPEG/konversi frame (opsional, tergantung
implementasi). 4. Backend virtual camera Windows, misalnya UnityCapture
atau solusi virtual camera yang kompatibel. 5. OBS untuk memilih
perangkat kamera virtual tersebut.

Untuk implementasi Python, salah satu pendekatan adalah `pyvirtualcam`
dengan backend Windows yang didukung (misalnya UnityCapture). Backend
dan driver virtual camera harus dipasang terpisah; `pyvirtualcam`
sendiri bukan pengganti driver kernel.

### Instalasi dasar Windows

Pasang: - Python 3 64-bit. - FFmpeg Windows build dan tambahkan
`ffmpeg.exe` ke PATH. - Driver virtual camera Windows yang dipilih
(misalnya UnityCapture). - OBS Studio (untuk pengujian/pemakaian).

Cek Python dan FFmpeg di PowerShell:

``` powershell
py --version
ffmpeg -version
```

Paket Python yang mungkin diperlukan untuk receiver Windows:

``` powershell
py -m pip install --upgrade pip
py -m pip install pyvirtualcam
```

**Penting:** ini baru dependensi dasar untuk jalur port Windows, bukan
installer siap pakai. `receiver.py` Linux saat ini memanggil FFmpeg
dengan output `-f v4l2 /dev/video10`; bagian tersebut harus ditulis
ulang agar mengirim frame ke backend virtual camera Windows. Jangan
sekadar mengganti `/dev/video10` menjadi nama kamera Windows---format
output FFmpeg-nya berbeda.

USB forwarding di Windows juga berbeda dari Linux `iproxy`; bisa memakai
`iproxy.exe` dari paket libusbmuxd yang kompatibel atau gunakan Wi-Fi
sebagai jalur awal yang lebih sederhana.

------------------------------------------------------------------------

## 7. Checklist backup sebelum mengubah proyek

-   [ ] Arsip seluruh folder `4sbuild`.
-   [ ] Simpan file `.deb` aplikasi iPhone yang terakhir diketahui
    berfungsi.
-   [ ] Simpan `receiver.py` yang terakhir diketahui berfungsi.
-   [ ] Simpan backup receiver lama dan catat mana yang stabil.
-   [ ] Simpan ikon, Makefile, source iOS, serta file konfigurasi.
-   [ ] Catat versi Linux Mint, kernel, Python, dan FFmpeg:

``` bash
cat /etc/os-release
uname -r
python3 --version
ffmpeg -version | head -3
```

-   [ ] Uji arsip dengan `tar -tzf`.
-   [ ] Simpan arsip di media lain.

## 8. Prinsip pemulihan cepat

Jika proyek terhapus: 1. Ekstrak arsip ke folder kerja. 2. Pasang
dependensi Linux pada bagian 2. 3. Muat `v4l2loopback` dengan
konfigurasi pada bagian 2. 4. Jalankan `iproxy` untuk USB atau gunakan
IP iPhone untuk Wi-Fi. 5. Jalankan `receiver.py`. 6. Start streaming di
aplikasi iPhone. 7. Buka OBS dan pilih **iPhone 4S Webcam**.

Jika aplikasi iPhone terhapus, pasang ulang `.deb` cadangan melalui
metode instalasi yang sesuai untuk iOS 6.1.3 jailbreak. Simpan salinan
paket dan jangan mengandalkan source saja.

made with ChatGPT Go, thx you, LOL
