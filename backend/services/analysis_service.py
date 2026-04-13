"""
Data analysis service for processing and analyzing datasets.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
import json


class DataAnalysisService:
    """Service for data analysis and processing operations."""
    
    @staticmethod
    def get_summary_statistics(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate summary statistics for dataset.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            Dictionary with summary statistics
        """
        summary = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "column_names": list(df.columns),
            "data_types": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "memory_usage_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "numeric_columns": df.select_dtypes(include=[np.number]).columns.tolist(),
            "categorical_columns": df.select_dtypes(include=['object']).columns.tolist(),
        }
        
        # Add numeric statistics for numeric columns
        numeric_stats = {}
        for col in summary["numeric_columns"]:
            numeric_stats[col] = {
                "mean": float(df[col].mean()),
                "median": float(df[col].median()),
                "std": float(df[col].std()),
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "25%": float(df[col].quantile(0.25)),
                "75%": float(df[col].quantile(0.75)),
            }
        
        summary["numeric_statistics"] = numeric_stats
        
        return summary
    
    @staticmethod
    def detect_missing_values(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Detect and analyze missing values in dataset.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            Dictionary with missing value analysis
        """
        missing_data = {
            "total_missing": int(df.isnull().sum().sum()),
            "missing_by_column": {},
            "missing_percentage": {}
        }
        
        for col in df.columns:
            missing_count = int(df[col].isnull().sum())
            missing_pct = (missing_count / len(df)) * 100
            
            missing_data["missing_by_column"][col] = missing_count
            missing_data["missing_percentage"][col] = float(round(missing_pct, 2))
        
        return missing_data
    
    @staticmethod
    def detect_duplicates(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Detect duplicate rows in dataset.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            Dictionary with duplicate analysis
        """
        duplicate_rows = int(df.duplicated().sum())
        
        return {
            "total_duplicate_rows": duplicate_rows,
            "duplicate_percentage": float(round((duplicate_rows / len(df)) * 100, 2)),
            "sample_duplicates": df[df.duplicated(keep=False)].head(5).to_dict('records') if duplicate_rows > 0 else []
        }
    
    @staticmethod
    def handle_missing_values(df: pd.DataFrame, method: str = "mean") -> pd.DataFrame:
        """
        Handle missing values in dataset.
        
        Args:
            df: Pandas DataFrame
            method: Method to handle missing values ('mean', 'median', 'forward_fill', 'drop')
            
        Returns:
            DataFrame with missing values handled
        """
        df_copy = df.copy()
        
        if method == "mean":
            # Fill numeric columns with mean, object columns with mode
            numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                df_copy[col].fillna(df_copy[col].mean(), inplace=True)
            
            object_cols = df_copy.select_dtypes(include=['object']).columns
            for col in object_cols:
                df_copy[col].fillna(df_copy[col].mode()[0] if len(df_copy[col].mode()) > 0 else "Unknown", inplace=True)
        
        elif method == "median":
            # Fill numeric columns with median
            numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                df_copy[col].fillna(df_copy[col].median(), inplace=True)
            
            object_cols = df_copy.select_dtypes(include=['object']).columns
            for col in object_cols:
                df_copy[col].fillna("Unknown", inplace=True)
        
        elif method == "forward_fill":
            # Forward fill method
            df_copy.fillna(method='ffill', inplace=True)
            df_copy.fillna(method='bfill', inplace=True)
        
        elif method == "drop":
            # Drop rows with any missing values
            df_copy.dropna(inplace=True)
        
        return df_copy
    
    @staticmethod
    def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove duplicate rows from dataset.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            DataFrame with duplicates removed
        """
        df_copy = df.copy()
        initial_rows = len(df_copy)
        df_copy.drop_duplicates(inplace=True)
        
        print(f"Removed {initial_rows - len(df_copy)} duplicate rows")
        
        return df_copy
    
    @staticmethod
    def get_column_correlation(df: pd.DataFrame, top_n: int = 10) -> Dict[str, List]:
        """
        Calculate correlation matrix for numeric columns.
        
        Args:
            df: Pandas DataFrame
            top_n: Number of top correlations to return
            
        Returns:
            Dictionary with correlation analysis
        """
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.shape[1] < 2:
            return {
                "message": "Not enough numeric columns for correlation analysis",
                "correlations": []
            }
        
        corr_matrix = numeric_df.corr()
        
        # Get top correlations (excluding 1.0 diagonal)
        corr_pairs = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                col1 = corr_matrix.columns[i]
                col2 = corr_matrix.columns[j]
                corr_value = float(corr_matrix.iloc[i, j])
                
                corr_pairs.append({
                    "column1": col1,
                    "column2": col2,
                    "correlation": corr_value
                })
        
        # Sort by absolute correlation value
        corr_pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)
        
        return {
            "total_numeric_columns": numeric_df.shape[1],
            "correlations": corr_pairs[:top_n],
            "correlation_matrix": corr_matrix.to_dict()
        }
    
    @staticmethod
    def get_data_types_info(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Get detailed data type information.
        
        Args:
            df: Pandas DataFrame
            
        Returns:
            Dictionary with data type analysis
        """
        dtypes_info = {
            "numeric": df.select_dtypes(include=[np.number]).columns.tolist(),
            "categorical": df.select_dtypes(include=['object']).columns.tolist(),
            "datetime": df.select_dtypes(include=['datetime64']).columns.tolist(),
            "boolean": df.select_dtypes(include=['bool']).columns.tolist(),
            "summary": {}
        }
        
        # Count each type
        for col in df.columns:
            dtype = str(df[col].dtype)
            unique_values = int(df[col].nunique())
            dtypes_info["summary"][col] = {
                "dtype": dtype,
                "unique_values": unique_values,
                "unique_percentage": float(round((unique_values / len(df)) * 100, 2))
            }
        
        return dtypes_info
    
    @staticmethod
    def convert_data_type(df: pd.DataFrame, column: str, target_type: str) -> pd.DataFrame:
        """
        Convert column data type.
        
        Args:
            df: Pandas DataFrame
            column: Column name to convert
            target_type: Target data type (int, float, str, datetime)
            
        Returns:
            DataFrame with converted column
        """
        df_copy = df.copy()
        
        try:
            if target_type == "int":
                df_copy[column] = pd.to_numeric(df_copy[column], errors='coerce').astype('Int64')
            elif target_type == "float":
                df_copy[column] = pd.to_numeric(df_copy[column], errors='coerce').astype('float64')
            elif target_type == "str":
                df_copy[column] = df_copy[column].astype('str')
            elif target_type == "datetime":
                df_copy[column] = pd.to_datetime(df_copy[column], errors='coerce')
            elif target_type == "category":
                df_copy[column] = df_copy[column].astype('category')
            
            return df_copy
        
        except Exception as e:
            raise ValueError(f"Error converting column {column} to {target_type}: {str(e)}")
    
    @staticmethod
    def get_value_counts(df: pd.DataFrame, column: str, top_n: int = 10) -> Dict[str, Any]:
        """
        Get value counts for a column.
        
        Args:
            df: Pandas DataFrame
            column: Column name
            top_n: Number of top values to return
            
        Returns:
            Dictionary with value counts
        """
        if column not in df.columns:
            raise ValueError(f"Column {column} not found")
        
        value_counts = df[column].value_counts().head(top_n).to_dict()
        
        return {
            "column": column,
            "total_unique_values": int(df[column].nunique()),
            "top_values": value_counts,
            "missing_count": int(df[column].isnull().sum())
        }
