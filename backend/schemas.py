from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List, Any, Dict


# ==================== User Schemas ====================

class UserBase(BaseModel):
    """Base schema for user data."""
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr


class UserCreate(UserBase):
    """Schema for user registration."""
    password: str = Field(..., min_length=8, max_length=255)


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserDetail(UserResponse):
    """Detailed user response with relationships."""
    datasets: List['DatasetResponse'] = []

    class Config:
        from_attributes = True


# ==================== Authentication Schemas ====================

class TokenResponse(BaseModel):
    """Schema for authentication token response."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenData(BaseModel):
    """Schema for token payload data."""
    email: Optional[str] = None
    exp: Optional[float] = None


# ==================== Dataset Schemas ====================

class DatasetBase(BaseModel):
    """Base schema for dataset."""
    description: Optional[str] = None


class DatasetCreate(DatasetBase):
    """Schema for dataset creation (file upload)."""
    pass


class DatasetResponse(BaseModel):
    """Schema for dataset response."""
    id: int
    user_id: int
    file_name: str
    file_path: str
    description: Optional[str]
    rows: Optional[int]
    columns: Optional[int]
    file_type: str
    file_size: Optional[int]
    upload_date: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DatasetDetail(DatasetResponse):
    """Detailed dataset response with analysis results."""
    analysis_results: List['AnalysisResultResponse'] = []
    visualizations: List['VisualizationResponse'] = []

    class Config:
        from_attributes = True


# ==================== Analysis Schemas ====================

class AnalysisResultBase(BaseModel):
    """Base schema for analysis results."""
    analysis_type: str
    result_data: Dict[str, Any]


class AnalysisResultCreate(AnalysisResultBase):
    """Schema for creating analysis results."""
    pass


class AnalysisResultResponse(BaseModel):
    """Schema for analysis result response."""
    id: int
    dataset_id: int
    analysis_type: str
    result_data: Dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class DataSummary(BaseModel):
    """Schema for data summary statistics."""
    total_rows: int
    total_columns: int
    missing_values: Dict[str, int]
    duplicate_rows: int
    column_info: Dict[str, dict]


class DataCleaning(BaseModel):
    """Schema for data cleaning request/response."""
    handle_missing: bool = True
    remove_duplicates: bool = True
    method: str = "mean"  # mean, median, forward_fill, drop


# ==================== Visualization Schemas ====================

class VisualizationBase(BaseModel):
    """Base schema for visualization."""
    chart_type: str
    chart_title: str
    x_column: Optional[str] = None
    y_column: Optional[str] = None


class VisualizationCreate(VisualizationBase):
    """Schema for creating visualization."""
    pass


class VisualizationResponse(BaseModel):
    """Schema for visualization response."""
    id: int
    dataset_id: int
    chart_type: str
    chart_title: str
    file_path: str
    x_column: Optional[str]
    y_column: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== AI Assistant Schemas ====================

class AIQuestion(BaseModel):
    """Schema for questions to AI assistant."""
    dataset_id: int
    question: str = Field(..., min_length=1, max_length=1000)
    use_ai_api: bool = False  # True = use OpenAI, False = use pandas operations


class AIResponse(BaseModel):
    """Schema for AI assistant response."""
    question: str
    response: str
    method: str = "dataset"
    data_sample: Optional[Dict[str, Any]] = None
    generated_at: datetime


# ==================== Prediction Schemas ====================

class PredictionRequest(BaseModel):
    """Schema for prediction request."""
    dataset_id: int
    target_column: str
    feature_columns: List[str]
    model_type: str = "linear_regression"


class PredictionResponse(BaseModel):
    """Schema for prediction response."""
    model_id: int
    dataset_id: int
    model_type: str
    target_column: str
    r_squared: Optional[float]
    predictions: List[float]
    trained_at: datetime


class PredictionData(BaseModel):
    """Schema for prediction data input."""
    model_id: int
    features: Dict[str, float]


# ==================== Report Schemas ====================

class ReportResponse(BaseModel):
    """Schema for comprehensive report."""
    dataset_id: int
    file_name: str
    total_rows: int
    total_columns: int
    missing_values: Dict[str, int]
    duplicate_rows: int
    column_info: Dict[str, dict]
    visualizations: List[VisualizationResponse]
    created_at: datetime


# ==================== Error Schemas ====================

class ErrorResponse(BaseModel):
    """Schema for error responses."""
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Update forward references for circular dependencies
DatasetDetail.model_rebuild()
UserDetail.model_rebuild()
