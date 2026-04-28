from pydantic import BaseModel, Field

class SwapLeg(BaseModel):
    """Configuration for one side of the swap with automatic data validation."""
    
    # The name of the participant. Ellipsis (...) means the field is strictly required.
    # min_length=1 prevents assigning an empty string ("").
    party_name: str = Field(..., min_length=1)
    
    # The currency or token being offered. Must also be a non-empty string.
    currency: str = Field(..., min_length=1)
    
    # The amount of currency to swap. 
    # gt=0 (greater than zero) ensures the amount is strictly positive.
    amount: float = Field(..., gt=0, description="Amount must be greater than zero")