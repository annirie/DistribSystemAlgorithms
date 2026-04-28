import time
from src.utils.crypto import sha256_hex

class HTLC:
    """
    Hash Time-Locked Contract . 
    Contract that locks funds and releases them under exactly one of two conditions:
    REDEEM if recipient provides the correct secret before deadline
    REFUND if deadline expires, and funds are returned to the senderr
    """
    
    def __init__(self, name: str, sender: str, recipient: str, amount: float, 
                 currency: str, hash_lock: str, timelock_sec: int):
        
        self.name = name
        
        # The party locking the funds
        self.sender = sender
        
        # The party who can claim the funds if they know the secret
        self.recipient = recipient
        
        # The amount of cryptocurrency locked in this contract
        self.amount = amount
        self.currency = currency
        
        # H(S) = SHA-256(secret). This is public 
        # To unlock, the recipient must provide 'S' such that SHA-256(S) == hash_lock
        self.hash_lock = hash_lock
        
        # The deadline in seconds when the sender can reclaim their funds
        self.timelock_sec = timelock_sec
        
        self.created_at = time.time()
        
        # Funds are locked
        self.state = "PENDING" 

        
    def is_expired(self) -> bool:
        """
        Checks if time is strictly greater than or equal to the deadlin
        """
        return time.time() >= (self.created_at + self.timelock_sec)

    def redeem(self, secret: str) -> bool:
        """
        Attempt to claim the funds by revealing the secret 'S'.
        """
        # Check if contract is PENDING and not expired
        if self.state != "PENDING" or self.is_expired():
            return False
            
        # Check if secret is valid by hash_lock
        if sha256_hex(secret) != self.hash_lock:
            return False
            
        self.state = "REDEEMED"
        return True

    def refund(self) -> bool:
        """
        Attempt to reclaim the funds back to the sender when there is timeout
        """
        # The sender cannot refund early, it must wait for the timelock
        if self.state != "PENDING" or not self.is_expired():
            return False
            
        # If timeput and nobody claimed the funds, refunding
        self.state = "REFUNDED"
        return True