# 每日健康日签 · 云端免费托管与 08:30 自动推送部署指南

本目录可直接作为一个完整的 GitHub 仓库上传，利用 **GitHub Pages + GitHub Actions + Server酱** 实现全免费、免开机、每天早上约 08:30 自动生成高清日签图片并推送到微信。

## 一、5 分钟上线步骤

1. **新建 GitHub 仓库**
   - 登录 GitHub 新建仓库（例如命名为 `daily-health-card`，推荐设为 **Public**，免费且 GitHub Pages 无限制）。
   - 将本目录 `cloud-deploy/` 内的全部文件（含 `.github/workflows/daily_push.yml`、`index.html`、`scripts/daily_push.py`、`requirements.txt`）上传或 `git push` 到仓库根目录。

2. **开启 GitHub Pages（采用 GitHub Actions 源）**
   - 进入仓库的 `Settings` → `Pages`。
   - 在 **Build and deployment → Source** 下拉框中，选择 **GitHub Actions**。

3. **配置 Server酱 密钥（绝不写进代码）**
   - 进入仓库的 `Settings` → `Secrets and variables` → `Actions`。
   - 点击 **New repository secret**：
     - Name 填：`SERVERCHAN_SENDKEY`
     - Secret 填：你在 Server酱（`sct.ftqq.com`）获取的 SendKey。

4. **手动触发一次立即验证**
   - 进入仓库顶部的 `Actions` 标签页，左侧选择 **每日健康日签自动生图与微信推送**。
   - 点击右侧 **Run workflow** → 绿色确认按钮。
   - 等待约 1—2 分钟运行完成，微信「方糖」服务号即会收到今日高清日签图文提醒，点开后长按图片即可直接转发。

## 二、日常运行说明

- **推送时间**：定时规则已设为 `20 0 * * *`（北京时间 08:20 触发，含渲染和部署约 **08:25—08:35** 送达；GitHub 免费定时队列偶尔有数分钟浮动，属正常现象）。
- **无电脑依赖**：所有生图与推送均在云端完成，电脑关机也照常准点推送。
- **防休眠机制**：每次运行仅更新 20 字节的 `daily/heartbeat.txt`，图片不进 Git 提交历史，仓库长期保持轻巧且不会触发 60 天自动停跑。
- **后续扩充或改样式**：修改 `knowledge_base_V1.json` 或模板后，在本地运行 `底稿/build_V1.ps1`，将更新后的 `index.html` 推回 GitHub 即可，网页端与每日微信推送图片自动保持完全一致。
