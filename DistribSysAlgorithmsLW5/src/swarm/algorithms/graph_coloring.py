import threading
import random
from core.graph import Graph
import math

class ChangeTracker:
    """
    A thread-safe counter used to determine if the algorithm has converged.
    If no changes occur in a full round, the coloring is complete and locally optimal.    """
    def __init__(self):
        # Shared counter across all threads
        self.changes = 0 
        # Mutex to protect the counter from 'Write-Write' race conditions
        self.lock = threading.Lock() 
        
    def add_change(self):
        """Atomically increments the change counter."""
        with self.lock:
            self.changes += 1

def gc_worker(thread_id: int, num_calls: int, graph: Graph, barrier: threading.Barrier, tracker: ChangeTracker):
    """
    The worker function executed by each thread. 
    It performs local color minimization for randomly selected nodes in the swarm.
    """
    for _ in range(num_calls):
        
        # 1 Identify the Conflict Set S = {v} U Neighbors(v)
        # To change a node's color safely, we must ensure its neighbors don't 
        # change their colors at the same time.
        v_id = random.randint(0, graph.num_nodes - 1)
        neighbor_ids = [n_id for n_id, _ in graph.out_edges[v_id]]  
        required_locks_ids = [v_id] + neighbor_ids
        
        # 2 If Thread A locks (X then Y) and Thread B locks (Y then X), there is deadlock
        # Sorting IDs is a defense against Deadlocks. We enforce a global hierarchy.
        required_locks_ids.sort()
        
        acquired_locks = []
        try:
            # 3 We acquire locks one by one in the pre-defined sorted order
            for current_id in required_locks_ids:
                lock = graph.nodes[current_id].node_lock
                lock.acquire()
                acquired_locks.append(lock)
                
            # 4 Read neighbor colors . It under locks -> guaranteed no stale reads 
            neighbor_colors = {graph.nodes[n_id].color for n_id in neighbor_ids}
            current_node = graph.nodes[v_id]
            
            # 5 Find the smallest non-negative integer color not used by any neighbor
            min_color = 0
            while min_color in neighbor_colors:
                min_color += 1
                
            # 6 Update if the new color is strictly smaller.
            if min_color < current_node.color:
                current_node.color = min_color
                tracker.add_change()
                
        finally:
            # 7 Release locks in reverse order 
            for lock in reversed(acquired_locks):
                lock.release()
                
    # Wait for all threads to finish their chunk of work in this round
    barrier.wait()

def run_graph_coloring(graph: Graph, num_threads: int):
    """
    Orchestrates the Graph Coloring process in discrete rounds.
    """
    rounds_taken = 0
    total_calls_per_round = graph.num_nodes
    # Divide the workload among available threads
    calls_per_thread = math.ceil(total_calls_per_round / num_threads)
    
    while True:
        rounds_taken += 1
        tracker = ChangeTracker()
        
        # Use a Barrier to synchronize worker threads + the main thread (+1). 
        # Main thread will participate as one of the parties to know when round ends.
        barrier = threading.Barrier(num_threads + 1)
        
        threads = []
        for t_id in range(num_threads):
            t = threading.Thread(target=gc_worker, args=(t_id, calls_per_thread, graph, barrier, tracker))
            threads.append(t)
            t.start()
            
        # Main thread waits for the round to complete
        barrier.wait()
        
        # If no thread performed a change (tracker.changes == 0), 
        # then node is satisfied with its color relative to its neighbors.
        # The system has reached a Locally Optimal
        if tracker.changes == 0:
            break

