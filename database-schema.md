# BankPilot Database Schema Design

## Entity-Relationship Diagram (ASCII Art)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                            BANKPILOT DATABASE SCHEMA                         │
└──────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────┐
                              │    User     │
                              │   (Auth)    │
                              └──────┬──────┘
                                     │ 1:N
                                     ▼
                        ┌────────────────────────────┐
                        │      Profile               │
                        │  (Customer Info + Photo)   │
                        └────┬──────────────┬────────┘
                             │              │
                       1:N    │              │ 1:N
                             ▼              ▼
        ┌────────────────────────────┐  ┌──────────────────────┐
        │   LoanApplication          │  │  ApplicationConsent  │
        │ (Submitted Applications)   │  │ (Consent/Docs Track) │
        └────┬──────────┬────────────┘  └──────────────────────┘
             │          │
       1:N   │          │ 1:1
             ▼          ▼
    ┌─────────────────────────────┐  ┌─────────────────────────┐
    │ ApplicationSuggestion       │  │  ApplicationHistory     │
    │ (AI-Generated Suggestions)  │  │ (Status Change Tracking)│
    └─────────────────────────────┘  └─────────────────────────┘
             │
       N:1   │
             │
    ┌─────────────────────────────┐
    │   LoanProduct               │
    │ (Product Database)          │
    └─────────────────────────────┘


    ┌──────────────┐              ┌──────────────────────┐
    │   Officer    │              │      Branch          │
    │ (Loan Mgrs)  │◄──────N:1───►│  (Bank Branches)     │
    └──────────────┘              └──────────────────────┘
             ▲
             │ N:M (via Specialization)
             │
    ┌────────────────────────────┐
    │   ProductSpecialization    │
    │ (Officer expertise areas)  │
    └────────────────────────────┘
             ▲
             │ N:1
             │
    ┌────────────────────────────┐
    │   LoanProduct              │
    └────────────────────────────┘

    ┌─────────────────────────────┐
    │   Document                  │
    │ (Application Documents)     │
    └─────────────────────────────┘
             │
             │ N:1
             ▼
    ┌─────────────────────────────┐
    │   LoanApplication           │
    └─────────────────────────────┘
