# R2 Bucket Downloader

A Python script to list and download files from your Cloudflare R2 bucket using the S3 API.

## Installation

1. Copy the example environment file and add your credentials:
```bash
cp .env.example .env
```

2. Edit `.env` and fill in your R2 credentials:
```bash
R2_ACCESS_KEY_ID=your_access_key_id
R2_SECRET_ACCESS_KEY=your_secret_access_key
R2_ENDPOINT_URL=https://your_account_id.eu.r2.cloudflarestorage.com
R2_BUCKET_NAME=your_bucket_name
```

3. Install required dependencies:
```bash
pip install -r requirements.txt
```

4. Make the script executable (optional):
```bash
chmod +x download_r2_files.py
```

## Usage

The script supports four main actions:

### 1. List Files

List all files in the bucket:
```bash
python download_r2_files.py list
```

List files with a specific prefix:
```bash
python download_r2_files.py list --prefix "folder/subfolder/"
```

### 2. Download Single File

Download a specific file:
```bash
python download_r2_files.py download --file "path/to/file.jpg" --destination ./downloads
```

### 3. Download All Files

Download all files from the bucket:
```bash
python download_r2_files.py download-all
```

Download files with specific prefix:
```bash
python download_r2_files.py download-all --prefix "datasets/"
```

Download only files with specific extension:
```bash
python download_r2_files.py download-all --extension ".jpg"
```

Specify custom destination directory:
```bash
python download_r2_files.py download-all --destination ./my-downloads
```

Combine options:
```bash
python download_r2_files.py download-all --prefix "2024/" --extension ".mp4" --destination ./videos
```

### 4. Save File List

Export the list of files to a JSON file:
```bash
python download_r2_files.py save-list
```

Save with custom output file:
```bash
python download_r2_files.py save-list --output my-file-list.json --prefix "data/"
```

## Features

- **Progress bars**: Visual progress indicators for file downloads using tqdm
- **Batch downloads**: Download all files or filter by prefix/extension
- **Error handling**: Graceful error handling with clear error messages
- **File listing**: List all files with size and modification date
- **JSON export**: Export file lists to JSON for further processing
- **Automatic directory creation**: Creates local directories matching bucket structure
- **Download statistics**: Summary of successful and failed downloads

## Configuration

All credentials are stored in the `.env` file. The script automatically loads these environment variables on startup.

**Important**: Never commit your `.env` file to version control. The `.gitignore` file is already configured to exclude it.

To update your credentials, simply edit the `.env` file.

## Examples

### Example 1: Download all images
```bash
python download_r2_files.py download-all --extension ".jpg" --destination ./images
```

### Example 2: List files and save to JSON
```bash
# First, save the file list
python download_r2_files.py save-list --output bucket-contents.json

# Then view the JSON file
cat bucket-contents.json
```

### Example 3: Download specific dataset
```bash
python download_r2_files.py download-all --prefix "drone-footage/2024/" --destination ./drone-data
```

## Output

- Downloaded files maintain the same directory structure as in the bucket
- Progress bars show download speed and estimated time
- Summary statistics are displayed after batch downloads
- JSON exports include file metadata (size, last modified, etc.)

## Error Handling

The script handles various error scenarios:
- Invalid credentials
- Network connectivity issues
- Missing files (404 errors)
- Permission errors
- Disk space issues

All errors are reported with clear messages to help troubleshoot issues.