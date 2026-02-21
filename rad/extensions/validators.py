from pydantic import BaseModel, Field



# Pydantic schema from Authentication
class AuthPydantic(BaseModel):
    username: str
    password: str


# Helper class schema for KPI and ML on the real transaction item
class TransactionItem(BaseModel):
    TransactionID: str
    CustomerID:    str | None = None
    Date:          str | None = None               # or date if you want stricter parsing
    Quantity:      int | None = Field(None, ge=0)
    SellingPrice:  float | None = Field(None, ge=0.0)
    CostPrice:     float | None = Field(None, ge=0.0)
    Discount:      float | None = Field(None, ge=0.0)             # or int if always whole numbers
    FinalAmount:   float | None = Field(None, ge=0.0)
    # Add any other fields that might appear


# Pydantic schema for KPIs
class KPIPydantic(BaseModel):
    startDate: str
    endDate: str
    transactions: list[TransactionItem]


# Pydantic schema for Machine Learning (incase another file upload required for analysis of machine learning)
class MLPydantic(BaseModel):
    startDate: str
    endDate: str
    transactions: list[TransactionItem]