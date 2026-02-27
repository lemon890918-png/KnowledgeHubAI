#!/usr/bin/env python3
"""
依赖包更新和检查脚本
自动检查并更新项目依赖到最新稳定版本
"""

import subprocess
import sys
import json
from pathlib import Path
from typing import Dict, List, Tuple

def get_latest_version(package_name: str) -> str:
    """获取包的最新版本"""
    try:
        result = subprocess.run([
            sys.executable, '-m', 'pip', 'index', 'versions', package_name
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            # 解析输出获取最新版本
            lines = result.stdout.strip().split('\n')
            for line in lines:
                if 'Available versions:' in line:
                    versions = line.split(': ')[1].split(', ')
                    # 返回第一个稳定版本（非预发布版本）
                    for version in versions:
                        if 'a' not in version and 'b' not in version and 'rc' not in version:
                            return version
        return None
    except Exception as e:
        print(f"获取 {package_name} 版本信息失败: {e}")
        return None

def parse_requirements_file(file_path: Path) -> Dict[str, str]:
    """解析requirements文件"""
    dependencies = {}
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '>=' in line:
                    package_part = line.split('>=')[0].strip()
                    version_part = line.split('>=')[1].split(',')[0].strip()
                    dependencies[package_part] = version_part
    except Exception as e:
        print(f"解析 {file_path} 失败: {e}")
    return dependencies

def update_requirements_file(file_path: Path, updates: Dict[str, str]):
    """更新requirements文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        updated_lines = []
        for line in lines:
            original_line = line
            line = line.strip()
            
            if line and not line.startswith('#') and '>=' in line:
                package_part = line.split('>=')[0].strip()
                if package_part in updates:
                    old_version = line.split('>=')[1].split(',')[0].strip()
                    new_version = updates[package_part]
                    # 替换版本号
                    updated_line = line.replace(f'>={old_version}', f'>={new_version}')
                    updated_lines.append(updated_line + '\n')
                    print(f"更新 {package_part}: {old_version} -> {new_version}")
                else:
                    updated_lines.append(original_line)
            else:
                updated_lines.append(original_line)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.writelines(updated_lines)
            
    except Exception as e:
        print(f"更新 {file_path} 失败: {e}")

def check_security_issues():
    """检查安全问题"""
    print("🔍 检查安全问题...")
    try:
        result = subprocess.run([
            sys.executable, '-m', 'safety', 'check', '--full-report'
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ 未发现安全问题")
        else:
            print("⚠️  发现安全问题:")
            print(result.stdout)
            return False
    except Exception as e:
        print(f"安全检查失败: {e}")
    return True

def main():
    """主函数"""
    print("🚀 开始依赖包更新检查...")
    
    # 定义要检查的文件
    requirements_files = [
        Path('requirements.txt'),
        Path('requirements-dev.txt'),
        Path('pyproject.toml')
    ]
    
    # 存储需要更新的包
    updates_needed = {}
    
    # 检查每个requirements文件
    for req_file in requirements_files:
        if not req_file.exists():
            print(f"⚠️  文件不存在: {req_file}")
            continue
            
        print(f"\n📄 检查 {req_file}...")
        dependencies = parse_requirements_file(req_file)
        
        for package, current_version in dependencies.items():
            print(f"  检查 {package} ({current_version})...")
            latest_version = get_latest_version(package)
            
            if latest_version and latest_version != current_version:
                updates_needed[package] = latest_version
                print(f"    🔧 可更新: {current_version} -> {latest_version}")
            else:
                print(f"    ✅ 已是最新版本")
    
    # 显示更新摘要
    if updates_needed:
        print(f"\n📋 发现 {len(updates_needed)} 个包需要更新:")
        for package, version in updates_needed.items():
            print(f"  {package}: {version}")
        
        # 询问是否更新
        response = input("\n是否更新这些包版本? (y/N): ").strip().lower()
        if response in ['y', 'yes']:
            # 更新所有requirements文件
            for req_file in requirements_files:
                if req_file.exists():
                    update_requirements_file(req_file, updates_needed)
            
            print("\n✅ 依赖包版本已更新!")
            print("💡 建议运行以下命令安装更新:")
            print("   pip install -r requirements.txt")
            print("   pip install -r requirements-dev.txt")
        else:
            print("❌ 取消更新")
    else:
        print("\n✅ 所有依赖包都是最新版本!")
    
    # 运行安全检查
    print("\n🛡️  运行安全检查...")
    check_security_issues()
    
    print("\n🎉 依赖检查完成!")

if __name__ == "__main__":
    main()