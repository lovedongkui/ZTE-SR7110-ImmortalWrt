# ZTE ZXSLC SR7110（晴天 BE5100 Pro+）ImmortalWrt 适配

> **维护说明**：本仓库已完成硬件全功能适配与关键 Bug 修复，现进入归档状态，不再主动维护；欢迎任意开发者 Fork 后自行维护、迭代或向上游提交 PR。
>
> **免责声明**：本固件仅在作者自有设备上测试通过。同一型号设备可能因生产批次不同存在硬件差异（尤其是 Wi-Fi、PHY 与闪存），刷机前请务必完整备份原厂所有分区（尤其是 `tags` 与 `wifi` 校准分区）并提前验证 TTL 串口，刷机风险自负。

基于上游 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（ImmortalWrt 25.12 + Linux 7.3.8）完成的中兴 **ZXSLC SR7110（晴天 BE5100 Pro+，板型 `E3710P` / `product_vid=4`）** 开源内核与固件适配。完整移植过程与版本变更见 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)。

## 硬件规格与适配状态

| 项目 | 硬件规格 | 适配状态 |
|---|---|---|
| SoC | ZTE ZX279133（双核 Cortex-A53 @ 1.0 GHz） | ✅ 正常 |
| 内存 / 闪存 | 512 MiB DDR3 / 128 MiB Foresee SPI-NAND（双系统槽位） | ✅ 正常 |
| 2.5G WAN | `XMAC1` (`hw_port=6`) + `pon_serdes` + `xpcs1` + `ZX279051 @ mdio1:01` | ✅ 2.5G / 1G / PPPoE 双栈实测通过 |
| 2.5G LAN1 | `XMAC0` (`hw_port=5`) + `uni_serdes` + `xpcs0` + `ZX279051 @ mdio0:01` | ✅ 2.5G / 1G 实测通过 |
| 1G LAN2 / LAN3 | `SMAC1` (`hw_port=2`, `mdio0:0b`) + `SMAC2` (`hw_port=3`, `mdio0:0c`) | ✅ 实测通过 |
| Wi-Fi 7 | MediaTek MT7992（PCIe Gen3 x2，2.4G + 5G 双频） | ✅ `mt76` 驱动 + 7680B EEPROM 实测通过 |
| 双槽位切换 | `zte-fwslot` + `sysupgrade`（Slot 0 `0x800000` / Slot 1 `0x3500000`） | ✅ 原生双槽无缝升级 / 回滚 |
| 流量总数统计 | `nlbwmon` + `luci-app-nlbwmon`（含中文语言包与 `chartjs`） | ✅ 已加入源码配置 |
| 概览实时速率条 | `30_network.js`（每 3 秒通过 `ubus network.device status` 刷新 WAN 收发速率） | ✅ 已修复缓存不动问题 |
| 重置按键 | `gpio0 0`（长按 10 秒恢复出厂） | ✅ 实测通过 |
| 温度传感器 | `zx279133-pvt` (`/sys/class/thermal/thermal_zone0/temp`) | ✅ 实测通过 |

> ⚠️ **兼容性提醒**：不同批次的机器可能物料不一样，本固件只在作者自己的机器上完美测试成功，刷机后建议观察一段时间。若遇到 2.5G 网口异常，请在 SSH 中执行以下命令并反馈输出：
> ```sh
> ip -br link; dmesg | grep -iE '279051|serdes|xpcs|xmac|mdio|eth|link' | tail -n 30
> ```

## 仓库目录结构

- `firmware/`：编译好的 `sysupgrade` 成品固件及 `SHA256SUMS`（含中文 LuCI 界面）
- `zwrt-overlay/`：面向 `fxfall/ZWRT`（基于 commit `7e5ef9d`）的完整适配补丁与新增文件
  - `zwrt-sr7110-modified.patch`：对上游已有文件的修改（`zte-fwslot`、`platform.sh`、`02_network`、`routers.mk`（已加入 `nlbwmon` 流量总数统计）、`image/Makefile` 等）
  - `luci-patches/30_network.js`：修复状态概览页实时速率条轮询不刷新的补丁（改用 `network.device status` 实时读取字节计数）
  - `target/linux/zte/files/arch/arm64/boot/dts/zte/zx279133-sr7110.dts`：SR7110 设备树
  - `target/linux/zte/patches-7.3/735-net-zx279133-sr7110-dual-2g5.patch`：ZX279133 双 2.5G `XMAC0 + XMAC1` 并发支持补丁
  - `target/linux/zte/mkfw/sr7110-mkfw.py`：SR7110 双槽固件打包与 U-Boot 内存窗口补丁脚本
  - `Dockerfile.zwrt`：Ubuntu 24.04 编译环境镜像定义