```

## 13 Core Tables

### 1. **User** - Authentication & Base Info
- `user_id` (PK)
- `email` (unique)
- `phone` (unique)
- `password_hash`
- `user_type` (CUSTOMER, OFFICER, ADMIN, STAFF)
- `is_active`, `is_verified`
- `created_at`, `updated_at`, `last_login`

### 2. **Profile** - Customer Profile
- `profile_id` (PK)
- `user_id` (FK → User)
- `first_name`, `last_name`
- `date_of_birth`, `gender`, `nationality`
- `pan_number`, `aadhar_number` (unique)
- `profile_photo_url`, `profile_photo_key`
- `occupation`, `annual_income`, `credit_score`
- `employment_type`, `employment_years`, `business_type`
- `profile_status` (INCOMPLETE, ACTIVE, SUSPENDED, ARCHIVED)
- `is_primary`, `created_at`, `updated_at`

### 3. **Branch** - Bank Branches
- `branch_id` (PK)
- `branch_code` (unique), `branch_name`
- `city`, `state`, `postal_code`, `address`
- `latitude`, `longitude` (for location-based search)
- `phone`, `email`, `manager_name`
- `working_hours` (JSON), `is_active`

### 4. **Officer** - Loan Officers & Relationship Managers
- `officer_id` (PK)
- `user_id` (FK → User), `branch_id` (FK → Branch)
- `first_name`, `last_name`, `employee_id`
- `designation`, `status` (AVAILABLE, BUSY, ON_LEAVE, INACTIVE)
- `phone`, `email`, `years_of_experience`
- `total_applications_processed`, `approval_rate`
- `average_processing_time_days`
- `video_consultation_capable`, `max_concurrent_consultations`
- `availability_start_time`, `availability_end_time`
- `rating` (1-5 stars), `total_ratings`

### 5. **LoanProduct** - Loan Product Database
- `product_id` (PK)
- `product_code` (unique), `product_name`, `loan_type` (PERSONAL, HOME, AUTO, BUSINESS, EDUCATIONAL, MEDICAL, WEDDING, TOP_UP)
- `min_amount`, `max_amount`
- `min_tenure_months`, `max_tenure_months`
- `min_interest_rate`, `max_interest_rate`, `rate_type` (FIXED, FLOATING, STEP_UP)
- `processing_fee`, `min_credit_score`
- `max_age`, `min_age`, `min_employment_years`, `min_annual_income`
- `collateral_required`, `collateral_type`
- `prepayment_allowed`, `prepayment_penalty`
- `documents_required` (JSON), `eligibility_criteria`
- `features` (JSON), `is_active`

### 6. **LoanApplication** - Submitted Applications
- `application_id` (PK)
- `application_code` (unique)
- `profile_id` (FK → Profile), `product_id` (FK → LoanProduct)
- `branch_id` (FK → Branch), `assigned_officer_id` (FK → Officer)
- `loan_amount_requested`, `loan_amount_approved`
- `tenure_months_requested`, `tenure_months_approved`
- `interest_rate_offered`, `processing_fee`
- `loan_purpose`, `collateral_details` (JSON)
- `status` (DRAFT, SUBMITTED, UNDER_REVIEW, DOCUMENT_PENDING, ELIGIBILITY_CHECK, APPROVED, REJECTED, ON_HOLD, DISBURSED, CLOSED, WITHDRAWN)
- `priority` (LOW, NORMAL, HIGH, URGENT)
- `rejection_reason`, `approval_date`, `rejection_date`, `disbursement_date`
- `expected_disbursement_date`, `customer_contact_number`, `customer_email`
- `submitted_date`, `created_at`, `updated_at`

### 7. **ApplicationSuggestion** - AI-Generated Recommendations
- `suggestion_id` (PK)
- `application_id` (FK → LoanApplication), `product_id` (FK → LoanProduct)
- `suggestion_type` (ELIGIBILITY_MATCH, RECOMMENDED_PRODUCT, ALTERNATIVE_PRODUCT, etc.)
- `suggestion_text`, `reasoning` (Explainable AI)
- `confidence_level` (LOW, MEDIUM, HIGH, VERY_HIGH)
- `confidence_score` (0-100%)
- `suggested_amount`, `suggested_tenure`, `suggested_interest_rate`
- `customer_accepted`, `customer_feedback`
- `ai_model_used`, `model_version`, `processing_time_ms`

### 8. **ApplicationHistory** - Status Change Tracking
- `history_id` (PK)
- `application_id` (FK → LoanApplication)
- `action` (CREATED, SUBMITTED, STATUS_CHANGED, DOCUMENT_UPLOADED, DOCUMENT_VERIFIED, OFFICER_ASSIGNED, AMOUNT_MODIFIED, APPROVED, REJECTED, DISBURSED, etc.)
- `previous_status`, `new_status`
- `previous_value`, `new_value` (JSON)
- `changed_by_user_id` (FK → User), `changed_by_officer_id` (FK → Officer)
- `action_notes`, `system_notes`, `created_at`

### 9. **Document** - Application Documents
- `document_id` (PK)
- `application_id` (FK → LoanApplication)
- `document_type` (SALARY_SLIP, BANK_STATEMENT, ID_PROOF, PAN_CARD, etc.)
- `document_name`, `file_path`, `file_key`, `file_size_bytes`, `mime_type`
- `status` (UPLOADED, PENDING_VERIFICATION, VERIFIED, REJECTED, EXPIRED)
- `verification_notes`, `verified_by_officer_id`, `verified_at`
- `rejection_reason`, `ai_verification_result` (JSON), `extraction_data` (JSON)

### 10. **ApplicationConsent** - Consent & Data Sharing
- `consent_id` (PK)
- `application_id` (FK → LoanApplication), `profile_id` (FK → Profile)
- `consent_type` (DATA_SHARING, ACCOUNT_AGGREGATOR, CREDIT_BUREAU_CHECK, COMMUNICATION, MARKETING, KYC_VERIFICATION)
- `consent_given`, `consent_date`, `valid_until` (expiry)
- `consent_reference`, `consent_text`
- `revocation_date`, `created_at`, `updated_at`

### 11. **ProductSpecialization** - Officer-Product Mapping (N:M)
- `specialization_id` (PK)
- `officer_id` (FK → Officer), `product_id` (FK → LoanProduct)
- `expertise_level` (novice, intermediate, expert)
- `applications_handled`, `success_rate`
- **Unique Constraint:** (officer_id, product_id)

### 12. **OfficerAvailability** - Consultation Slots
- `availability_id` (PK)
- `officer_id` (FK → Officer)
- `slot_date`, `slot_start_time`, `slot_end_time`
- `consultation_type` (VIDEO, BRANCH_VISIT, PHONE_CALL)
- `is_available`, `max_bookings`, `current_bookings`

### 13. **ConsultationBooking** - Consultation Scheduling
- `booking_id` (PK)
- `booking_code` (unique)
- `application_id` (FK → LoanApplication), `profile_id` (FK → Profile)
- `officer_id` (FK → Officer), `availability_id` (FK → OfficerAvailability)
- `consultation_type`
- `scheduled_start`, `scheduled_end`
- `status` (PENDING, CONFIRMED, COMPLETED, CANCELLED, NO_SHOW)
- `meeting_link`, `meeting_notes`
- `customer_feedback_rating`, `customer_feedback_text`
- `cancelled_by_user_id`, `cancellation_reason`

## Key Enums & Constants

```python
class UserType(Enum):
    CUSTOMER = "customer"
    OFFICER = "officer"
    ADMIN = "admin"
    STAFF = "staff"

