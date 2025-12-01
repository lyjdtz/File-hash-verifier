# FILE-HASH-VERIFIER

## Installation Requirements

- Python 3.6+
- Dependencies: tqdm

### Install Dependencies

```bash
pip install tqdm
```

## Usage Steps

### 1. Generate Hash List on Source Directory

```bash
python generate_folder_hashes.py -d "D:\source_directory" -o "D:\source_hashes.json" --workers 8
```
- `--dir, -d`: Root directory path to process (required)
- `--output, -o`: Output hash list file path (required)
- `--no-subfolders`: Do not include files in subfolders (optional)
- `--workers`: Number of concurrent worker threads (default: 4)

### 2. Generate Hash List on Target Directory

```bash
python generate_folder_hashes.py -d "E:\target_directory" -o "E:\target_hashes.json" --workers 8
```
### 3. Compare Hash Lists

```bash
python compare_folder_hashes.py -s "source_hashes.json" -t "target_hashes.json" -o "comparison_report.txt"
```
- `--source, -s`: Source hash list file path (required)
- `--target, -t`: Target hash list file path (required)
- `--output, -o`: Output report file path (optional)
## License

[MIT](LICENSE)