- `tools/`：
  - `config_sr7110_telnet_clean.bin`：通用开启 Telnet 配置包（导入后 Web 后台 `admin/admin`，Telnet `root` / `abc123!@#`）
  - `zte-fwslot-sr7110`：静态编译的原厂系统兼容刷机工具（用于原厂 Telnet 首次刷入备用槽位）
  - `uart.py`：零依赖 Python 串口终端脚本（TTL 救砖用，115200 8N1）

## 快速刷机说明

> ⚠️ **刷机前务必备份原厂 `mtd1`~`mtd10`（尤其是 `mtd2 tags` 和 `mtd3 wifi`）！**

### 0. 开启原厂永久 Root Telnet（无拆机）
1. 登录 SR7110 原厂 Web 管理后台（默认 `http://192.168.5.1`），进入 **路由设置 → 恢复备份配置**，上传 `tools/config_sr7110_telnet_clean.bin` 并等待重启。
2. 重启后：
   - 原厂 Web 后台默认密码为 `admin`（Wi-Fi 默认 `ZTE-BE5100` / `ZTE-BE5100-5G`，密码 `12345678`）；
   - 使用任意终端（Windows 可用 PowerShell `telnet` / PuTTY / MobaXterm，Linux/macOS 直接 `telnet`）连接 `192.168.5.1` 端口 `23`：账号 `root`，密码 `abc123!@#`。

### 1. 首次从原厂系统刷入（通过原厂 Telnet）
在电脑的仓库目录下启动临时 HTTP 服务（如 `python3 -m http.server 8000`），然后在路由器 Telnet 中下载 `tools/zte-fwslot-sr7110` 和 `firmware/sr7110-immortalwrt-25.12-sysupgrade.bin` 到 `/tmp/` 后执行：
```sh
chmod +x /tmp/zte-fwslot-sr7110
/tmp/zte-fwslot-sr7110 info
/tmp/zte-fwslot-sr7110 write /tmp/sr7110-immortalwrt-25.12-sysupgrade.bin
reboot
```
**双槽位启动机制说明**：SR7110 的 U-Boot 并非固定从 A 槽或 B 槽启动，而是开机时同时读取 Slot 0（A 槽 `0x800000`）与 Slot 1（B 槽 `0x3500000`）的固件头，**自动启动 `serial` 序号更大的有效槽位**。`zte-fwslot write` 和 `sysupgrade` 都会自动写入当前未运行的备用槽位，并将其 `serial` 设为 `当前最大 serial + 1`，因此无论新固件写入 A 槽还是 B 槽，重启后都会自动从新槽位启动；原系统保留在另一槽位作为备份。

### 2. 已在 ImmortalWrt 内在线升级
直接在 LuCI 网页 **系统 → 备份与升级 → 刷写新固件** 上传 `.bin`（勾选「保留配置」），或在 SSH 执行：
```sh
sysupgrade /tmp/sr7110-immortalwrt-25.12-sysupgrade.bin
```

> ⚠️ **双槽防呆必读（非常重要）**：
> - `zte-fwslot write` 与 `sysupgrade` **每次都会覆盖另一个槽位**！如果你从原厂首次刷入 ImmortalWrt 后，**再次连续刷入第二遍固件，原厂备份槽位就会被彻底覆盖**，双槽内将不再有原厂系统。
> - 每次升级前先执行 `zte-fwslot info` 看清两个槽位分别是什么版本；**新槽位未经充分验证稳定前，切勿再次执行第二次刷写**。
> - 遇到小问题（如某个网口协商异常）请先换网口/查日志，不要盲目反复刷写双槽。

### 3. 旁路由用户注意
如内网接有旁路由（单臂非对称路由），建议在 **网络 → 防火墙** 中关闭「软件流量分载」与「硬件流量分载」（`flow_offloading=0`、`flow_offloading_hw=0`），避免 NPU 硬件流卸载导致非对称回包被丢弃。

