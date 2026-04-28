from typing import Dict, Optional
from src.utils.logger import setup_logger

logger = setup_logger("Agent")

class Agent:
    """
    Represents an independent participant. Agent constantly monitors the blockchain.
    It manages its agent's local state 
    """
    
    def __init__(self, name: str):
        self.name = name
        
        # Dictionary (tickers (e.g., "BTC", "ALT"); float balances)
        self.wallet: Dict[str, float] = {}
        
        # Secret starts as None. 
        # Agent learns this secret either by generating it initially
        # or by observing it on-chain when another party redeems a contract
        self.known_secret: Optional[str] = None

    def add_funds(self, currency: str, amount: float):
        """
        Method for initial system setup.
        Funds the party's wallet before the atomic swap protocol begins
        """
        self.wallet[currency] = self.wallet.get(currency, 0.0) + amount


    def lock_funds(self, currency: str, amount: float):
        """
        Deducts funds from the wallet to "lock" them into an HTLC.
        Raises an error if the party has insufficient funds.
        """
        current_balance = self.wallet.get(currency, 0.0)
        if current_balance < amount:
            raise ValueError(f"[{self.name}] insufficient funds! Has {current_balance}, needs {amount}")
        
        self.wallet[currency] = current_balance - amount
        logger.info(f"[{self.name}] locked {amount} {currency}. Remaining: {self.wallet[currency]}")

    def receive_funds(self, currency: str, amount: float):
        """
        Credits the wallet after a successful on-chain operation.
        Happy Path: The party successfully redeems a target contract using the secret.
        Timeout Path: The party receives a refund after a contract timelock expires.
        """
        self.wallet[currency] = self.wallet.get(currency, 0.0) + amount
        logger.info(f"[{self.name}] received {amount} {currency}. New balance: {self.wallet[currency]}")

    def learn_secret(self, secret: str):
        """
        Records the revealed cryptographic secret.  
        When they agent a contract redeemed with secret, they save it 
        to instantly unlock their own downstream contracts.
        """
        self.known_secret = secret
        
    def print_wallet(self):
        balances = ", ".join([f"{amt} {cur}" for cur, amt in self.wallet.items() if amt > 0])
        logger.info(f"Wallet {self.name}: {balances or 'Empty'}")