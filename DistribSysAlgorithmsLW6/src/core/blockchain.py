from typing import Callable, List, Dict, Optional
from enum import Enum
from src.core.htlc import HTLC
from src.utils.logger import setup_logger

logger = setup_logger("Blockchain")

class EventType(Enum):
    
    DEPLOYED = "DEPLOYED"
    REDEEMED = "REDEEMED"
    REFUNDED = "REFUNDED"

class Blockchain:
    """
    Simulation of a single-currency blockchain node 
    It's an event-driven ledger using the Observer design pattern.
    """
    
    def __init__(self, currency: str):
        # Cryptocurrency of specific blockchain
        self.currency = currency
        
        # In-memory registry of all deployed contracts, keyed by their unique names
        self.contracts: Dict[str, HTLC] = {}
        
        # List of subscribers listening for on-chain events
        self.listeners: List[Callable] = []

    def subscribe(self, listener: Callable):
        """
        Registers a new listener to monitor this blockchain's activity.
        This represents nodes/wallets syncing with the network.
        """
        self.listeners.append(listener)

    def deploy(self, contract: HTLC):
        """
        Publishes a new HTLC to the blockchain and locks the funds.
        """
        self.contracts[contract.name] = contract
        logger.info(f"[{self.currency} chain] Deployed: {contract.name} (Timelock: {contract.timelock_sec}s)")
        # Broadcast the deployment event to all network participants
        self._emit(EventType.DEPLOYED, contract, None)

    def redeem(self, contract_name: str, secret: str, caller: str) -> bool:
        """
        Happy Path: Attempts to claim funds by providing the secret.
        """
        contract = self.contracts.get(contract_name)
        
        # If the contract exists and the secret is cryptographically valid
        if contract and contract.redeem(secret):
            logger.info(f"[SUCCESS] {contract.name} REDEEMED by {caller}. Secret revealed on-chain!")
            
            # The secret becomes public on the ledger 
            # Notify everyone so downstream parties can use it
            self._emit(EventType.REDEEMED, contract, secret)
            return True
            
        return False

    def refund(self, contract_name: str, caller: str) -> bool:
        """
        Timeout Path: Attempts to reclaim funds after the timelock expires.
        """
        contract = self.contracts.get(contract_name)
        
        # If the contract exists and the time has successfully expired
        if contract and contract.refund():
            logger.warning(f"[TIMEOUT] {contract.name} REFUNDED back to {caller}.")
            
            # Notify the network that the swap has failed and funds were returned
            self._emit(EventType.REFUNDED, contract, None)
            return True
            
        return False

    def _emit(self, event_type: EventType, contract: HTLC, secret: Optional[str]):
        """
        Internal method to broadcast events to all subscribed parties
        """
        for listener in self.listeners:
            listener(event_type, contract, secret)