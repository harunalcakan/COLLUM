# COLLUM rc7 — v16 doğrulama güncellemesi
Bilimsel kaynak kodu rc7 ile aynıdır. Yeni iki doğrulama betiği ve test altyapısı eklenmiştir. Bu arşiv private çalışma içindir; lisans onayı yoktur.

## WSL/Linux (mevcut collum-q1 ortamı)
Arşivi ayrı klasöre açıp bu klasöre geçin. `conda activate collum-q1`.
`python -m pip show ase spglib gemmi` ile kontrol edin. Eksikse yalnız eksik paketleri kurun; tüm Conda ortamını yeniden kurmayın.
`bash Validate_rc7_WSL.sh` ile yeni katalog, aktarım ve regresyon testleri çalışır. QE/ICET eski hesaplarını tekrarlamaz. Sonuç ZIP yolunu terminal yazdırır.

## Windows native
ZIP'i Windows tarafında açın, klasörün içinde PowerShell çalıştırın:
`powershell -NoProfile -ExecutionPolicy Bypass -File .\Validate_Windows.ps1`
Python 3.12, Tk ve py launcher gerekir. Betik Windows kullanıcı dizininde evidence ZIP oluşturur. Gerçek Windows çalıştırması bu revizyonda yapılmadı.

## macOS
Private GitHub deposuna açılmış kaynak klasörü yükleyin (ZIP'in kendisi değil, .github dahil kaynak ağacı). Actions / Cross-platform regression and graphical smoke iş akışını çalıştırın. macOS sonucu ve loglarını indirin; otomatik smoke testi native kullanıcı deneyimini tek başına kanıtlamaz. Henüz remote CI çalıştırılmadı.
