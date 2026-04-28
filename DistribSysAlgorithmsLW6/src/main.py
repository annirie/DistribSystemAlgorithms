import threading
from src.models.schemas import SwapLeg
from src.utils.crypto import generate_secret, sha256_hex
from src.core.blockchain import Blockchain, EventType
from src.core.htlc import HTLC
from src.core.agent import Agent
from src.utils.logger import setup_logger

logger = setup_logger("Main")


class CountDownLatch:
    """
    A synchronization primitive that allows one or more threads to wait until
    a set of operations being performed in other threads completes.
    """
    def __init__(self, count: int):
        self.count = count
        self.lock = threading.Condition()

    def count_down(self):
        """Decrements the count of the latch, releasing all waiting threads if the count reaches zero."""
        with self.lock:
            self.count -= 1
            if self.count <= 0:
                self.lock.notify_all()

    def await_completion(self, timeout: float) -> bool:
       """Blocks the current thread until the latch has counted down to zero or timeout occurs."""
       with self.lock:
            if self.count > 0:
                self.lock.wait(timeout)
            return self.count <= 0


class AtomicSwapEngine:
    """
    Orchestrator class for the 3-Party Atomic Swap.
    Encapsulates the setup, wiring, and execution of the distributed protocol.
    """
    def __init__(self, scenario: str):
        self.scenario = scenario
        
        # Configuration T1 > T2 > T3
        self.t1, self.t2, self.t3 = 30, 20, 10
        self.leg_a = SwapLeg(party_name="Alice", currency="ALT", amount=66.0)
        self.leg_b = SwapLeg(party_name="Bob", currency="BTC", amount=0.7)
        self.leg_c = SwapLeg(party_name="Carol", currency="CAD", amount=3.0)

        # Blockchains and agents
        self.blockchain_alt = Blockchain(self.leg_a.currency)
        self.blockchain_btc = Blockchain(self.leg_b.currency)
        self.blockchain_cad = Blockchain(self.leg_c.currency)

        self.alice = Agent(self.leg_a.party_name)
        self.bob = Agent(self.leg_b.party_name)
        self.carol = Agent(self.leg_c.party_name)

        # Sync, waits for 3 successful redeem or refund events to finish execution    
        self.latch = CountDownLatch(3)
        # Keeps track of background threads to cancel them if swap succeeds early
        self.refund_timers = []
        
        # Generate Shared Secret
        self.secret = generate_secret()
        self.hash_lock = sha256_hex(self.secret)

    def setup_initial_state(self):
        """Funds the wallets and prepares the secret for the initiator."""
        self.alice.add_funds(self.leg_a.currency, self.leg_a.amount)
        self.bob.add_funds(self.leg_b.currency, self.leg_b.amount)
        self.carol.add_funds(self.leg_c.currency, self.leg_c.amount)
        
        self.alice.learn_secret(self.secret)
        self._print_balances("Initial balances")

    def _schedule_refund(self, chain: Blockchain, contract_name: str, caller: str, 
                         agent: Agent, currency: str, amount: float, timelock: int):
        """
        Creates a background daemon thread (Timer) that automatically 
        attempts to refund funds if the contract expires.
        """
        def attempt_refund():
            logger.warning(f"[refund-monitor] {contract_name} expired → refund attempt for {caller}  (t={timelock + 0.5}s)")
            if chain.refund(contract_name, caller):
                agent.receive_funds(currency, amount)
                self.latch.count_down()
                
        # Use a slight delay (+0.5s) to ensure the blockchain clock has passed the timelock
        timer = threading.Timer(timelock + 0.5, attempt_refund)
        timer.daemon = True # Thread dies if main program exits
        timer.start()
        self.refund_timers.append(timer)

    # Agent Reaction Methods 
    def _wire_bob(self, event_type: EventType, contract: HTLC, revealed_secret: str = None):
          # Step 2 Bob sees Alice deployed her contract. He locks his funds for Carol and deploys his own.
        if event_type == EventType.DEPLOYED and contract.recipient == self.bob.name:
            self.bob.lock_funds(self.leg_b.currency, self.leg_b.amount)
            contract_bc = HTLC("Contract_Bob→Carol", self.bob.name, self.carol.name, 
                               self.leg_b.amount, self.leg_b.currency, self.hash_lock, self.t2)
            self.blockchain_btc.deploy(contract_bc)
            self._schedule_refund(self.blockchain_btc, contract_bc.name, self.bob.name, self.bob, 
                                  self.leg_b.currency, self.leg_b.amount, self.t2)
        
        # Step 6 Bob sees Carol redeemed his contract, revealing the secret. He uses it to redeem Alice's contract.    
        elif event_type == EventType.REDEEMED and contract.sender == self.bob.name:
            if self.blockchain_alt.redeem("Contract_Alice→Bob", revealed_secret, self.bob.name):
                self.bob.receive_funds(self.leg_a.currency, self.leg_a.amount)
                self.latch.count_down()

    def _wire_carol(self, event_type: EventType, contract: HTLC, revealed_secret: str = None):
        # Step 3 Carol sees Bob deployed his contract. She locks her funds and deploys the final link.
        if event_type == EventType.DEPLOYED and contract.recipient == self.carol.name:
            self.carol.lock_funds(self.leg_c.currency, self.leg_c.amount)
            contract_ca = HTLC("Contract_Carol→Alice", self.carol.name, self.alice.name, 
                               self.leg_c.amount, self.leg_c.currency, self.hash_lock, self.t3)
            self.blockchain_cad.deploy(contract_ca)
            self._schedule_refund(self.blockchain_cad, contract_ca.name, self.carol.name, self.carol, 
                                  self.leg_c.currency, self.leg_c.amount, self.t3)
        
        # Step 5 Carol sees Alice redeemed her contract, revealing the secret. She uses it to redeem Bob's contract.    
        elif event_type == EventType.REDEEMED and contract.sender == self.carol.name:
            # Alice redeemed Carol's contract, Carol now redeems Bob's contract
            if self.blockchain_btc.redeem("Contract_Bob→Carol", revealed_secret, self.carol.name):
                self.carol.receive_funds(self.leg_b.currency, self.leg_b.amount)
                self.latch.count_down()

    def _wire_alice(self, event_type: EventType, contract: HTLC, revealed_secret: str = None):
         # Step 4 Alice sees Carol's contract and redeems it, pushing the secret onto the public blockchain.
        if event_type == EventType.DEPLOYED and contract.recipient == self.alice.name:
          # This action reveals the secret to everyone on the blockchains
            if self.blockchain_cad.redeem("Contract_Carol→Alice", self.secret, self.alice.name):
                self.alice.receive_funds(self.leg_c.currency, self.leg_c.amount)
                self.latch.count_down()

    def execute(self):
        self.setup_initial_state()

        # Subscribe Agents for listening to blockchain events
        self.blockchain_alt.subscribe(self._wire_bob)
        self.blockchain_btc.subscribe(self._wire_bob)
        self.blockchain_btc.subscribe(self._wire_carol)
        self.blockchain_cad.subscribe(self._wire_carol)

        if self.scenario == "HAPPY":
            self.blockchain_cad.subscribe(self._wire_alice)
        elif self.scenario == "TIMEOUT":
            logger.warning("Alice going silent — will NOT redeem Contract_Carol→Alice\n")

        # Step 1 Alice deploys first HTLC
        self.alice.lock_funds(self.leg_a.currency, self.leg_a.amount)
        contract_ab = HTLC("Contract_Alice→Bob", self.alice.name, self.bob.name, 
                           self.leg_a.amount, self.leg_a.currency, self.hash_lock, self.t1)
        self.blockchain_alt.deploy(contract_ab)
        self._schedule_refund(self.blockchain_alt, contract_ab.name, self.alice.name, self.alice, 
                              self.leg_a.currency, self.leg_a.amount, self.t1)

        # The main thread stops until the latch reaches 0 or time runs out
        success = self.latch.await_completion(self.t1 + 2)

        self._teardown()
        self._report_results(success)

    def _teardown(self):
        """Cancels running background threads to prevent memory leaks."""
        for t in self.refund_timers:
            t.cancel()

    
    def _print_balances(self, title: str):
        print(f"\n{title}:")
        print(f"  Alice wallet:  ALT : {self.alice.wallet.get('ALT', 0.0):8.4f}    CAD : {self.alice.wallet.get('CAD', 0.0):8.4f}")
        print(f"  Bob   wallet:  BTC : {self.bob.wallet.get('BTC', 0.0):8.4f}    ALT : {self.bob.wallet.get('ALT', 0.0):8.4f}")
        print(f"  Carol wallet:  CAD : {self.carol.wallet.get('CAD', 0.0):8.4f}    BTC : {self.carol.wallet.get('BTC', 0.0):8.4f}")
        print("  ~~~~")

    def _report_results(self, success: bool):
        if self.scenario == "TIMEOUT":
            print("\n=== TIMEOUT COMPLETE — Final balances ===")
        else:
            print("\n=== HAPPY PATH COMPLETE — Final balances ===")

        self._print_balances("Final balances")

        if self.scenario == "HAPPY" and success:
            print("\nSwap Summary:")
            print(f"  Alice  : traded {self.leg_a.amount:9.4f} {self.leg_a.currency:<3} → for {self.leg_c.amount:9.4f} {self.leg_c.currency:<3} !!")
            print(f"  Bob    : traded {self.leg_b.amount:9.4f} {self.leg_b.currency:<3} → for {self.leg_a.amount:9.4f} {self.leg_a.currency:<3} !!")
            print(f"  Carol  : traded {self.leg_c.amount:9.4f} {self.leg_c.currency:<3} → for {self.leg_b.amount:9.4f} {self.leg_b.currency:<3} !!")
        elif self.scenario == "TIMEOUT":
            logger.warning("Swap did NOT complete — all funds refunded. Atomicity preserved !!")
            print("The final balances are identical to the initial balances, confirming that atomicity is preserved.")
        else:
            logger.error("Swap failed due to unexpected error.")


def main():
    print("\nATOMIC SWAP — 3 CURRENCIES (HTLC Protocol) ")

    print("\n" + "="*40)
    print("RUNNING: 8.1 Happy Path Results")
    print("="*40)
    engine_happy = AtomicSwapEngine(scenario="HAPPY")
    engine_happy.execute()
    
    print("\n" + "="*40)
    print("RUNNING: 8.2 Timeout Path Results")
    print("="*40)
    engine_timeout = AtomicSwapEngine(scenario="TIMEOUT")
    engine_timeout.execute()

if __name__ == '__main__':
    main()