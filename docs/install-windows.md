# Windows 安装与更新

1. 在 GitHub Releases 选择标明 Windows x64 的完整安装包。将 PowerShell `Get-FileHash -Algorithm SHA256` 的结果与该版本校验表核对。
2. 运行安装程序。如安装器发现正在运行的 Clash Verge，按提示保存工作并退出。完成安装后，从开始菜单打开 **Clash Verge JZH-MT**。
3. 在设置页核对当前客户端及 JZH-MT 内核版本。在订阅页导入自己的配置，按需启用系统代理或 TUN。首次安装服务时按 Windows 提示授权。
4. 使用 Tailnet 功能时，每台设备独立认证。配置由订阅或脚本生成时，多个独立节点需要不同的状态目录，同一节点的入站和出站使用约定的共享身份。可先导入基本示例检查 YAML 和本地代理。 [基本 YAML 示例](../examples/basic.yaml)

## 更新、修复与回退

使用发行清单列出的客户端和核心组合。安装新的 JZH-MT 安装包前，核对其兼容版本和校验值。出现核心摘要不符或更新覆盖时，先从开始菜单打开 **Clash Verge JZH-MT 维护** 读取检查结果，再按提示修复。若报告客户端版本不兼容，请查看对应发行说明，等维护者审核该组合后再升级。

全新安装的交付包省略了原版附带的可选 UWP 回环工具。该工具是独立程序，常规代理、TUN 以及 Tailnet 转发按照各自的验收范围提供。

国家、ASN 和 GeoIP 规则数据来自 DB-IP Lite，由 CC BY 4.0 授权。域名规则来自 MIT 许可的 v2fly Domain List Community。使用第三方规则集专有分类的配置可以继续指定自己的规则数据源。数据版本以发行清单为准。 [DB-IP](https://db-ip.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [GeoSite](https://github.com/v2fly/domain-list-community)

如需恢复上游核心，先从托盘退出客户端，然后在 Windows **已安装的应用** 中卸载 **Clash Verge JZH-MT 核心组件**。回退版本为使用安全依赖重建的原版 Mihomo，版本标识为 `v1.19.34-UPSTREAM-SECURITY.1`。原有订阅和配置由客户端独立管理。报告故障时可提交版本、Build ID 和脱敏错误信息。

## English

Download the Windows x64 desktop installer from Releases and compare its SHA-256 with the selected release. Run Setup, close any existing Clash Verge instance when asked, then open **Clash Verge JZH-MT** from Start. Verify the core under Settings and import your own configuration. Grant Windows service permissions if you use TUN and authenticate each Tailnet device separately.

Use the client and core combinations listed in the release manifest. Open the maintenance shortcut to inspect or repair a changed core. To restore the upstream core, exit the desktop client and remove the JZH-MT core component from Windows Installed apps.

Fresh installations omit the optional UWP loopback utility bundled by the upstream client.

The rollback restores upstream Mihomo rebuilt with reviewed Go dependencies, identified as `v1.19.34-UPSTREAM-SECURITY.1`. IP Geolocation by DB-IP. The bundled country, ASN, and GeoIP data uses DB-IP Lite under CC BY 4.0. GeoSite comes from the MIT-licensed v2fly Domain List Community. Check the release manifest for exact dataset versions. [DB-IP](https://db-ip.com) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [GeoSite](https://github.com/v2fly/domain-list-community)
