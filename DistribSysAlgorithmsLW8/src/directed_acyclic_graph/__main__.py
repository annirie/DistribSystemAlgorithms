import collections

class Matrix:
    """Клас для представлення матриці або її під-виду view без копіювання даних."""
    def __init__(self, data, start_row=0, start_col=0, rows=None, cols=None):
        self.data = data
        self.start_row = start_row
        self.start_col = start_col
        self.rows = rows if rows is not None else len(data)
        self.cols = cols if cols is not None else len(data[0]) if len(data) > 0 else 0

    def __getitem__(self, idx):
        r, c = idx
        return self.data[self.start_row + r][self.start_col + c]

    def to_list(self):
        return [[self[r, c] for c in range(self.cols)] for r in range(self.rows)]

    def split(self):
        mid_r = self.rows // 2
        mid_c = self.cols // 2
        a11 = Matrix(self.data, self.start_row, self.start_col, mid_r, mid_c)
        a12 = Matrix(self.data, self.start_row, self.start_col + mid_c, mid_r, self.cols - mid_c)
        a21 = Matrix(self.data, self.start_row + mid_r, self.start_col, self.rows - mid_r, mid_c)
        a22 = Matrix(self.data, self.start_row + mid_r, self.start_col + mid_c, self.rows - mid_r, self.cols - mid_c)
        return a11, a12, a21, a22

class Node:
    _id_counter = 1
    def __init__(self, name_prefix):
        self.id = Node._id_counter
        Node._id_counter += 1
        self.name = f"{name_prefix}_{self.id}"
        self.dependencies = []
        self.result = None

class MultiplyNode(Node):
    def __init__(self, A, B):
        super().__init__("MULTIPLY")
        self.A = A
        self.B = B

    def execute(self):
        m, k, n = self.A.rows, self.A.cols, self.B.cols
        res = [[0.0 for _ in range(n)] for _ in range(m)]
        for i in range(m):
            for j in range(n):
                for l in range(k):
                    res[i][j] += self.A[i, l] * self.B[l, j]
        self.result = res

