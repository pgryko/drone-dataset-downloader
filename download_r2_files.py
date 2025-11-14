#!/usr/bin/env python3
"""
Script to list and download files from Cloudflare R2 bucket using S3 API
"""

import os
import sys
import boto3
from botocore.exceptions import NoCredentialsError, ClientError
from pathlib import Path
from tqdm import tqdm
import argparse
from datetime import datetime
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# R2 Configuration from environment variables
R2_CONFIG = {
    "access_key_id": os.getenv("R2_ACCESS_KEY_ID"),
    "secret_access_key": os.getenv("R2_SECRET_ACCESS_KEY"),
    "endpoint_url": os.getenv("R2_ENDPOINT_URL"),
    "bucket_name": os.getenv("R2_BUCKET_NAME"),
    "region_name": "auto"  # R2 uses 'auto' as region
}


class R2BucketDownloader:
    def __init__(self, config=R2_CONFIG):
        """Initialize the R2 bucket downloader with provided configuration."""
        self.config = config
        self.bucket_name = config["bucket_name"]

        # Validate configuration
        if not all([config.get("access_key_id"), config.get("secret_access_key"),
                   config.get("endpoint_url"), config.get("bucket_name")]):
            print("✗ Error: Missing required environment variables in .env file")
            print("  Required: R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_ENDPOINT_URL, R2_BUCKET_NAME")
            sys.exit(1)

        # Initialize S3 client for R2
        try:
            self.s3_client = boto3.client(
                's3',
                endpoint_url=config["endpoint_url"],
                aws_access_key_id=config["access_key_id"],
                aws_secret_access_key=config["secret_access_key"],
                region_name=config["region_name"]
            )
            print(f"✓ Successfully connected to R2 bucket: {self.bucket_name}")
        except Exception as e:
            print(f"✗ Failed to initialize S3 client: {e}")
            sys.exit(1)

    def list_files(self, prefix="", max_keys=1000):
        """
        List all files in the R2 bucket.

        Args:
            prefix: Filter results to objects with this prefix
            max_keys: Maximum number of objects to return per request

        Returns:
            List of file information dictionaries
        """
        files = []
        continuation_token = None

        try:
            while True:
                # Prepare list_objects_v2 parameters
                params = {
                    'Bucket': self.bucket_name,
                    'MaxKeys': max_keys
                }

                if prefix:
                    params['Prefix'] = prefix

                if continuation_token:
                    params['ContinuationToken'] = continuation_token

                # List objects
                response = self.s3_client.list_objects_v2(**params)

                # Process files
                if 'Contents' in response:
                    for obj in response['Contents']:
                        file_info = {
                            'key': obj['Key'],
                            'size': obj['Size'],
                            'last_modified': obj['LastModified'].strftime('%Y-%m-%d %H:%M:%S'),
                            'etag': obj.get('ETag', '').strip('"')
                        }
                        files.append(file_info)

                # Check if there are more files to fetch
                if response.get('IsTruncated', False):
                    continuation_token = response['NextContinuationToken']
                else:
                    break

            print(f"\n✓ Found {len(files)} file(s) in bucket '{self.bucket_name}'")
            return files

        except ClientError as e:
            print(f"✗ Error listing files: {e}")
            return []

    def download_file(self, key, local_path=None):
        """
        Download a single file from the R2 bucket.

        Args:
            key: The S3 object key (file path in bucket)
            local_path: Local path to save the file (if None, uses the key structure)

        Returns:
            Boolean indicating success
        """
        if local_path is None:
            local_path = key

        # Create directory if it doesn't exist
        local_file_path = Path(local_path)
        local_file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # Get object metadata first to get size for progress bar
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            file_size = response['ContentLength']

            # Download with progress bar
            with tqdm(total=file_size, unit='B', unit_scale=True, desc=f"Downloading {key}") as pbar:
                def callback(bytes_amount):
                    pbar.update(bytes_amount)

                self.s3_client.download_file(
                    self.bucket_name,
                    key,
                    str(local_file_path),
                    Callback=callback
                )

            print(f"✓ Downloaded: {key} -> {local_file_path}")
            return True

        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                print(f"✗ File not found: {key}")
            else:
                print(f"✗ Error downloading {key}: {e}")
            return False
        except Exception as e:
            print(f"✗ Unexpected error downloading {key}: {e}")
            return False

    def download_all_files(self, destination_dir="downloads", prefix="", filter_extension=None):
        """
        Download all files from the bucket to a local directory.

        Args:
            destination_dir: Local directory to save files
            prefix: Only download files with this prefix
            filter_extension: Only download files with this extension (e.g., '.jpg')

        Returns:
            Dictionary with download statistics
        """
        # Create destination directory
        dest_path = Path(destination_dir)
        dest_path.mkdir(parents=True, exist_ok=True)

        # List all files
        files = self.list_files(prefix=prefix)

        if not files:
            print("No files to download")
            return {"total": 0, "success": 0, "failed": 0}

        # Filter by extension if specified
        if filter_extension:
            files = [f for f in files if f['key'].endswith(filter_extension)]
            print(f"Filtered to {len(files)} file(s) with extension '{filter_extension}'")

        # Download statistics
        stats = {
            "total": len(files),
            "success": 0,
            "failed": 0,
            "total_size": sum(f['size'] for f in files)
        }

        print(f"\nStarting download of {stats['total']} file(s)")
        print(f"Total size: {self._format_size(stats['total_size'])}\n")

        # Download each file
        for i, file_info in enumerate(files, 1):
            key = file_info['key']
            local_path = dest_path / key

            print(f"\n[{i}/{stats['total']}] {key}")
            print(f"  Size: {self._format_size(file_info['size'])}")
            print(f"  Last modified: {file_info['last_modified']}")

            if self.download_file(key, local_path):
                stats['success'] += 1
            else:
                stats['failed'] += 1

        return stats

    def _format_size(self, size_bytes):
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    def save_file_list(self, output_file="file_list.json", prefix=""):
        """
        Save the list of files to a JSON file.

        Args:
            output_file: Path to save the file list
            prefix: Filter files by prefix
        """
        files = self.list_files(prefix=prefix)

        if files:
            # Calculate total size
            total_size = sum(f['size'] for f in files)

            output_data = {
                "bucket": self.bucket_name,
                "timestamp": datetime.now().isoformat(),
                "total_files": len(files),
                "total_size_bytes": total_size,
                "total_size_formatted": self._format_size(total_size),
                "files": files
            }

            with open(output_file, 'w') as f:
                json.dump(output_data, f, indent=2)

            print(f"✓ File list saved to: {output_file}")
            print(f"  Total files: {len(files)}")
            print(f"  Total size: {self._format_size(total_size)}")
        else:
            print("No files to save")


