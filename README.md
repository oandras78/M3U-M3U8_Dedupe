# M3U-M3U8 Dedupe

[Magyar](#magyar) | [English](#english)

---

## Magyar

### Duplikált zeneszámok eltávolítása M3U és M3U8 lejátszási listákból

Az **M3U-M3U8 Dedupe** egy Windowsos grafikus segédprogram, amely M3U és M3U8 lejátszási listákban keresi a duplikált zenei bejegyzéseket. A találatokat áttekinthető csoportokba rendezi, és segít kiválasztani, melyik példány maradjon meg.

### Főbb funkciók

- **Előadó + cím:** ID3 tagek alapján, ezek hiányában a fájlnév vagy az `EXTINF` sor alapján.
- **Fájlnév:** kiterjesztés, kis- és nagybetűk, valamint ékezetek figyelmen kívül hagyásával.
- **Teljes elérési út:** ugyanazon fájl ismételt hivatkozásainak keresése.
- **Teljes fájltartalom:** bájtra pontos SHA-256 összehasonlítás.
- **MP3 hangtartalom:** azonos hangadat keresése az ID3 és APE tagek kihagyásával.
- **Hangminta-hasonlóság:** ugyanazon felvétel felismerése eltérő bitráta vagy formátum esetén is.

Beállítható a zeneszámok időtartamának eltérési tűrése és a hangminta-mód hasonlósági küszöbe. A program automatikusan javaslatot tesz a megtartandó példányra bitráta, hossz vagy fájlméret alapján; a döntés kézzel is módosítható.

### Használat

1. Nyisd meg a programot, majd válaszd ki az `.m3u` vagy `.m3u8` lejátszási listát.
2. Válaszd ki, mi alapján keresse a duplikációkat.
3. Állítsd be a hossz-tűrést és a megtartási szempontot, ha szükséges.
4. Ellenőrizd a csoportokat. Dupla kattintással módosíthatod egy bejegyzés „marad / törlendő” állapotát.
5. Kattints a **Mentés másként** gombra, és mentsd el az új, tisztított listát.

A program alapértelmezés szerint új, `_dedup` végződésű fájlba ment, így az eredeti lejátszási lista változatlan marad. A mentés megőrzi a playlist fejlécét és a bejegyzésekhez tartozó metaadat-sorokat.

### Külső összetevők

Az alapvető keresési módokhoz nincs szükség külső Python-csomagokra.

A hangminta-alapú összehasonlításhoz **NumPy** és **miniaudio** szükséges:

```bash
python -m pip install numpy miniaudio
```

Az **FFmpeg** opcionálisan használható további hangformátumok (például M4A vagy WMA) dekódolásához. A program tartalmaz külső összetevőket kezelő ablakot, amely segíthet a szükséges komponensek telepítésében.

A hangminta-mód a zeneszám első legfeljebb 20 percét vizsgálja; a 3 másodpercnél rövidebb vagy nem dekódolható fájlok ebben a módban nem vizsgálhatók.

### Fontos

A program új playlistet készít, és nem törli a zenefájlokat a számítógépről. Mentés után ellenőrizd a létrehozott listát a használt lejátszóban, mielőtt az eredetit lecserélnéd.

### Hibajelentés és letöltés

- [GitHub projekt](https://github.com/oandras78/M3U-M3U8_Dedupe)
- [Hibajelentés (Issues)](https://github.com/oandras78/M3U-M3U8_Dedupe/issues)
- [Letöltések / Releases](https://github.com/oandras78/M3U-M3U8_Dedupe/releases)

---

## English

### Remove duplicate tracks from M3U and M3U8 playlists

**M3U-M3U8 Dedupe** is a Windows GUI utility that finds duplicate music entries in M3U and M3U8 playlists. It groups matches and helps you choose which copy to keep.

### Features

- **Artist + title:** uses ID3 tags, or the filename / `EXTINF` entry when tags are unavailable.
- **Filename:** ignores the extension, letter case, and accents.
- **Full path:** finds repeated references to the same file path.
- **Full file contents:** exact SHA-256 comparison.
- **MP3 audio content:** compares audio data while excluding ID3 and APE tags.
- **Audio fingerprint similarity:** can identify the same recording across different bitrates or formats.

You can set a duration tolerance and a similarity threshold for fingerprint mode. The application suggests which copy to keep based on bitrate, duration, or file size. You can also change the keep/remove decision manually.

### How to use

1. Open the application and select an `.m3u` or `.m3u8` playlist.
2. Choose the duplicate detection method.
3. Configure duration tolerance and the preferred copy criteria if needed.
4. Review the groups. Double-click an entry to toggle its status between “keep” and “remove”.
5. Click **Save As** and save the cleaned playlist.

By default, the application saves a new file with the `_dedup` suffix, leaving the original playlist untouched. The playlist header and entry metadata lines are preserved.

### Optional dependencies

Basic search methods do not require additional Python packages.

Audio fingerprint comparison requires **NumPy** and **miniaudio**:

```bash
python -m pip install numpy miniaudio
```

**FFmpeg** can optionally decode additional audio formats, such as M4A or WMA. The application includes a dependency-management window to help install the required components.

Fingerprint mode analyzes up to the first 20 minutes of a track. Files shorter than 3 seconds or files that cannot be decoded are not available for comparison in this mode.

### Important

The application creates a cleaned playlist; it does not delete music files from your computer. Check the output playlist in your player before replacing your original playlist.

### Issues and downloads

- [GitHub repository](https://github.com/oandras78/M3U-M3U8_Dedupe)
- [Bug reports (Issues)](https://github.com/oandras78/M3U-M3U8_Dedupe/issues)
- [Releases / Downloads](https://github.com/oandras78/M3U-M3U8_Dedupe/releases)
