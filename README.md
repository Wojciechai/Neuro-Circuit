# Neuro Circuit

72 auta. Każde widzi tylko pięć odległości do pobocza i własną prędkość. Sieć 6 → 8 → 2 wybiera skręt i przyspieszenie. Osiem najlepszych sterowników przechodzi dalej, reszta to ich mutacje.

```sh
python -m pip install -r requirements.txt
python race.py
```

Zacznij od toru B. Złoty kierowca trenował tylko na A. Zielony ćwiczył na A i B, a o awansie decydował słabszy wynik. Toru C żaden z nich nie widział w treningu.

| Trening | Tor A | Tor B | Tor C |
|---|---:|---:|---:|
| A | 1,673 | 0,426 | 0,016 |
| A i B | 1,673 | 1,662 | 0,989 |

Wyniki w okrążeniach dla generacji 40, seed 0, 330 kroków na trasę. Druga grupa miała dwa razy więcej przejazdów treningowych. To porównanie jednego eksperymentu. Postęp liczę ze zmiany kąta względem środka trasy, a wypadnięcie z toru sprawdzam w środku auta.

Odznacz **Dwa treningi**, żeby porównać pierwszą generację z dowolną późniejszą na pojedynczym treningu A. Suwak wybiera generację, spacja zatrzymuje jazdę, R powtarza próbę.

`python engine.py` trenuje ponownie i zastępuje drivers.npz. `python -m unittest` uruchamia testy. Python 3.12 z Tk.

Wojciech Żydek · 22.12.2026
