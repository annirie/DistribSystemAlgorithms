from typing import List, Tuple

class MaximumIndependentSet:
    """
    Алгоритм знаходження Maximum Independent Set,  у графі типу дерево
    із використанням методу динамічного програмування (DP).

    G = (V, E) — зв'язний неорієнтований граф без циклів (дерево).
    Для кожної вершини u ∈ V визначаються два стани:
    1. Стан 'включено'  I_{in}(u): скільки вершин можна зібрати в цій гілці, якщо взяти цей вузол (u ∈ MIS).
    2. Стан 'виключено' I_{out}(u): скільки вершин можна зібрати, якщо цей вузол не брати (u ∉ MIS).
    """
    
    def __init__(self, num_vertices: int, edge_list: List[Tuple[int, int]], root_vertex: int = 1):
        self.n = num_vertices
        self.root = root_vertex
        
        # Представлення графа G = (V, E) у вигляді списків суміжності
        self.graph: List[List[int]] = [[] for _ in range(self.n + 1)]
        for u, v in edge_list:
            self.graph[u].append(v)
            self.graph[v].append(u)
            
        # Масиви для збереження значень цільової функції (DP стани)
        self.with_node = [0] * (self.n + 1)     # Відповідає I_{in}
        self.without_node = [0] * (self.n + 1)  # Відповідає I_{out}
        
        # Результуюча множина вершин S ⊆ V
        self.result_set: List[int] = []

    def _calculate_dp(self, current: int, previous: int) -> None:
        """
        Обчислення значень цільової функції для піддерева шляхом обходу в глибину (DFS).
        
        Математична модель переходу для кожної вершини u:
        1. Якщо u ∈ MIS, жоден з нащадків v не може належати MIS:
           I_{in}(u) = 1 + \sum_{v \in children(u)} I_{out}(v)
           
        2. Якщо u ∉ MIS, для кожного нащадка v обирається локальний оптимум:
           I_{out}(u) = \sum_{v \in children(u)} \max(I_{in}(v), I_{out}(v))
        """
        print(f"DFS u={current}, parent={previous}")
        
        self.with_node[current] = 1  
        self.without_node[current] = 0
        
        for neighbor in self.graph[current]:
            # Уникнення зворотного проходу до батьківської вершини
            if neighbor == previous:
                continue
                
            # Рекурсивний виклик для піддерева нащадка
            self._calculate_dp(neighbor, current)
            
            # Агрегація результатів згідно з рекурентними співвідношеннями
            self.with_node[current] += self.without_node[neighbor]
            self.without_node[current] += max(self.with_node[neighbor], self.without_node[neighbor])

        optimal_val = max(self.with_node[current], self.without_node[current])
        print(f"DP u={current}: with_node={self.with_node[current]}, without_node={self.without_node[current]}, I[u]={optimal_val}")

    def _reconstruct_set(self, current: int, previous: int, is_included: bool) -> None:
        """
        Функція відновлення множини S на основі обчислених оптимумів.
        
        Правила прийняття рішень для нащадків v вершини u:
        - Якщо u включена (is_included == True), її дітей брати заборонено.
        - Якщо u не включена (is_included == False), для кожної дитини обираємо вигідніший для неї стан.
        """
        if is_included:
            print(f"Включаємо: u={current} у S - дітей !не беремо.")
            self.result_set.append(current)
            for neighbor in self.graph[current]:
                if neighbor == previous:
                    continue
                # Нащадки гарантовано виключаються з множини S
                self._reconstruct_set(neighbor, current, False)
        else:
            print(f"!Не включаємо: u={current} у S - беремо оптимум по дітях")
            for neighbor in self.graph[current]:
                if neighbor == previous:
                    continue
                # Вибір локально оптимального стану для нащадка v
                take_neighbor = self.with_node[neighbor] >= self.without_node[neighbor]
                self._reconstruct_set(neighbor, current, take_neighbor)

    def execute(self) -> Tuple[int, List[int]]:
        """
        Ініціалізація алгоритму.
        Повертає пару: 
        1. I(root) = \max(I_{in}(root), I_{out}(root)) — максимальна к-ть елементів незалежної множини.
        2. S — множина вершин, що задовольняє цю к-ть елементів .
        """
        print(f"Початок пошуку MIS у дереві. Корінь (root) = {self.root}")
        
        # Обчислення DP
        self._calculate_dp(self.root, 0)
        
        best_size = max(self.with_node[self.root], self.without_node[self.root])
        print(f"DP завершено: with root={self.with_node[self.root]}, without root={self.without_node[self.root]}, I[root]={best_size}")
        
        # Відновлення незалежної множини
        print(f"Відновлення множини:")
        start_included = self.with_node[self.root] >= self.without_node[self.root]
        self._reconstruct_set(self.root, 0, start_included)
        
        self.result_set.sort()
        print(f"Набір S відновлено, де |S| = {len(self.result_set)}")
        print(f"S = {self.result_set}")
        
        return best_size, self.result_set

def run_test_case(title: str, n_nodes: int, connections: List[Tuple[int, int]], root: int, input_mock: str):
    print(title)
    print("Ввід\n")
    print(input_mock)
    print("Вивід")
    
    print(f"Вхід: N={n_nodes}, root={root}")
    
    solver = MaximumIndependentSet(n_nodes, connections, root)
    final_size, final_nodes = solver.execute()
    
    print(f"Результат роботи алгоритму:")
    print(f"MIS_size={final_size}")
    print(f"MIS_nodes={final_nodes}")
    print(" \n")

def main():
    input1 = "8\n1 2\n1 3\n2 4\n3 5\n3 6\n5 7\n5 8\n1"
    run_test_case(
        "1. Нерегулярне дерево на 8 вершин",
        n_nodes=8,
        connections=[(1, 2), (1, 3), (2, 4), (3, 5), (3, 6), (5, 7), (5, 8)],
        root=1,
        input_mock=input1
    )

    input2 = "6\n2 1\n2 3\n2 4\n2 5\n2 6\n2"
    run_test_case(
        "2. Зіркоподібне дерево",
        n_nodes=6,
        connections=[(2, 1), (2, 3), (2, 4), (2, 5), (2, 6)],
        root=2,
        input_mock=input2
    )


    input3 = "3\n1 2\n1 3\n1"
    run_test_case(
        "3. V-подібне дерево",
        n_nodes=3,
        connections=[(1, 2), (1, 3)],
        root=1,
        input_mock=input3
    )

if __name__ == "__main__":
    main()