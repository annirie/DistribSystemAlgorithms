import time
import random

def logger_log(p_id, msg):
    current_time = time.strftime("%H:%M:%S", time.localtime())
    print(f"{current_time}. Philosopher {p_id}: {msg}")

def philosopher_room_task(p_id, left_fork, right_fork, room, iterations):
    """
    Approach 1: Limiting the number of people in the room to N-1.
    This breaks the 'Circular Wait' condition for Deadlock.
    """
    for i in range(1, iterations + 1):
        logger_log(p_id, "is thinking...")
        time.sleep(random.uniform(0.03, 0.12))

        logger_log(p_id, f"is hungry (Cycle {i})")
        
        # Request permission to enter the room (max N-1 philosophers)
        room.acquire()
        logger_log(p_id, "entered the dining room.")

        # Picking up forks sequentially
        left_fork.pick_up()
        logger_log(p_id, f"picked up left fork #{left_fork.id}")

        right_fork.pick_up()
        logger_log(p_id, f"picked up right fork #{right_fork.id}")

        # Eating
        logger_log(p_id, "--- IS EATING ---")
        time.sleep(random.uniform(0.03, 0.12))

        # Releasing resources
        right_fork.put_down()
        left_fork.put_down()

        # Leaving the room, releasing permit for another philosopher
        room.release()
        logger_log(p_id, "left the dining room.")

def philosopher_mutex_task(p_id, left_fork, right_fork, mutex, iterations):
    """
    Approach 2: Atomic acquisition of both forks using a global lock.
    This breaks the 'Hold and Wait' condition for Deadlock.
    """
    for i in range(1, iterations + 1):
        logger_log(p_id, "is thinking...")
        time.sleep(random.uniform(0.03, 0.12))

        logger_log(p_id, f"is hungry (Cycle {i})")

        while True:
            # Global lock ensures that checking both forks is an atomic action
            mutex.acquire() 
            got_left = left_fork.try_acquire() 
            got_right = False
            
            if got_left:
                got_right = right_fork.try_acquire() 

            if got_left and got_right:
                logger_log(p_id, f"acquired both forks #{left_fork.id} and #{right_fork.id} atomically.")
                mutex.release() # Release global lock after acquiring forks
                break 
            
            # If we couldn't get both, release any we held and the global lock
            if got_left:
                left_fork.release()
            mutex.release()

            # Random backoff to avoid Livelock (repeatedly clashing at the same time)
            time.sleep(random.uniform(0.005, 0.025))

        # Critical Section: Eating
        logger_log(p_id, "--- IS EATING ---")
        time.sleep(random.uniform(0.03, 0.12))

        # Release both resources for others
        right_fork.release()
        left_fork.release()
        logger_log(p_id, f"released forks #{left_fork.id} and #{right_fork.id}")