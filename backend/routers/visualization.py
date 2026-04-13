from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import User, Dataset, Visualization
from schemas import VisualizationResponse
from auth import get_current_user_email
from services.file_service import DataLoadingService
from services.visualization_service import VisualizationService

router = APIRouter(
    prefix="/visualize",
    tags=["Visualizations"]
)

# Initialize services
data_service = DataLoadingService()
viz_service = VisualizationService(output_dir="./visualizations")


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


@router.post("/{dataset_id}/bar", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_bar_chart(
    x_column: str = Query(...),
    y_column: str = Query(...),
    title: str = Query("Bar Chart"),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a bar chart visualization.
    
    Args:
        x_column: Column name for X-axis
        y_column: Column name for Y-axis
        title: Chart title
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        # Validate columns
        if x_column not in df.columns:
            raise ValueError(f"X column '{x_column}' not found in dataset")
        if y_column not in df.columns:
            raise ValueError(f"Y column '{y_column}' not found in dataset")

        # Create chart
        chart_path = viz_service.create_bar_chart(df, x_column, y_column, title=title)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="bar",
            chart_title=title,
            file_path=chart_path,
            x_column=x_column,
            y_column=y_column
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating bar chart: {str(e)}"
        )


@router.post("/{dataset_id}/line", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_line_chart(
    x_column: str = Query(...),
    y_columns: List[str] = Query(...),
    title: str = Query("Line Chart"),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a line chart visualization.
    
    Args:
        x_column: Column name for X-axis
        y_columns: Column names for Y-axis (multiple lines)
        title: Chart title
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        # Validate columns
        if x_column not in df.columns:
            raise ValueError(f"X column '{x_column}' not found")
        
        for col in y_columns:
            if col not in df.columns:
                raise ValueError(f"Column '{col}' not found")
        
        # Create chart
        chart_path = viz_service.create_line_chart(df, x_column, y_columns, title=title)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="line",
            chart_title=title,
            file_path=chart_path,
            x_column=x_column,
            y_column=",".join(y_columns)
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating line chart: {str(e)}"
        )


@router.post("/{dataset_id}/pie", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_pie_chart(
    x_column: str = Query(...),
    y_column: str = Query(...),
    title: str = Query("Pie Chart"),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a pie chart visualization.
    
    Args:
        x_column: Column with category names
        y_column: Column with values
        title: Chart title
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        # Validate columns
        if x_column not in df.columns:
            raise ValueError(f"Category column '{x_column}' not found in dataset")
        if y_column not in df.columns:
            raise ValueError(f"Value column '{y_column}' not found in dataset")

        # Create chart - x_column is names, y_column is values
        chart_path = viz_service.create_pie_chart(df, y_column, x_column, title=title)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="pie",
            chart_title=title,
            file_path=chart_path,
            x_column=x_column,
            y_column=y_column
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating pie chart: {str(e)}"
        )


@router.post("/{dataset_id}/histogram", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_histogram(
    column: str = Query(...),
    title: str = Query("Histogram"),
    nbins: int = Query(30, ge=5, le=100),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a histogram visualization.
    
    Args:
        column: Column to visualize
        title: Chart title
        nbins: Number of bins
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        if column not in df.columns:
            raise ValueError(f"Column '{column}' not found")
        
        # Create chart
        chart_path = viz_service.create_histogram(df, column, title=title, nbins=nbins)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="histogram",
            chart_title=title,
            file_path=chart_path,
            x_column=column
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating histogram: {str(e)}"
        )


@router.post("/{dataset_id}/scatter", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_scatter_plot(
    x_column: str = Query(...),
    y_column: str = Query(...),
    title: str = Query("Scatter Plot"),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a scatter plot visualization.
    
    Args:
        x_column: Column name for X-axis
        y_column: Column name for Y-axis
        title: Chart title
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        if x_column not in df.columns or y_column not in df.columns:
            raise ValueError("Column not found in dataset")
        
        # Create chart
        chart_path = viz_service.create_scatter_chart(df, x_column, y_column, title=title)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="scatter",
            chart_title=title,
            file_path=chart_path,
            x_column=x_column,
            y_column=y_column
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating scatter chart: {str(e)}"
        )


@router.post("/{dataset_id}/heatmap", response_model=VisualizationResponse, status_code=status.HTTP_201_CREATED)
async def create_correlation_heatmap(
    title: str = Query("Correlation Heatmap"),
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    Create a correlation heatmap visualization.
    
    Args:
        title: Chart title
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        Visualization metadata
    """
    try:
        df = data_service.load_data(dataset.file_path)
        
        # Create chart
        chart_path = viz_service.create_heatmap(df, title=title)
        
        # Store visualization metadata
        visualization = Visualization(
            dataset_id=dataset.id,
            chart_type="heatmap",
            chart_title=title,
            file_path=chart_path
        )
        
        db.add(visualization)
        db.commit()
        db.refresh(visualization)
        
        return visualization
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating heatmap: {str(e)}"
        )


@router.get("/{dataset_id}/charts", response_model=List[VisualizationResponse])
async def list_visualizations(
    dataset: Dataset = Depends(verify_dataset_ownership),
    db: Session = Depends(get_db)
):
    """
    List all visualizations for a dataset.
    
    Args:
        dataset: Dataset object (verified ownership)
        db: Database session
        
    Returns:
        List of visualizations
    """
    try:
        visualizations = db.query(Visualization).filter(
            Visualization.dataset_id == dataset.id
        ).all()
        
        return visualizations
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
