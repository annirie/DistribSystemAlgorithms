import math
import hashlib


class BloomFilter:
    def __init__(self, n: int, p: float):
        """
        Ініціалізує Фільтр Блума оптимальними параметрами.
        n: очікувана кількість елементів
        p: цільова ймовірність хибнопозитивного результату (False Positive)
        """
        self.n_expected = n
        self.p_target = p
        
        # Обчислення оптимального розміру бітового масиву (m) та кількості хеш-функцій (k)
        self.m = math.ceil(-n * math.log(p) / (math.log(2) ** 2))
        self.k = max(1, round((self.m / n) * math.log(2)))
        
        # Використовуємо bytearray для точного контролю пам'яті
        self.bit_array = bytearray((self.m + 7) // 8)
        self.insertions = 0

    def _get_h1_h2(self, element: str) -> tuple[int, int]:
        """
        Генерує два незалежних 64-бітних хеші з одного MD5 хешу для подвійного хешування.
        """
        digest = hashlib.md5(element.encode('utf-8')).digest()
        # Розбиваємо 16 байт MD5 на два 8-байтових цілих числа
        h1 = int.from_bytes(digest[:8], byteorder='little', signed=False)
        h2 = int.from_bytes(digest[8:], byteorder='little', signed=False)
        return h1, h2

    def add(self, element: str) -> None:
        """Додає елемент до фільтра."""
        h1, h2 = self._get_h1_h2(element)
        for i in range(self.k):
            # Подвійне хешування: (h1 + i * h2) % m
            pos = (h1 + i * h2) % self.m
            byte_idx = pos // 8
            bit_idx = pos % 8
            self.bit_array[byte_idx] |= (1 << bit_idx)
        self.insertions += 1

    def might_contain(self, element: str) -> bool:
        """Перевіряє, чи ймовірно елемент присутній у фільтрі."""
        h1, h2 = self._get_h1_h2(element)
        for i in range(self.k):
            pos = (h1 + i * h2) % self.m
            byte_idx = pos // 8
            bit_idx = pos % 8
            # Якщо хоча б один біт дорівнює 0, елемента точно немає
            if not (self.bit_array[byte_idx] & (1 << bit_idx)):
                return False
        return True # Ймовірно присутній

    def clear(self) -> None:
        """Очищає фільтр, скидаючи всі біти в 0."""
        self.bit_array = bytearray((self.m + 7) // 8)
        self.insertions = 0

    def _count_set_bits(self) -> int:
        """Рахує кількість встановлених бітів (одиниць) у масиві."""
        return sum(bin(byte).count('1') for byte in self.bit_array)

    def theoretical_fp_rate(self) -> float:
        """Теоретична ймовірність FP на основі кількості вставлених елементів."""
        if self.insertions == 0:
            return 0.0
        exponent = - (self.k * self.insertions) / self.m
        return (1.0 - math.exp(exponent)) ** self.k

    def current_fp_rate(self) -> float:
        """Емпірична ймовірність FP на основі заповненості бітового масиву."""
        set_bits = self._count_set_bits()
        return (set_bits / self.m) ** self.k