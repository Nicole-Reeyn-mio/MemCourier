# 发布 MemCourier v0.6.0

在项目根目录用 PowerShell 执行。正式发布建议选择下方的 GitHub Actions 路线。手动上传同一版本后不要再触发同版本的自动发布。

## 1. 本地重建和验收

使用 64 位 Python 3.14。发布前先确定 README、版本号、授权文件和代码，修改后重新构建。使用新版本号时请移走 dist 中其他版本的构建文件。

```powershell
python -m venv .venv-release
$py = (Resolve-Path .\.venv-release\Scripts\python.exe).Path
& $py -m pip install -e ".[dev,build]"
& $py -m pytest -q
& $py -m build
& $py -m twine check --strict dist/*.whl dist/*.tar.gz
& .\scripts\build_win.ps1 -Python $py
& $py scripts/check_portable.py
& $py scripts/check_release.py
```

便携版自检会在两个临时目录解压，使用独立配置运行真实窗口、托盘、音效及接入向导。请在具有音频输出的 Windows 桌面运行。自检使用内存中的 Skill 文本，保留原有系统剪贴板。CI 使用 Qt 离屏模式，不能代替本机音频和托盘验收。

## 2. 可选的 TestPyPI 试发

在 [TestPyPI](https://test.pypi.org/manage/account/token/) 创建测试令牌。提示输入密码时粘贴令牌。不要将令牌写入仓库。测试索引和正式索引使用不同的账户及令牌。

```powershell
& $py -m twine upload --repository testpypi --username __token__ dist/memcourier-0.6.0-py3-none-any.whl dist/memcourier-0.6.0.tar.gz
```

试装时先从正式索引装依赖，再从测试索引只下载本项目。

```powershell
python -m venv .venv-testpypi
$test = (Resolve-Path .\.venv-testpypi\Scripts\python.exe).Path
& $test -m pip install "PySide6>=6.7"
& $test -m pip install --index-url https://test.pypi.org/simple/ --no-deps memcourier==0.6.0
& $test -m pip check
& $test tests/smoke_install.py
```

## 3. 通过 GitHub Actions 正式发布

1. 在 GitHub 创建空仓库 [Nicole-Reeyn-mio/MemCourier](https://github.com/Nicole-Reeyn-mio/MemCourier)，保持默认分支为 main。建议设置 Topics 为 gemini、codex、antigravity、ai-memory、memory-sync、desktop-pet。
2. 在仓库 Settings → Environments 创建 `pypi` 环境，建议限制为发布标签并配置审核人。
3. 首次发布在 [PyPI Publishing](https://pypi.org/manage/account/publishing/) 添加 GitHub Pending Publisher，项目名 `memcourier`，Owner 为 `Nicole-Reeyn-mio`，Repository 为 `MemCourier`，Workflow 为 `release.yml`，Environment 为 `pypi`。若项目已创建，在项目设置中添加 Trusted Publisher。参考 [PyPI 官方指南](https://docs.pypi.org/trusted-publishers/using-a-publisher/)。
4. 首次连接空仓库时执行下方命令。示例在本仓库使用 GitHub 用户名与隐私邮箱作为提交身份。若 GitHub 的 Emails 页面提供带数字 ID 的专属隐私邮箱，可用它替换下面的邮箱以关联贡献记录。若已有 origin，请先用 `git remote -v` 核对并跳过添加步骤。提交前检查暂存区，确认没有真实配置、历史归档和不希望公开的 Git 作者邮箱。

```powershell
git config --local user.name "Nicole-Reeyn-mio"
git config --local user.email "Nicole-Reeyn-mio@users.noreply.github.com"
git remote add origin https://github.com/Nicole-Reeyn-mio/MemCourier.git
git add -- .github .gitignore LICENSE THIRD_PARTY_LICENSES.md README.md README_ZH.md CHANGELOG.md MANIFEST.in pyproject.toml docs scripts src/memcourier tests
git diff --cached --stat
git diff --cached --check
git commit -m "Release MemCourier v0.6.0"
if ($LASTEXITCODE) { throw "Git commit failed" }
git push -u origin main
```

确认远端 main 和工作流内容无误后推送正式标签。这一步将触发真实发布。

```powershell
git fetch origin main
if ($LASTEXITCODE -or (git rev-parse HEAD) -ne (git rev-parse origin/main)) { throw "Check origin/main" }
git tag -a v0.6.0 -m "MemCourier v0.6.0"
if ($LASTEXITCODE) { throw "Tag creation failed" }
git push origin v0.6.0
```

Windows 任务核对标签、测试、构建并验收 wheel 与 ZIP。Linux 发布任务仅下载 wheel 和 sdist，使用 OIDC 发布到 PyPI。最后 GitHub Release 从 `docs/RELEASE-v0.6.0.md` 读取正文，附上 Windows ZIP、wheel、sdist 和 SHA256SUMS.txt。若 PyPI 已成功而 Release 失败，仅重跑失败的任务。

## 4. 手动正式上传备选

仅在未启用自动发布、且该版本尚未上传时使用。输入正式 PyPI 令牌。此命令不会创建 GitHub Release。

```powershell
& $py -m twine upload --repository pypi --username __token__ dist/memcourier-0.6.0-py3-none-any.whl dist/memcourier-0.6.0.tar.gz
```

始终分别指定 Python 分发文件，不要将 Windows ZIP 或校验和上传至 PyPI。
