# Рендер часов

Нужны Python 3.11+, `bpy` 5.x, `numpy`, `opencv-python`, `shapely`. Все размеры в миллиметрах.

```bash
python3 seq.py desk            # 121 горизонтальный кадр, 1920×1080
python3 seq.py mob             # 97 вертикальных, 900×1500
python3 herobeat.py desk       # ход баланса на первом кадре, то же для mob
python3 stills.py mech dialm crown strap beat watch-steel front-steel   # макро и исполнения
python3 build_assets.py        # промежуточные кадры, WebP и паки в ../public
python3 export_glb.py          # модель для three.js
```

Готовые кадры пропускаются, поэтому рендер можно прерывать. На двух ядрах без видеокарты кадр занимает 15–30 секунд.
