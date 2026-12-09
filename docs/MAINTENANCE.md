# 检查上游与发版

当前发行的版本、源码提交和文件 SHA-256 以各发行标签下的 `docs/releases/<tag>/release-manifest.json` 为准。程序放在同一条 Release。对应源码、构建配方、许可证、软件物料清单、验收资料和校验值放在仓库的版本目录。

## 检查更新

在仓库的 **Actions → Check reviewed upstream versions → Run workflow** 运行只读检查。也可以在仓库根目录运行 `python scripts/check-upstreams.py --report upstream-report.json`。`upstream-lock.json` 保存已审核的上游参照。检查分别报告 Windows 的 Clash Verge Rev 与服务组件、Android 的 ClashMetaForAndroid、共享 Mihomo、MetaCubeX Tailscale fork 及官方 Tailscale 安全参照。查看 `REVIEW_REQUIRED` 行的提交、变更文件和影响范围，再决定是否更新锁。

| 变更 | 构建与验收 |
| --- | --- |
| Windows 客户端或服务 | 重建 Windows 安装器，验证升级、实际加载的定制核心及受影响的服务功能。 |
| Android 客户端 | 重建 APK，使用原证书签名。验证覆盖升级、数据保留和受影响的功能。 |
| Mihomo 或内嵌 Tailscale | 用同一锁重建受影响平台及独立核心。按变更范围补验运行、兼容性及网络。 |
| 官方 Tailscale 安全参照 | 先判断公告是否影响内嵌 fork，再选上游更新或必要回补。 |
| 新平台或架构 | 先生成对应安装交付物和验收证据，再将该产物加入统一发行清单。Linux 暂缓。 |

未受影响的产物可以沿用已验收的字节和 SHA-256。客户端与核心的构建配方见[当前版本资料](releases/v1.0.1/README.md)。工作区内的统一构建入口仍负责补丁、缓存及原生上游替代门禁。

## 保留已加入的 Tailscale 设备

核心、客户端和服务升级及回退，都应按 [Tailnet 身份验收](TAILNET-UPGRADE.md) 检查。缺少同一节点的升级和回退记录，或出现重复设备及重新认证提示时，候选留在测试阶段。沿用的发行附件仍使用原 SHA-256。

## 发版附件与版本资料

在发布说明顶部按以下顺序提供三个直接下载链接。GitHub Release 的手动上传附件为这三个成品。

1. **Android**，ClashMeta-T ARM64 APK。
2. **Windows**，ClashVerge-T x64 安装包。
3. **独立核心**，Windows x64 版本。

把对应源码、构建说明、安装与回退指南、许可证、发行清单和 `SHA256SUMS.txt` 集中放在 `docs/releases/<tag>/`。发布说明在三个下载入口下放一个 **版本资料** 链接，指向同一发行标签下的 `docs/releases/<tag>/README.md`。资料索引内再列出源码和校验文件。

发布前核对草稿里项目上传的附件恰好三个。确认三个直接下载链接和版本资料链接都能访问。GitHub 自动生成的仓库源码快照和发布证明由平台展示。此规范从 v1.0.2 之后的发行开始采用。

## 生成下一版草稿

1. 用新的版本目录记录批准的产物及支持资料，更新发行清单和 `SHA256SUMS.txt`。写入产物的版本、Build ID、SHA-256 和实际验收证据。用与该目录对应的新标签标记经审核的源码提交。
2. 按上面的规范准备三件成品和版本资料。以下以 `release-intake` 和 `v1.0.3` 为例，命令核对交付文件、标签内资料和远端提交，再创建 GitHub 草稿。

```powershell
python scripts/verify-release-intake.py release-intake v1.0.3 Jiang831/Mihomo-Tailscale-Core --records docs/releases/v1.0.3 --grouped --create-draft
```

仅做本地预检时省略 `--create-draft`。生成草稿后复核 GitHub 上的文件摘要，确认发行后，用匿名下载验证最终文件。每个已公开版本的标签及附件都固定。

## 定时检查与手动发版

私有开发仓库每天北京时间 09:23 检查六条上游并按提交去重。发现新版本时创建私有 Issue，由维护者决定是否整合、构建和验收。

公开仓库的 **Actions → Verify a reviewed release** 可对指定标签运行只读预检。它检查标签、发行资料及下载 SHA-256。候选通过验收后，使用上面的命令建立正式草稿，核对附件后手动发布，再匿名下载安装包核对 SHA-256。最后更新仓库首页的下载入口。
