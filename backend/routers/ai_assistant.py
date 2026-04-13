from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, Dataset
from schemas import AIQuestion, AIResponse
from auth import get_current_user_email
from services.file_service import DataLoadingService
from services.ai_service import AIAssistantService, InsightGenerator
from datetime import datetime

router = APIRouter(
    prefix="/ai",
    tags=["AI Assistant"]
)

# Initialize services
data_service = DataLoadingService()
ai_service = AIAssistantService()
insight_generator = InsightGenerator()


async def verify_dataset_ownership(
    dataset_id: int,
    email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
) -> Dataset:
    """
    Verify that the current user owns the dataset.
    """
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found"
        )
    
    if dataset.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this dataset"
        )
    
    return dataset


@router.post("/ask", response_model=AIResponse)
async def ask_ai_assistant(
    ai_question: AIQuestion,
    db: Session = Depends(get_db),
    email: str = Depends(get_current_user_email)
):
    """
    Ask AI assistant a question about dataset.
    Can use either Pandas operations or OpenAI API.
    
    Args:
        ai_question: Question about dataset
        db: Database session
        email: Current user's email
        
    Returns:
        AI response with answer and optional data
    """
    try:
        # Verify dataset ownership
        dataset = await verify_dataset_ownership(ai_question.dataset_id, email, db)
        
        # Load dataset
        df = data_service.load_data(dataset.file_path)
        
        # Get response using appropriate method
        if ai_question.use_ai_api:
            # Use OpenAI API
            dataset_summary = ai_service.get_dataset_summary_for_ai(df)
            result = ai_service.analyze_with_ai(df, ai_question.question, summary=dataset_summary)
        else:
            # Use Pandas operations
            result = ai_service.analyze_with_pandas(df, ai_question.question)
        
        return AIResponse(
            question=ai_question.question,
            response=result["response"],
            method=result.get("method", "dataset"),
            data_sample=result.get("data"),
            generated_at=datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing question: {str(e)}"
        )


@router.get("/{dataset_id}/insights", response_model=dict)
async def get_data_insights(
    dataset: Dataset = Depends(verify_dataset_ownership)
):
    """
    Get AI-generated insights and recommendations for dataset.
    
    Args:
        dataset: Dataset object (verified ownership)
        
    Returns:
        List of insights and recommendations
    """
    try:
        df = data_service.load_data(dataset.file_path)
        insights = insight_generator.generate_insights(df)
        
        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.file_name,
            "insights": insights,
            "generated_at": datetime.utcnow()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating insights: {str(e)}"
        )


@router.get("/{dataset_id}/summary", response_model=dict)
async def get_ai_summary(
    dataset: Dataset = Depends(verify_dataset_ownership)
):
    """
    Get detailed AI summary of dataset.
    
    Args:
        dataset: Dataset object (verified ownership)
        
    Returns:
        Comprehensive dataset summary for AI context
    """
    try:
        df = data_service.load_data(dataset.file_path)
        summary = ai_service.get_dataset_summary_for_ai(df)
        
        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.file_name,
            "summary": summary
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )
