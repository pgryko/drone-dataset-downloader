#!/usr/bin/env python3
"""
Simple test script to download a single file from R2 bucket
"""

import os
import sys
import boto3
from botocore.exceptions import ClientError
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# R2 Configuration from environment variables
ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID")
SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY")
ENDPOINT_URL = os.getenv("R2_ENDPOINT_URL")
BUCKET_NAME = os.getenv("R2_BUCKET_NAME")

# Validate that credentials are loaded
if not all([ACCESS_KEY_ID, SECRET_ACCESS_KEY, ENDPOINT_URL, BUCKET_NAME]):
    print("✗ Error: Missing required environment variables in .env file")
    print("  Required: R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ENDPOINT_URL, R2_BUCKET_NAME")
    print("  Please create a .env file with your credentials (see .env.example)")
    sys.exit(1)


def list_first_files(limit=10):
    """List the first few files in the bucket to see what's available."""
    print(f"Connecting to bucket: {BUCKET_NAME}...")

    s3_client = boto3.client(
        's3',
        endpoint_url=ENDPOINT_URL,
        aws_access_key_id=ACCESS_KEY_ID,
        aws_secret_access_key=SECRET_ACCESS_KEY,
        region_name='auto'
    )

    try:
        response = s3_client.list_objects_v2(Bucket=BUCKET_NAME, MaxKeys=limit)

        if 'Contents' in response:
            print(f"\nFirst {limit} files in bucket:")
            print("-" * 80)
            for i, obj in enumerate(response['Contents'], 1):
                size_mb = obj['Size'] / (1024 * 1024)
                print(f"{i}. {obj['Key']}")
                print(f"   Size: {size_mb:.2f} MB | Last modified: {obj['LastModified']}")
            print("-" * 80)
            return [obj['Key'] for obj in response['Contents']]
        else:
            print("No files found in bucket")
            return []

    except ClientError as e:
        print(f"Error listing files: {e}")
        return []


def download_single_file(file_key, local_filename=None):
    """
    Download a single file from the R2 bucket.

    Args:
        file_key: The key (path) of the file in the bucket
        local_filename: Optional local filename (defaults to same as file_key)

    Returns:
        Boolean indicating success
    """
    if local_filename is None:
        local_filename = file_key

    print(f"\nDownloading: {file_key}")
    print(f"Saving to: {local_filename}")

    # Create S3 client
    s3_client = boto3.client(
        's3',
        endpoint_url=ENDPOINT_URL,
        aws_access_key_id=ACCESS_KEY_ID,
        aws_secret_access_key=SECRET_ACCESS_KEY,
        region_name='auto'
    )

    # Create local directory if needed
    local_path = Path(local_filename)
    local_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # Get file info
        response = s3_client.head_object(Bucket=BUCKET_NAME, Key=file_key)
        file_size_mb = response['ContentLength'] / (1024 * 1024)
        print(f"File size: {file_size_mb:.2f} MB")

        # Download the file
        print("Downloading...")
        s3_client.download_file(BUCKET_NAME, file_key, str(local_path))

        print(f"✓ Successfully downloaded to: {local_path}")
        print(f"✓ File size: {local_path.stat().st_size / (1024*1024):.2f} MB")
        return True

    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404':
            print(f"✗ File not found: {file_key}")
        else:
            print(f"✗ Error downloading file: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 80)
    print("R2 Bucket Test Download Script")
    print("=" * 80)

    # First, list some files to see what's available
    available_files = list_first_files(limit=10)

    if available_files:
        print("\n" + "=" * 80)
        print("To download a file, uncomment one of these examples:")
        print("=" * 80)
        print(f"\n# Example 1: Download the first file")
        print(f'# download_single_file("{available_files[0]}", "test_download/{available_files[0]}")')
        print(f"\n# Example 2: Download to a custom location")
        print(f'# download_single_file("{available_files[0]}", "my_test_file.ext")')

        # Uncomment this line and modify to test downloading a specific file:
        # download_single_file(available_files[0], f"test_download/{available_files[0]}")

        print("\n" + "=" * 80)
        print("Edit this script and uncomment the download_single_file() call above,")
        print("or use it in Python:")
        print("=" * 80)
        print("\nfrom test_download import download_single_file")
        print(f'download_single_file("{available_files[0]}", "my_file")')
    else:
        print("\nCouldn't retrieve file list. Check your credentials and network connection.")
