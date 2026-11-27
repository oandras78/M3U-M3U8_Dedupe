# Változásnapló

## 1.2.1
- Javítás: a lista végén, az utolsó szám után álló megjegyzések mentéskor már nem vesznek el.
- Javítás: üres lista megnyitásakor a táblázat kiürül, és az állapotsor jelzi, hogy a lista üres.
- Biztonság: a hangminta-gyorsítótár pickle helyett sima .npz fájl (allow_pickle=False), sérült vagy idegen fájlt figyelmen kívül hagy. A régi `.m3u_dedupe_hangminta.pkl` fájl nem használódik, törölhető; a hangminták egyszer újra elkészülnek.

## 1.2.0
- Több szempont egyszerre: a módok jelölőnégyzetek lettek (címke, fájlnév, útvonal, tartalom, hanganyag, hangminta tetszőleges kombinációban). ÉS: mindegyiknek egyeznie kell; VAGY: elég, ha bármelyik egyezik.

## 1.1.0
- Párhuzamos ujjlenyomat-készítés (ProcessPoolExecutor): 2 magon ~2,4x gyorsabb; megszakítható, hibánál soros tartalék.
- Ikon (make_icon.py) és verziószám: Névjegy ablak, ablakikon, `--version`, exe verzióinfó.
- Első indításkor (és a "Külső összetevők…" ablakban) hiányzó összetevők telepítése: numpy/miniaudio (pip, csak Python-futtatásnál), ffmpeg letöltése ellenőrző összeggel.
- `build_exe.py`: 64 és 32 bites exe (`--both`). A 32 bites exe-ben nincs Similarity mód.
- Hibajavítás: veszteségmentes (FLAC) formátum előnyben a "legnagyobb bitráta" megtartásánál.

## 1.0
- Címke/név/útvonal/bájt-hash/hangminta (Similarity) alapú duplikátum-keresés.
