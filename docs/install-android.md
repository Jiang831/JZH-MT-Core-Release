# Android ARM64 安装与升级

1. [下载完整 APK](https://github.com/Jiang831/Mihomo-Tailscale-Core/releases/download/v1.0.1/ClashMeta-T-2.11.38-arm64-v8a.apk)，按[发行校验值](releases/v1.0.1/SHA256SUMS.txt)核对 SHA-256。
2. 打开 APK，按 Android 系统提示完成安装。包名为 `com.jiang831.cmtfa`。已安装且证书匹配的 ClashMeta-T 可以覆盖升级并保留用户配置。
3. 打开 ClashMeta-T，在「配置」中从文件、URL 或二维码导入。扫码需要相机权限，图像在手机本地识别。
4. 选择配置并启动。按 Android 提示授权 VPN。首次加入 Tailnet 时，在本机完成认证。若是覆盖升级，先检查原有设备是否在同一个 Tailnet 恢复在线。

Android 14 的 MIX 4 已实测覆盖升级、扫码及保存。版本范围见[发行资料](releases/v1.0.1/README.md)。

2.11.37（版本代码 211037）到已发行的 ARM64 2.11.38（211038）沿用同一包名和签名证书。实机测试保留了应用数据。升级时保留原订阅与状态目录。如果系统提示签名不匹配、原配置不见了或要求重新加入 Tailnet，先停止并核对，保留旧 APK 和现有应用数据。安装证书匹配仅证明 Android 允许覆盖，Tailnet 是否沿用还需对照原节点 ID 和状态目录。

## English

Download and verify the ARM64 APK, then open it with the Android package installer. An existing ClashMeta-T installation under the same certificate can be upgraded in place. Use Profiles to import a file, URL, or QR code. Grant camera access for QR import and VPN permission when starting a tunnel. Keep the existing application's data during the upgrade and check that the original Tailnet device returns online. If Android reports a signature mismatch or the app asks to join again, stop and check the existing profile and state directory.
