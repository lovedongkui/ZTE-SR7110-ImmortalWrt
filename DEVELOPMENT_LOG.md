# ZTE ZXSLC SR7110（晴天 BE5100 Pro+）ImmortalWrt 移植开发日志

> **维护说明**：本仓库已完成硬件全功能适配与关键 Bug 修复，现进入归档状态，不再主动维护；欢迎任意开发者 Fork 后自行维护、迭代或向上游提交 PR。
>
> **免责声明**：本固件仅在作者自有设备上测试通过。同一型号设备可能因生产批次不同存在硬件差异（尤其是 Wi-Fi、PHY 与闪存），刷机前请务必完整备份原厂所有分区（尤其是 `tags` 与 `wifi` 校准分区）并提前验证 TTL 串口，刷机风险自负。

---

## 一、硬件规格与端口映射

| 项目 | 规格与驱动映射 |
|---|---|
| SoC | ZTE ZX279133（双核 ARM Cortex-A53 @ 1.0 GHz） |
| 内存 / 闪存 | 512 MiB DDR3 @ 1866 Mbps / 128 MiB Foresee SPI-NAND（128 KiB eraseblock） |
| 双系统槽位 | Slot 0（`0x800000`）/ Slot 1（`0x3500000`），共享 `Plugin`（JFFS2 `.owrt`）overlay |
| 2.5G WAN | `XMAC1` (`hw_port=6`) + `pon_serdes` (`16000000.phy`) + `xpcs1` (`1b000000`) + `ZX279051 @ 14f02000.mdio:01` |
| 2.5G LAN1 | `XMAC0` (`hw_port=5`) + `uni_serdes` (`16100000.phy`) + `xpcs0` (`1a000000`) + `ZX279051 @ 14f01000.mdio:01` |
| 1G LAN2 | `SMAC1` (`hw_port=2`) + 内置 GEPHY `14f01000.mdio:0b` |
| 1G LAN3 | `SMAC2` (`hw_port=3`) + 内置 GEPHY `14f01000.mdio:0c` |
| Wi-Fi 7 | MediaTek MT7992（PCIe Gen3 x2，2.4G + 5G 双频，7680 B EEPROM） |
| 按键 / 温感 | 重置按键 `gpio0 0`（长按 10 秒恢复出厂）/ `zx279133-pvt` |

---

## 二、开发与适配时间线

