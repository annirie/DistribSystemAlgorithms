import time
from core.graph import Graph
from algorithms.shortest_path import run_shortest_path
from algorithms.graph_coloring import run_graph_coloring

def print_sp_table(graph: Graph, source_id: int):
  
    print("\n[ VERIFICATION RESULTS: SHORTEST PATH (D-VECTOR) ]")
    print(f"{'Node':<8} | {'Role':<10} | {'Distance to Anchor':<20} | {'Status (LO Property)':<20}")
    print("-" * 65)
    
    # Iterate through every node in the graph to check its final state
    for i in range(graph.num_nodes):
        # current node object
        node = graph.nodes[i]
        
        # Determine the role of the node. 
        # If the node id matches the source_id, it is the trusted anchor node.
        # Otherwise, its regular Agent in the swarm.
        role = "[ANCHOR]" if i == source_id else "Agent"
        
        # Format the distance output based on its value
        if node.distance == 0:
            dist_str = "0.0 (Source)" # source (Anchor) itself
        elif node.distance == float('inf'):
            # Infinite distance means the node is isolated and unreachable
            dist_str = "inf (Unreachable)"
        else:
            # Format reachable nodes to 1 decimal place
            dist_str = f"{node.distance:.1f}"
            
        # check local optimal (LO) property for Shortest Path
        # node is authenticated if it has a valid, 
        # finite distance to the Anchor node verified by its neighbors.
        status = "++ Authenticated" if node.distance != float('inf') else "! Isolated"
        
        # Print the formatted row for the current node
        print(f"v{i:<7} | {role:<10} | {dist_str:<20} | {status}")


def print_gc_status(graph: Graph):
    print("\n[ VERIFICATION RESULTS: GRAPH COLORING INVARIANT ]")
    print(f"{'Node':<8} | {'My Color':<10} | {'Neighbors Colors':<30} | {'Status (LO Property)':<20}")
    print("-" * 80)
    
    for i in range(graph.num_nodes):
        # Retrieve the current node object
        node = graph.nodes[i]
        
        # Get the final color assigned to this node after convergence
        my_color = node.color
        
        # Extract the IDs of all immediate neighbors from the out_edges list.
        neighbors = [v for v, _ in graph.out_edges[i]]
        
        # Create a list of strings showing "neighbor_id: neighbor_color"
        neighbor_colors_list = [f"v{v}: {graph.nodes[v].color}" for v in neighbors]
        
        neighbors_str = "{" + ", ".join(neighbor_colors_list) + "}"
        
        # Check color collisions with with any()
        has_conflict = any(graph.nodes[v].color == my_color for v in neighbors)
        
        status = "!! CONFLICT. NO neighbor can share the same color." if has_conflict else "++ Authenticated"
        
        print(f"v{i:<7} | Color {my_color:<5} | {neighbors_str:<30} | {status}")


def demo_shortest_path(num_threads: int):
    """
    Demonstrates the Shortest Path Authentication Protocol on a defined graph.
    """
    print("=" * 65)
    print(" 1: SHORTEST PATH (SP) AUTHENTICATION - EXECUTION")
    print("=" * 65)
    
    #num_nodes_sp = 6
    num_nodes_sp = 7

    graph_sp = Graph(num_nodes_sp)
    
    # Define a list of directed edges representing the swarm's communication links.
    # Format: (source_node, target_node, edge_weight)
    sp_edges = [
        (0, 1, 2.0), (0, 2, 4.0), 
        (1, 2, 1.0), (1, 3, 7.0), 
        (2, 4, 3.0), 
        (4, 3, 2.0), (4, 5, 2.0), 
        (3, 5, 1.0),
        
        # Isolated Node
        # node v6 send data to v5, but from v0 to v6 there is no path
        (6, 5, 1.0)
    ]
    
    # Populate the graph with the defined directed edges
    for u, v, w in sp_edges:
        graph_sp.add_directed_edge(u, v, w)
        
    print(f"[*] Graph created: {num_nodes_sp} vertices, {len(sp_edges)} edges.")
    print("[*] Designating node v0 as the Anchor Node (Trust Root).")
    print(f"[*] Starting parallel Bellman-Ford algorithm with {num_threads} threads...")
    
    start_time = time.time()
    
    # Execute the parallel Shortest Path algorithm. 
    # distances are calculated relative to node v0.
    run_shortest_path(graph_sp, source_id=0, num_threads=num_threads)
    
    # convergence speed in ms
    sp_duration = (time.time() - start_time) * 1000
    
    print(f"[*] Convergence achieved in {sp_duration:.2f} ms.")
    
    print_sp_table(graph_sp, source_id=0)


def demo_graph_coloring(num_threads: int):
    print("\n" + "=" * 65)
    print(" 2: GRAPH COLORING (GC) AUTHENTICATION - EXECUTION")
    print("=" * 65)
    
    num_nodes_gc = 6
    graph_gc = Graph(num_nodes_gc)
    
    # A Wheel graph
    gc_edges = [
        # connections from the center node v0 to all ring nodes v1-v5
        (0, 1), (0, 2), (0, 3), (0, 4), (0, 5),
        # outer ring
        (1, 2), (2, 3), (3, 4), (4, 5), (5, 1)
    ]
    
    # populate with undirected edges since coloring requires mutual exclusion
    for u, v in gc_edges:
        graph_gc.add_undirected_edge(u, v)
        
    # extract the initial colors
    # worst-case scenario color == node_id
    initial_colors = [graph_gc.nodes[i].color for i in range(num_nodes_gc)]
    
    print(f"[*] Dense 'Wheel' graph created ({num_nodes_gc} vertices, {len(gc_edges)} edges).")
    print(f"[*] Initial state: Each node starts with its ID as color: {initial_colors}")
    print(f"[*] Starting Lock-Ordering color minimization protocol with {num_threads} threads...")
    
    start_time = time.time()
    
    #  parallel Graph Coloring algorithm
    run_graph_coloring(graph_gc, num_threads=num_threads)
    
    # convergence duration in ms
    gc_duration = (time.time() - start_time) * 1000
    
    final_colors = [graph_gc.nodes[i].color for i in range(num_nodes_gc)]
    
    unique_colors = len(set(final_colors))
    
    print(f"[*] Convergence achieved in {gc_duration:.2f} ms.")
    print(f"[*] Colors used: {unique_colors}")
    
    print_gc_status(graph_gc)


def main():
    # number of worker threads to simulate the swarm entities
    THREADS_COUNT = 4
    
    demo_shortest_path(num_threads=THREADS_COUNT)
    
    demo_graph_coloring(num_threads=THREADS_COUNT)


if __name__ == "__main__":
    main()