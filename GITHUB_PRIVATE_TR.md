# COLLUM GitHub çalışma düzeni (özel depo)

- main: doğrulanmış kaynak; dev: geliştirme. Python dosyalarının 83/83 hash'i denetlenmiş rc7 staging ile aynıdır.
- Actions: her push ve PR'da Windows ve Ubuntu 22.04 koşucularında kaynak testleri; Private native packaging trial manuel çalışır, test edilmiş Pillow/Tk hidden importlarını ekler. CI koşuları henüz yapılmadı.
- Paketleme başarılı olursa GitHub Actions artifact olarak Windows ZIP ve Linux tar.gz ile SHA256 getirir; otomatik public release yoktur.
- Geliştirici bilgisayarının önceki derlemeleri özel draft release'de saklanabilir; bunların CI kaynak ve paket karşılığı yeniden kurulmuş sayılmaz.
- Makale, ESI, ham doğrulama paketleri ve üçüncü taraf arşivleri Git'e eklenmez. Public repository/release öncesi haklar, lisans, dağıtılan bağımlılıklar (Numba/TBB dahil), bağımsız kullanıcı ve yazar onayı gerekir.
- Eski paketleri değiştirmek yerine yeni sürüm etiketi kullan. Makalenin dayandığı rc7 kaynağı korunmalı.
