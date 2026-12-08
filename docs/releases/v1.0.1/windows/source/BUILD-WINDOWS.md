# Windows 构建与维护

Windows 客户端为 Clash Verge Rev 2.5.10，定制核心为 `v1.19.34-JZH-MT.1`。完整构建来源、核心 Build ID、各组件 SHA-256 和实际验收范围见当前发行的 `release-manifest.json` 与 `distribution-provenance.json`。

## 对应源码

- `Clash-Verge-Rev-JZH-MT-2.5.10-r13-x64-source-inputs.zip` 包含固定版本的 Clash Verge Rev、Windows 服务源码、精确 Mihomo 插件归档、补丁、打包脚本和规则数据的对应源码。
- `mihomo-pinned-source.zip` 为固定提交的 Mihomo 上游源码。`candidate-source-inputs.zip` 提供该版本的定制补丁、依赖锁和公共核心构建输入。
- `windows-amd64-sbom.cdx.json` 记录完整安装器的文件与依赖。`THIRD-PARTY-NOTICES.md` 和随附的归档提供版权与许可资料。

## 复现步骤

1. 复算本次发行的 `SHA256SUMS.txt`。在独立构建目录解包对应源码，保留原有缓存和已发行资产。
2. 按定制源码包内的公共构建入口检查锁定的 Mihomo 上游版本并应用补丁。Windows 内核使用 Go 1.26.11，目标为 `windows/amd64`，启用 `with_gvisor`，依赖以 `candidate.mod` 和 `candidate.sum` 为准。发行版本链接参数及校验逻辑见 `mihomo/build_windows_candidate.py`。
3. 用相同 Go 版本重建回退内核。以 Mihomo v1.19.34 上游源码为输入，使用相同的安全依赖锁，按 `desktop/build_windows_rollback.py` 中的选项生成并检查回退版本。
4. 使用 `desktop/service-pair/prepare_windows_service_pair.ps1` 准备桌面和服务源码，按同目录 `windows-service-pair.yml` 的目标、特性和 Cargo 锁进行 MSVC 构建。桌面与服务同时锁定 IPC 2.8.2。运行 `desktop/bundle_windows_distribution.py` 装配配套 Tauri 安装器。规则数据来源及转换程序在 `desktop` 和 `rules` 目录。

5. 使用 `installer/setup.nsi` 与 `installer/build_installer.py` 中的装配规则生成外层安装器。对照两个安装层、应用程序和服务二进制的实际摘要。NSIS 安装器的时间戳和工具元数据可能随装配而异，正式发行资产以发行清单的摘要为准。
6. 在隔离环境运行受影响的生命周期和运行验收。保存证据后生成新的发行候选。通过分发审查后再创建 Release 草稿。

## Updating

Check the pinned Clash Verge Rev, Mihomo, and Tailscale sources independently. Use the corresponding source bundle as the reference for build flags, security patches, service binaries, and rule data. Changes to a shipped component need scoped regression evidence and a new release manifest. Keep private profiles, device state, test network logs, and signing credentials in local storage.
