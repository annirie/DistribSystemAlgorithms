
from bloom_filter.filter_logic import BloomFilter  # Переконайся, що шлях вірний
import uuid
import time

def generate_optimality_table():
    print("\n=== Parameter Optimality & Resource Usage ===")
    # Шапка таблиці
    header = f"{'Target p':<10} | {'n (items)':<10} | {'m (bits)':<10} | {'k':<3} | {'Memory':<10} | {'Actual FP'}"
    print(header)
    print("-" * len(header))
    
    scenarios = [
        (0.02, 5000), 
        (0.05, 3000),     
        (0.0125, 15000),  
        (0.0075, 45000),   
        (0.002, 80000),    
        (0.0004, 125000)   
    ]
    
    for p_target, n_count in scenarios:
        bf = BloomFilter(n_count, p_target)
        
        # Наповнення
        for i in range(n_count):
            bf.add(f"data_seed_{i}")
            
        # Емпірична перевірка (15,000 запитів для вищої точності заміру)
        fp_count = 0
        test_queries = 15000
        for i in range(test_queries):
            # Використовуємо префікс, якого точно не було при додаванні
            if bf.might_contain(f"verification_query_{i}"):
                fp_count += 1
        
        actual_fp = fp_count / test_queries
        memory_kb = len(bf.bit_array) / 1024
        
        # Вивід рядка з форматуванням
        print(f"{p_target*100:>7.2f}% | {n_count:>10} | {bf.m:>10} | {bf.k:>3} | {memory_kb:>7.1f} KB | {actual_fp:.5%}")

    print("-" * len(header))

def generate_saturation_table():
    print("\n=== Saturation and Graceful Degradation Table. n=5000, p=2%   ===")
    header = f"{'Saturation':<12} | {'FP rate (exp)':<12} | {'setBits / m':<12} | {'False Negatives'}"
    print(header)
    print("-" * len(header))

    n_capacity = 5000
    p_target = 0.02
    bf = BloomFilter(n_capacity, p_target)
    
    # Сценарії насичення: 1x, 2x, 5x, 10x
    multipliers = [1, 2, 5, 10]
    added_items = []

    for m in multipliers:
        target_count = n_capacity * m
        # Додаємо елементи до потрібного рівня
        current_added = len(added_items)
        for i in range(current_added, target_count):
            item = f"sat_item_{i}"
            bf.add(item)
            added_items.append(item)

        # 1. Рахуємо реальний FP (на 5000 сторонніх запитах)
        fp_hits = 0
        for i in range(5000):
            if bf.might_contain(f"alien_item_{i}"):
                fp_hits += 1
        measured_fp = fp_hits / 5000

        # 2. Рахуємо заповненість бітів (setBits / m)
        set_bits = bf._count_set_bits()
        bits_ratio = set_bits / bf.m

        # 3. Перевіряємо на False Negatives
        fn_count = 0
        # Перевіряємо вибірку з уже доданих
        for i in range(0, len(added_items), 10): # крок 10 для швидкості
            if not bf.might_contain(added_items[i]):
                fn_count += 1
        
        print(f"{m:<12}x | {measured_fp:>12.2%} | {bits_ratio:>12.2%} | {fn_count}")

# --- Оновлений блок основних 10 тестів ---
def run_main_tests():
    print("\n=== Full Test Summary ===")
    print(f"{'#':<3} | {'Назва тесту':<25} | {'Статус':<10} | {'Результат'}")
    print("-" * 75)

    # Тест 1
    bf = BloomFilter(5000, 0.02)
    res1 = "ПРОЙДЕНО" if bf.m == 40712 and bf.k == 6 else "ПОМИЛКА"
    print(f"1   | Optimal params (5k, 2%)   | {res1:<10} | m={bf.m}, k={bf.k}")

    # Тест 2
    bf.clear()
    bf.add("Python")
    res2 = "ПРОЙДЕНО" if not bf.might_contain("python") else "ПОМИЛКА"
    print(f"2   | Case-sensitivity         | {res2:<10} | Розрізняє регістр")

    # Тест 3
    items = [str(uuid.uuid4()) for _ in range(2000)]
    for it in items: bf.add(it)
    res3 = "ПРОЙДЕНО" if all(bf.might_contain(it) for it in items) else "ПОМИЛКА"
    print(f"3   | Zero False Negatives     | {res3:<10} | 0 FN знайдено")

    # Тест 4
    bf.clear()
    for _ in range(10): bf.add("key")
    res4 = "ПРОЙДЕНО" if bf.insertions == 10 else "ПОМИЛКА"
    print(f"4   | Repetitive adds          | {res4:<10} | insertions=10")

    # Тест 5
    bf.clear()
    for i in range(5000): bf.add(f"t_{i}")
    diff = abs(bf.theoretical_fp_rate() - bf.current_fp_rate())
    res5 = "ПРОЙДЕНО" if diff < 0.01 else "ПОМИЛКА"
    print(f"5   | FP Comparison (Δ)        | {res5:<10} | Δ={diff:.5f}")

    # Тест 6
    bf.clear()
    res6 = "ПРОЙДЕНО" if not bf.might_contain("x") and bf.insertions == 0 else "ПОМИЛКА"
    print(f"6   | Empty filter             | {res6:<10} | FP = 0.0")

    # Тест 7
    for i in range(5000 * 10): bf.add(f"extra_{i}")
    res7 = "ПРОЙДЕНО" if bf.current_fp_rate() > 0.95 else "ПОМИЛКА"
    print(f"7   | Saturation 10x           | {res7:<10} | FP={bf.current_fp_rate():.2f}")

    # Тест 8
    bf.clear()
    bf.add("new")
    res8 = "ПРОЙДЕНО" if bf.insertions == 1 and bf.might_contain("new") else "ПОМИЛКА"
    print(f"8   | Clear & Reuse            | {res8:<10} | Скинуто успішно")

    # Тест 9
    stress_n = 100000
    s_bf = BloomFilter(stress_n, 0.01)
    start = time.time()
    for i in range(stress_n): s_bf.add(f"s_{i}")
    elapsed = time.time() - start
    res9 = "ПРОЙДЕНО" if elapsed < 1.0 else "УВАГА"
    print(f"9   | Scalability (100k)       | {res9:<10} | Час: {elapsed:.2f}с")

    # Тест 10
    fps = sum(1 for i in range(10000) if s_bf.might_contain(f"rand_{i}"))
    actual_p = fps / 10000
    res10 = "ПРОЙДЕНО" if actual_p < 0.05 else "ПОМИЛКА"
    print(f"10  | Empirical FP (10k q)     | {res10:<10} | Виміряно: {actual_p:.2%}")

if __name__ == "__main__":
    generate_saturation_table()
    generate_optimality_table()
    run_main_tests()
