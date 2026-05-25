from pydantic import BaseModel, Field, EmailStr


# Pydantic schema from Authentication.
class AuthPydantic(BaseModel):
    """
    DATA VALIDATOR: AUTHENTICATION
    Ensures that incoming login/register payloads contain the necessary string fields.
    """
    username: str
    password: str


# Helper class schema for KPI and ML on the real transaction item.
class TransactionItem(BaseModel):
    """
    DATA VALIDATOR: RETAIL TRANSACTION UNIT
    The granular schema for a single line-item in a retail dataset.
    Uses 'Optional' fields (None) to handle inconsistent or "dirty" CSV/JSON data.
    """
    TransactionID: str
    CustomerID:    str | None = None
    Date:          str | None = None               # or date if you want stricter parsing
    Quantity:      int | None = Field(None, ge=0)
    SellingPrice:  float | None = Field(None, ge=0.0)
    CostPrice:     float | None = Field(None, ge=0.0)
    Discount:      float | None = Field(None, ge=0.0)             # or int if always whole numbers
    FinalAmount:   float | None = Field(None, ge=0.0)
    # Add any other fields that might appear


# Pydantic schema for KPIs.
class KPIPydantic(BaseModel):
    """
    DATA VALIDATOR: ANALYTICS REQUEST
    The wrapper for bulk KPI processing.
    Ensures the 'engine' receives a valid time range and a structured list of items.
    """
    startDate: str
    endDate: str
    transactions: list[TransactionItem]


# Pydantic schema for Machine Learning (incase another file upload required for analysis of machine learning).
class MLPydantic(BaseModel):
    """
    DATA VALIDATOR: MACHINE LEARNING INPUT
    The schema designed for high-dimensional data analysis.
    Separated from KPI schema to allow for future ML-specific field additions (e.g. 'ClusterID').
    """
    startDate: str
    endDate: str
    transactions: list[TransactionItem]


class PreviewPydantic(BaseModel):
    """
    DATA VALIDATOR: DATA PREVIEW REQUEST
    The schema designed to see the details on the dataset.
    """
    transactions: list[TransactionItem]


class ForgotPasswordSchema(BaseModel):
    email: EmailStr

class ResetPasswordSchema(BaseModel):
    new_password: str = Field(..., min_length=8)
    confirm_password: str = Field(...)

    def validate_password_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")