import threading
import math
from core.graph import Graph

def sp_worker(thread_id: int, partition: list, graph: Graph, num_iterations: int, barrier: threading.Barrier):
    """
    Each thread 'owns' a specific set of nodes. Only one thread is responsible for updating 
    the D[v] distance of a specific node
    """
    for iteration in range(num_iterations): # |V| iterations for a graph with |V| vertices
        for node in partition:
            # Iterate over all incoming edges w -> v to get
            # distance data from neighbors
            for w_id, weight in graph.in_edges[node.id]:
                w_dist = graph.nodes[w_id].distance # neighbor's current distance
                
                if w_dist != math.inf:
                    # Calculate the proposed new distance through this neighbor since it found a path to the Anchor 
                    new_dist = w_dist + weight
                    node.atomic_min_distance(new_dist)
                    
        try:
            # If N threads are defined, this blocks until all N arrive
            # So all writes by any thread in the iteration is visible to 
            # all other threads before the next iteration starts
            barrier.wait()
        except threading.BrokenBarrierError:
            break

def run_shortest_path(graph: Graph, source_id: int, num_threads: int):
    graph.nodes[source_id].distance = 0 # Anchor
    num_iterations = graph.num_nodes # N = |V| required for Bellman-Ford convergence 
    
    # Synchronization between threads
    # It requires num_threads to reach it before releasing them
    barrier = threading.Barrier(num_threads)
    
    nodes_list = list(graph.nodes.values())
    chunk_size = math.ceil(graph.num_nodes / num_threads)
    
    # Crerate partitions for EACH thread.
    # If less partitions than threads, the threading.Barrier will 
    # wait forever for threads that didnt started
    partitions = []
    for i in range(num_threads):
        start_idx = i * chunk_size
        end_idx = min(start_idx + chunk_size, graph.num_nodes)
        
        # If a thread has no nodes to process like 10 nodes for 4 threads, 
        # it receives an empty list [], but it STILL runs to participate in the barrier.
        partitions.append(nodes_list[start_idx:end_idx])
    
    # Create and start the worker threads
    threads = []
    for t_id in range(num_threads):
        t = threading.Thread(
            target=sp_worker, 
            args=(t_id, partitions[t_id], graph, num_iterations, barrier)
        )
        threads.append(t)
        t.start()
            
    # Main thread waits for all worker threads to complete their verification rounds
    for t in threads:
        t.join()