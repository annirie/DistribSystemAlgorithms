from core.node import Node

class Graph:
    """
    Network topology of the autonomous agent swarm.
    """
    def __init__(self, num_nodes: int):
        self.num_nodes = num_nodes
        
        # Dictionary: id; node 
        self.nodes = {i: Node(i) for i in range(num_nodes)}
        
        # Two lists:
        # 1. in_edges: Stores incoming connections
        # Used for Shortest Path, where a node v 'pulls' 
        # distance updates from its predecessors: w -> v to calculate its own D-vector.
        self.in_edges = {i: [] for i in range(num_nodes)}
        
        # 2. out_edges: Stores outgoing connections (neighbors: v -> w).
        # Used for Graph Coloring (GC) protocol to get immediate 
        # neighbors and verify the Locally Optimal color invariant.
        self.out_edges = {i: [] for i in range(num_nodes)}

    def add_directed_edge(self, u: int, v: int, weight: float = 1.0):
        """
        Adds a one-way communication link from node 'u' to node 'v'.
        """
        # Node v is outgoing neighbor of 'u'
        self.out_edges[u].append((v, weight))
        
        # Node 'u' is incoming predecessor of 'v'
        self.in_edges[v].append((u, weight))

    def add_undirected_edge(self, u: int, v: int):
        """
        Adds bidirectional communication link between 'u' and 'v'.
        """
        # An undirected edge is represented as two directed edges in opposite directions
        self.add_directed_edge(u, v, 1.0)
        self.add_directed_edge(v, u, 1.0)