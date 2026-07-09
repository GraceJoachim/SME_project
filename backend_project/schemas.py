from pydantic import BaseModel, Extra, Field
from typing import Literal


class MLInput(BaseModel):
    payment_delay_days: int = Field(..., ge=0)
    transaction_consistency: float = Field(..., ge=0.0, le=1.0)
    delivery_success_rate: float = Field(..., ge=0.0, le=1.0)
    avg_transaction_value: float = Field(..., ge=0.0)
    transaction_frequency: int = Field(..., ge=0)
    complaint_rate: float = Field(..., ge=0.0, le=1.0)
    repeat_customer_ratio: float = Field(..., ge=0.0, le=1.0)
    region_risk_level: int = Field(..., ge=0, le=5)

    class Config:
        extra = Extra.forbid


class TransactionCreate(BaseModel):
    counterparty: str
    amount: float = Field(..., ge=0.0)
    invoiceDate: str | None = None
    paymentDate: str
    supplierId: str | None = None
    buyerId: str | None = None
    paymentStatus: Literal["Paid", "Late", "Pending", "Defaulted"] = "Paid"
    orderType: Literal["Distributor", "Supplier", "Retailer"]
    deliveryCompleted: Literal["Yes", "No"] = "Yes"
    notes: str = ""

    class Config:
        extra = Extra.ignore


class SmeProfileCreate(BaseModel):
    fullName: str
    email: str
    password: str = Field(..., min_length=4)
    businessName: str = ""
    businessType: str = "General"
    industry: str | None = None
    yearsInBusiness: int = Field(0, ge=0)
    location: str = "Dar es Salaam"
    ownerName: str | None = None
    phone: str = ""
    monthlyRevenue: float = Field(0, ge=0)
    defaultHistory: int = Field(0, ge=0)

    class Config:
        extra = Extra.ignore


class LoginRequest(BaseModel):
    email: str
    password: str
    role: Literal["sme", "lender"] = "sme"

    class Config:
        extra = Extra.ignore


class LenderSignup(BaseModel):
    fullName: str
    email: str
    password: str = Field(..., min_length=4)

    class Config:
        extra = Extra.ignore
