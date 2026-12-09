# 升级时保留已加入的 Tailscale 设备

适用于后续 Windows、Android 和旁路由版本的核心更新、换壳、上游整合、覆盖安装和回退。日常核心升级应使原有设备继续在同一 Tailnet 上工作。现用独立 Tailscale 客户端及其系统服务与 Mihomo 内嵌的 Tailscale 节点分别记录，核心安装流程不得注销、重装或改写独立 Tailscale 服务的状态。

## 升级前核对

- 记录已有设备的稳定节点 ID、Tailnet、设备名、MagicDNS 名称、Tailnet IPv4/IPv6、ACL 标签和已批准路由。保留当前使用的 `hostname`、`control-url`、认证方式与临时节点设置。
- 检查出站与入站实际使用的 `state-dir`、核心数据目录、运行账号和目录权限。相对 `state-dir` 以当前核心的数据目录为准，Windows 使用客户端传给核心的 `-d` 路径。新账号、普通模式与系统服务之间的切换、应用标识或容器挂载变化都可能使同一份 YAML 指向另一份状态。
- 保留状态目录及 `tailscaled.state`。备份时先停止持有该状态的进程，在同一设备上保留受保护的本地备份和原权限。禁止同时启动两份核心共用状态。状态文件、auth key、API secret 和真实设备凭据不进安装包、日志、测试回执或公开仓库。
- 保留现有入站和出站的配对、TCP/UDP 转发、ACL、标签、子网路由和相关权限。核心替换阶段检查配置及状态文件没有被安装程序改写。启动以后状态可以正常更新，身份是否保持以实际节点 ID 和访问结果为准。

## 验收与回退

1. 用已经授权的测试节点建立升级前基线。记录实际运行的核心版本和哈希、状态上下文及同一台已授权对端看到的设备记录。现有的 开发工作区的对端见证工具 可用于局域网对端观察，比较时同一轮测试继续使用原观察节点和同一 `identity_nonce`。
2. 退出旧版本并确认核心已停止，按正常升级入口启动新版本。验证原节点恢复在线，稳定节点 ID、设备名、地址、标签和原有访问能力都保留。确认没有新增同名设备、弹出重新加入提示或自动提交认证。检查原 TCP/UDP 转发和 ACL 行为。
3. 停止新版本后按原回退入口恢复旧版本，通过同一份状态再次确认同一节点恢复在线。确认回退后不会产生重复设备。若状态格式升级不向后兼容，先在隔离环境验证保留旧身份的迁移与恢复方案，再安排用户升级。
4. 将真实三阶段回执与核心哈希一起归档。`scripts/check-tailnet-upgrade.py` 核对回执中的一致性。没完成实机观察、发现节点或配置变化，或出现需要重新加入的提示，正式发布门禁保持关闭。证据比对脚本、离线文件测试和订阅解析成功都不能替代实机身份验收。

若控制面明确报告节点已撤销、设备密钥已过期，或者状态确实无法迁移，先停在可回退的版本，说明原因、影响和回退条件，得到用户确认后再做必要的认证或设置。普通断线、运行账号变化、目录权限或相对路径解析错误先按原状态排查。入网 auth key 的到期与已加入设备的节点密钥到期分别判断。[Tailscale auth key 说明](https://tailscale.com/docs/features/access-control/auth-keys) · [Tailscale 节点密钥到期说明](https://tailscale.com/docs/features/access-control/key-expiry)

## 回执字段

`before`、`upgraded`、`rolled_back` 各填实际运行的 `core_sha256`、同轮对端见证的 `identity_sha256`、`state_context_sha256`、`network_config_sha256` 和 `tailnet_addresses_sha256`。后三项分别使用本地核验过的状态上下文、非秘密网络设置和规范化排序后的地址生成摘要。状态上下文包含真实数据根目录、`state-dir` 解析结果、运行账号及访问权限；网络设置包含设备名、Tailnet/控制面、认证方式、临时节点设置、转发、标签、ACL 和已批准路由。比较项不包含私钥、auth key、真实状态内容或会正常变化的会话数据。

每阶段实机记录 `online`、`forwarding_ok`、`acl_ok`、`duplicate_device`、`reauth_required`。前三项应为 `true`，后两项应为 `false`。候选核心与基线核心允许相同，例如只升级壳或服务时。调用命令如下。

```text
python scripts/check-tailnet-upgrade.py <回执.json> --previous-core <旧核心SHA256> --candidate-core <新核心SHA256>
```
