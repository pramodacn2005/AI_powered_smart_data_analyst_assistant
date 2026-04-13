"""
Utility functions for the FastAPI application.
Includes helpers for common operations.
"""

from datetime import datetime
from pathlib import Path
from functools import wraps
import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


def log_execution(func: Callable) -> Callable:
    """
    Decorator to log function execution time and results.
    
    Args:
        func: Function to decorate
        
    Returns:
        Decorated function
    """
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        start_time = datetime.now()
        func_name = func.__name__
        
        try:
            result = func(*args, **kwargs)
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.info(f"✓ {func_name} completed in {elapsed:.2f}s")
            return result
        except Exception as e:
            elapsed = (datetime.now() - start_time).total_seconds()
            logger.error(f"✗ {func_name} failed after {elapsed:.2f}s: {str(e)}")
            raise
    
    return wrapper


def format_file_size(bytes_size: int) -> str:
    """
    Format bytes to human-readable size.
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024
    return f"{bytes_size:.2f} TB"


def ensure_directory(directory: str) -> Path:
    """
    Ensure directory exists, create if necessary.
    
    Args:
        directory: Directory path
        
    Returns:
        Path object
    """
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_file_extension(filename: str) -> str:
    """
    Get file extension (without dot).
    
    Args:
        filename: File name
        
    Returns:
        File extension
    """
    return Path(filename).suffix.lstrip('.').lower()


def is_valid_file_extension(filename: str, allowed: set) -> bool:
    """
    Check if file extension is in allowed list.
    
    Args:
        filename: File name
        allowed: Set of allowed extensions
        
    Returns:
        True if valid, False otherwise
    """
    ext = get_file_extension(filename)
    return f".{ext}" in allowed


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for storage.
    Removes potentially dangerous characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import re
    # Remove path separators and invalid characters
    filename = str(Path(filename).name)
    # Keep only alphanumeric, dash, underscore, and dot
    filename = re.sub(r'[^\w\s.-]', '', filename)
    return filename.strip()


def parse_numeric_value(value: Any) -> float:
    """
    Safely parse value to float.
    
    Args:
        value: Value to parse
        
    Returns:
        Float value
        
    Raises:
        ValueError: If value cannot be converted
    """
    try:
        return float(value)
    except (ValueError, TypeError) as e:
        raise ValueError(f"Cannot convert '{value}' to numeric value: {str(e)}")


def batch_process(items: list, batch_size: int = 100):
    """
    Process items in batches.
    Useful for large dataset processing.
    
    Args:
        items: List of items
        batch_size: Size of each batch
        
    Yields:
        Batches of items
    """
    for i in range(0, len(items), batch_size):
        yield items[i:i + batch_size]


class Timer:
    """
    Context manager for measuring execution time.
    
    Usage:
        with Timer("Operation name"):
            # code to measure
    """
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        logger.info(f"▶ {self.name} started")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            logger.info(f"✓ {self.name} completed in {elapsed:.2f}s")
        else:
            logger.error(f"✗ {self.name} failed after {elapsed:.2f}s")
        
        return False


def get_pandas_info_dict(df) -> dict:
    """
    Get comprehensive info about pandas DataFrame.
    
    Args:
        df: Pandas DataFrame
        
    Returns:
        Dictionary with DataFrame info
    """
    import numpy as np
    
    return {
        "shape": df.shape,
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_total": int(df.isnull().sum().sum()),
        "duplicates_total": int(df.duplicated().sum()),
        "memory_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
        "numeric_columns": df.select_dtypes(include=[np.number]).columns.tolist(),
        "categorical_columns": df.select_dtypes(include=['object']).columns.tolist(),
    }


def safe_divide(numerator: float, denominator: float, default: float = 0) -> float:
    """
    Safely divide two numbers.
    
    Args:
        numerator: Numerator
        denominator: Denominator
        default: Default value if denominator is 0
        
    Returns:
        Division result or default
    """
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except Exception:
        return default


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format datetime object to string.
    
    Args:
        dt: Datetime object
        format_str: Format string
        
    Returns:
        Formatted datetime string
    """
    if dt is None:
        return "N/A"
    return dt.strftime(format_str)