### 阶段 1：基线选型与编译环境（2026-12-10 ~ 2026-12-11）
- 基于上游 [fxfall/ZWRT](https://github.com/fxfall/ZWRT) 的 **`master` 分支（commit `7e5ef9dd`）**，构建 Ubuntu 24.04 Docker 编译镜像 `zwrt-builder`（见 `zwrt-overlay/Dockerfile.zwrt`）。
- 注意：上游默认分支已迁移至 `next`，复现编译时需显式检出 `master`（`7e5ef9dd`）并执行 `./scripts/feeds update -a && ./scripts/feeds install -a`。

### 阶段 2：双槽固件打包与共享 Overlay（v1 ~ v5）
- 编写 `target/linux/zte/mkfw/sr7110-mkfw.py`，实现 SR7110 双槽固件打包并包含 U-Boot 内存窗口补丁。
- 适配 `zte-fwslot`、`luci-app-zte-fwslot`、`platform.sh` 与 `210-soc-zx279133-boot-slots.patch`，支持原厂 Telnet 首次写入备用槽位及 ImmortalWrt 内原生双槽 `sysupgrade`（开机扫描双槽固件头，自动启动 `serial` 更大的有效槽位）。
- 在 `package/system/fstools/patches/200-shared-volume-overlay.patch` 与 `05_zte_ubi_overlay_prepare` 中加入 `zte,zx279133-sr7110` 支持，使 `Plugin` 分区正确挂载为 `/overlay/.owrt` 共享 overlay。
- v5 阶段成功进入 ImmortalWrt 25.12 + Linux 7.3.8 控制台，SPI-NAND、真实 MAC 与基础 `br-lan` 启动正常。

### 阶段 3：双 2.5G 与千兆直连网口收敛（v6 ~ v15）
- **1G 口（LAN2/LAN3）**：确认旧 `.config` 未启用 `kmod-zte-direct-ge` 导致直连千兆口未注册，显式启用 `CONFIG_PACKAGE_kmod-zte-direct-ge=y` 后恢复正常。
- **双 2.5G 口（WAN/LAN1）**：编写 `735-net-zx279133-sr7110-dual-2g5.patch`：
  - 同时驱动 `XMAC1`（主 XMAC，`wan`，`hw_port=6`，走上游 `phylink + dw-xpcs`）与 `XMAC0`（副 XMAC，`lan1`，`hw_port=5`）；
  - 补齐 `XMAC0` 的 SGMII in-band AN、`DIG_CTRL1` 与 `uni_serdes` 重武装逻辑；
  - 修复 `zx279133-np.c` 与 `zx279133-idm.c` 中 `hw_port 5/6` 的转发与收发包问题；
  - 修复 `02_network` 漏扫 `port@4` 导致恢复出厂后漏掉 `lan1` 的问题。

### 阶段 4：MT7992 Wi-Fi 7 点亮与实机验收（2026-12-13）
- 在 `242-pci-zx279133-pcie.patch` 中加入 SR7110 的 5 路 `vendor-power-gpios` 上电时序（`gpio1.2 -> 3ms -> gpio2.5 -> 3ms -> gpio0.7 -> 18ms -> gpio0.8 -> 500ms -> gpio2.6`），在 DTS 中配置 40 MHz 参考时钟与 `sr7110-mt7992-eeprom.bin`，搭配 `kmod-mt7992-firmware` 与 `kmod-mt7992-23-firmware` 驱动双频 Wi-Fi 7。
- 实机验收：`wan` 2500Mb/s、`lan1` 2500Mb/s、`lan3` 1000Mb/s、PPPoE IPv4/IPv6 双栈、Wi-Fi 7 双频、双槽切换均工作正常，整机负载与温度表现稳定。

### 阶段 5：流量统计固化、概览实时速率修复与归档收官（2026-12-16 ~ 2026-12-20）
- **累积流量统计**：在 `target/linux/zte/image/routers.mk` 的 `zte_zxslc-sr7110` `DEVICE_PACKAGES` 中加入 `nlbwmon`、`luci-app-nlbwmon`、`luci-i18n-nlbwmon-zh-cn`、`luci-lib-chartjs` 并固化进镜像（可在 **服务 → 带宽监控** 查看，不依赖 `flow_offloading`）。
- **概览页实时速率条（`zwrt-overlay/luci-patches/30_network.js`）**：
  - 移除 `render()` 内与 `status/index.js` 原生 5 秒轮询冲突的重复 `poll.add`；
  - 在 `.cbi-progressbar` 右侧增加实时 `Kbps / Mbps` 文本显示（不再依赖鼠标悬停）。
  - 确认直接打入 `feeds/luci/modules/luci-mod-status/htdocs/luci-static/resources/view/status/include/30_network.js`，避免与 `base-files` 产生 `apk` 文件冲突。
- **在线主机速率列说明**：确认 `tools/clienttraffic.js` 与 `luci.client-traffic` 已由 `fxfall/luci` feed（`luci-mod-status` + `rpcd-mod-luci`）原生提供，无缺失文件。由于该接口仅统计内核 `flowtable` 卸载流量，当旁路由场景关闭 `flow_offloading=0` / `flow_offloading_hw=0` 时，在线主机表格中的每台设备实时速率列与加速总流量列显示 `-` 属于上游机制限制。
- **界面主题与最终校验**：回归默认 `luci-theme-bootstrap` 主题（移除 `luci-theme-design`）；干净全量重编并核验 `.manifest` 包含全部关键驱动与包（`kmod-mt7992-firmware`、`kmod-mt7992-23-firmware`、`zte-sr1010-shared-overlay`、`luci-app-zte-fwslot`、`nlbwmon`、`luci-app-nlbwmon`、`luci-i18n-nlbwmon-zh-cn`、`luci-lib-chartjs`、`rpcd-mod-luci`）。
- **稳定性验证**：实机双槽升级后检查持久化日志，无 `panic`、`oops`、`OOM`、`segfault` 或 SerDes / XMAC / MT7992 异常，随后关闭持久化日志与临时定时重启任务，项目正式进入归档状态。

### 阶段 6：社区反馈 2.5G 网口兼容性修复（2026-12-29）
- **修复 `lan1`（`XMAC0`）`2500BASE-X ↔ SGMII`（1G/100M）切换缺陷**（`735-net-zx279133-sr7110-dual-2g5.patch`）：
  - 对齐上游主 XMAC（`zx279133_xpcs_sgmii_quirk()`）：切换前清除 `BMCR_ANENABLE`、`AN_INTR_EN`、`SGMII_LINK_STS`、`MAC_AUTO_SW` 及 `VEND2`/`MDIO_MMD_PCS` 两侧的 `2G5_EN` 与 `SPEED_SEL`；
  - `SGMII` 模式下清除 `VR_XS_PCS_XAUI_CTRL` `BIT(0)` 并设置 `SR_MII_SPEED_MASK = BIT(6)` 与 `FULLDPLX`；
  - 在 `LOW_POWER` 复位脉冲前后增加 `PSEQ == Power_Good (4)` 状态轮询，替代固定 `usleep_range`；
  - `SGMII`（1G/100M）模式下改为上游验证的 AN-disabled 路径（移除 `AN_INTR_EN`、`MAC_AUTO_SW` 与 `BMCR_ANENABLE`）。
- **补充 `240-phy-zx279133-serdes.patch` PLL 告警放行**：当 `pon_serdes` PLL 状态位未及时置位时记录 `status` 并放行（跳过易超时的 `CDR` 校验），避免冷启动或空载时 `wan` SerDes 报错退出。
- **清理 DTS 过时注释**：修正 `zx279133-sr7110.dts` 头部描述与实际 `XMAC1 (wan)` / `XMAC0 (lan1)` 映射一致。
- **说明**：上述修复已针对仓库标准固件重编并推送；硬件批次若采用不同 2.5G PHY 型号或 MDIO 地址仍需按实际 `dmesg` 调整 DTS。

---

## 三、最终固件信息

- 文件：`firmware/sr7110-immortalwrt-25.12-sysupgrade.bin`
- SHA-256：`b2497f7ef29a3de5995ced17753aba0a4848657fcfd48bb1f010fdc769de3988`
- 编译基线：`fxfall/ZWRT`（`master` @ `7e5ef9dd`）+ `zwrt-overlay/` + `zwrt-overlay/luci-patches/30_network.js`

---

## 四、致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT)
- [GaoYuCan/sr7100-openwrt](https://github.com/GaoYuCan/sr7100-openwrt)
