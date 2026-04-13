"""
File upload service for handling CSV and Excel file uploads.
"""

import os
import shutil
from pathlib import Path
from datetime import datetime
from typing import Tuple, Optional
import pandas as pd
from fastapi import UploadFile


class FileUploadService:
    """Service for handling file uploads and storage."""
    
    def __init__(self, upload_dir: str = "./uploads"):
        """
        Initialize file upload service.
        
        Args:
            upload_dir: Directory to store uploaded files
        """
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(exist_ok=True)
        self.allowed_extensions = {".csv", ".xlsx", ".xls"}
        self.max_file_size = 10 * 1024 * 1024  # 10MB
    
    def validate_file(self, file: UploadFile) -> Tuple[bool, Optional[str]]:
        """
        Validate uploaded file.
        
        Args:
            file: Uploaded file to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in self.allowed_extensions:
            return False, f"File type {file_ext} not allowed. Allowed: {', '.join(self.allowed_extensions)}"
        
        # File size will be checked when saving
        return True, None
    
    async def save_file(self, file: UploadFile, user_id: int) -> Tuple[str, str, int]:
        """
        Save uploaded file to disk.
        
        Args:
            file: Uploaded file to save
            user_id: ID of user uploading file
            
        Returns:
            Tuple of (file_path, file_type, file_size)
            
        Raises:
            Exception: If file save fails
        """
        # Create user-specific directory
        user_dir = self.upload_dir / str(user_id)
        user_dir.mkdir(exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_ext = Path(file.filename).suffix.lower()
        unique_filename = f"{timestamp}_{file.filename}"
        file_path = user_dir / unique_filename
        
        try:
            # Save file
            contents = await file.read()
            file_size = len(contents)
            
            # Check file size
            if file_size > self.max_file_size:
                raise ValueError(f"File size exceeds maximum of {self.max_file_size / 1024 / 1024}MB")
            
            # Write file to disk
            with open(file_path, "wb") as f:
                f.write(contents)
            
            # Return relative path and file type
            relative_path = str(file_path).replace("\\", "/")
            file_type = file_ext.lstrip(".")
            
            return relative_path, file_type, file_size
            
        except Exception as e:
            # Clean up if save failed
            if file_path.exists():
                file_path.unlink()
            raise Exception(f"Error saving file: {str(e)}")
    
    def get_file_path(self, file_path: str) -> Path:
        """
        Get full file path.
        
        Args:
            file_path: Relative file path
            
        Returns:
            Full Path object
        """
        return Path(file_path)
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from disk.
        
        Args:
            file_path: Path to file to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                return True
            return False
        except Exception as e:
            print(f"Error deleting file: {str(e)}")
            return False


class DataLoadingService:
    """Service for loading and parsing data files."""
    
    @staticmethod
    def load_data(file_path: str) -> pd.DataFrame:
        """
        Load data from CSV or Excel file.
        
        Args:
            file_path: Path to data file
            
        Returns:
            Pandas DataFrame with loaded data
            
        Raises:
            Exception: If file cannot be loaded
        """
        try:
            file_ext = Path(file_path).suffix.lower()
            
            if file_ext == ".csv":
                df = pd.read_csv(file_path)
            elif file_ext in [".xlsx", ".xls"]:
                df = pd.read_excel(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_ext}")
            
            return df
            
        except Exception as e:
            raise Exception(f"Error loading data: {str(e)}")
    
    @staticmethod
    def get_dataset_info(df: pd.DataFrame) -> dict:
        """
        Get basic information about dataset.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            Dictionary with dataset information
        """
        return {
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "memory_usage": df.memory_usage(deep=True).sum(),
        }
