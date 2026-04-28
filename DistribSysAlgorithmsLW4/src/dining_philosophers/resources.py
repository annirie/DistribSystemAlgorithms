import threading
from primitives import CustomSemaphore

class ForkMonitor:
    """
    Represents a fork using a Monitor approach to ensure mutual exclusion.
    """
    def __init__(self, fork_id):
        self.id = fork_id
        self.taken = False
        self.cond = threading.Condition()

    def pick_up(self):
        """Blocks until the fork status 'taken' is False, then sets it to True."""
        with self.cond:
            while self.taken:
                self.cond.wait()
            self.taken = True

    def put_down(self):
        """Sets 'taken' to False and alerts other philosophers."""
        with self.cond:
            self.taken = False
            self.cond.notify_all()

class ForkSemaphore:
    """
    Represents a fork using the CustomSemaphore as a binary semaphore , mutex.
    """
    def __init__(self, fork_id):
        self.id = fork_id
        self.sem = CustomSemaphore(1) # Start with 1 permit (available)

    def try_acquire(self):
        return self.sem.try_acquire()

    def release(self):
        self.sem.release()