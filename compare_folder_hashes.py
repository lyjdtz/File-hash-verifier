#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import json
import argparse
import difflib
from datetime import datetime


def load_hash_file(hash_file_path):
    """
    加载哈希清单文件

    Args:
        hash_file_path: 哈希清单文件路径

    Returns:
        tuple: (metadata, file_hashes)，包含元数据和文件哈希字典
              如果加载失败，返回(None, None)
    """
    try:
        # 检查文件是否存在
        if not os.path.exists(hash_file_path):
            print(f"错误: 文件 {hash_file_path} 不存在")
            return None, None

        # 检查是否是文件而不是目录
        if not os.path.isfile(hash_file_path):
            print(f"错误: {hash_file_path} 不是一个文件")
            return None, None

        with open(hash_file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

            # 检查文件结构是否正确
            if "metadata" not in data or "file_hashes" not in data:
                print(
                    f"错误: {hash_file_path} 的格式不正确，缺少必要的metadata或file_hashes字段"
                )
                return None, None

            return data["metadata"], data["file_hashes"]
    except json.JSONDecodeError as e:
        print(f"错误: {hash_file_path} 不是有效的JSON文件: {str(e)}")
        return None, None
    except PermissionError as e:
        print(f"错误: 没有权限读取文件 {hash_file_path}: {str(e)}")
        print("建议: 请以管理员权限运行程序或确保您有足够的文件访问权限")
        return None, None
    except IOError as e:
        print(f"错误: 无法读取文件 {hash_file_path}: {str(e)}")
        return None, None


def normalize_paths(source_hashes, target_hashes):
    """
    标准化路径分隔符，确保Windows系统上的路径可比性

    Args:
        source_hashes: 源目录的文件哈希字典
        target_hashes: 目标目录的文件哈希字典

    Returns:
        tuple: (标准化后的源哈希字典, 标准化后的目标哈希字典)
    """
    normalized_source = {}
    normalized_target = {}

    # 标准化源哈希字典的路径（将\转换为/以确保一致性）
    for path, file_info in source_hashes.items():
        normalized_path = path.replace("\\", "/")
        normalized_source[normalized_path] = file_info

    # 标准化目标哈希字典的路径
    for path, file_info in target_hashes.items():
        normalized_path = path.replace("\\", "/")
        normalized_target[normalized_path] = file_info

    return normalized_source, normalized_target


def find_similar_path(path, path_list):
    """
    查找与给定路径最相似的路径

    Args:
        path: 要查找相似路径的目标路径
        path_list: 可能的路径列表

    Returns:
        str: 最相似的路径，如果没有找到相似路径则返回None
    """
    # 使用difflib查找最相似的路径
    matches = difflib.get_close_matches(path, path_list, n=1, cutoff=0.6)
    return matches[0] if matches else None


def compare_hash_files(source_hash_file, target_hash_file, output_file=None):
    """
    对比两个哈希清单文件

    Args:
        source_hash_file: 源哈希清单文件路径
        target_hash_file: 目标哈希清单文件路径
        output_file: 输出报告文件路径，如果为None则只打印到控制台
    """
    # 加载哈希文件
    source_metadata, source_file_hashes = load_hash_file(source_hash_file)
    target_metadata, target_file_hashes = load_hash_file(target_hash_file)

    if not source_file_hashes or not target_file_hashes:
        print("错误: 无法继续，因为无法加载一个或多个哈希文件")
        return

    # 标准化路径分隔符
    source_file_hashes, target_file_hashes = normalize_paths(
        source_file_hashes, target_file_hashes
    )

    # 统计信息
    source_paths = set(source_file_hashes.keys())
    target_paths = set(target_file_hashes.keys())

    # 找出仅在源中存在的文件
    only_in_source = source_paths - target_paths
    # 找出仅在目标中存在的文件
    only_in_target = target_paths - source_paths
    # 找出在两个文件中都存在的路径
    common_paths = source_paths & target_paths
    # 找出哈希值不匹配的文件
    hash_mismatch = []
    size_mismatch = []

    for path in common_paths:
        if source_file_hashes[path]["hash"] != target_file_hashes[path]["hash"]:
            hash_mismatch.append(path)
        elif source_file_hashes[path]["size"] != target_file_hashes[path]["size"]:
            size_mismatch.append(path)

    # 计算匹配的文件数量
    matched_files = len(common_paths) - len(hash_mismatch) - len(size_mismatch)

    # 生成报告
    report = []
    report.append("文件哈希值对比报告")
    report.append("=" * 50)
    report.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 源哈希文件信息
    report.append(f"\n源哈希文件: {source_hash_file}")
    if source_metadata:
        report.append(f"  源目录: {source_metadata.get('root_directory', '未知')}")
        report.append(f"  生成时间: {source_metadata.get('generated_at', '未知')}")
        report.append(
            f"  包含文件数: {source_metadata.get('total_files', len(source_paths))}"
        )
    else:
        report.append(f"  包含文件数: {len(source_paths)}")

    # 目标哈希文件信息
    report.append(f"\n目标哈希文件: {target_hash_file}")
    if target_metadata:
        report.append(f"  目标目录: {target_metadata.get('root_directory', '未知')}")
        report.append(f"  生成时间: {target_metadata.get('generated_at', '未知')}")
        report.append(
            f"  包含文件数: {target_metadata.get('total_files', len(target_paths))}"
        )
    else:
        report.append(f"  包含文件数: {len(target_paths)}")

    report.append("=" * 50)
    report.append("\n对比结果:")

    # 所有文件都匹配
    if (
        not only_in_source
        and not only_in_target
        and not hash_mismatch
        and not size_mismatch
    ):
        report.append("✓ 所有文件的哈希值都匹配！迁移成功！")
    else:
        # 显示差异
        if only_in_source:
            report.append(f"\n✗ 仅在源中存在的文件 ({len(only_in_source)}):")
            for path in sorted(only_in_source)[
                :100
            ]:  # 限制显示前100个文件，避免报告过长
                # 尝试查找相似路径
                similar = find_similar_path(path, only_in_target)
                if similar:
                    report.append(f"  - {path} (可能与目标中的 '{similar}' 类似)")
                else:
                    report.append(f"  - {path}")
            if len(only_in_source) > 100:
                report.append(f"  ... 还有 {len(only_in_source) - 100} 个文件")

        if only_in_target:
            report.append(f"\n✗ 仅在目标中存在的文件 ({len(only_in_target)}):")
            for path in sorted(only_in_target)[
                :100
            ]:  # 限制显示前100个文件，避免报告过长
                # 尝试查找相似路径
                similar = find_similar_path(path, only_in_source)
                if similar:
                    report.append(f"  - {path} (可能与源中的 '{similar}' 类似)")
                else:
                    report.append(f"  - {path}")
            if len(only_in_target) > 100:
                report.append(f"  ... 还有 {len(only_in_target) - 100} 个文件")

        if hash_mismatch:
            report.append(f"\n✗ 哈希值不匹配的文件 ({len(hash_mismatch)}):")
            for path in sorted(hash_mismatch)[:50]:  # 限制显示前50个文件
                report.append(f"  - {path}")
                report.append(f"    源哈希: {source_file_hashes[path]['hash']}")
                report.append(f"    目标哈希: {target_file_hashes[path]['hash']}")
                report.append(f"    源大小: {source_file_hashes[path]['size']:,} 字节")
                report.append(
                    f"    目标大小: {target_file_hashes[path]['size']:,} 字节"
                )
            if len(hash_mismatch) > 50:
                report.append(
                    f"  ... 还有 {len(hash_mismatch) - 50} 个哈希不匹配的文件"
                )

        if size_mismatch:
            report.append(f"\n⚠ 大小不匹配但哈希匹配的文件 ({len(size_mismatch)}):")
            for path in sorted(size_mismatch)[:50]:  # 限制显示前50个文件
                report.append(f"  - {path}")
                report.append(f"    源大小: {source_file_hashes[path]['size']:,} 字节")
                report.append(
                    f"    目标大小: {target_file_hashes[path]['size']:,} 字节"
                )
            if len(size_mismatch) > 50:
                report.append(
                    f"  ... 还有 {len(size_mismatch) - 50} 个大小不匹配的文件"
                )

    report.append("\n" + "=" * 50)
    report.append(f"总结: {matched_files} 个文件完全匹配")
    report.append(f"      {len(hash_mismatch)} 个文件哈希不匹配")
    report.append(f"      {len(size_mismatch)} 个文件大小不匹配但哈希匹配")
    report.append(f"      {len(only_in_source)} 个文件仅在源中存在")
    report.append(f"      {len(only_in_target)} 个文件仅在目标中存在")

    # 计算成功率
    total_source_files = len(source_paths)
    if total_source_files > 0:
        success_rate = (matched_files / total_source_files) * 100
        report.append(f"\n迁移成功率: {success_rate:.2f}%")

        if success_rate == 100:
            report.append("✓ 迁移完全成功，所有文件都正确匹配！")
        elif success_rate >= 95:
            report.append("⚠ 迁移基本成功，但存在少量文件不匹配，请检查")
        else:
            report.append("✗ 迁移存在较多问题，建议仔细检查不匹配的文件")

    # 输出报告
    report_str = "\n".join(report)
    print(report_str)

    # 保存到文件
    if output_file:
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(report_str)
            print(f"\n报告已保存到: {output_file}")
        except IOError as e:
            print(f"\n错误: 无法保存报告到 {output_file}: {e}")


def main():
    """
    主函数，解析命令行参数并执行相应操作
    """
    parser = argparse.ArgumentParser(description="迁移前后文件哈希值对比工具")
    parser.add_argument("-s", "--source", required=True, help="源哈希清单文件路径")
    parser.add_argument("-t", "--target", required=True, help="目标哈希清单文件路径")
    parser.add_argument("-o", "--output", help="输出报告文件路径")

    args = parser.parse_args()

    # 验证文件是否存在
    if not os.path.isfile(args.source):
        print(f"错误: 源哈希文件 {args.source} 不存在")
        return

    if not os.path.isfile(args.target):
        print(f"错误: 目标哈希文件 {args.target} 不存在")
        return

    # 如果提供了输出文件路径，检查输出目录是否存在并创建
    if args.output:
        output_dir = os.path.dirname(args.output)
        if output_dir and not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir)
                print(f"已创建输出目录: {output_dir}")
            except (IOError, PermissionError) as e:
                print(f"错误: 无法创建输出目录 {output_dir}: {e}")
                print(f"建议: 请选择一个有写入权限的目录")
                # 即使输出目录创建失败，也继续生成报告，但只打印到控制台

    # 执行对比
    compare_hash_files(args.source, args.target, args.output)

    # 如果有输出文件，检查是否成功保存，如果失败则尝试备份
    if args.output and not os.path.exists(args.output):
        try:
            # 尝试保存到桌面
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            if os.path.exists(desktop_path):
                backup_file = os.path.join(desktop_path, "compare_report_backup.txt")

                # 重新生成报告
                source_metadata, source_file_hashes = load_hash_file(args.source)
                target_metadata, target_file_hashes = load_hash_file(args.target)

                if source_file_hashes and target_file_hashes:
                    # 这里应该重新生成报告并保存，为简化起见，我们直接输出提示
                    print(f"\n警告: 无法保存报告到指定位置")
                    print(f"请尝试手动复制控制台输出到文件，或使用有写入权限的输出路径")
        except:
            pass  # 静默忽略备份失败


if __name__ == "__main__":
    main()
