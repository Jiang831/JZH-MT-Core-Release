# Android ARM64 安装与升级

1. [下载完整 APK](https://github.com/Jiang831/JZH-MT-Core-Release/releases/download/v1.0.0/ClashMeta-T-2.11.38-arm64-v8a.apk)，按[发行校验值](releases/v1.0.0/SHA256SUMS.txt)核对 SHA-256。
2. 打开 APK，按 Android 系统提示完成安装。包名为 `com.jiang831.cmtfa`。已安装且证书匹配的 ClashMeta-T 可以覆盖升级并保留用户配置。
3. 打开 ClashMeta-T，在「配置」中从文件、URL 或二维码导入。扫码需要相机权限，图像在手机本地识别。
4. 选择配置并启动。按 Android 提示授权 VPN。若配置启用了 Tailnet，请在本机完成认证。

Android 14 的 MIX 4 已实测覆盖升级、扫码及保存。版本范围见[发行资料](releases/v1.0.0/README.md)。

## English

Download and verify the ARM64 APK, then open it with the Android package installer. An existing ClashMeta-T installation under the same certificate can be upgraded in place. Use Profiles to import a file, URL, or QR code. Grant camera access for QR import and VPN permission when starting a tunnel.
