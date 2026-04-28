import math
import threading

class Node:
    """
    Represents an autonomous agent  in the swarm graph
    """
    def __init__(self, node_id: int):
        self.id = node_id
        
        
        # Initial distance to the Anchor node
        # Convergence occurs when nodes find the minimum-weight path to the root
        self.distance = math.inf
        
        # Lock to simulate atomic Compare-And-Swap behavior.
        # Used to prevents 'Write-Write' races where two threads try to update distance
        self.dist_lock = threading.Lock()
        
        #  Each node starts with its ID as a color, then it is minimized 
        self.color = node_id 
        
        # lock to protect color field during the minimization to avoid deadlocks 
        self.node_lock = threading.Lock()

    def atomic_min_distance(self, new_dist: float) -> bool:
        """
        This method uses a Mutex dist_lock to prevent read-write race
        """
        with self.dist_lock:
            # Only update if the newly found path is shorter than the current one.
            if new_dist < self.distance:
                self.distance = new_dist
                return True # Indicates a state change occurred
            return False # No change needed