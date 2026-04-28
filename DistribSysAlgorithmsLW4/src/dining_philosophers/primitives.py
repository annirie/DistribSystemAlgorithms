import threading

class CustomSemaphore:
    """
    Implementation of a counting semaphore using the Monitor pattern (threading.Condition).
    It controls access to a shared resource by maintaining a counter of available permits.
    """
    def __init__(self, initial_permits):
        if initial_permits < 0:
            raise ValueError("Initial permits cannot be negative")
        self.permits = initial_permits
        # Condition object allows threads to wait for specific state changes
        self.cond = threading.Condition()

    def acquire(self):
        """
        Blocks the thread until a permit becomes available.
        """
        with self.cond:
            # While loop is used instead of 'if' to handle spurious wakeups.
            # The thread re-checks the condition after being notified.
            while self.permits == 0:
                self.cond.wait()  # Thread sleeps and releases the underlying lock
            self.permits -= 1  # Consume a permit

    def try_acquire(self):
        """
        Non-blocking attempt to acquire a permit. Returns True if successful.
        """
        with self.cond:
            if self.permits > 0:
                self.permits -= 1
                return True
            return False

    def release(self):
        """
        Increments the permit count and notifies waiting threads.
        """
        with self.cond:
            self.permits += 1
            # notify_all() wakes up all waiting threads to re-evaluate the 'while' condition
            self.cond.notify_all()