
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
from typing import Dict, List, Tuple, Any


class Manager:
    """
    Accountant/warehouse manager.
    Całe dane trzymane wewnątrz obiektu (brak zmiennych globalnych).
    """

    def __init__(self) -> None:
        self.balance: int = 0
        self.inventory: Dict[str, int] = {}
        self.history: List[Tuple[Any, ...]] = []
        self._commands = {}
        self._max_script_depth = 5  # zabezpieczenie przed nieskończoną rekurencją
        self.assign()

    # ---------- ROUTING ----------
    def assign(self) -> None:
        """Przypisz nazwy poleceń do metod."""
        self._commands = {
            "saldo": self.cmd_saldo,
            "zakup": self.cmd_zakup,
            "sprzedaz": self.cmd_sprzedaz,
            "sprzedaż": self.cmd_sprzedaz,
            "konto": self.cmd_konto,
            "lista": self.cmd_lista,
            "magazyn": self.cmd_magazyn,
            "przeglad": self.cmd_przeglad,
            "przegląd": self.cmd_przeglad,
            "zapisz": self.cmd_zapisz_json,
            "wczytaj": self.cmd_wczytaj_json,
            "zapisz_operacje": self.cmd_zapisz_operacje_txt,
            "wczytaj_scenariusz": self.cmd_wykonaj_scenariusz,
            "pomoc": self.cmd_pomoc,
            "koniec": self.cmd_koniec,
        }

    def execute(self, command: str, *args: str) -> None:
        """Uruchom komendę po nazwie."""
        if not command:
            return
        fn = self._commands.get(command)
        if not fn:
            print(f"Nieznana komenda: {command}. Napisz 'pomoc' aby zobaczyć listę.")
            return
        try:
            fn(*args)
        except TypeError:
            # np. zła liczba argumentów
            print("Błędne argumenty. Użyj 'pomoc' aby sprawdzić składnię.")
        except ValueError as e:
            print(f"Błąd wartości: {e}")
        except FileNotFoundError as e:
            print(f"Plik nie istnieje: {e}")
        except json.JSONDecodeError:
            print("Błędny format JSON podczas wczytywania.")
        except Exception as e:
            print(f"Nieoczekiwany błąd: {e}")

    # ---------- POMOC ----------
    def cmd_pomoc(self) -> None:
        print(
            "Dostępne komendy:\n"
            "  saldo <kwota> [opis]\n"
            "  zakup <produkt> <cena> <ilosc>\n"
            "  sprzedaz|sprzedaż <produkt> <cena> <ilosc>\n"
            "  konto\n"
            "  lista\n"
            "  magazyn <produkt>\n"
            "  przeglad|przegląd <od> <do>\n"
            "  zapisz <plik.json>\n"
            "  wczytaj <plik.json>\n"
            "  zapisz_operacje <plik.txt>\n"
            "  wczytaj_scenariusz <plik.txt>\n"
            "  pomoc\n"
            "  koniec"
        )

    # ---------- KOMENDY BIZNESOWE ----------
    def cmd_saldo(self, amount: str, *desc: str) -> None:
        kwota = int(amount)
        opis = " ".join(desc) if desc else ""
        self.balance += kwota
        self.history.append(("saldo", kwota, opis))

    def cmd_zakup(self, product: str, price: str, qty: str) -> None:
        cena = int(price)
        ilosc = int(qty)
        koszt = cena * ilosc
        if koszt > self.balance:
            print("Brak środków na koncie na zakup.")
            return
        self.balance -= koszt
        self.inventory[product] = self.inventory.get(product, 0) + ilosc
        self.history.append(("zakup", product, cena, ilosc))

    def cmd_sprzedaz(self, product: str, price: str, qty: str) -> None:
        cena = int(price)
        ilosc = int(qty)
        stan = self.inventory.get(product, 0)
        if ilosc > stan:
            print("Brak wystarczającej ilości w magazynie.")
            return
        self.inventory[product] = stan - ilosc
        self.balance += cena * ilosc
        self.history.append(("sprzedaz", product, cena, ilosc))

    def cmd_konto(self) -> None:
        print(self.balance)

    def cmd_lista(self) -> None:
        for i, op in enumerate(self.history):
            print(i, op)

    def cmd_magazyn(self, product: str) -> None:
        print(self.inventory.get(product, 0))

    def cmd_przeglad(self, start: str, end: str) -> None:
        a = int(start)
        b = int(end)
        for i, op in enumerate(self.history[a:b], start=a):
            print(i, op)

    # ---------- ZAPIS / ODCZYT STANU ----------
    def _to_state(self) -> Dict[str, Any]:
        return {
            "balance": self.balance,
            "inventory": self.inventory,
            "history": self.history,
        }

    def _from_state(self, state: Dict[str, Any]) -> None:
        self.balance = int(state.get("balance", 0))
        # upewniamy się, że ilości są intami
        self.inventory = {k: int(v) for k, v in state.get("inventory", {}).items()}
        self.history = [tuple(op) for op in state.get("history", [])]

    def cmd_zapisz_json(self, filename: str) -> None:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self._to_state(), f, ensure_ascii=False, indent=2)
        print(f"Zapisano stan do: {filename}")

    def cmd_wczytaj_json(self, filename: str) -> None:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        self._from_state(data)
        print(f"Wczytano stan z: {filename}")

    def cmd_zapisz_operacje_txt(self, filename: str) -> None:
        with open(filename, "w", encoding="utf-8") as f:
            for i, op in enumerate(self.history):
                f.write(f"{i}: {op}\n")
        print(f"Zapisano historię operacji do: {filename}")

    # ---------- SCENARIUSZ (WSAD KOMEND) ----------
    def cmd_wykonaj_scenariusz(self, filename: str, _depth: str = "0") -> None:
        """Wykonuje komendy z pliku tekstowego (jedna komenda w linii).
        `_depth` zabezpiecza przed nieskończoną rekurencją.
        """
        depth = int(_depth)
        if depth >= self._max_script_depth:
            print("Przekroczono maksymalną głębokość scenariuszy.")
            return

        with open(filename, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split()
                cmd, *args = parts
                # jeśli w pliku znów wywołamy scenariusz, przekażemy zwiększoną głębokość
                if cmd == "wczytaj_scenariusz":
                    self.execute(cmd, *(args + [str(depth + 1)]))
                else:
                    self.execute(cmd, *args)

    # ---------- WYJŚCIE ----------
    def cmd_koniec(self) -> None:
        print("Koniec programu.")
        raise SystemExit(0)


def repl(argv: List[str]) -> None:
    mgr = Manager()

    # możliwość odpalenia od razu scenariusza: python app.py scenariusz.txt
    if len(argv) > 1:
        mgr.execute("wczytaj_scenariusz", argv[1])

    print("Accountant v2 – wpisz 'pomoc' aby zobaczyć komendy.")
    while True:
        try:
            raw = input("> ").strip()
            if not raw:
                continue
            parts = raw.split()
            cmd, *args = parts
            mgr.execute(cmd, *args)
        except (EOFError, KeyboardInterrupt):
            # ładne wyjście na Ctrl+D / Ctrl+C
            print("\nKoniec programu.")
            break
        except SystemExit:
            break


if __name__ == "__main__":
    repl(sys.argv)