class AddNode(Node):
    def __init__(self, node1, node2):
        super().__init__("ADD")
        self.dependencies = [node1, node2]

    def execute(self):
        m1, m2 = self.dependencies[0].result, self.dependencies[1].result
        rows = max(len(m1), len(m2))
        if rows == 0:
            self.result = []
            return
        cols = max(len(m1[0]) if len(m1) > 0 else 0, len(m2[0]) if len(m2) > 0 else 0)
        
        res = [[0.0 for _ in range(cols)] for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                v1 = m1[r][c] if r < len(m1) and c < len(m1[0]) else 0.0
                v2 = m2[r][c] if r < len(m2) and c < len(m2[0]) else 0.0
                res[r][c] = v1 + v2
        self.result = res

class AssembleNode(Node):
    def __init__(self, c11, c12, c21, c22):
        super().__init__("ASSEMBLE")
        self.dependencies = [c11, c12, c21, c22]

    def execute(self):
        r1, r2, r3, r4 = [n.result for n in self.dependencies]
        top_rows = max(len(r1), len(r2))
        bottom_rows = max(len(r3), len(r4))
        result = []
        for i in range(top_rows):
            row_left = r1[i] if i < len(r1) else []
            row_right = r2[i] if i < len(r2) else []
            result.append(row_left + row_right)
        for i in range(bottom_rows):
            row_left = r3[i] if i < len(r3) else []
            row_right = r4[i] if i < len(r4) else []
            result.append(row_left + row_right)
        self.result = result

class ComputationGraph:
    def __init__(self):
        self.nodes = []

    def add_node(self, node):
        self.nodes.append(node)
        return node

    def execute(self):
        in_degree = {node: 0 for node in self.nodes}
        consumers = collections.defaultdict(list)
        for node in self.nodes:
            for dep in node.dependencies:
                in_degree[node] += 1
                consumers[dep].append(node)
        queue = collections.deque([n for n in self.nodes if in_degree[n] == 0])
        executed_count = 0
        while queue:
            curr = queue.popleft()
            curr.execute()
            executed_count += 1
            for consumer in consumers[curr]:
                in_degree[consumer] -= 1
                if in_degree[consumer] == 0:
                    queue.append(consumer)
        if executed_count != len(self.nodes):
            raise Exception("Cycle detected in DAG!")
        return self.nodes[-1].result if self.nodes else None

class BlockMatrixMultiplier:
    def __init__(self, threshold_L):
        self.L = threshold_L
        self.graph = ComputationGraph()

    def build_recursive(self, A, B):
        if A.rows <= self.L and A.cols <= self.L and B.cols <= self.L:
            return self.graph.add_node(MultiplyNode(A, B))
        a11, a12, a21, a22 = A.split()
        b11, b12, b21, b22 = B.split()
        m1 = self.build_recursive(a11, b11)
        m2 = self.build_recursive(a12, b21)
        m3 = self.build_recursive(a11, b12)
        m4 = self.build_recursive(a12, b22)
        m5 = self.build_recursive(a21, b11)
        m6 = self.build_recursive(a22, b21)
        m7 = self.build_recursive(a21, b12)
        m8 = self.build_recursive(a22, b22)
        c11 = self.graph.add_node(AddNode(m1, m2))
        c12 = self.graph.add_node(AddNode(m3, m4))
        c21 = self.graph.add_node(AddNode(m5, m6))
        c22 = self.graph.add_node(AddNode(m7, m8))
        return self.graph.add_node(AssembleNode(c11, c12, c21, c22))

    def execute(self):
        return self.graph.execute()

def naive_multiply(A, B):
    m, k, n = len(A), len(A[0]), len(B[0])
    res = [[0.0 for _ in range(n)] for _ in range(m)]
    for i in range(m):
        for j in range(n):
            for l in range(k):
                res[i][j] += A[i][l] * B[l][j]
    return res

def run_test(m, k, n, L, name):
    print(f"\n{'=' * 42}\n {name}: {m}x{k}x{n}, L={L}\n{'=' * 42}")
    data_A = [[float(i * k + j + 1) for j in range(k)] for i in range(m)]
    data_B = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(k)]
    if "Test 1" in name:
        data_B = [[1, 0, 0, 1], [0, 1, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1]]
    A = Matrix(data_A)
    B = Matrix(data_B)
    multiplier = BlockMatrixMultiplier(L)
    multiplier.build_recursive(A, B)
    result_graph = multiplier.execute()
    result_naive = naive_multiply(data_A, data_B)
    if m <= 6:
        print("A =")
        for row in data_A: print("  ", "  ".join(f"{v:6.2f}" for v in row))
        print("Graph C =")
        for row in result_graph: print("  ", "  ".join(f"{v:6.2f}" for v in row))
    node_counts = collections.Counter([type(n).__name__ for n in multiplier.graph.nodes])
    print(f"Graph nodes: {len(multiplier.graph.nodes)}")
    print(f"MULTIPLY: {node_counts['MultiplyNode']}  ADD: {node_counts['AddNode']}  ASSEMBLE: {node_counts['AssembleNode']}")
    match = True
    for r in range(m):
        for c in range(n):
            if abs(result_graph[r][c] - result_naive[r][c]) > 1e-9: match = False
    print(f"  {'!!' if match else '✘'} {name}: {'PASSED' if match else 'FAILED'}")

if __name__ == "__main__":
    Node._id_counter = 1
    run_test(4, 4, 4, 2, "Test 1")
    run_test(6, 6, 6, 3, "Test 2")
    run_test(12, 12, 12, 3, "Test 3")
    run_test(7, 7, 7, 3, "Test 4, non-square/non-power-2")
    run_test(3, 5, 4, 2, "Test 5, rectangular")
    run_test(4, 4, 4, 4, "Test 6, L >= size")
    run_test(32, 32, 32, 4, "Test 7")