> **说明**：关闭软件/硬件流量分载后，内核 `flowtable` 为空，状态概览页「在线主机」表格中的每台设备实时速率和加速总流量（`luci.client-traffic`）会显示为 `-`（属于上游机制限制，非固件故障）。此时仍可在 **服务 → 带宽监控（`nlbwmon`）** 查看各设备累积流量统计，或在网络概览区查看 `wan` 口总上传/下载实时速率条。

### 4. TTL 串口救砖说明（双槽回退）
SR7110 支持双系统槽位（Slot 0 `0x800000` / Slot 1 `0x3500000`，每槽大小 `0x2d00000`）。如果刷入的新槽位无法正常启动，只需用 TTL 串口擦除坏槽即可自动回退到另一正常槽位：

1. **连接串口**：将 USB 转 TTL 模块按 `TX→RX`、`RX→TX`、`GND→GND`（**不要接 VCC**）连接到路由器串口焊盘，电脑端使用仓库自带脚本打开终端（115200 8N1）：
   ```sh
   python3 tools/uart.py /dev/ttyUSB0 115200
   ```
   （Windows 用户可将 `/dev/ttyUSB0` 替换为对应 `COM` 口，或使用 PuTTY / MobaXterm。）
2. **进入 U-Boot 命令行**：给路由器重新上电，在串口看到 `*** Press 1 means entering boot mode ***` 提示时立即按 `1` 进入 Boot Mode（若提示输入密码，请输入你本机原厂对应的 Boot Mode 密码；已刷入本仓库编译固件的槽位默认关闭密码校验），直至出现 `=>` 提示符。
3. **擦除异常槽位并重启**（**务必确认另一槽位完好，只擦出问题的那个槽位**）：
   - 如果不确定上一轮启动的是哪个槽，先输入 `reset` 让它跑一轮重启（不要按 `1`），看清日志里的启动地址（`0x800000` = Slot 0，`0x3500000` = Slot 1）后再按 `1` 进来操作。
   - 若 **Slot 1（B 槽）** 启动异常，且确认 Slot 0（A 槽）完好：
     ```sh
     mtd erase.spread spi-nand0 0x3500000 0x2d00000
     reset
     ```
   - 若 **Slot 0（A 槽）** 启动异常，且确认 Slot 1（B 槽）完好：
     ```sh
     mtd erase.spread spi-nand0 0x800000 0x2d00000
     reset
     ```
   - （ZTE U-Boot 命令行可能不支持 `&&` 串联，请**分两行输入**。）

> 🛑 **救砖防呆红线（血泪教训）**：
> - **绝对不要盲擦两个槽位！** 如果擦完一个槽位重启后依然无法进入系统，**立刻停手**，拍下完整串口日志求助，切勿继续擦第二个槽位。
> - 如果此前已经**连续刷写过两次**导致双槽均非原厂、或串口已出现整槽 `block @0x800000 ... @0x34e0000 is bad block` 后接 `CAN NOT FIND VALID VERSION!!!`，说明双槽内已无有效引导/固件，**TTL 串口已无法软救**，只能拆下 SPI-NAND 闪存用编程器烧录原厂备份恢复。
> - **切勿**在 U-Boot 中盲目执行来路不明的 `nand erase` / `nand write` 命令（尤其是未经确认的偏移或 AI 自动生成的命令），错误的擦写参数会破坏 OOB / ECC 导致整槽被识别为坏块。
> - **严禁**在 U-Boot 中擦写 `0x0`（`bootloader`）、`0x100000`（`tags`，含 SN/MAC）、`0x200000`（`wifi`，含无线校准）分区！

## 从源码复现编译

```bash
git clone --depth=1 https://github.com/fxfall/ZWRT.git
cd ZWRT
./scripts/feeds update -a && ./scripts/feeds install -a
git apply /path/to/zwrt-overlay/zwrt-sr7110-modified.patch
cp -r /path/to/zwrt-overlay/{target,package} ./
cp /path/to/zwrt-overlay/luci-patches/30_network.js \
   feeds/luci/modules/luci-mod-status/htdocs/luci-static/resources/view/status/include/30_network.js
# 在配置中选择 Target: zte/zx279133 -> Profile: ZTE ZXSLC SR7110 后编译
make -j$(nproc)
```

## 致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT)：提供完整的 ZX279133 开源内核、NPU 驱动、SerDes/XPCS 及 `zte-fwslot` 框架
- [GaoYuCan/sr7100-openwrt](https://github.com/GaoYuCan/sr7100-openwrt)：参考同系列硬件与打包思路
