# Neuro Circuit

Projekt do nauki Pythona. Ćwiczę tu czytanie kodu symulacji i szukanie błędów w odtwarzaniu przejazdów. Na przykład sprawdzam, czy po przekroczeniu mety duch wraca na start razem z liderem.

![Trening na torze C i odtworzenie nieudanego przejazdu](trening.gif)

Uruchom **Demo.cmd**. Na żywo startują 72 auta z losowymi sieciami neuronowymi. Na torze C obserwuj, ile z nich zdoła pokonać trzy okrążenia. Potem przełącz na trudniejszy tor A.

- **1× – 8×** zmienia tempo. Spacja zatrzymuje jazdę i trening.
- **G** pokazuje lub ukrywa ducha. Pomarańczowa linia to jego trasa, czerwony krzyżyk oznacza miejsce wypadnięcia.
- **R** lub **Od zera** powtarza trening od pierwszej generacji z tym samym ziarnem losowym. Zmiana toru i zamknięcie okna kończą bieżącą sesję. Postęp jest przechowywany w pamięci.

### Jak działa trening

Sieć 6 → 8 → 2 wybiera skręt i przyspieszenie na podstawie pięciu odległości do pobocza i prędkości. Auta nie zderzają się ze sobą. O wypadnięciu decyduje środek pojazdu.

Próba trwa do trzech okrążeń, wypadnięcia lub dwóch sekund bez postępu. Limit całej generacji to 30 sekund czasu symulacji. Pierwszeństwo mają auta na mecie z najkrótszym czasem. Pozostałe oceniam według postępu kątowego. Osiem najlepszych przechodzi dalej, reszta to ich mutacje. Po sukcesie zmniejsza się siła mutacji. Trening trwa bez limitu generacji, a wykres pokazuje ostatnie 50.

### Duch

Po generacji z wypadkami wybieram spośród rozbitych aut to, które zaszło najdalej. Zapisuję tylko jego ostatnie, nieudane okrążenie. Duch odtwarza je w oryginalnym tempie od początku każdego okrążenia lidera. Po wypadnięciu czeka przy krzyżyku. Jeśli lider jest szybszy, może rozpocząć kolejne okrążenie wcześniej. Po czystej generacji zostaje ostatni dostępny duch.

### Uruchomienie z terminala

Python 3.12 z Tk. Wytrenowane wcześniej modele są potrzebne tylko w dodatkowym trybie porównań.

```sh
python -m pip install -r requirements.txt
python race.py
python -m unittest
```

### Dodatkowy tryb porównań

Uruchom `python replay.py` lub **Porownanie.cmd**. Ten tryb korzysta z zapisanego eksperymentu.

Zacznij od toru B. Złoty kierowca trenował tylko na A. Zielony ćwiczył na A i B, a o awansie decydował słabszy wynik. Toru C żaden z nich nie widział w treningu.

| Trening | Tor A | Tor B | Tor C |
|---|---:|---:|---:|
| A | 1,673 | 0,426 | 0,016 |
| A i B | 1,673 | 1,662 | 0,989 |

Wyniki w okrążeniach dla generacji 40, seed 0, 330 kroków na trasę. Druga grupa miała dwa razy więcej przejazdów treningowych. To porównanie jednego eksperymentu. Postęp liczę ze zmiany kąta względem środka trasy, a wypadnięcie z toru sprawdzam w środku auta.

Odznacz **Dwa treningi**, żeby porównać pierwszą generację z dowolną późniejszą na pojedynczym treningu A. Suwak wybiera generację, spacja zatrzymuje jazdę, R powtarza próbę.

`python engine.py` trenuje ponownie i zastępuje drivers.npz. `python -m unittest` uruchamia testy. Python 3.12 z Tk.

Wojciech Żydek · 22.12.2026
