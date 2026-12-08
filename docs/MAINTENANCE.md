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

## 生成下一版草稿

1. 用新的版本目录记录批准的产物及支持资料，更新发行清单和 `SHA256SUMS.txt`。写入产物的版本、Build ID、SHA-256 和实际验收证据。用与该目录对应的新标签标记经审核的源码提交。
2. 把清单中的完整程序放入同一个上传目录。以下命令以 `release-intake` 和 `v1.0.2` 为例，核对每个文件、标签内资料和远端提交，并创建只包含这些程序的 GitHub 草稿。

```powershell
python scripts/verify-release-intake.py release-intake v1.0.2 Jiang831/JZH-MT-Core-Release --records docs/releases/v1.0.2 --grouped --create-draft
```

仅做本地预检时省略 `--create-draft`。生成草稿后复核 GitHub 上的文件摘要，确认发行后，用匿名下载验证最终文件。每个已公开版本的标签及附件都固定。

## 云端检查与正式发行

私有开发 Actions 负责每天的上游检查及更新去重。发生新变更时建立私有维护 Issue，经配置的 Codex 生成候选补丁和构建配方，Windows 或 Ubuntu 构建作业按配方执行。候选构建产物与报告保存在私有 Actions。验收门禁继续以实际设备回执和对应下载摘要为准。

当前正式版可在 **Actions → Verify or publish a reviewed release** 中填稳定标签做只读校验。新版本先完成签名、分发审查、对应平台验收和版本资料，再使用上面的分组预检创建草稿。确认准备完整时，可给创建草稿的命令追加 `--publish-reviewed`，它会触发 GitHub 重新核对标签、草稿附件、审核资料及不可变发行设置。发布后会匿名完整下载全部文件核验摘要，并将首页快进到该标签的已审核提交。新标签中的中英文 README 应包含该版本的完整下载地址。

首次使用 GitHub 的自动正式发布前，将只读的发行仓库 Administration 令牌存为 Actions Secret `JZH_RELEASE_SETTINGS_TOKEN`。仅用于查询不可变设置。发布步骤通过 GitHub Actions 自带的仓库令牌执行。
