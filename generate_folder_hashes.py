#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import hashlib
import json
import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm


def calculate_file_hash(file_path, hash_algo=hashlib.sha256, block_size=65536):
    """
    计算单个文件的哈希值

    Args:
        file_path: 文件路径
        hash_algo: 哈希算法，默认为sha256
        block_size: 读取块大小，默认为65536字节

    Returns:
        dict: 包含文件路径、哈希值和文件大小的字典，如果计算失败则返回None
    """
    try:
        # 获取文件大小
        file_size = os.path.getsize(file_path)
        hasher = hash_algo()
        with open(file_path, "rb") as f:
            buf = f.read(block_size)
            while buf:
                hasher.update(buf)
                buf = f.read(block_size)
        return {"path": file_path, "hash": hasher.hexdigest(), "size": file_size}
    except (IOError, PermissionError) as e:
        print(f"警告: 无法读取文件 {file_path}: {e}")
        return None


def collect_files(directory, include_subfolders=True):
    """
    收集指定目录中的所有文件路径

    Args:
        directory: 目录路径
        include_subfolders: 是否包含子文件夹，默认为True

    Returns:
        list: 文件路径列表
    """
    file_paths = []
    try:
        if include_subfolders:
            for root, _, files in os.walk(directory):
                for file in files:
                    file_path = os.path.join(root, file)
                    file_paths.append(file_path)
        else:
            for item in os.listdir(directory):
                item_path = os.path.join(directory, item)
                if os.path.isfile(item_path):
                    file_paths.append(item_path)
    except (PermissionError, IOError) as e:
        print(f"警告: 无法访问目录 {directory}: {e}")

    return file_paths


def generate_file_hashes(root_dir, output_file, include_subfolders=True, max_workers=4):
    """
    生成指定目录下所有文件的哈希值清单

    Args:
        root_dir: 根目录路径
        output_file: 输出文件路径
        include_subfolders: 是否包含子文件夹中的文件，默认为True
        max_workers: 并发工作线程数，默认为4
    """
    # 检查输出路径
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        try:
            os.makedirs(output_dir)
            print(f"已创建输出目录: {output_dir}")
        except (IOError, PermissionError) as e:
            print(f"错误: 无法创建输出目录 {output_dir}: {e}")
            print(f"建议: 请选择一个有写入权限的目录或确保您有足够的权限创建目录")
            return

    # 确保输出是文件而不是目录
    if os.path.exists(output_file) and os.path.isdir(output_file):
        print(f"错误: 输出路径 '{output_file}' 是一个目录，而不是文件")
        print(f"建议: 请指定一个具体的文件名，例如 '{output_file}\file_hashes.json'")
        return

    file_hashes = {}
    start_time = time.time()

    print(f"开始扫描目录: {root_dir}")
    print(f"子文件夹扫描: {'包含' if include_subfolders else '不包含'}")

    # 收集所有文件
    all_files = collect_files(root_dir, include_subfolders)
    total_files = len(all_files)

    print(f"找到 {total_files} 个文件，开始计算哈希值...")

    # 使用线程池并发计算文件哈希值
    successful_count = 0
    failed_count = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # 使用tqdm显示进度
        for file_info in tqdm(
            executor.map(calculate_file_hash, all_files),
            total=total_files,
            desc="计算文件哈希值",
        ):
            if file_info:
                # 使用文件的相对路径作为键，便于后续对比
                # 从根目录开始的相对路径
                try:
                    rel_path = os.path.relpath(file_info["path"], root_dir)
                    file_hashes[rel_path] = {
                        "hash": file_info["hash"],
                        "size": file_info["size"],
                        "full_path": file_info["path"],
                    }
                    successful_count += 1
                except ValueError:
                    # 如果无法获取相对路径（可能是不同驱动器），使用绝对路径
                    file_hashes[file_info["path"]] = {
                        "hash": file_info["hash"],
                        "size": file_info["size"],
                        "full_path": file_info["path"],
                    }
                    successful_count += 1
            else:
                failed_count += 1

    # 添加元数据信息
    result_data = {
        "metadata": {
            "root_directory": root_dir,
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_files": total_files,
            "successful_files": successful_count,
            "failed_files": failed_count,
            "execution_time": time.time() - start_time,
            "include_subfolders": include_subfolders,
        },
        "file_hashes": file_hashes,
    }

    # 保存结果到文件
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)
        print(f"哈希清单已保存到: {output_file}")
        print(f"总共处理了 {total_files} 个文件")
        print(f"成功计算: {successful_count} 个文件")
        print(f"失败: {failed_count} 个文件")
        print(f"耗时: {time.time() - start_time:.2f} 秒")
    except PermissionError as e:
        print(f"错误: 没有权限写入文件 {output_file}: {e}")
        print(f"建议:")
        print(f"  1. 尝试以管理员权限运行程序")
        print(f"  2. 选择一个您有写入权限的目录，例如用户文档文件夹")
        print(f"  3. 检查目标文件夹的权限设置")
    except IOError as e:
        print(f"错误: 无法保存哈希清单到 {output_file}: {e}")
        print(f"建议: 请检查文件路径是否正确，确保磁盘有足够空间")

    # 即使保存失败，也尝试将结果保存到备用位置
    if not os.path.exists(output_file) and result_data:
        try:
            # 尝试保存到桌面
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            if os.path.exists(desktop_path):
                backup_file = os.path.join(desktop_path, "file_hashes_backup.json")
                with open(backup_file, "w", encoding="utf-8") as f:
                    json.dump(result_data, f, ensure_ascii=False, indent=2)
                print(f"\n已将哈希结果备份到桌面: {backup_file}")
        except:
            pass  # 静默忽略备份失败


def main():
    """
    主函数，解析命令行参数并执行相应操作
    """
    parser = argparse.ArgumentParser(description="文件哈希值生成工具")
    parser.add_argument("-d", "--dir", required=True, help="要处理的根目录路径")
    parser.add_argument("-o", "--output", required=True, help="输出的哈希清单文件路径")
    parser.add_argument(
        "--no-subfolders", action="store_true", help="不包含子文件夹中的文件"
    )
    parser.add_argument("--workers", type=int, default=4, help="并发工作线程数")

    args = parser.parse_args()

    if not os.path.isdir(args.dir):
        print(f"错误: 目录 {args.dir} 不存在或不是一个有效的目录")
        return

    include_subfolders = not args.no_subfolders
    generate_file_hashes(args.dir, args.output, include_subfolders, args.workers)


if __name__ == "__main__":
    main()