class ApplicationStatus(Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    DOCUMENT_PENDING = "document_pending"
    ELIGIBILITY_CHECK = "eligibility_check"
    APPROVED = "approved"
    REJECTED = "rejected"
    ON_HOLD = "on_hold"
    DISBURSED = "disbursed"
    CLOSED = "closed"
    WITHDRAWN = "withdrawn"

class LoanType(Enum):
    PERSONAL = "personal"
    HOME = "home"
    AUTO = "auto"
    BUSINESS = "business"
    EDUCATIONAL = "educational"
    MEDICAL = "medical"
    WEDDING = "wedding"
    TOP_UP = "top_up"

class DocumentStatus(Enum):
    UPLOADED = "uploaded"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"
    EXPIRED = "expired"

class SuggestionConfidence(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
```

## Relationships Summary

| Relationship | Type | Details |
|---|---|---|
| User → Profile | 1:N | One user can have multiple profiles |
| Profile → LoanApplication | 1:N | Profile can have multiple applications |
| LoanProduct → LoanApplication | 1:N | Product has many applications |
| LoanApplication → ApplicationSuggestion | 1:N | Application gets multiple suggestions |
| LoanApplication → ApplicationHistory | 1:N | Track all status changes |
| LoanApplication → Document | 1:N | Multiple documents per application |
| LoanApplication → ApplicationConsent | 1:N | Multiple consents per application |
| Officer → LoanApplication | 1:N | Officer assigned to multiple applications |
| Officer → Branch | N:1 | Officer works at one branch |
| Officer → ProductSpecialization → LoanProduct | N:M | Officer specializes in products |
| Officer → OfficerAvailability | 1:N | Officer has multiple slots |
| Officer → ConsultationBooking | 1:N | Officer has multiple bookings |

## Critical Indexes for Performance

```
idx_user_email           - Fast user lookups by email
idx_user_phone           - Fast user lookups by phone
idx_app_status           - Filter applications by status
idx_app_profile          - Get all apps for a profile
idx_app_created          - Sort by creation date
idx_doc_status           - Filter documents by status
idx_avail_officer_date   - Find slots for officer on date
idx_booking_scheduled    - Find bookings by time
idx_app_code             - Quick application code lookup
idx_app_priority         - Find urgent applications
idx_product_type         - Find products by loan type
```

## Sample Implementation (SQLAlchemy)

**Models Location:** `backend/app/models/database.py`

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, Text, Enum, ForeignKey, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from enum import Enum as PyEnum

Base = declarative_base()

class User(Base):
    __tablename__ = 'user'
    
    user_id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    user_type = Column(Enum(UserType), nullable=False, default=UserType.CUSTOMER)
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

class Profile(Base):
    __tablename__ = 'profile'
    
    profile_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.user_id'), nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    # ... additional fields ...
    profile_photo_url = Column(String(500))
    annual_income = Column(Numeric(15, 2))
    credit_score = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class LoanApplication(Base):
    __tablename__ = 'loan_application'
    
    application_id = Column(Integer, primary_key=True)
    application_code = Column(String(50), unique=True, nullable=False, index=True)
    profile_id = Column(Integer, ForeignKey('profile.profile_id'), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey('loan_product.product_id'), index=True)
    loan_amount_requested = Column(Numeric(15, 2), nullable=False)
    status = Column(Enum(ApplicationStatus), nullable=False, default=ApplicationStatus.DRAFT, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# ... More models ...
```

---

This comprehensive database schema supports all BankPilot features including profile management, loan applications, AI suggestions, officer booking, and status tracking.
