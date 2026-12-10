# DotBase Store — registry

DotBase Store'un uygulama listesi. Mağaza (DotBase içindeki **Store** bölümü ya da `dotbase --app store`)
bu depodaki `registry/apps.json` dosyasını okur, her uygulamanın dosyasını o uygulamanın GitHub deposundaki
**son release**'ten indirir.

```
registry/apps.json      uygulamalar (id, ad, kategori, açıklama, ikon, gradyan, sürüm, platformlar)
registry/icons/*.svg    ikonlar
tools/add-app           tek komutla uygulama ekler ve apps.json'ı doğrular
tools/gen-icons.py      ilk ikonları DotBase kaynağından üretir
```

## Yeni uygulama eklemek

```bash
tools/add-app            # adı, kategoriyi, repoyu, platformu ve ikonu sorar
git push                 # ya da: tools/add-app --push
```

Mağaza kodu değişmez. Uygulamanın reposunda henüz release yoksa mağazada **Yakında** görünür;
release'e `asset_pattern` ile eşleşen bir dosya (`.deb` / `.wgt`) yüklendiği anda **Kur** düğmesi açılır.

Soru sormadan:

```bash
tools/add-app --name "Pdev" --category productivity --repo vagres91/pdev \
  --platform linux --package pdev --icon ~/pdev.svg --yes
tools/add-app --name "DB Music" --category tv --repo vagres91/dbmusic-tv \
  --platform tv --tizen-folder ~/Documents/DBMusicTV --yes
```

Doğrulama: `tools/add-app --validate` (yalnızca dosya), `tools/add-app --validate --online` (GitHub release'leri de).

## apps.json

```json
{
  "id": "music",
  "name": "DotBase Music",
  "category": "entertainment",
  "description": "…",
  "icon": "icons/music.svg",
  "gradient": ["#ff6341", "#873221"],
  "version": "3.5.0",
  "platforms": {
    "linux": { "type": "deb", "repo": "vagres91/Dotbase", "asset_pattern": "DotBase_*_amd64.deb",
               "package": "dot-base", "launch": ["dotbase", "--app", "music"] },
    "tv":    { "type": "wgt", "repo": "vagres91/dbmusic-tv", "asset_pattern": "DBMusic*.wgt",
               "tizen_id": "DBMusicTV1.DBMusic" }
  }
}
```

| Alan | Anlamı |
|---|---|
| `platforms.linux` | `.deb`; `pkexec apt-get install` ile kurulur (şifre sorulur). `package` = deb paket adı, `launch` = "Aç" komutu (program o paketle kurulmuş olmalı). |
| `platforms.tv` | `.wgt`; Samsung TV'ye Wi-Fi üzerinden `tizen install` / `sdb` ile kurulur. `tizen_id` = config.xml'deki `tizen:application id`. |
| `asset_pattern` | Release dosyası deseni; `*` herhangi bir metin, `?` tek karakter. |
| `version` | Release yokken gösterilen sürüm. Release varsa sürüm, etiketinden (`v3.5.0`) okunur. |

Aynı `package`'ı paylaşan uygulamalar (DotBase ve bölümleri) tek paket olarak kurulur/kaldırılır.

## Gizli (private) depolar

Mağaza → **Ayarlar → GitHub erişimi**: isteğe bağlı token (yalnızca o bilgisayarda, yalnızca kullanıcının
okuyabildiği bir dosyada saklanır). Token yoksa ve bilgisayarda `gh auth login` yapılmışsa onun girişi kullanılır.
Token bu depoya asla yazılmaz.
