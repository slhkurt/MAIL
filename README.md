# 12 Kalıcı E-posta Adresi Kayıt Sistemi

Bu proje GitHub Actions üzerinden tek çalıştırmada **tam 12 adres kaydı** üretir. Python standart kütüphanesi dışında `pip` bağımlılığı yoktur.

> **Gerçekçilik ve kapsam:** Araç e-posta sağlayıcısında hesap veya posta kutusu açmaz. `plus_alias` mevcut bir posta kutusunun sağlayıcı destekliyorsa yönlendirebileceği alias biçimleri önerir. `domain_template` ilgili alan adı altında kullanılabilecek adres şablonları üretir. Gerçek posta teslimatı, alan adı sahipliği, kutu oluşturma ve alias desteği sağlayıcı ayarlarına bağlıdır. CAPTCHA, SMS, hesap doğrulaması veya sağlayıcı kontrolleri atlatılmaz. `permanent: true`, yalnızca bu depodaki kaydın kalıcı saklanmasını ifade eder.

## Özellikler

- Tam 12 kayıt: `#01`–`#12`; 13. kayıt üretilmez.
- `plus_alias`: `kullanici+kutu-01@example.com` biçimi.
- `domain_template`: `kutu-01@example.com` biçimi.
- Aynı adres yeniden üretildiğinde `created_at` ve `label` korunur; `updated_at` yenilenir.
- Temel adres, ön ek veya mod değiştiğinde farklı adresin eski oluşturulma tarihi taşınmaz.
- JSON, CSV ve TXT dosyaları.
- GitHub Actions özeti ve 90 günlük artifact.
- Değişen `data/` çıktılarının otomatik commit/push edilmesi.
- Python 3.12 ve 3.13 üzerinde otomatik kalite kontrolü.
- Harici servis, API anahtarı, ücretli servis veya `pip` paketi yoktur.

## Dizin yapısı

```text
.
├── .github/workflows/
│   ├── create-12-permanent-mails.yml
│   └── python-quality.yml
├── scripts/
│   ├── __init__.py
│   └── generate_12_mails.py
├── tests/
│   └── test_generate_12_mails.py
├── data/                         # Üretim çıktıları (ilk çalıştırmada oluşur)
│   ├── kalici_mailler_12.json
│   ├── kalici_mailler_12.csv
│   └── kalici_mailler_12.txt
└── README.md
```

## GitHub kurulumu

1. Dosyaları GitHub deposunun kök dizinine ekleyin.
2. **Gerçek adres kullanmadan önce depoyu Private yapın.** Workflow, herkese açık depoda çalışmayı güvenlik nedeniyle reddeder. E-posta girdisi ve üretilen kayıtlar kişisel veri içerebilir.
3. `Settings > Actions > General > Workflow permissions` bölümünde `Read and write permissions` seçeneğini etkinleştirin.
4. Kurum/depo politikalarının `GITHUB_TOKEN` yazma iznini engellemediğini doğrulayın.
5. Değişiklikleri varsayılan dala gönderin.

Üretim workflow'u `contents: write` izni ister. Python kalite workflow'u yalnızca `contents: read` kullanır.

## Tek tıkla çalıştırma

1. Depoda **Actions** sekmesini açın.
2. **12 Kalıcı E-posta Kaydı Oluştur** workflow'unu seçin.
3. **Run workflow** düğmesine basın.
4. Güvenli kullanım için `Settings > Secrets and variables > Actions > New repository secret` yolundan `BASE_EMAIL` adlı secret oluşturup temel adresi bu alana kaydedin. Workflow formundaki `base_email` alanını boş bırakın.
5. Secret kullanmayacaksanız, yalnızca depo Private olduktan sonra `base_email` alanına adres girin.
6. `prefix` alanını girin veya varsayılan `kutu` değerini kullanın.
7. `mode` alanında `plus_alias` veya `domain_template` seçin.
8. **Run workflow** ile başlatın.

### Modların örneği

Temel adres: `kullanici@example.com`, ön ek: `kutu`.

- `plus_alias`: `kullanici+kutu-01@example.com` … `kullanici+kutu-12@example.com`
- `domain_template`: `kutu-01@example.com` … `kutu-12@example.com`

İkinci biçimde `kutu-01@example.com` posta kutusunun mevcut olduğu varsayılmaz. Alan adı sahibi veya e-posta yöneticisi ilgili kutuları ayrıca tanımlamalıdır.

## Üretilen dosyalar

| Dosya | Açıklama |
|---|---|
| `data/kalici_mailler_12.json` | 12 kayıt ve tüm alanlar |
| `data/kalici_mailler_12.csv` | Başlık satırı ve 12 kayıt |
| `data/kalici_mailler_12.txt` | Alt alta 12 adres |
| Actions özeti | 12 satırlık Markdown tablosu ve TXT kopyalama bloğu |
| `kalici-mailler-12` artifact'i | JSON, CSV ve TXT; 90 gün saklanır |

Git'e gönderilen `data/` dosyaları depoda siz silene/değiştirene kadar kalır. Artifact saklama süresi ise 90 gündür.

## Yerel çalıştırma

Python 3.12 önerilir. Harici paket yüklemeniz gerekmez.

```bash
python3 scripts/generate_12_mails.py \
  --base-email "kullanici@example.com" \
  --prefix "kutu" \
  --mode "plus_alias" \
  --out-dir "data"
```

Alan adı şablonu:

```bash
python3 scripts/generate_12_mails.py \
  --base-email "kullanici@example.com" \
  --prefix "kutu" \
  --mode "domain_template" \
  --out-dir "data"
```

## Testler

```bash
python3 -m unittest discover -s tests -v
```

Testler; 12 kayıt sınırını, iki üretim modunu, idempotensiyi, giriş doğrulamasını, çıkış kodlarını, üç dosyanın içeriğini ve mevcut JSON kayıt bütünlüğünü denetler. GitHub Actions ayrıca Python 3.12/3.13 kalite workflow'unda testleri ve derleme kontrolünü çalıştırır.

## GitHub'a gönderme

```bash
git add README.md scripts/ tests/ .github/workflows/
git commit -m "12 adres kayıt sistemi ve CI kontrollerini ekle"
git push origin HEAD
```

İlk başarılı Actions üretiminden sonra `data/` çıktıları da workflow tarafından commit edilir.

## Güvenlik ve hata yönetimi

- Geçersiz e-posta, ön ek veya mod Türkçe hata mesajı ve sıfırdan farklı çıkış kodu üretir.
- Plus alias biçiminde üretilen yerel bölümün 64 karakter sınırı da denetlenir.
- Dosya sistemi hataları yakalanır ve sıfırdan farklı kodla bildirilir.
- Workflow yalnızca Private depoda üretim yapar; herkese açık depoda üretim adımını durdurur. En güvenli kullanım `BASE_EMAIL` Actions secret'ıdır. Workflow formuna yazılan normal input, secret değildir; public depoda gerçek adres girmeyin. Adres loglarda ayrıca maskelenir.
- Private depo kullanılsa bile depoya erişimi olan kişiler üretilen adres kayıtlarını görebilir. Erişim izinlerini sınırlayın.
- Araç e-posta göndermez, gelen kutusunu kontrol etmez, hesap doğrulamaz ve adresin teslimat alabileceğini kanıtlamaz.
