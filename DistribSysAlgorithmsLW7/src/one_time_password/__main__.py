import hashlib
import time

def sha256_hash(data: str) -> str:
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

class LamportClient:
    def __init__(self, client_id: str, secret_password: str, total_rounds: int):
        self.client_id = client_id
        self.t = total_rounds
        
        # H^0(w) це  пароль
        self.hash_chain = [secret_password]
        
        # Генерація ланцюжка гешів: H^1(w) ... H^t(w)
        for i in range(1, total_rounds + 1):
            next_hash = sha256_hash(self.hash_chain[-1])
            self.hash_chain.append(next_hash)

    def get_initial_server_value(self) -> str:
        """Повертає H^t(w) для початкового налаштування сервера."""
        return self.hash_chain[self.t]

    def get_otp_for_round(self, round_num: int):
        """Повертає OTP для конкретного раунду: H^(t - round_num)(w)"""
        if round_num >= self.t:
            return None # Раунди вичерпано
        return self.hash_chain[self.t - round_num]


class LamportServer:
    def __init__(self):
        # База даних сервера: зберігає стан для кожного клієнта
        self.clients_db = {}

    def register_client(self, client_id: str, initial_hash: str, total_rounds: int):
        """Реєстрація клієнта (відбувається через безпечний канал)"""
        self.clients_db[client_id] = {
            "current_stored_hash": initial_hash,
            "expected_round": 1,
            "max_rounds": total_rounds
        }

    def authenticate(self, client_id: str, round_num: int, otp: str) -> bool:
        """Процес перевірки OTP від клієнта."""
        print(f"~ Сервер: Перевірка запиту від [{client_id}] | Раунд {round_num}")
        
        if client_id not in self.clients_db:
            print(f"  [ERROR] Клієнта {client_id} не знайдено в базі.\n")
            return False

        client_record = self.clients_db[client_id]
        expected_round = client_record["expected_round"]
        stored_hash = client_record["current_stored_hash"]

        print(f"  Отриманий OTP : {otp}")

        # Перевірка 1: Захист від Replay Attack (перевірка лічильника раундів)
        if round_num != expected_round:
            print(f"  [VIOLATION] Виявлено повторне використання або розсинхронізацію!")
            print(f"  Очікувався раунд: {expected_round}, отримано: {round_num}. Відмова у доступі.\n")
            return False

        # Перевірка 2: Перевірка валідності гешу
        calculated_hash = sha256_hash(otp)
        print(f"  H(OTP)        : {calculated_hash}")
        print(f"  Еталон у БД   : {stored_hash}")

        if calculated_hash == stored_hash:
            print(f"  [SUCCESS] Автентифікація успішна. Оновлення еталонного значення.\n")
            # Оновлюємо стан сервера для наступного раунду
            self.clients_db[client_id]["current_stored_hash"] = otp
            self.clients_db[client_id]["expected_round"] += 1
            return True
        else:
            print(f"  [VIOLATION] Геші не співпадають. Можлива підміна даних.\n")
            return False


def run_demonstration():
    print("       LAMPORT ONE-TIME PASSWORD (OTP) PROTOCOL       ")

    # --- 1. ІНІЦІАЛІЗАЦІЯ ---
    print("\n>>> ЕТАП 1: ІНІЦІАЛІЗАЦІЯ СИСТЕМИ")
    client_name = "User_Alex"
    password = "very@3secure_password&^"
    t_rounds = 5

    client = LamportClient(client_name, password, t_rounds)
    server = LamportServer()

    initial_server_value = client.get_initial_server_value()
    server.register_client(client_name, initial_server_value, t_rounds)

    print(f"Клієнт: {client_name}")
    print(f"Секретний пароль (w): '{password}'")
    print(f"Кількість раундів (t): {t_rounds}")
    print(f"Передано на сервер (безпечним каналом): H^{t_rounds}(w) = {initial_server_value}")

    print("\n--- Згенерований ланцюжок гешів клієнта ---")
    for i, h in enumerate(client.hash_chain):
        if i == 0:
            print(f"H^0(w) [w]   : {h} (Ніколи не передається)")
        else:
            print(f"H^{i}(w)        : {h}")
    print("-" * 45)

    print("\n>>> ЕТАП 2: РАУНДИ АВТЕНТИФІКАЦІЇ")
    
    # Виконуємо всі доступні раунди (від 1 до t-1)
    for i in range(1, t_rounds):
        time.sleep(0.5) # пауза
        print(f"\n--- Раунд {i} ---")
        
        # Клієнт генерує OTP
        otp = client.get_otp_for_round(i)
        print(f"~ Клієнт: Надсилає OTP = {otp}")
        
        # Сервер перевіряє
        server.authenticate(client_name, i, otp)

    print("\n>>> ЕТАП 3: ІМІТАЦІЯ REPLAY ATTACK")
    print("Зловмисник перехопив OTP з Раунду 2 і намагається використати його знову")
    
    stolen_otp = client.get_otp_for_round(2)
    stolen_round = 2
    
    print(f"!! Attacker: Надсилає вкрадені дані (Раунд {stolen_round}, OTP = {stolen_otp})")
    server.authenticate(client_name, stolen_round, stolen_otp)

    # --- 4. ВИЧЕРПАННЯ РАУНДІВ ---
    print(">>> ЕТАП 4: ВИЧЕРПАННЯ РАУНДІВ")
    final_otp = client.get_otp_for_round(t_rounds)
    if final_otp is None:
        print(f"[INFO] Ланцюжок вичерпано. Раунд {t_rounds} недоступний. Потрібна повторна ініціалізація з новим 'w'.")

if __name__ == "__main__":
    run_demonstration()