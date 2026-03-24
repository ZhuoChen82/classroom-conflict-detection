# GitHub上传指南

## 准备工作

### 1. 安装Git

如果还没有安装Git，请下载安装：
- 官网：https://git-scm.com/download/win
- 或使用GitHub Desktop：https://desktop.github.com/

### 2. 配置Git

打开命令行，配置你的GitHub用户名和邮箱：

```bash
git config --global user.name "你的GitHub用户名"
git config --global user.email "你的GitHub邮箱"
```

## 上传步骤

### 方法一：命令行上传（推荐）

#### 步骤1：初始化本地仓库（已完成）

```bash
cd D:\AI\yongchuan
git init
```

#### 步骤2：添加文件到暂存区

```bash
# 添加所有文件
git add .

# 或者逐个添加
git add conflict_detection/
git add run_optimized.py
git add requirements.txt
git add README.md
git add .gitignore
git add LICENSE
```

#### 步骤3：提交更改

```bash
git commit -m "Initial commit: Classroom Conflict Detection System v2.0"
```

#### 步骤4：在GitHub创建仓库

1. 打开 https://github.com/new
2. 填写仓库名称，例如：`classroom-conflict-detection`
3. 选择公开(Public)或私有(Private)
4. 不要勾选 "Initialize this repository with a README"（我们已经有README了）
5. 点击 "Create repository"

#### 步骤5：关联远程仓库

```bash
# 替换 yourusername 为你的GitHub用户名
# 替换 repo-name 为你创建的仓库名
git remote add origin https://github.com/yourusername/repo-name.git
```

例如：
```bash
git remote add origin https://github.com/zhangsan/classroom-conflict-detection.git
```

#### 步骤6：推送到GitHub

```bash
git push -u origin main
```

如果默认分支是master：
```bash
git push -u origin master
```

### 方法二：使用GitHub Desktop（图形界面）

#### 步骤1：下载安装GitHub Desktop
https://desktop.github.com/

#### 步骤2：添加本地仓库

1. 打开GitHub Desktop
2. 点击 "File" → "Add local repository"
3. 选择文件夹：`D:\AI\yongchuan`
4. 点击 "Add Repository"

#### 步骤3：提交更改

1. 在GitHub Desktop中，你会看到所有更改的文件
2. 填写提交信息："Initial commit: Classroom Conflict Detection System v2.0"
3. 点击 "Commit to main"

#### 步骤4：发布到GitHub

1. 点击 "Publish repository"
2. 填写仓库名称和描述
3. 选择公开或私有
4. 点击 "Publish Repository"

### 方法三：直接上传文件（最简单，适合新手）

#### 步骤1：在GitHub创建仓库

1. 打开 https://github.com/new
2. 填写仓库名称：`classroom-conflict-detection`
3. 勾选 "Initialize this repository with a README"
4. 点击 "Create repository"

#### 步骤2：上传文件

1. 在新创建的仓库页面，点击 "Add file" → "Upload files"
2. 将以下文件拖拽到上传区域：
   - `conflict_detection/` 文件夹（整个文件夹）
   - `run_optimized.py`
   - `requirements.txt`
   - `config.json`
   - `README.md`
   - `.gitignore`
   - `LICENSE`
   - `一键启动.bat`
   - `install_dependencies.bat`
3. 填写提交信息："Add project files"
4. 点击 "Commit changes"

## 验证上传

### 检查仓库内容

打开浏览器，访问：
```
https://github.com/yourusername/repo-name
```

你应该能看到：
- ✅ README.md 正确显示
- ✅ 所有代码文件都在
- ✅ 项目结构清晰

### 测试克隆

```bash
# 在一个新文件夹测试克隆
cd C:\Temp
git clone https://github.com/yourusername/repo-name.git
cd repo-name
python run_optimized.py
```

## 常见问题

### Q1: 提示 "fatal: not a git repository"

**解决**：
```bash
cd D:\AI\yongchuan
git init
```

### Q2: 提示 "Permission denied"

**解决**：
1. 检查GitHub用户名密码是否正确
2. 或使用SSH密钥：`git remote set-url origin git@github.com:yourusername/repo-name.git`
3. 或使用GitHub Token（推荐）

### Q3: 文件太大无法上传

**解决**：
1. 确保 `.gitignore` 已排除大文件（模型文件、视频等）
2. 使用Git LFS管理大文件

### Q4: 中文文件名乱码

**解决**：
```bash
git config --global core.quotepath false
git config --global gui.encoding utf-8
```

## 最佳实践

### 提交规范

```bash
# 功能添加
git commit -m "feat: add voice recognition V2"

# Bug修复
git commit -m "fix: resolve audio delay issue"

# 文档更新
git commit -m "docs: update README"

# 性能优化
git commit -m "perf: optimize video processing"
```

### 分支管理

```bash
# 创建开发分支
git checkout -b develop

# 创建功能分支
git checkout -b feature/new-detector

# 合并分支
git checkout main
git merge feature/new-detector
```

### 标签发布

```bash
# 创建版本标签
git tag -a v2.0.0 -m "Release version 2.0.0"

# 推送标签到GitHub
git push origin v2.0.0

# 推送所有标签
git push origin --tags
```

## 后续更新

修改代码后，同步到GitHub：

```bash
# 查看更改
git status

# 添加更改
git add .

# 提交
git commit -m "update: description of changes"

# 推送
git push
```

## 需要帮助？

- GitHub文档：https://docs.github.com/cn
- Git教程：https://www.liaoxuefeng.com/wiki/896043488029600
- 提交Issue：https://github.com/yourusername/repo-name/issues
