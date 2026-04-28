import threading
import time
# Importing our custom components from other modules
from primitives import CustomSemaphore
from resources import ForkMonitor, ForkSemaphore
from tasks import philosopher_room_task, philosopher_mutex_task

def run_variant_1():
    """
    We only allow N-1 philosophers to sit at the table.
    This breaks the 'Circular Wait' condition for deadlocks.
    """
    print("\n--- Running Approach 1: Room Limit (N-1) ---")
    
    N = 5           # Total number of philosophers and forks
    iterations = 5  # How many times each philosopher will eat
    
    # room guarantee that at least one philosopher can always get two forks.
    room = CustomSemaphore(N - 1) 
    
    forks = [ForkMonitor(i) for i in range(N)]
    
    threads = []
    for i in range(N):
        # Assign Philosopher 'i' gets fork 'i' and fork 'i+1'
        # Modulo (%) ensures the last philosopher picks up the first fork, circular table
        left = forks[i]
        right = forks[(i + 1) % N]
        
        # Create a new thread for each philosopher
        t = threading.Thread(
            target=philosopher_room_task, 
            args=(i, left, right, room, iterations)
        )
        threads.append(t)
        t.start() # Begin thread execution

    # The main thread waits for all philosopher threads to finish
    for t in threads:
        t.join()

def run_variant_2():
    """
    Philosophers try to grab both forks simultaneously under a global lock.
    This prevents 'Hold and Wait' situations.
    """
    print("\n--- Running Approach 2: Atomic Acquisition & Mutex ---")
    
    N = 5
    iterations = 5
    
    # A single global binary lock to ensure that checking 
    # and grabbing forks is an atomic, all-or-nothing, operation.
    global_mutex = CustomSemaphore(1) 
    
    # Create forks using the Semaphore-based approach
    forks = [ForkSemaphore(i) for i in range(N)]
    
    threads = []
    for i in range(N):
        left = forks[i]
        right = forks[(i + 1) % N]
        
        # Initialize philosopher thread with the second strategy task
        t = threading.Thread(
            target=philosopher_mutex_task, 
            args=(i, left, right, global_mutex, iterations)
        )
        threads.append(t)
        t.start()

    # Ensure variant 2 completes before main thread continues
    for t in threads:
        t.join()

if __name__ == "__main__":
    
    run_variant_1()
    
    time.sleep(1)
    
    run_variant_2()
    
    print("\nSimulation successfully finished.")