def main():
    """Main function to handle command-line arguments and execute operations."""
    parser = argparse.ArgumentParser(
        description='List and download files from Cloudflare R2 bucket using S3 API'
    )

    parser.add_argument(
        'action',
        choices=['list', 'download', 'download-all', 'save-list'],
        help='Action to perform'
    )

    parser.add_argument(
        '--prefix',
        default='',
        help='Filter files by prefix (e.g., "folder/subfolder/")'
    )

    parser.add_argument(
        '--destination',
        default='downloads',
        help='Destination directory for downloads (default: downloads)'
    )

    parser.add_argument(
        '--extension',
        help='Filter files by extension (e.g., ".jpg", ".mp4")'
    )

    parser.add_argument(
        '--file',
        help='Specific file key to download (for "download" action)'
    )

    parser.add_argument(
        '--output',
        default='file_list.json',
        help='Output file for save-list action (default: file_list.json)'
    )

    args = parser.parse_args()

    # Initialize downloader
    downloader = R2BucketDownloader()

    # Execute action
    if args.action == 'list':
        # List files
        files = downloader.list_files(prefix=args.prefix)

        if files:
            print("\nFiles in bucket:")
            print("-" * 80)
            for file_info in files:
                size_formatted = downloader._format_size(file_info['size'])
                print(f"{file_info['key']:<50} {size_formatted:>10} {file_info['last_modified']}")
            print("-" * 80)
            total_size = sum(f['size'] for f in files)
            print(f"Total: {len(files)} file(s), {downloader._format_size(total_size)}")

    elif args.action == 'download':
        # Download single file
        if not args.file:
            print("✗ Error: --file argument is required for download action")
            sys.exit(1)

        success = downloader.download_file(args.file,
                                          os.path.join(args.destination, args.file))
        if not success:
            sys.exit(1)

    elif args.action == 'download-all':
        # Download all files
        print(f"Downloading files to: {args.destination}")
        if args.prefix:
            print(f"Filtering by prefix: {args.prefix}")
        if args.extension:
            print(f"Filtering by extension: {args.extension}")

        stats = downloader.download_all_files(
            destination_dir=args.destination,
            prefix=args.prefix,
            filter_extension=args.extension
        )

        # Print summary
        print("\n" + "=" * 60)
        print("DOWNLOAD SUMMARY")
        print("=" * 60)
        print(f"Total files: {stats['total']}")
        print(f"✓ Successful: {stats['success']}")
        print(f"✗ Failed: {stats['failed']}")

        if stats['failed'] > 0:
            sys.exit(1)

    elif args.action == 'save-list':
        # Save file list to JSON
        downloader.save_file_list(output_file=args.output, prefix=args.prefix)


if __name__ == "__main__":
    main()