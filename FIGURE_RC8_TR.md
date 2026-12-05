# COLLUM 1.0-rc8 candidate — Figure Studio

Bu değişiklik, rc7 bilimsel model motorunu değiştirmeyen bir görselleştirme aday güncellemesidir. Eski rc7 geometri ve koordinat kanıtları tarihsel olarak korunmuştur. rc8 paket doğrulaması henüz yapılmamıştır.

## Kullanım
- Ana editörde Figure düğmesini kullanın. Graphsene'in ayrı hücre/koordinasyon diyalogunda da Figure Studio düğmesi vardır (primitive, N4 ve diğer seçili modeller).
- Atom ve bağ ölçeğini ayrı seçin; element seçip renk düğmesine basın. Görünüm ve aydınlatmayı ayarlayın. Ayar değişikliği ana sahneye veya koordinatlara uygulanmaz.
- Orthographic ile geometrik olarak kalibre edilmiş Å ölçek çubuğu kullanılabilir. Perspective seçince ölçek çubuğu kapatılır; perspective görüntüde tek bir mutlak ölçek geçerli değildir.
- Preview, 900 px genişliğinde her paneli ayrı süreçte oluşturur. Kaydetme sırasında panel başına 1800, 2400 veya 3600 px kullanılabilir. PNG/TIFF çıktısında 600 dpi metadata bulunur; gerçek baskı boyutu piksel sayısına bağlıdır. PNG'de şeffaf arka plan tek panel için desteklenir.
- Add panel ile o anki yapı ve görünüm ayarlarının bağımsız kopyasını alın. Pencereyi kapatıp başka modele geçin ve tekrar açın. En fazla dört panel, bir veya iki sütun, otomatik A–D harfleri. Panel seçiminde farklı kadrajlar olabilir; her ortografik panelin kendi ölçeği vardır. Panel listesi oturum içindir, JSON preset ise görünüm ayarlarını diske kaydeder; model dosyası değildir.
- Graphsene ayrı diyalogundaki C–C/C–N/N–N çizgileri ana kafesin geometrik komşuluklarından gelir. Yerleştirilen metal atomlar görünür; yeni metal bağları tahmin edilmez. Bu görüntüler relakse yapılar değildir.

## Performans tasarımı
Canlı sahne ve render sahnesi ayrıdır. Önizleme ya da dışa aktarma düğmesi basılmadıkça yeni render yapılmaz. Tek arka plan işi, iptal imkanı, 180 saniye üst sınırı, önizlemede düşük poligon yoğunluğu, en fazla dört panel. Mevcut VTK glyph yöntemi kullanılır. Gerçek cihazlarda süre ve bellek değerlendirilmelidir; performans garantisi verilmez.

## Doğrulama
- `python -m unittest test_figure_rc8 -v`: ayarlar, ayrı snapshot, gerçek Graphsene primitive/rectangular koordinatları, ölçek çubuğu, PNG/TIFF panel birleştirme ve worker komutu.
- Mevcut 75 testlik regresyon ve bağımsız geometri denetimi değiştirilmedi.
- Native smoke artık Figure Studio açılışı, gerçek asenkron önizleme, iki panelli TIFF, 600 dpi, değişmeyen proje/kamera kontrolünü içerir. Frozen package smoke da bu sonucu zorunlu tutar.
- GitHub Actions üzerinden Ubuntu 22.04 + Windows testleri ve ardından private packaging çalıştırılmalı. Önce dev; main ve private release'e ancak kanıtlar incelendikten sonra aktarılmalı.
- Fiziksel GPU, WSLg ve interaktif performans için kullanıcı testi: 120 atom BN, 320 atom yüzey, N4, 4 panel 3600 px; uygulamanın tepki verdiğini, iptali, ölçekleri, renkleri, gerçek dosyaları kontrol edin. Mevcut otomatik smoke gerçek interaktif kullanılabilirlik testi değildir.
