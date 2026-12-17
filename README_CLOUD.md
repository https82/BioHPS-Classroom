# BioHPS 实验中心 · Streamlit Cloud 发布文件

公开参赛展示的入口为 `app.py`。必须保留整个 `inquiry/` 目录和其中的数据文件。不要将本机匿名班级的 `classroom.py` 作为公开入口。云端演示数据可能随实例重建而丢失，请使用虚构记录。

本压缩包的根目录即为 GitHub 仓库根目录：`app.py` 必须位于根目录，不要把整个 ZIP 上传到仓库作为单个文件，也不要再套一层目录。

## 更新现有网站
1. 登录原有 GitHub 仓库 `BioHPS-Classroom`，确认部署时选择的是包含 DeepSeek 参赛版提交的分支。
2. 打开 `Add file → Upload files`，把本压缩包解压后的**所有文件和文件夹**拖进上传区域，提交到对应分支。
3. 现有 Streamlit Cloud 站点会自动拉取变更。保留原站点域名 `https://biohps-classroom.streamlit.app/`。
4. 在 Streamlit Cloud 的 Secrets 中设置 `BIOHPS_API_KEY` 为 DeepSeek 密钥。请移除旧供应商的地址和模型配置，默认使用 `https://api.deepseek.com` 和 `deepseek-flash`。不要把密钥写进 GitHub。
5. 打开站点验收初中／高中切换，学生A／B／C／D与教师，课程、AI连续提问、章节练习、科学探究、教师统计及PPT下载。

## 技术与安全边界
- 演示身份可被所有访问者切换，并非真实的师生登录权限。不要输入真实学生数据、个人信息或隐私。
- 演示数据写入云端本地 SQLite；云实例重启可能清空，本项目没有持久化数据库。
- 在线 AI 请求会消耗模型账户额度；请做好配额和费用管理。
- 历史上已公开过的 API 密钥必须撤销并替换为新的有效密钥。
- `knowledge/learning_resources_5000.jsonl` 包含5,000条课程微资源，不等同于5,000篇经教师审核的完整讲义。

部署时排除虚拟环境、演示数据库、`secrets.toml` 及本地录制资料。
