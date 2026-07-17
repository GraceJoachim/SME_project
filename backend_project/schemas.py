from pydantic import BaseModel, Extra, Field, field_validator
from typing import Literal, Optional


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
    counterparty: str = ""
    amount: float = Field(0.0, ge=0.0)
    invoiceDate: str | None = None
    paymentDate: str | None = None
    supplierId: str | None = None
    buyerId: str | None = None
    paymentStatus: Literal["Paid", "Late", "Pending", "Defaulted"] = "Paid"
    orderType: Literal["Distributor", "Supplier", "Retailer"] = "Distributor"
    deliveryCompleted: Literal["Yes", "No"] = "Yes"
    notes: str = ""
    receiptNumber: str | None = None

    @field_validator("amount", mode="before")
    @classmethod
    def normalize_amount(cls, value):
        if value is None:
            return 0.0
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned:
                return 0.0
        return value

    @field_validator("invoiceDate", "paymentDate", mode="before")
    @classmethod
    def normalize_optional_dates(cls, value):
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    class Config:
        extra = Extra.ignore


class TransactionUpdate(BaseModel):
    counterparty: str | None = None
    amount: float | None = Field(None, ge=0.0)
    invoiceDate: str | None = None
    paymentDate: str | None = None
    supplierId: str | None = None
    buyerId: str | None = None
    paymentStatus: Literal["Paid", "Late", "Pending", "Defaulted"] | None = None
    orderType: Literal["Distributor", "Supplier", "Retailer"] | None = None
    deliveryCompleted: Literal["Yes", "No"] | None = None
    notes: str | None = None
    receiptNumber: str | None = None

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


class BorrowingCapacityResponse(BaseModel):
    recommendedLoan: float
    maxBorrowingLimit: float
    confidenceScore: float
    medianTransactionValue: float
    transactionCount: int
    cashFlow: float
    businessTurnover: float
    revenueStability: float
    factors: list[dict]


class LoanRecommendationResponse(BaseModel):
    riskCategory: str
    riskReason: str
    recommendedLoan: float
    medianTransactionValue: float
    confidenceScore: float
    transactionCount: int
    recommendation: str