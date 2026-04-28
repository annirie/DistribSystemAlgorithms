import collections
import random
from enum import Enum

class Direction(Enum):
    LEFT = "LEFT"
    RIGHT = "RIGHT"

class Message:
    def __init__(self, uid, phase, hops_left, is_outbound, direction):
        self.uid = uid # Ідентифікатор вузла, який створив повідомлення
        self.phase = phase # Номер фази, на якій було створено повідомлення
        self.hops_left = hops_left # Лічильник кроків, які залишилося пройти
        
        self.is_outbound = is_outbound  # True: повідомлення шукає суперників (йде від власника).
        # False: повертається назад з перемогою (йде до власника).
        self.direction = direction # Напрямок, у якому зараз рухається повідомлення


class Node:
    def __init__(self, uid, network):
        self.uid = uid # UID ініціатора фази
        self.network = network 
        # UNKNOWN (бореться за лідерство), RELAY (програв, передає дані), LEADER 
        self.status = "UNKNOWN"
        self.phase = 0
        self.replies_expected = 0
        
        self._left_neighbor = None
        self._right_neighbor = None
        self._mailbox = collections.deque() # вхідний буфер повідомлень

    def set_neighbors(self, left, right):
        self._left_neighbor = left
        self._right_neighbor = right

    def receive_message(self, message: Message):
        """Вузол не читає повідомлення миттєво, а кладе його в скриньку."""
        self._mailbox.append(message)

    def start_phase(self):
        """Ініціалізація нової фази (пошук 2^i)."""
        # Якщо вузол програв і став реле, він не починає нових фаз
        if self.status != "UNKNOWN":
            return
            
        dist = 2 ** self.phase # Розрахунок дистанції
        self.replies_expected = 2
        
        # відправка розвідників в обидва боки
        self._send(Direction.RIGHT, Message(self.uid, self.phase, dist, True, Direction.RIGHT))
        self._send(Direction.LEFT, Message(self.uid, self.phase, dist, True, Direction.LEFT))

    def _send(self, direction: Direction, message: Message):
        self.network.increment_message_count()
        if direction == Direction.RIGHT:
            self._right_neighbor.receive_message(message)
        else:
            self._left_neighbor.receive_message(message)

    def process_next_message(self):
        if not self._mailbox:
            return False

        msg = self._mailbox.popleft() # найстаріше повідомлення з черги

        # Обробка вихідних повідомлень (пошук конкурентів)
        if msg.is_outbound: 
            if msg.uid == self.uid: # Повідомлення обійшло все кільце і повернулося до ініціатора з іншого боку
                self.status = "LEADER"
                print(f"! Вузол {self.uid} став ЛІДЕРОМ на фазі {self.phase}!")
                return True
                
            elif msg.uid > self.uid: # слабший UID, тепер транзитор
                self.status = "RELAY" 
                if msg.hops_left > 1:
                    # 'Розвідник' ще має пройти певну дистанцію. Передає його далі.
                    msg.hops_left -= 1
                    self._send(msg.direction, msg)
                elif msg.hops_left == 1:
                    # дистанція вичерпана, повідомлення розвертається до власника
                    return_dir = Direction.LEFT if msg.direction == Direction.RIGHT else Direction.RIGHT
                    reply = Message(msg.uid, msg.phase, 1, False, return_dir)
                    self._send(return_dir, reply)
                    
            else:
                # поточний вузол сильніший, він ігнорує повідомлення
                pass
                    
        # Обробка вхідних повідомлень (ті, що повернулись)
        else: 
            # Відповідь повернулася до свого власника-ініціатора
            if msg.uid == self.uid:
                self.replies_expected -= 1 # Один розвідник успішно повернувся
              
              
              
              # Якщо повернулися обидва розвідники з обох боків
                if self.replies_expected == 0:
                    self.phase += 1 # Збільшуємо зону пошуку
                    self.start_phase() # Починаємо наступну фазу
            else:
                # реле, передача відповіді далі до власника
                self._send(msg.direction, msg)
                
        return True

class RingNetwork:
    def __init__(self, uids):
        self.total_messages = 0 
        self.nodes = [Node(uid, self) for uid in uids] 
        self._build_ring()

    def increment_message_count(self):
        self.total_messages += 1

    def _build_ring(self):
        n = len(self.nodes)
        for i in range(n):
            left_node = self.nodes[(i - 1) % n]
            right_node = self.nodes[(i + 1) % n]
            self.nodes[i].set_neighbors(left_node, right_node)

    def run_simulation(self):
        n = len(self.nodes)
        print(f"Симуляція HS для кільця з {n} вузлів.")
        print(f"UID: {[n.uid for n in self.nodes]}")
        
        for node in self.nodes:
            node.start_phase()

        active_network = True
        steps = 0
        while active_network:
            active_network = False
            # Вузли обробляють повідомлення у випадковому порядку
            random.shuffle(self.nodes) 
            for node in self.nodes:
                # Якщо вузол обробив хоча б одне повідомлення, мережа ще жива
                if node.process_next_message():
                    active_network = True
                    steps += 1
                
                if node.status == "LEADER":
                    print(f"Вибори завершено")
                    print(f"Лідер: Вузол {node.uid}")
                    print(f"Кроків симуляції: {steps}")
                    print(f"Сумарна кількість переданих повідомлень у системі: {self.total_messages}")
                    return node.uid


if __name__ == "__main__":
    # uids = random.sample(range(1, 100), 50)
    uids = (16, 12, 11, 8, 7, 20, 15)

    network = RingNetwork(uids)
    network.run_simulation()