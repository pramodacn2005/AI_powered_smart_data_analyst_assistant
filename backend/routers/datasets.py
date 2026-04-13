from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from database import get_db
from models import User, Dataset
from schemas import DatasetResponse, DatasetDetail
from auth import get_current_user_email
from services.file_service import FileUploadService, DataLoadingService

router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"]
)

# Initialize services
file_service = FileUploadService(upload_dir="./uploads")
data_service = DataLoadingService()


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    description: str = None,
    email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    """
    Upload a CSV or Excel file and store metadata in database.
    Protected endpoint - requires authentication.
    
    Args:
        file: Uploaded CSV or Excel file
        description: Optional description for dataset
        email: Current user's email from JWT token
        db: Database session
        
    Returns:
        Created dataset information
        
    Raises:
        HTTPException: If file validation fails or user not found
    """
    try:
        # Get current user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Validate file
        is_valid, error_msg = file_service.validate_file(file)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # Save file
        file_path, file_type, file_size = await file_service.save_file(file, user.id)
        
        # Load data to get dataset info
        df = data_service.load_data(file_path)
        dataset_info = data_service.get_dataset_info(df)
        
        # Create dataset record in database
        new_dataset = Dataset(
            user_id=user.id,
            file_name=file.filename,
            file_path=file_path,
            file_type=file_type,
            file_size=file_size,
            description=description,
            rows=dataset_info["rows"],
            columns=dataset_info["columns"]
        )
        
        db.add(new_dataset)
        db.commit()
        db.refresh(new_dataset)
        
        return new_dataset
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading file: {str(e)}"
        )


@router.get("", response_model=list[DatasetResponse])
async def list_user_datasets(
    email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    """
    Get list of all datasets uploaded by current user.
    Protected endpoint - requires authentication.
    
    Args:
        email: Current user's email from JWT token
        db: Database session
        
    Returns:
        List of user's datasets
        
    Raises:
        HTTPException: If user not found
    """
    try:
        # Get current user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get all datasets for user
        datasets = db.query(Dataset).filter(Dataset.user_id == user.id).all()
        
        return datasets
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{dataset_id}", response_model=DatasetDetail)
async def get_dataset(
    dataset_id: int,
    email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific dataset.
    Protected endpoint - only dataset owner can access.
    
    Args:
        dataset_id: ID of dataset to retrieve
        email: Current user's email from JWT token
        db: Database session
        
    Returns:
        Detailed dataset information with analysis results and visualizations
        
    Raises:
        HTTPException: If dataset not found or unauthorized
    """
    try:
        # Get current user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get dataset and check ownership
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
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: int,
    email: str = Depends(get_current_user_email),
    db: Session = Depends(get_db)
):
    """
    Delete a dataset and its associated file.
    Protected endpoint - only dataset owner can delete.
    
    Args:
        dataset_id: ID of dataset to delete
        email: Current user's email from JWT token
        db: Database session
        
    Raises:
        HTTPException: If dataset not found or unauthorized
    """
    try:
        # Get current user
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get dataset and check ownership
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Dataset not found"
            )
        
        if dataset.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to delete this dataset"
            )
        
        # Delete file from disk
        file_service.delete_file(dataset.file_path)
        
        # Delete from database
        db.delete(dataset)
        db.commit()
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
